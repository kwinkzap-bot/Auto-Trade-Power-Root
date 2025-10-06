# Dhan Trading Configuration
# IMPORTANT: Never commit actual credentials to version control
# Use environment variables or secure credential management
import os  # Import os module to access environment variables
import sys
from typing import Dict, Any  # Import type hints for better code documentation
from pathlib import Path

# Add project root to sys.path to allow for absolute imports
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

def validate_dhan_credentials() -> Dict[str, Any]:
    """
    Validate that all required Dhan credentials are properly configured.

    Returns:
        Dict containing validated configuration

    Raises:
        ValueError: If any required credentials are missing or invalid
    """
    client_id = os.getenv("DHAN_CLIENT_ID")
    access_token = os.getenv("DHAN_ACCESS_TOKEN")

    if not client_id:
        raise ValueError("DHAN_CLIENT_ID environment variable is required")
    if not access_token:
        raise ValueError("DHAN_ACCESS_TOKEN environment variable is required")

    # Basic validation of credential format
    if len(client_id) < 5:
        raise ValueError("DHAN_CLIENT_ID appears to be invalid (too short)")
    if len(access_token) < 50:
        raise ValueError("DHAN_ACCESS_TOKEN appears to be invalid (too short)")

    return {
        "CLIENT_ID": client_id,
        "ACCESS_TOKEN": access_token,
        "BASE_URL": "https://api.dhan.co"
    }

# Load and validate credentials
try:
    DHAN_CONFIG = validate_dhan_credentials()
except ValueError as e:
    print(f"WARNING: Dhan credentials not properly configured: {e}")
    print("Please set the following environment variables:")
    print("- DHAN_CLIENT_ID")
    print("- DHAN_ACCESS_TOKEN")
    # Use placeholder values for development/testing only
    DHAN_CONFIG = {
        "CLIENT_ID": "your_client_id_here",
        "ACCESS_TOKEN": "your_access_token_here",
        "BASE_URL": "https://api.dhan.co"
    }

def get_dynamic_expiry(symbol="NIFTY"):
    """Get actual option expiry date from NSE for any symbol"""
    try:
        import requests
        from datetime import datetime
        
        # Try indices first
        url = f"https://www.nseindia.com/api/option-chain-indices?symbol={symbol}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        
        # If indices API fails, try equities API
        if response.status_code != 200:
            url = f"https://www.nseindia.com/api/option-chain-equities?symbol={symbol}"
            response = requests.get(url, headers=headers, timeout=10)
        
        data = response.json()
        
        # Get nearest expiry date
        expiry_dates = data['records']['expiryDates']
        nearest_expiry_str = expiry_dates[0]  # First date is nearest
        
        # Return in YYYY-MM-DD format for reliable matching
        expiry_date_obj = datetime.strptime(nearest_expiry_str, '%d-%b-%Y')
        return expiry_date_obj.strftime('%Y-%m-%d')
        
    except Exception as e:
        # Fallback to Thursday calculation if API fails
        from datetime import datetime, timedelta
        today = datetime.now()
        days_ahead = 3 - today.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        expiry = today + timedelta(days_ahead)
        return expiry.strftime('%Y-%m-%d')

DHAN_TRADING_CONFIG = {
    "EXCHANGE": "NSE",
    "SEGMENT": "FNO",
    "QUANTITY": 75,
    "PRODUCT": "NRML",  # MIS for intraday, CNC for delivery
    "ORDER_TYPE": "MARKET",
    "VALIDITY": "DAY"
}

DHAN_RISK_CONFIG = {
    "MAX_TRADES_PER_DAY": 5,
    "MAX_LOSS_PER_DAY": 5000,
    "STOP_LOSS_PERCENTAGE": 20
}