import os
import pandas as pd
import logging
from datetime import datetime
from typing import List, Dict, Optional
from models.database import DatabaseManager
from models.cache import CacheManager
from config.app_config import DATABASE_CONFIG, CACHE_CONFIG, PERFORMANCE_CONFIG

class DataManager:
    def __init__(self, excel_file, trade_log_file, use_database: bool = None):
        """
        Initialize DataManager with support for both CSV and database storage.

        Args:
            excel_file: CSV file path for signals
            trade_log_file: CSV file path for trade logs
            use_database: Whether to use database (auto-detected if None)
        """
        self.excel_file = excel_file
        self.trade_log_file = trade_log_file

        # Auto-detect database usage if not specified
        if use_database is None:
            use_database = PERFORMANCE_CONFIG.enable_database

        self.use_database = use_database

        # Initialize database manager if enabled
        if self.use_database:
            try:
                self.db_manager = DatabaseManager(
                    database_url=DATABASE_CONFIG.url,
                    pool_size=DATABASE_CONFIG.pool_size,
                    max_overflow=DATABASE_CONFIG.max_overflow
                )
                logging.info("Database storage enabled")
            except Exception as e:
                logging.error(f"Failed to initialize database: {e}")
                self.use_database = False
                self.db_manager = None
        else:
            self.db_manager = None

        # Initialize cache manager if enabled
        if PERFORMANCE_CONFIG.enable_cache:
            try:
                self.cache_manager = CacheManager(
                    host=CACHE_CONFIG.host,
                    port=CACHE_CONFIG.port,
                    db=CACHE_CONFIG.db,
                    password=CACHE_CONFIG.password
                )
                logging.info("Redis caching enabled")
            except Exception as e:
                logging.error(f"Failed to initialize cache: {e}")
                self.cache_manager = None
        else:
            self.cache_manager = None
    
    def read_signals(self):
        try:
            if os.path.exists(self.excel_file):
                df = pd.read_csv(self.excel_file)
                return df.to_dict('records')
            return []
        except Exception as e:
            logging.error(f"Error reading CSV: {e}")
            return []
    
    def save_signal(self, signal_data):
        try:
            if 'Signal' not in signal_data:
                raise KeyError("'Signal' key missing from signal_data")
            
            df = pd.DataFrame([signal_data])
            df.to_csv(self.excel_file, mode='a', header=not os.path.exists(self.excel_file), index=False)
            logging.info(f"Signal saved: {signal_data['Signal']}")
        except KeyError as e:
            logging.error(f"Invalid signal data: {e}")
        except Exception as e:
            logging.error(f"Error saving signal: {e}")
    
    def log_trade(self, trade_data):
        try:
            # Check file existence atomically with write operation
            file_exists = os.path.exists(self.trade_log_file)
            df = pd.DataFrame([trade_data])
            df.to_csv(self.trade_log_file, mode='a', header=not file_exists, index=False)
        except (IOError, OSError, PermissionError) as e:
            logging.error(f"File operation error logging trade: {e}")
        except Exception as e:
            logging.error(f"Error logging trade: {e}")
    
    def get_trade_log(self):
        try:
            if os.path.exists(self.trade_log_file):
                df = pd.read_csv(self.trade_log_file)
                return df.to_dict('records')
            return []
        except FileNotFoundError:
            logging.warning(f"Trade log file not found: {self.trade_log_file}")
            return []
        except PermissionError as e:
            logging.error(f"Permission denied accessing trade log: {e}")
            return []
        except pd.errors.EmptyDataError:
            logging.warning("Trade log file is empty")
            return []
        except Exception as e:
            logging.error(f"Trade log error: {e}")
            return []

    # Database Methods

    def save_signal_db(self, signal_data: Dict) -> bool:
        """
        Save signal to database with caching.

        Args:
            signal_data: Signal data dictionary

        Returns:
            True if successful, False otherwise
        """
        if not self.use_database or not self.db_manager:
            logging.warning("Database not available, falling back to CSV")
            return self.save_signal(signal_data)

        try:
            # Add dateTime if not present
            if 'dateTime' not in signal_data:
                signal_data['dateTime'] = datetime.utcnow()

            # Save to database
            success = self.db_manager.save_signal(signal_data)

            if success:
                # Cache the signal for quick retrieval
                if self.cache_manager:
                    symbol = signal_data.get('symbol', 'NIFTY')
                    cached_signals = self.cache_manager.get_cached_signal_history(symbol) or []
                    cached_signals.append(signal_data)

                    # Keep only recent signals in cache (last 1000)
                    if len(cached_signals) > 1000:
                        cached_signals = cached_signals[-1000:]

                    self.cache_manager.cache_signal_history(
                        symbol,
                        cached_signals,
                        CACHE_CONFIG.ttl_signal_history
                    )

                logging.info(f"Signal saved to database: {signal_data.get('signal_type', 'UNKNOWN')}")
                return True
            else:
                logging.error("Failed to save signal to database")
                return False

        except Exception as e:
            logging.error(f"Error saving signal to database: {e}")
            return False

    def save_trade_db(self, trade_data: Dict) -> bool:
        """
        Save trade to database with caching.

        Args:
            trade_data: Trade data dictionary

        Returns:
            True if successful, False otherwise
        """
        if not self.use_database or not self.db_manager:
            logging.warning("Database not available, falling back to CSV")
            return self.log_trade(trade_data)

        try:
            # Add dateTime if not present
            if 'dateTime' not in trade_data:
                trade_data['dateTime'] = datetime.utcnow()

            # Save to database
            success = self.db_manager.save_trade(trade_data)

            if success:
                # Cache the trade for quick retrieval
                if self.cache_manager:
                    symbol = trade_data.get('symbol', 'NIFTY')
                    cached_trades = self.cache_manager.get_cached_trade_history(symbol) or []
                    cached_trades.append(trade_data)

                    # Keep only recent trades in cache (last 500)
                    if len(cached_trades) > 500:
                        cached_trades = cached_trades[-500:]

                    self.cache_manager.cache_trade_history(
                        symbol,
                        cached_trades,
                        CACHE_CONFIG.ttl_trade_history
                    )

                logging.info(f"Trade saved to database: {trade_data.get('order_id', 'UNKNOWN')}")
                return True
            else:
                logging.error("Failed to save trade to database")
                return False

        except Exception as e:
            logging.error(f"Error saving trade to database: {e}")
            return False

    def get_recent_signals_db(self, symbol: str, limit: int = 100) -> List[Dict]:
        """
        Get recent signals from database with caching.

        Args:
            symbol: Trading symbol
            limit: Maximum number of signals to return

        Returns:
            List of signal dictionaries
        """
        if not self.use_database or not self.db_manager:
            logging.warning("Database not available, falling back to CSV")
            return self.read_signals()

        try:
            # Try cache first
            if self.cache_manager:
                cached_signals = self.cache_manager.get_cached_signal_history(symbol)
                if cached_signals:
                    # Return most recent signals up to limit
                    return cached_signals[-limit:] if len(cached_signals) > limit else cached_signals

            # Fetch from database
            signals = self.db_manager.get_recent_signals(symbol, limit)

            # Cache the results
            if self.cache_manager and signals:
                self.cache_manager.cache_signal_history(
                    symbol,
                    signals,
                    CACHE_CONFIG.ttl_signal_history
                )

            return signals

        except Exception as e:
            logging.error(f"Error fetching signals from database: {e}")
            return []

    def get_trades_by_date_range_db(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """
        Get trades within date range from database.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of trade dictionaries
        """
        if not self.use_database or not self.db_manager:
            logging.warning("Database not available, falling back to CSV")
            return self.get_trade_log()

        try:
            return self.db_manager.get_trades_by_date_range(start_date, end_date)
        except Exception as e:
            logging.error(f"Error fetching trades from database: {e}")
            return []

    # Cache-Only Methods

    def cache_market_data(self, symbol: str, timeframe: str, data: List[Dict]) -> bool:
        """
        Cache market data in Redis.

        Args:
            symbol: Trading symbol
            timeframe: Data timeframe
            data: Market data list

        Returns:
            True if successful, False otherwise
        """
        if not self.cache_manager:
            return False

        try:
            return self.cache_manager.cache_market_data(
                symbol,
                timeframe,
                data,
                CACHE_CONFIG.ttl_market_data
            )
        except Exception as e:
            logging.error(f"Error caching market data: {e}")
            return False

    def get_cached_market_data(self, symbol: str, timeframe: str) -> Optional[List[Dict]]:
        """
        Get cached market data.

        Args:
            symbol: Trading symbol
            timeframe: Data timeframe

        Returns:
            Cached market data or None
        """
        if not self.cache_manager:
            return None

        try:
            return self.cache_manager.get_cached_market_data(symbol, timeframe)
        except Exception as e:
            logging.error(f"Error getting cached market data: {e}")
            return None

    def get_cache_stats(self) -> Dict:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache statistics
        """
        if not self.cache_manager:
            return {'status': 'disabled', 'keys': 0, 'memory': 0}

        return self.cache_manager.get_cache_stats()

    def clear_symbol_cache(self, symbol: str) -> bool:
        """
        Clear all cache entries for a specific symbol.

        Args:
            symbol: Trading symbol

        Returns:
            True if successful, False otherwise
        """
        if not self.cache_manager:
            return False

        return self.cache_manager.clear_symbol_cache(symbol)

    # Health Check Methods

    def log_system_health(self, component: str, status: str, response_time: float = None,
                         error_message: str = None, metadata: Dict = None) -> bool:
        """
        Log system health metrics.

        Args:
            component: System component name
            status: Health status
            response_time: Response time in seconds
            error_message: Error message if any
            metadata: Additional metadata

        Returns:
            True if successful, False otherwise
        """
        if not self.use_database or not self.db_manager:
            return False

        return self.db_manager.log_system_health(component, status, response_time, error_message, metadata)

    def get_health_metrics(self, component: str = None, hours: int = 24) -> List[Dict]:
        """
        Get health metrics for analysis.

        Args:
            component: Optional component filter
            hours: Hours to look back

        Returns:
            List of health records
        """
        if not self.use_database or not self.db_manager:
            return []

        return self.db_manager.get_health_metrics(component, hours)

    def close(self):
        """Close database and cache connections."""
        if self.db_manager:
            self.db_manager.close()
        if self.cache_manager:
            self.cache_manager.close()
