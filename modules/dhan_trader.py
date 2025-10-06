import logging
import time
from config.dhan_config import DHAN_CONFIG, DHAN_TRADING_CONFIG, DHAN_RISK_CONFIG
from config.app_config import get_current_symbol_config

class DhanTrader:
    def __init__(self, enable_trading=True):
        self.enable_trading = enable_trading
        if enable_trading:
            try:
                from dhanhq import dhanhq
                self.dhan = dhanhq(DHAN_CONFIG["CLIENT_ID"], DHAN_CONFIG["ACCESS_TOKEN"])
            except ImportError:
                logging.error("dhanhq library not installed. Run: pip install dhanhq")
                self.enable_trading = False
        
    def close_existing_positions(self):
        if not self.enable_trading:
            logging.info("Trading disabled - Would close existing positions")
            return
            
        try:
            positions = self.dhan.get_positions()
            if positions['status'] == 'success':
                for position in positions['data']:
                    if position["netQty"] != 0 and get_current_symbol_config().trading in position["tradingSymbol"]:
                        symbol = position["tradingSymbol"]
                        qty = abs(position["netQty"])
                        transaction_type = "SELL" if position["netQty"] > 0 else "BUY"
                        
                        self.place_order(symbol, transaction_type, qty)
                        logging.info(f"Closed position: {symbol}")
        except Exception as e:
            logging.error(f"Error closing positions: {e}")
    
    def place_order(self, symbol, transaction_type, quantity=None):
        if not self.enable_trading:
            logging.info(f"Trading disabled - Would place: {transaction_type} {symbol}")
            return "DEMO_ORDER"
            
        try:
            order_id = self.dhan.place_order(
                security_id=self.get_security_id(symbol),
                exchange_segment=self.dhan.FNO,
                transaction_type=self.dhan.BUY if transaction_type == "BUY" else self.dhan.SELL,
                quantity=quantity or DHAN_TRADING_CONFIG["QUANTITY"],
                order_type=self.dhan.MARKET,
                product_type=self.dhan.INTRA,
                price=0
            )
            
            if order_id['status'] == 'success':
                logging.info(f"Order placed: {transaction_type} {symbol}, Order ID: {order_id['data']['orderId']}")
                return order_id['data']['orderId']
            else:
                logging.error(f"Order failed: {order_id['remarks']}")
                return None
        except Exception as e:
            logging.error(f"Dhan API error placing order for {symbol}: {e}")
            return None
    
    def get_security_id(self, symbol):
        # This would need to be implemented with Dhan's instrument master
        # For now, return a placeholder
        return "52175"  # NIFTY option example
    
    def execute_trade(self, signal_data):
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
            expiry_date = DHAN_TRADING_CONFIG["EXPIRY_DATE"]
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