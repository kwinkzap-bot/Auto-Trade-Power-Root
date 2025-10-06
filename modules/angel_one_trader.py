"""
Angel One SmartAPI Trader for NiftyAutoTrader.

This module handles Angel One SmartAPI trading operations.
"""

import logging
import time
from config.angel_one_config import ANGEL_ONE_CONFIG, ANGEL_ONE_TRADING_CONFIG, ANGEL_ONE_RISK_CONFIG
from config.app_config import get_current_symbol_config

class AngelOneTrader:
    """Trader class for Angel One SmartAPI operations."""

    def __init__(self, enable_trading=True):
        """
        Initialize Angel One trader.

        Args:
            enable_trading: Whether to enable actual trading operations
        """
        self.enable_trading = enable_trading
        self.smart_api = None

        if enable_trading:
            try:
                from SmartApi import SmartConnect
                self.smart_api = SmartConnect(api_key=ANGEL_ONE_CONFIG["API_KEY"])

                # Set access token if available
                if ANGEL_ONE_CONFIG.get("ACCESS_TOKEN"):
                    self.smart_api.setAccessToken(ANGEL_ONE_CONFIG["ACCESS_TOKEN"])
                    self.smart_api.setPublicToken(ANGEL_ONE_CONFIG["PUBLIC_TOKEN"])

                logging.info("Angel One SmartAPI initialized successfully")
            except ImportError:
                logging.error("SmartApi library not installed. Run: pip install smartapi-python")
                self.enable_trading = False
            except Exception as e:
                logging.error(f"Failed to initialize Angel One SmartAPI: {e}")
                self.enable_trading = False

    def close_existing_positions(self):
        """
        Close all existing positions.
        """
        if not self.enable_trading:
            logging.info("Trading disabled - Would close existing positions")
            return

        try:
            # Get current positions
            positions = self.smart_api.position()

            if positions['status'] and positions['data']:
                for position in positions['data']:
                    if position["netqty"] != 0 and get_current_symbol_config().trading in position["tradingsymbol"]:
                        symbol = position["tradingsymbol"]
                        qty = abs(position["netqty"])
                        transaction_type = "SELL" if position["netqty"] > 0 else "BUY"

                        self.place_order(symbol, transaction_type, qty)
                        logging.info(f"Closed position: {symbol}")
            else:
                logging.info("No positions to close")

        except Exception as e:
            logging.error(f"Error closing positions: {e}")

    def place_order(self, symbol, transaction_type, quantity=None):
        """
        Place a trading order.

        Args:
            symbol: Trading symbol
            transaction_type: BUY or SELL
            quantity: Order quantity

        Returns:
            Order ID if successful, None otherwise
        """
        if not self.enable_trading:
            logging.info(f"Trading disabled - Would place: {transaction_type} {symbol}")
            return "DEMO_ORDER"

        try:
            order_params = {
                "variety": ANGEL_ONE_TRADING_CONFIG["VARIETY"],
                "tradingsymbol": symbol,
                "symboltoken": self._get_symbol_token(symbol),
                "transactiontype": transaction_type,
                "exchange": ANGEL_ONE_TRADING_CONFIG["EXCHANGE"],
                "ordertype": ANGEL_ONE_TRADING_CONFIG["ORDER_TYPE"],
                "producttype": ANGEL_ONE_TRADING_CONFIG["PRODUCT"],
                "duration": "DAY",
                "quantity": quantity or ANGEL_ONE_TRADING_CONFIG["QUANTITY"]
            }

            # Add price for limit orders
            if ANGEL_ONE_TRADING_CONFIG["ORDER_TYPE"] == "LIMIT":
                order_params["price"] = 0  # Would need to get current price

            response = self.smart_api.placeOrder(order_params)

            if response['status'] and response['data']:
                order_id = response['data']['orderid']
                logging.info(f"Order placed: {transaction_type} {symbol}, Order ID: {order_id}")
                return order_id
            else:
                logging.error(f"Order failed: {response.get('message', 'Unknown error')}")
                return None

        except Exception as e:
            logging.error(f"Angel One API error placing order for {symbol}: {e}")
            return None

    def _get_symbol_token(self, symbol):
        """
        Get symbol token for Angel One API.

        Args:
            symbol: Trading symbol

        Returns:
            Symbol token string
        """
        # This would need to be implemented with Angel One's instrument master
        # For now, return a placeholder based on symbol pattern
        try:
            # Extract strike and type from option symbol
            if symbol.endswith(('CE', 'PE')):
                # NIFTY24DEC24500CE -> 24500CE
                strike_info = symbol[-7:]  # Last 7 characters for strike + type
                return f"NIFTY_{strike_info}"
            else:
                return "NIFTY_FUT"
        except:
            return "NIFTY_FUT"  # Default fallback

    def execute_trade(self, signal_data):
        """
        Execute a complete trade based on signal data.

        Args:
            signal_data: Dictionary with signal information

        Returns:
            True if successful, False otherwise
        """
        try:
            logging.info("*** SIGNAL CHANGE - Exiting previous positions ***")
            self.close_existing_positions()
            time.sleep(1)

            signal = signal_data['Signal']
            buy_option = signal_data['buyOption']
            sell_option = signal_data['sellOption']

            # Validate option format
            if len(buy_option) < 3 or not buy_option.endswith(('CE', 'PE')):
                raise ValueError(f"Invalid buy option format: {buy_option}")
            if len(sell_option) < 3 or not sell_option.endswith(('CE', 'PE')):
                raise ValueError(f"Invalid sell option format: {sell_option}")

            buy_type = buy_option[-2:]
            buy_strike = buy_option[:-2]
            sell_type = sell_option[-2:]
            sell_strike = sell_option[:-2]

            if not buy_strike.isdigit() or not sell_strike.isdigit():
                raise ValueError(f"Invalid strike prices: {buy_strike}, {sell_strike}")

            trading_symbol = get_current_symbol_config().trading
            expiry_date = ANGEL_ONE_TRADING_CONFIG["EXPIRY_DATE"]
            buy_symbol = f"{trading_symbol}{expiry_date}{buy_strike}{buy_type}"
            sell_symbol = f"{trading_symbol}{expiry_date}{sell_strike}{sell_type}"

            logging.info(f"*** Placing NEW {signal} signal orders ***")

            buy_order = self.place_order(buy_symbol, "BUY")
            sell_order = self.place_order(sell_symbol, "SELL")

            if buy_order and sell_order:
                logging.info(f"Trade completed: {signal} spread executed")
                return True
            else:
                logging.error("Failed to execute complete new trade")
                return False

        except Exception as e:
            logging.error(f"Error executing trade: {e}")
            return False

    def get_positions(self):
        """
        Get current positions.

        Returns:
            Positions data or None if failed
        """
        if not self.enable_trading:
            return []

        try:
            response = self.smart_api.position()
            if response['status']:
                return response['data']
            else:
                logging.error(f"Failed to get positions: {response.get('message')}")
                return []
        except Exception as e:
            logging.error(f"Error getting positions: {e}")
            return []

    def get_orders(self):
        """
        Get order history.

        Returns:
            Orders data or None if failed
        """
        if not self.enable_trading:
            return []

        try:
            response = self.smart_api.orderBook()
            if response['status']:
                return response['data']
            else:
                logging.error(f"Failed to get orders: {response.get('message')}")
                return []
        except Exception as e:
            logging.error(f"Error getting orders: {e}")
            return []
