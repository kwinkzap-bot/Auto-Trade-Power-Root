import json  # Import json for file operations
import os  # Import os for file path operations
import logging  # Import logging for error tracking
from datetime import datetime, timezone  # Import datetime for dateTimes
from kiteconnect import KiteConnect  # Import KiteConnect for trading API
from config.kite_config import ZERODHA_CONFIG, TRADING_CONFIG  # Import trading configurations
from config.app_config import FILE_CONFIG  # Import file configurations

class OrderCloser:  # Class to handle order closing operations
    def __init__(self):  # Initialize order closer
        self.kite = KiteConnect(api_key=ZERODHA_CONFIG["API_KEY"])  # Create KiteConnect instance
        self.kite.set_access_token(ZERODHA_CONFIG["ACCESS_TOKEN"])  # Set access token for authentication
    
    def get_open_orders(self):  # Method to get all open orders from file
        orders_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), FILE_CONFIG['TEST_ORDERS_FILE'])  # Get orders file path
        
        if not os.path.exists(orders_file):  # Check if orders file exists
            return []  # Return empty list if file doesn't exist
        
        try:  # Try to read orders from file
            with open(orders_file, 'r') as f:  # Open file for reading
                orders = json.load(f)  # Load orders from file
            return orders  # Return loaded orders
        except Exception as e:  # Handle any errors in file reading
            logging.error(f"Error reading orders file: {e}")  # Log error message
            return []  # Return empty list on error
    
    def close_last_order(self):  # Method to close the most recent open order
        try:  # Try to close last order
            orders = self.get_open_orders()  # Get all orders from file
            
            if not orders:  # Check if any orders exist
                return {'success': False, 'error': 'No orders to close'}  # Return error if no orders
            
            last_order = orders[-1]  # Get the most recent order
            
            if last_order['status'] == 'CLOSED':  # Check if order is already closed
                return {'success': False, 'error': 'Order already closed'}  # Return error if already closed
            
            close_order_id = self.kite.place_order(  # Place opposite order to close position
                variety=self.kite.VARIETY_REGULAR,  # Use regular order variety
                exchange=TRADING_CONFIG["EXCHANGE"],  # Use NFO exchange
                tradingsymbol=last_order['symbol'],  # Use same option symbol
                transaction_type="BUY" if last_order['type'] == "SELL" else "SELL",  # Use opposite transaction type
                quantity=last_order['quantity'],  # Use same quantity
                product=TRADING_CONFIG["PRODUCT"],  # Use product type from config
                order_type=self.kite.ORDER_TYPE_MARKET  # Use market order type
            )
            
            last_order['status'] = 'CLOSED'  # Update order status to closed
            last_order['close_order_id'] = close_order_id  # Store close order ID
            last_order['close_dateTime'] = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')  # Store close dateTime
            
            self._save_orders(orders)  # Save updated orders to file
            logging.info(f"Order closed: {last_order['symbol']}, Close Order ID: {close_order_id}")  # Log successful order closure
            return {'success': True, 'close_order_id': close_order_id}  # Return success response
            
        except Exception as e:  # Handle any errors in order closing
            logging.error(f"Order closure error: {e}")  # Log error message
            return {'success': False, 'error': str(e)}  # Return error response
    
    def close_specific_order(self, order_id):  # Method to close a specific order by ID
        try:  # Try to close specific order
            orders = self.get_open_orders()  # Get all orders from file
            
            target_order = None  # Initialize target order as None
            for order in orders:  # Loop through all orders
                if order['order_id'] == order_id and order['status'] == 'PLACED':  # Find matching open order
                    target_order = order  # Set target order
                    break  # Exit loop when found
            
            if not target_order:  # Check if target order was found
                return {'success': False, 'error': f'No open order found with ID {order_id}'}  # Return error if not found
            
            close_order_id = self.kite.place_order(  # Place opposite order to close position
                variety=self.kite.VARIETY_REGULAR,  # Use regular order variety
                exchange=TRADING_CONFIG["EXCHANGE"],  # Use NFO exchange
                tradingsymbol=target_order['symbol'],  # Use same option symbol
                transaction_type="BUY" if target_order['type'] == "SELL" else "SELL",  # Use opposite transaction type
                quantity=target_order['quantity'],  # Use same quantity
                product=TRADING_CONFIG["PRODUCT"],  # Use product type from config
                order_type=self.kite.ORDER_TYPE_MARKET  # Use market order type
            )
            
            target_order['status'] = 'CLOSED'  # Update order status to closed
            target_order['close_order_id'] = close_order_id  # Store close order ID
            target_order['close_dateTime'] = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')  # Store close dateTime
            
            self._save_orders(orders)  # Save updated orders to file
            logging.info(f"Specific order closed: {target_order['symbol']}, Close Order ID: {close_order_id}")  # Log successful order closure
            return {'success': True, 'close_order_id': close_order_id}  # Return success response
            
        except Exception as e:  # Handle any errors in specific order closing
            logging.error(f"Specific order closure error: {e}")  # Log error message
            return {'success': False, 'error': str(e)}  # Return error response
    
    def _save_orders(self, orders):  # Private method to save orders to file
        orders_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), FILE_CONFIG['TEST_ORDERS_FILE'])  # Get orders file path
        
        with open(orders_file, 'w') as f:  # Open file for writing
            json.dump(orders, f, indent=2)  # Save orders to file with formatting