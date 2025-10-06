import json  # Import json for file operations
import os  # Import os for file path operations
import logging  # Import logging for error tracking
from config.app_config import FILE_CONFIG  # Import file configurations
from modules.trader import ZerodhaTrader

class OrderManager:  # Class to manage order data and history
    def __init__(self):  # Initialize order manager
        self.orders_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), FILE_CONFIG['TEST_ORDERS_FILE'])  # Set orders file path
        self.trader = ZerodhaTrader()

    def get_all_positions(self):  # Method to get all positions from file
        try:
            return self.trader.kite.positions()["net"]
        except Exception as e:  # Handle any errors in file reading
            logging.error(f"Error reading positions: {e}")  # Log error message
            return []  # Return empty list on error
    
    def get_all_orders(self):  # Method to get all orders from file
        try:  # Try to read all orders
            if os.path.exists(self.orders_file):  # Check if orders file exists
                with open(self.orders_file, 'r') as f:  # Open file for reading
                    orders = json.load(f)  # Load orders from file
                return orders  # Return loaded orders
            return []  # Return empty list if file doesn't exist
        except Exception as e:  # Handle any errors in file reading
            logging.error(f"Error reading orders: {e}")  # Log error message
            return []  # Return empty list on error
    
    def get_open_orders(self):  # Method to get only open orders
        all_orders = self.get_all_orders()  # Get all orders from file
        return [order for order in all_orders if order['status'] == 'PLACED']  # Filter and return only open orders
    
    def get_closed_orders(self):  # Method to get only closed orders
        all_orders = self.get_all_orders()  # Get all orders from file
        return [order for order in all_orders if order['status'] == 'CLOSED']  # Filter and return only closed orders
    
    def get_order_by_id(self, order_id):  # Method to get specific order by ID
        all_orders = self.get_all_orders()  # Get all orders from file
        for order in all_orders:  # Loop through all orders
            if order['order_id'] == order_id:  # Check if order ID matches
                return order  # Return matching order
        return None  # Return None if order not found
    
    def get_order_statistics(self):  # Method to get order statistics
        all_orders = self.get_all_orders()  # Get all orders from file
        
        if not all_orders:  # Check if any orders exist
            return {  # Return empty statistics
                'total_orders': 0,
                'open_orders': 0,
                'closed_orders': 0,
                'success_rate': 0
            }
        
        open_count = len([o for o in all_orders if o['status'] == 'PLACED'])  # Count open orders
        closed_count = len([o for o in all_orders if o['status'] == 'CLOSED'])  # Count closed orders
        
        return {  # Return order statistics
            'total_orders': len(all_orders),  # Total number of orders
            'open_orders': open_count,  # Number of open orders
            'closed_orders': closed_count,  # Number of closed orders
            'success_rate': round((closed_count / len(all_orders)) * 100, 2) if all_orders else 0  # Calculate success rate percentage
        }
    
    def clear_all_orders(self):  # Method to clear all order history
        try:  # Try to clear orders file
            if os.path.exists(self.orders_file):  # Check if orders file exists
                os.remove(self.orders_file)  # Delete orders file
                logging.info("All orders cleared")  # Log successful clearing
                return {'success': True, 'message': 'All orders cleared'}  # Return success response
            return {'success': True, 'message': 'No orders to clear'}  # Return success if no file exists
        except Exception as e:  # Handle any errors in file deletion
            logging.error(f"Error clearing orders: {e}")  # Log error message
            return {'success': False, 'error': str(e)}  # Return error response