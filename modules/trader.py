import logging  # Import logging for trade execution logs
import time  # Import time for delays between operations
import pandas as pd  # Import pandas for data handling
from kiteconnect import KiteConnect  # Import Zerodha KiteConnect API
from config.kite_config import ZERODHA_CONFIG, TRADING_CONFIG, KITE_RISK_CONFIG, get_current_expiry  # Import trading configurations
from config.app_config import get_current_symbol_config  # Import app configuration

class ZerodhaTrader:  # Class to handle Zerodha trading operations
    def __init__(self, enable_trading=True):  # Initialize trader with trading enable/disable flag
        self.enable_trading = enable_trading  # Store trading enabled status
        self.api_key = ZERODHA_CONFIG["API_KEY"]  # Store API key
    
    def _get_kite_instance(self):  # Method to get fresh KiteConnect instance
        from config.kite_config import ZERODHA_CONFIG  # Import fresh config
        kite = KiteConnect(api_key=self.api_key)  # Create KiteConnect instance
        kite.set_access_token(ZERODHA_CONFIG["ACCESS_TOKEN"])  # Set current access token
        return kite
        
    def close_existing_positions(self):
        if not self.enable_trading:
            logging.info("Trading disabled - Would close existing positions")
            return
            
        try:
            kite = self._get_kite_instance()  # Get fresh kite instance
            positions = kite.positions()["net"]
            for position in positions:
                if position["quantity"] != 0 and get_current_symbol_config().trading in position["tradingsymbol"]:
                    symbol = position["tradingsymbol"]
                    qty = abs(position["quantity"])
                    transaction_type = "SELL" if position["quantity"] > 0 else "BUY"
                    
                    self.place_order(symbol, transaction_type, qty)
                    logging.info(f"Closed position: {symbol}")
        except Exception as e:
            logging.error(f"Error closing positions: {e}")
    
    def place_order(self, symbol, transaction_type, quantity=None):
        if not self.enable_trading:
            logging.info(f"Trading disabled - Would place: {transaction_type} {symbol}")
            return "DEMO_ORDER"
            
        try:
            kite = self._get_kite_instance()  # Get fresh kite instance
            order_id = kite.place_order(
                variety=kite.VARIETY_REGULAR,
                exchange=TRADING_CONFIG["EXCHANGE"],
                tradingsymbol=symbol,
                transaction_type=transaction_type,
                quantity=quantity or TRADING_CONFIG["QUANTITY"],
                product=TRADING_CONFIG["PRODUCT"],
                order_type=TRADING_CONFIG["ORDER_TYPE"]
            )
            logging.info(f"Order placed: {transaction_type} {symbol}, Order ID: {order_id}")
            return order_id
        except Exception as e:
            logging.error(f"Kite API error placing order for {symbol}: {e}")
            return None
    
    def execute_trade(self, signal_data):
        try:
            logging.info("*** SIGNAL CHANGE - Exiting previous positions ***")
            self.close_existing_positions()
            # Configurable delay for position closing
            delay = TRADING_CONFIG.get('POSITION_CLOSE_DELAY', 1)
            time.sleep(delay)
            
            signal = signal_data['Signal']
            buy_option = signal_data['buyOption']
            sell_option = signal_data['sellOption']
            
            # Validate and extract option components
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
            expiry_date = get_current_expiry(trading_symbol)  # Get dynamic expiry date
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