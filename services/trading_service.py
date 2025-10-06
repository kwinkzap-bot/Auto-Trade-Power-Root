"""
Trading Service Layer for NiftyAutoTrader.

This module contains the core business logic for trading operations,
separated from the Flask routes for better organization and testability.
"""

import os
import time
from typing import Dict, Any, Optional

from modules.signal_processor import SignalProcessor
from modules.data_manager import DataManager
from modules.risk_manager import RiskManager
from modules.token_manager import TokenManager
from modules.logger import log_trading_event, log_error_with_context
from modules.exceptions import (
    CredentialError, APIError, SignalProcessingError,
    OrderExecutionError, DataFetchError, ConfigurationError
)
from modules.utils import (
    update_config_file, validate_order_params,
    get_error_response, get_success_response,
    is_market_open
)
from config.app_config import get_current_symbol_config
from config.kite_config import ZERODHA_CONFIG, TRADING_CONFIG, KITE_RISK_CONFIG
from config.app_config import RISK_CONFIG
from config.dhan_config import DHAN_CONFIG
from config.angel_one_config import ANGEL_ONE_CONFIG

class TradingService:
    """
    Service class for trading operations.

    Handles all trading-related business logic including signal processing,
    order placement, and trade management.
    """

    def __init__(self, logger):
        """
        Initialize trading service.

        Args:
            logger: Logger instance for logging operations
        """
        self.logger = logger
        self.signal_processor = None
        self.data_manager = None
        self.trader = None
        self._initialize_components()

    def _initialize_components(self):
        """Initialize service components."""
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
                excel_file=os.path.join(os.path.dirname(__file__), '..', 'data', 'signals.csv'),
                trade_log_file=os.path.join(os.path.dirname(__file__), '..', 'data', 'trade_log.csv')
            )

            # Initialize risk manager
            self.risk_manager = RiskManager(self.logger)

            # Initialize token manager
            self.token_manager = TokenManager(self.logger)

            self.logger.info("Trading service components initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize trading service components: {e}")
            raise ConfigurationError(f"Trading service initialization failed: {str(e)}")

    def get_signal_details(self, symbol: str, timeframe: str) -> Dict[str, Any]:
        """
        Get detailed signal analysis.

        Args:
            symbol (str): The trading symbol (e.g., 'NIFTY').
            timeframe (str): The chart timeframe (e.g., '5m').

        Returns:
            Dictionary with signal data or error information
        """
        try:
            # Update signal processor with the requested symbol and timeframe
            from config.app_config import AVAILABLE_SYMBOLS
            symbol_config = AVAILABLE_SYMBOLS.get(symbol)
            if symbol_config:
                yfinance_symbol = symbol_config.yfinance
            else:
                yfinance_symbol = '^NSEI'
            self.signal_processor.update_settings(symbol=yfinance_symbol, timeframe=timeframe)
            signals = self.signal_processor.analyze_supertrend()

            if not signals.empty:
                return get_success_response({
                    'signals': signals.to_dict('records'),
                    'count': len(signals)
                })

            return get_success_response({
                'signals': [],
                'count': 0
            })

        except SignalProcessingError as e:
            log_error_with_context(self.logger, e, "Signal processing failed in service")
            return get_error_response('Signal error', 500)
        except DataFetchError as e:
            log_error_with_context(self.logger, e, "Data fetching failed in service")
            # Return empty signals instead of error to prevent UI breaking
            return get_success_response({
                'signals': [],
                'count': 0,
                'message': 'Data unavailable'
            })
        except Exception as e:
            log_error_with_context(self.logger, e, "Unexpected error in signal details service")
            return get_error_response('Server error', 500)

    def generate_broker_token(self, broker: str) -> Dict[str, Any]:
        """
        Generate access token for broker.

        Args:
            broker: Broker name (KITE, DHAN, KOTAK, ANGEL_ONE)

        Returns:
            Dictionary with login URL or error information
        """
        try:
            broker = broker.upper()

            if broker == 'KITE':
                try:
                    from kiteconnect import KiteConnect
                    kite = KiteConnect(api_key=ZERODHA_CONFIG["API_KEY"])
                    login_url = kite.login_url()
                except CredentialError as e:
                    self.logger.error(f"Invalid Kite credentials: {e}")
                    return get_error_response('Invalid credentials', 401)
                except Exception as e:
                    log_error_with_context(self.logger, e, "KiteConnect initialization failed", broker=broker)
                    return get_error_response('Broker init failed', 500)

            elif broker == 'DHAN':
                login_url = "https://web.dhan.co/login"

            elif broker == 'ANGEL_ONE':
                login_url = "https://smartapis.angelone.in/"

            else:
                self.logger.warning(f"Unsupported broker requested: {broker}")
                return get_error_response('Unsupported broker', 400)

            self.logger.info(f"Token generation initiated for broker: {broker}")
            return get_success_response({'login_url': login_url})

        except Exception as e:
            log_error_with_context(self.logger, e, "Token generation error", broker=broker)
            return get_error_response('Internal server error', 500)

    def complete_token_setup(self, broker: str, token: str) -> Dict[str, Any]:
        """
        Complete token setup and save to configuration.

        Args:
            broker: Broker name
            token: Access token

        Returns:
            Dictionary with success status or error information
        """
        try:
            if not token:
                return get_error_response('Token is required', 400)

            broker = broker.upper()

            if broker == 'KITE':
                try:
                    from kiteconnect import KiteConnect
                    import requests
                    
                    # Always treat as request token and call generate_session
                    kite = KiteConnect(api_key=ZERODHA_CONFIG["API_KEY"], timeout=30)
                    self.logger.info(f"Generating session with request_token: {token[:10]}...")
                    
                    for attempt in range(3):
                        try:
                            session = kite.generate_session(token, api_secret=ZERODHA_CONFIG["API_SECRET"])
                            access_token = session["access_token"]
                            self.logger.info(f"Session generated successfully, access_token: {access_token[:10]}...")
                            
                            # Validate the generated token immediately
                            kite.set_access_token(access_token)
                            profile = kite.profile()
                            self.logger.info(f"Token validated successfully for user: {profile.get('user_name', 'Unknown')}")
                            break
                            
                        except requests.exceptions.ReadTimeout:
                            self.logger.warning(f"Token generation timeout on attempt {attempt + 1}")
                            if attempt == 2:
                                return get_error_response('Token timeout', 408)
                            time.sleep(2)
                        except Exception as e:
                            self.logger.error(f"Token generation failed on attempt {attempt + 1}: {e}")
                            if attempt == 2:
                                raise e
                            time.sleep(1)
                    
                    # Update the config with new access token
                    from config.kite_config import update_access_token
                    if update_access_token(access_token):
                        self.logger.info(f"Access token updated successfully: {access_token[:10]}...")
                    else:
                        self.logger.warning("Failed to update access token in config")
                        
                except Exception as e:
                    log_error_with_context(self.logger, e, "Kite token validation failed", broker=broker)
                    return get_error_response('Invalid token', 401)

            elif broker == 'DHAN':
                try:
                    from dhanhq import dhanhq
                    access_token = token
                    dhan = dhanhq(DHAN_CONFIG["CLIENT_ID"], access_token)
                    profile = dhan.get_fund_limits()
                    if profile.get('status') != 'success':
                        return get_error_response('Invalid token', 401)
                except Exception as e:
                    log_error_with_context(self.logger, e, "Dhan token validation failed", broker=broker)
                    return get_error_response('Invalid token', 401)

            elif broker == 'ANGEL_ONE':
                try:
                    try:
                        from smartapi import SmartConnect  # type: ignore
                    except ImportError:
                        return get_error_response('Package not installed', 500)
                    
                    smart_api = SmartConnect(api_key=ANGEL_ONE_CONFIG["API_KEY"])
                    smart_api.setAccessToken(token)
                    smart_api.setPublicToken(ANGEL_ONE_CONFIG.get("PUBLIC_TOKEN", ""))
                    # Test the connection by getting profile
                    profile = smart_api.getProfile(ANGEL_ONE_CONFIG["REFRESH_TOKEN"])
                    if not profile.get('status'):
                        return get_error_response('Invalid token', 401)
                    access_token = token
                except Exception as e:
                    log_error_with_context(self.logger, e, "Angel One token validation failed", broker=broker)
                    return get_error_response('Invalid token', 401)

            else:
                return get_error_response('Unsupported broker', 400)

            # Update .env file with access token
            env_updated = self._update_env_file(broker, access_token)
            
            # Update configuration file
            config_filename = f"{broker.lower()}_config.py"
            config_path = os.path.join(os.path.dirname(__file__), '..', 'config', config_filename)

            config_updated = update_config_file(broker, access_token, config_path)

            if env_updated and config_updated:
                return get_success_response(message=f'{broker} token updated successfully')
            elif env_updated:
                return get_success_response(message=f'{broker} token updated in .env file')
            elif config_updated:
                return get_success_response(message=f'{broker} token updated in config file')
            else:
                return get_error_response('Config update failed', 500)

        except Exception as e:
            log_error_with_context(self.logger, e, "Token completion error", broker=broker)
            return get_error_response('Internal server error', 500)

    def place_order(self, order_params: Dict[str, Any], daily_trades: int) -> Dict[str, Any]:
        """
        Place a trading order.

        Args:
            order_params: Order parameters
            daily_trades: Current daily trade count

        Returns:
            Dictionary with order result or error information
        """
        try:
            # Validate parameters
            validation_errors = validate_order_params(order_params)
            if validation_errors:
                return get_error_response(list(validation_errors.values())[0], 400)

            broker = order_params.get('broker', 'KITE').upper()

            # Check daily trade limits
            if daily_trades >= KITE_RISK_CONFIG["MAX_TRADES_PER_DAY"]:
                self.logger.warning(f"Daily trade limit reached: {daily_trades}/{KITE_RISK_CONFIG['MAX_TRADES_PER_DAY']}")
                return get_error_response('Daily trade limit reached', 429)

            # Check market hours
            # if not is_market_open():
            #     return get_error_response('Market is closed', 403)

            # Get order placer
            if broker == 'DHAN':
                from trading_operations.dhan_order_placer import DhanOrderPlacer
                placer = DhanOrderPlacer()
            elif broker == 'ANGEL_ONE':
                from trading_operations.angel_one_order_placer import AngelOneOrderPlacer
                placer = AngelOneOrderPlacer()
            else:
                from trading_operations.order_placer import OrderPlacer
                placer = OrderPlacer()

            # Place order
            strike = order_params.get('strike')
            option_type = order_params.get('option_type', 'PE')
            transaction_type = order_params.get('transaction_type', 'SELL')
            symbol = order_params.get('symbol', 'NIFTY')
            
            self.logger.info(f"Order params: symbol={symbol}, strike={strike}, option_type={option_type}, transaction_type={transaction_type}")
            
            # Calculate quantity based on symbol lot size
            lot_size = self._get_symbol_lot_size(symbol)
            self.logger.info(f"Calculated lot size for {symbol}: {lot_size}")
            
            # Apply dynamic position sizing if enabled
            quantity = self._calculate_dynamic_position_size(
                order_params, lot_size, daily_trades
            )
            
            # Ensure quantity is a multiple of lot size
            if quantity % lot_size != 0:
                quantity = ((quantity // lot_size) + 1) * lot_size
            
            self.logger.info(f"Final quantity after position sizing: {quantity} (multiple of {lot_size})")

            if strike:
                result = placer.place_custom_order(strike, option_type, transaction_type, quantity)
            else:
                result = placer.place_atm_order(option_type=option_type, transaction_type=transaction_type, quantity=quantity)

            # Log successful order placement
            if result.get('success', False):
                self.logger.info(f"Order placed successfully via service: {broker} {transaction_type} {option_type}")
                log_trading_event(
                    self.logger, "ORDER_PLACED", get_current_symbol_config().trading,
                    transaction_type, result.get('price', 0),
                    broker=broker, option_type=option_type, quantity=quantity
                )

            return result

        except OrderExecutionError as e:
            log_error_with_context(self.logger, e, "Order execution failed in service", broker=broker)
            error_msg = str(e).lower()
            if 'insufficient funds' in error_msg or 'margin' in error_msg:
                return get_error_response('Insufficient funds', 400)
            elif 'lot size' in error_msg or 'minimum quantity' in error_msg:
                return get_error_response('Invalid lot size', 400)
            elif 'invalid strike' in error_msg or 'strike price' in error_msg:
                return get_error_response('Invalid strike price', 400)
            elif 'market' in error_msg and 'closed' in error_msg:
                return get_error_response('Market closed', 403)
            elif 'order rejected' in error_msg:
                return get_error_response('Order rejected', 400)
            else:
                # Extract first sentence or up to first period
                clean_msg = str(e).split('.')[0].strip()
                if len(clean_msg) > 50:
                    clean_msg = clean_msg[:47] + '...'
                return get_error_response(clean_msg, 500)
        except CredentialError as e:
            log_error_with_context(self.logger, e, "Credential error in order placement service", broker=broker)
            return get_error_response('Authentication failed', 401)
        except APIError as e:
            log_error_with_context(self.logger, e, "API error in order placement", broker=broker)
            error_msg = str(e).lower()
            if 'timeout' in error_msg or 'connection' in error_msg:
                return get_error_response('Connection timeout', 408)
            elif 'rate limit' in error_msg or 'too many requests' in error_msg:
                return get_error_response('Too many requests', 429)
            else:
                return get_error_response('Broker API error', 503)
        except Exception as e:
            log_error_with_context(self.logger, e, "Unexpected error in order placement service", broker=broker)
            error_msg = str(e).lower()
            if 'market' in error_msg and 'closed' in error_msg:
                return get_error_response('Market closed', 403)
            elif 'lot size' in error_msg or 'minimum quantity' in error_msg:
                return get_error_response('Invalid lot size', 400)
            elif 'insufficient funds' in error_msg or 'margin' in error_msg:
                return get_error_response('Insufficient funds', 400)
            elif 'network' in error_msg or 'connection' in error_msg:
                return get_error_response('Network error', 503)
            elif 'token' in error_msg or 'authentication' in error_msg:
                return get_error_response('Token expired', 401)
            else:
                # Extract first sentence or up to first period
                clean_msg = str(e).split('.')[0].strip()
                if len(clean_msg) > 50:
                    clean_msg = clean_msg[:47] + '...'
                return get_error_response(clean_msg, 500)

    def close_order(self, order_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Close a trading order.

        Args:
            order_params: Order parameters including order_id and broker

        Returns:
            Dictionary with close result or error information
        """
        try:
            order_id = order_params.get('order_id')
            broker = order_params.get('broker', 'KITE')

            if broker == 'DHAN':
                from trading_operations.dhan_order_closer import DhanOrderCloser
                closer = DhanOrderCloser()
            elif broker == 'ANGEL_ONE':
                from trading_operations.angel_one_order_closer import AngelOneOrderCloser
                closer = AngelOneOrderCloser()
            else:
                from trading_operations.order_closer import OrderCloser
                closer = OrderCloser()

            if order_id:
                result = closer.close_specific_order(order_id)
            else:
                result = closer.close_last_order()

            return result

        except Exception as e:
            log_error_with_context(self.logger, e, "Order closure error in service", broker=broker)
            return get_error_response('Close failed', 500)

    def get_orders(self) -> Dict[str, Any]:
        """
        Get all orders.

        Returns:
            Dictionary with orders data or error information
        """
        try:
            from trading_operations.order_manager import OrderManager
            manager = OrderManager()
            orders = manager.get_all_orders()
            return get_success_response(orders)

        except Exception as e:
            log_error_with_context(self.logger, e, "Get orders error in service")
            return get_error_response('Orders fetch failed', 500)

    def change_symbol(self, new_symbol: str) -> Dict[str, Any]:
        """
        Change trading symbol.

        Args:
            new_symbol: New symbol to trade

        Returns:
            Dictionary with success status or error information
        """
        try:
            from config.app_config import AVAILABLE_SYMBOLS, APP_CONFIG

            if new_symbol not in AVAILABLE_SYMBOLS:
                return get_error_response('Invalid symbol', 400)

            APP_CONFIG.current_symbol = new_symbol

            # Reinitialize signal processor with new symbol
            symbol_config = get_current_symbol_config()
            self.signal_processor = SignalProcessor(
                symbol=symbol_config.yfinance,
                period='1mo',
                timeframe='5m',
                atr_period=12,
                atr_multiplier=4.5
            )

            self.logger.info(f"Symbol changed to: {new_symbol}")
            return get_success_response({'symbol': new_symbol})

        except Exception as e:
            log_error_with_context(self.logger, e, "Symbol change error", symbol=new_symbol)
            return get_error_response('Symbol change failed', 500)

    def change_timeframe(self, new_timeframe: str) -> Dict[str, Any]:
        """
        Change trading timeframe.

        Args:
            new_timeframe: New timeframe for analysis

        Returns:
            Dictionary with success status or error information
        """
        try:
            from config.app_config import AVAILABLE_TIMEFRAMES, APP_CONFIG

            if new_timeframe not in AVAILABLE_TIMEFRAMES:
                return get_error_response('Invalid timeframe', 400)

            APP_CONFIG.current_timeframe = new_timeframe

            # Reinitialize signal processor with new timeframe
            symbol_config = get_current_symbol_config()
            self.signal_processor = SignalProcessor(
                symbol=symbol_config.yfinance,
                period='1mo',
                timeframe=new_timeframe,
                atr_period=12,
                atr_multiplier=4.5
            )

            self.logger.info(f"Timeframe changed to: {new_timeframe}")
            return get_success_response({'timeframe': new_timeframe})

        except Exception as e:
            log_error_with_context(self.logger, e, "Timeframe change error", timeframe=new_timeframe)
            return get_error_response('Timeframe change failed', 500)

    def get_trading_status(self) -> Dict[str, Any]:
        """
        Get current trading status.

        Returns:
            Dictionary with trading status information
        """
        from config.app_config import APP_CONFIG
        return get_success_response({
            'trading_enabled': True,  # This would come from app state
            'daily_trades': 0,       # This would come from app state
            'max_trades': KITE_RISK_CONFIG['MAX_TRADES_PER_DAY'],
            'market_open': is_market_open(),
            'current_symbol': get_current_symbol_config().trading,
            'current_timeframe': APP_CONFIG.current_timeframe,
            'current_broker': APP_CONFIG.current_broker,
            'quantity': TRADING_CONFIG.get('QUANTITY', 1)
        })

    def get_available_symbols(self) -> Dict[str, Any]:
        """
        Get available trading symbols.

        Returns:
            Dictionary with symbols information
        """
        from config.app_config import AVAILABLE_SYMBOLS, APP_CONFIG
        return get_success_response({
            'symbols': list(AVAILABLE_SYMBOLS.keys()),
            'current': APP_CONFIG.current_symbol
        })

    def get_available_timeframes(self) -> Dict[str, Any]:
        """
        Get available timeframes.

        Returns:
            Dictionary with timeframes information
        """
        from config.app_config import AVAILABLE_TIMEFRAMES, APP_CONFIG
        return get_success_response({
            'timeframes': AVAILABLE_TIMEFRAMES,
            'current': APP_CONFIG.current_timeframe
        })

    def change_broker(self, new_broker: str) -> Dict[str, Any]:
        """
        Change trading broker.

        Args:
            new_broker: New broker to use for trading

        Returns:
            Dictionary with success status or error information
        """
        try:
            available_brokers = ['KITE', 'DHAN', 'ANGEL_ONE', 'KOTAK_NEO']

            if new_broker.upper() not in available_brokers:
                return get_error_response('Invalid broker', 400)

            from config.app_config import APP_CONFIG
            APP_CONFIG.current_broker = new_broker.upper()

            self.logger.info(f"Broker changed to: {new_broker.upper()}")
            return get_success_response({'broker': new_broker.upper()})

        except Exception as e:
            log_error_with_context(self.logger, e, "Broker change error", broker=new_broker)
            return get_error_response('Broker change failed', 500)

    def get_available_brokers(self) -> Dict[str, Any]:
        """
        Get available brokers.

        Returns:
            Dictionary with brokers information
        """
        from config.app_config import APP_CONFIG
        available_brokers = ['KITE', 'DHAN', 'ANGEL_ONE', 'KOTAK_NEO']
        return get_success_response({
            'brokers': available_brokers,
            'current': APP_CONFIG.current_broker
        })

    def get_valid_token(self, broker: str) -> Optional[str]:
        """
        Get a valid access token for the specified broker.

        Args:
            broker: Broker name (KITE, DHAN, ANGEL_ONE, KOTAK_NEO)

        Returns:
            Valid access token or None if unavailable
        """
        try:
            return self.token_manager.get_valid_token(broker.upper())
        except Exception as e:
            self.logger.error(f"Failed to get valid token for {broker}: {e}")
            return None

    def refresh_token(self, broker: str, new_token: str) -> Dict[str, Any]:
        """
        Refresh access token for the specified broker.

        Args:
            broker: Broker name
            new_token: New access token

        Returns:
            Dictionary with success status or error information
        """
        try:
            success = self.token_manager.refresh_token(broker.upper(), new_token)
            if success:
                return get_success_response(message=f'{broker} token refreshed successfully')
            else:
                return get_error_response('Failed to refresh token', 500)
        except Exception as e:
            self.logger.error(f"Failed to refresh token for {broker}: {e}")
            return get_error_response('Token refresh failed', 500)

    def get_token_status(self, broker: str) -> Dict[str, Any]:
        """
        Get token status for the specified broker.

        Args:
            broker: Broker name

        Returns:
            Dictionary with token status information
        """
        try:
            status = self.token_manager.get_token_status(broker.upper())
            return get_success_response(status)
        except Exception as e:
            self.logger.error(f"Failed to get token status for {broker}: {e}")
            return get_error_response('Status fetch failed', 500)

    def _update_env_file(self, broker: str, access_token: str) -> bool:
        """
        Update .env file with access token.

        Args:
            broker: Broker name
            access_token: Access token to save

        Returns:
            True if updated successfully, False otherwise
        """
        try:
            env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
            
            # Use correct key for Kite tokens
            if broker.upper() == 'KITE':
                env_key = "ZERODHA_ACCESS_TOKEN"
            else:
                env_key = f"{broker.upper()}_ACCESS_TOKEN"

            # Read existing .env file
            env_content = ""
            if os.path.exists(env_path):
                with open(env_path, 'r') as f:
                    env_content = f.read()

            # Update or add the token
            lines = env_content.split('\n')
            updated = False
            for i, line in enumerate(lines):
                if line.startswith(f"{env_key}="):
                    lines[i] = f"{env_key}={access_token}"
                    updated = True
                    break

            if not updated:
                lines.append(f"{env_key}={access_token}")

            # Write back to .env file
            with open(env_path, 'w') as f:
                f.write('\n'.join(lines))

            self.logger.info(f"Updated {env_key} in .env file")
            return True

        except Exception as e:
            self.logger.error(f"Failed to update .env file: {e}")
            return False

    def _calculate_dynamic_position_size(self, order_params: Dict[str, Any], base_quantity: int, daily_trades: int) -> int:
        """
        Calculate dynamic position size based on risk parameters.

        Args:
            order_params: Order parameters
            base_quantity: Base quantity from config
            daily_trades: Current daily trade count

        Returns:
            Adjusted quantity based on risk assessment
        """
        try:
            # For now, just return the base quantity to avoid lot size issues
            # TODO: Implement proper risk-based position sizing that maintains lot size multiples
            return base_quantity

        except Exception as e:
            self.logger.warning(f"Failed to calculate dynamic position size, using base quantity: {e}")
            return base_quantity

    def _get_symbol_lot_size(self, symbol: str) -> int:
        """
        Get lot size for the given symbol.

        Args:
            symbol: Trading symbol (e.g., 'NIFTY', 'BANKNIFTY')

        Returns:
            Lot size for the symbol
        """
        # Symbol-specific lot sizes (current market lot sizes)
        lot_sizes = {
            'NIFTY': 75,      # Updated lot size from March 2025 expiry
            'BANKNIFTY': 15,
            'FINNIFTY': 40,   # Updated lot size
            'MIDCPNIFTY': 75, # Updated lot size
            'SENSEX': 10,
            'BANKEX': 15
        }
        
        # Get lot size - use simple lookup without multiplier for now
        final_lot_size = lot_sizes.get(symbol.upper(), 75)  # Default to 75 for NIFTY
        
        self.logger.info(f"Symbol: {symbol.upper()}, Lot size: {final_lot_size}")
        
        return final_lot_size