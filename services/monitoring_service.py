"""
Background Monitoring Service for NiftyAutoTrader.

This module handles the background monitoring of trading signals,
trade execution, and system health checks.
"""

import time
import threading
from typing import Optional, Dict, Any
import logging

from modules.signal_processor import SignalProcessor
from modules.trader import ZerodhaTrader
from modules.data_manager import DataManager
from modules.logger import log_trading_event, log_error_with_context
from modules.exceptions import (
    SignalProcessingError, DataFetchError, OrderExecutionError,
    CredentialError, TradingError
)
from modules.utils import is_market_open
from config.app_config import get_current_symbol_config
from config.app_config import RISK_CONFIG

class MonitoringService:
    """
    Service for background monitoring of trading signals and execution.

    Handles continuous monitoring, signal processing, and automated trading
    with proper error handling and recovery mechanisms.
    """

    def __init__(self, logger, app_state):
        """
        Initialize monitoring service.

        Args:
            logger: Logger instance
            app_state: Application state manager
        """
        self.logger = logger
        self.app_state = app_state
        self.signal_processor = None
        self.data_manager = None
        self.trader = None
        self.previous_signal = None
        self.consecutive_errors = 0
        self.max_consecutive_errors = 5
        self.is_running = False
        self.monitor_thread = None

    def initialize(self):
        """Initialize monitoring components."""
        try:
            # Initialize signal processor
            symbol_config = get_current_symbol_config()
            self.signal_processor = SignalProcessor(
                symbol=symbol_config.yfinance,
                period='1mo',
                timeframe='5m'
            )

            # Initialize data manager
            self.data_manager = DataManager(
                excel_file='data/signals.csv',
                trade_log_file='data/trade_log.csv'
            )

            # Initialize trader if trading is enabled
            if self.app_state.get_trading_enabled():
                try:
                    from config.app_config import APP_CONFIG
                    current_broker = APP_CONFIG.get('CURRENT_BROKER', 'KITE')

                    if current_broker == 'ANGEL_ONE':
                        from modules.angel_one_trader import AngelOneTrader
                        self.trader = AngelOneTrader()
                    elif current_broker == 'DHAN':
                        from modules.dhan_trader import DhanTrader
                        self.trader = DhanTrader()
                    elif current_broker == 'KOTAK_NEO':
                        from modules.kotak_neo_trader import KotakNeoTrader
                        self.trader = KotakNeoTrader()
                    else:
                        # Default to ZerodhaTrader for KITE
                        self.trader = ZerodhaTrader(self.app_state.get_trading_enabled())

                    self.logger.info(f"Trading enabled with {current_broker} broker - Orders will be placed")
                except CredentialError as e:
                    self.logger.error(f"Credential error during trader initialization: {e}")
                    log_error_with_context(self.logger, e, "Trader initialization failed due to credentials")
                except Exception as e:
                    self.logger.error(f"Failed to initialize trader: {e}")
                    log_error_with_context(self.logger, e, "Failed to initialize trader")

            # Initialize with latest signal from history
            self._initialize_from_history()

            self.logger.info("Monitoring service initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize monitoring service: {e}")
            raise

    def _initialize_from_history(self):
        """Initialize with latest signal from history on startup."""
        try:
            existing_signals = self.data_manager.read_signals()
            if existing_signals and len(existing_signals) > 0:
                latest_signal = existing_signals[-1]
                self.app_state.set_signal_data(latest_signal)
                self.previous_signal = latest_signal['Signal']

                self.logger.info(f"Initialized with latest signal: {latest_signal['Signal']}")
                log_trading_event(
                    self.logger, "INITIALIZATION", get_current_symbol_config().trading,
                    latest_signal['Signal'], latest_signal['Price']
                )

        except Exception as e:
            log_error_with_context(self.logger, e, "Failed to initialize signal data")
            self.consecutive_errors += 1

    def start_monitoring(self):
        """Start the background monitoring thread."""
        if self.is_running:
            self.logger.warning("Monitoring service is already running")
            return

        self.is_running = True
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
        self.logger.info("Background monitoring started")

    def stop_monitoring(self):
        """Stop the background monitoring thread."""
        self.is_running = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        self.logger.info("Background monitoring stopped")

    def _monitoring_loop(self):
        """Main monitoring loop running in background thread."""
        self.logger.info("Starting monitoring loop")

        while self.is_running:
            try:
                self._process_signals()
                self._handle_errors()

            except Exception as e:
                self.logger.error(f"Unexpected error in monitoring loop: {e}")
                log_error_with_context(self.logger, e, "Unexpected error in monitoring loop")
                self.consecutive_errors += 1
                self._handle_errors()

    def _process_signals(self):
        """Process trading signals and execute trades if needed."""
        try:
            # Check if market is open
            if not is_market_open():
                time.sleep(300)  # Sleep for 5 minutes if market is closed
                return

            # Read existing signals
            existing_signals = self.data_manager.read_signals()

            # Get current live signal
            signal_data = self.signal_processor.get_live_signal(existing_signals)

            if signal_data and self._should_process_signal(signal_data):
                self._handle_signal_change(signal_data)

            # Reset error counter on successful iteration
            self.consecutive_errors = 0

        except SignalProcessingError as e:
            log_error_with_context(self.logger, e, "Signal processing error")
            self.consecutive_errors += 1
        except DataFetchError as e:
            log_error_with_context(self.logger, e, "Data fetching error")
            self.consecutive_errors += 1
        except Exception as e:
            log_error_with_context(self.logger, e, "Unexpected error in signal processing")
            self.consecutive_errors += 1

    def _should_process_signal(self, signal_data: Dict[str, Any]) -> bool:
        """
        Determine if a signal should be processed.

        Args:
            signal_data: Signal data to evaluate

        Returns:
            True if signal should be processed, False otherwise
        """
        # Check if signal has changed
        if self.previous_signal == signal_data['Signal']:
            return False

        # Check daily trade limits
        if self.app_state.get_daily_trades() >= RISK_CONFIG["MAX_TRADES_PER_DAY"]:
            self.logger.warning(f"Daily trade limit reached: {self.app_state.get_daily_trades()}")
            return False

        return True

    def _handle_signal_change(self, signal_data: Dict[str, Any]):
        """
        Handle signal change and execute trade if appropriate.

        Args:
            signal_data: New signal data
        """
        try:
            # Save signal to data manager
            self.data_manager.save_signal(signal_data)

            # Update application state
            self.app_state.set_signal_data(signal_data)

            # Log signal change
            log_trading_event(
                self.logger, "SIGNAL_CHANGE", get_current_symbol_config().trading,
                signal_data['Signal'], signal_data['Price'],
                previous_signal=self.previous_signal
            )

            # Execute trade if trader is available and not first signal
            if self.trader and self.previous_signal is not None:
                self._execute_trade(signal_data)

            # Update previous signal
            self.previous_signal = signal_data['Signal']

        except Exception as e:
            log_error_with_context(self.logger, e, "Error handling signal change", signal=signal_data['Signal'])

    def _execute_trade(self, signal_data: Dict[str, Any]):
        """
        Execute trade based on signal data.

        Args:
            signal_data: Signal data for trade execution
        """
        try:
            success = self.trader.execute_trade(signal_data)

            if success:
                self.app_state.increment_trades()
                self.logger.info(f"Trade executed successfully. Daily trades: {self.app_state.get_daily_trades()}")
            else:
                self.logger.warning("Trade execution returned False")

        except OrderExecutionError as e:
            log_error_with_context(self.logger, e, "Order execution failed", signal=signal_data['Signal'])
        except Exception as e:
            log_error_with_context(self.logger, e, "Unexpected error during trade execution", signal=signal_data['Signal'])

    def _handle_errors(self):
        """Handle consecutive errors with exponential backoff."""
        if self.consecutive_errors <= 0:
            # No errors, normal sleep
            time.sleep(300)
            return

        if self.consecutive_errors >= self.max_consecutive_errors:
            # Too many errors, extended sleep
            sleep_time = 300
            self.logger.warning(f"Too many consecutive errors ({self.consecutive_errors}), extending sleep time to {sleep_time} seconds")
        else:
            # Progressive delay based on error count
            sleep_time = 60 * self.consecutive_errors
            self.logger.warning(f"Error count: {self.consecutive_errors}, sleeping for {sleep_time} seconds")

        time.sleep(sleep_time)

    def get_status(self) -> Dict[str, Any]:
        """
        Get monitoring service status.

        Returns:
            Dictionary with status information
        """
        return {
            'is_running': self.is_running,
            'consecutive_errors': self.consecutive_errors,
            'previous_signal': self.previous_signal,
            'daily_trades': self.app_state.get_daily_trades(),
            'max_trades': RISK_CONFIG["MAX_TRADES_PER_DAY"],
            'market_open': is_market_open()
        }

    def reset_error_count(self):
        """Reset consecutive error count."""
        self.consecutive_errors = 0
        self.logger.info("Error count reset manually")

    def force_signal_check(self) -> Optional[Dict[str, Any]]:
        """
        Force a signal check outside of normal intervals.

        Returns:
            Signal data if available, None otherwise
        """
        try:
            existing_signals = self.data_manager.read_signals()
            return self.signal_processor.get_live_signal(existing_signals)
        except Exception as e:
            self.logger.error(f"Error in forced signal check: {e}")
            return None