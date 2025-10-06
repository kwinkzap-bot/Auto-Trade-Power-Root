import logging
import sys
import os
from pathlib import Path
import pandas as pd
from dhanhq.exceptions import DhanAPIError

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.dhan_config import DHAN_CONFIG, DHAN_TRADING_CONFIG, get_dynamic_expiry
from config.app_config import get_current_symbol_config

class DhanOrderPlacer:
    def __init__(self):
        try:
            from dhanhq import dhanhq
            self.dhan = dhanhq(DHAN_CONFIG["CLIENT_ID"], DHAN_CONFIG["ACCESS_TOKEN"])
        except ImportError:
            logging.error("dhanhq library not installed")
            self.dhan = None
        self.instrument_df = self._load_instruments()

    def _load_instruments(self):
        """Loads the Dhan instrument master file into a pandas DataFrame."""
        instrument_path = Path(__file__).parent.parent / 'dhan_instruments.csv'
        if instrument_path.exists():
            return pd.read_csv(instrument_path)
        return None
    
    def get_nifty_price(self):
        """Get current NIFTY price"""
        try:
            symbol_config = get_current_symbol_config()
            # Get security ID from config
            security_id = symbol_config.get('dhan_security_id')
            if not security_id:
                logging.error(f"Dhan security ID not found for symbol: {symbol_config.trading}")
                return 24000 # Fallback
            
            ltp_response = self.dhan.get_ltp_data("NSE", security_id)
            if ltp_response.get('status') == 'success' and ltp_response.get('data', {}).get('LTP'):
                return ltp_response['data']['LTP']
            
            logging.warning(f"Dhan LTP fetch failed for {symbol_config.trading}: {ltp_response}")
            return 24000  # Fallback
        except DhanAPIError as e:
            logging.error(f"Error fetching price from Dhan for {get_current_symbol_config().trading}: {e}")
            return 24000