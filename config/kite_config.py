# Zerodha API Configuration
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

# Credentials loaded from environment variables

def validate_credentials() -> Dict[str, Any]:
    """
    Get Zerodha credentials from environment variables.

    Returns:
        Dict containing configuration
    """
    # Load credentials from environment variables
    api_key = os.getenv("ZERODHA_API_KEY")
    api_secret = os.getenv("ZERODHA_API_SECRET")
    access_token = os.getenv("ZERODHA_ACCESS_TOKEN")
    
    if not api_key or not api_secret:
        raise ValueError("ZERODHA_API_KEY and ZERODHA_API_SECRET must be set in .env file")

    return {
        "API_KEY": api_key,
        "API_SECRET": api_secret,
        "ACCESS_TOKEN": access_token
    }

def update_access_token(new_token: str) -> bool:
    """
    Update the ZERODHA_ACCESS_TOKEN in environment.
    
    Args:
        new_token: The new access token to save
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Update environment variable
        os.environ["ZERODHA_ACCESS_TOKEN"] = new_token
        
        # Reload config
        global ZERODHA_CONFIG
        ZERODHA_CONFIG = validate_credentials()
        
        print(f"Token updated in environment: {new_token[:10]}...")
        return True
        
    except Exception as e:
        print("Error updating access token:", e)
        return False

# Load credentials
ZERODHA_CONFIG = validate_credentials()

def get_current_expiry(symbol="NIFTY"):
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
        nearest_expiry = expiry_dates[0]  # First date is nearest
        
        # Convert to required format (DDMMM)
        expiry_date = datetime.strptime(nearest_expiry, '%d-%b-%Y')
        return expiry_date.strftime('%d%b').upper()
        
    except Exception as e:
        # Fallback to Thursday calculation if API fails
        from datetime import datetime, timedelta
        today = datetime.now()
        days_ahead = 3 - today.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        expiry = today + timedelta(days_ahead)
        return expiry.strftime('%d%b').upper()

# Trading Configuration
TRADING_CONFIG = {  # Dictionary containing trading parameters
    "QUANTITY": 75,  # Number of shares per trade (one lot for NIFTY options)
    "PRODUCT": "NRML",  # Product type: MIS for intraday, NRML for normal/overnight
    "ORDER_TYPE": "MARKET",  # Order type: MARKET for immediate execution, LIMIT for specific price
    "EXCHANGE": "NFO"  # Exchange code for NIFTY Futures & Options
}



# Additional Kite-specific risk settings
KITE_RISK_CONFIG = {
    "MAX_LOSS_PER_TRADE": 5000,  # Maximum allowed loss per individual trade in rupees
    "MAX_TRADES_PER_DAY": 10,  # Maximum number of trades allowed per day
    "STOP_LOSS_PERCENTAGE": 20  # Stop loss percentage from entry price
}
