#!/usr/bin/env python3
# Debug script for order placer

import sys
import os

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

from modules.trader import KiteTrader # Assuming KiteTrader is the one to debug
from config.app_config import APP_CONFIG

def debug_order_placement():
    print("=== DEBUG: Order Placement ===")
    
    try:
        # Initialize the trader you want to debug (e.g., KiteTrader)
        # This requires environment variables to be set correctly.
        trader = KiteTrader()
        print("✓ Trader initialized successfully")
        
        # Example order data for debugging
        order_data = {
            "symbol": APP_CONFIG.get("CURRENT_SYMBOL", "NIFTY"),
            "order_type": "BUY",
            "quantity": 1, # Use a small quantity for debugging
            "price": 0, # For market order
            "order_type_detail": "MARKET"
        }
        
        print(f"Attempting to place order: {order_data}")
        result = trader.place_order(**order_data)
        print(f"✓ Order placement result: {result}")
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_order_placement()