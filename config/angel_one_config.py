"""
Angel One SmartAPI Configuration for NiftyAutoTrader.

This module handles Angel One SmartAPI credentials and configuration.
IMPORTANT: Never commit actual credentials to version control.
"""

import os
from typing import Dict, Any
import sys, os
from pathlib import Path

# Add project root to sys.path to allow for absolute imports from other modules
# when this script is run directly (e.g., by a token generator).
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from modules.exceptions import CredentialError

required_env_vars = [
    'ANGEL_ONE_API_KEY',
    'ANGEL_ONE_CLIENT_ID',
    'ANGEL_ONE_PIN',
    'ANGEL_ONE_TOTP_SECRET'
]

def validate_angel_one_credentials() -> Dict[str, Any]:
    """
    Validate that all required Angel One credentials are properly configured.

    Returns:
        Dictionary with validated credentials

    Raises:
        CredentialError: If required credentials are missing or invalid
    """
    missing_vars = []
    for var in required_env_vars:
        if not os.getenv(var):
            missing_vars.append(var)

    if missing_vars:
        raise CredentialError(f"Missing required Angel One environment variables: {', '.join(missing_vars)}")

    # Validate API key format (typically alphanumeric)
    api_key = os.getenv('ANGEL_ONE_API_KEY', '')
    if not api_key or len(api_key) < 10:
        raise CredentialError("Invalid Angel One API key format")

    # Validate client ID (typically numeric)
    client_id = os.getenv('ANGEL_ONE_CLIENT_ID', '')
    if not client_id or not client_id.isdigit():
        raise CredentialError("Invalid Angel One client ID format")

    return {
        "API_KEY": api_key,
        "CLIENT_ID": client_id,
        "PIN": os.getenv('ANGEL_ONE_PIN', ''),
        "TOTP_SECRET": os.getenv('ANGEL_ONE_TOTP_SECRET', ''),
        "ACCESS_TOKEN": os.getenv('ANGEL_ONE_ACCESS_TOKEN', ''),
        "PUBLIC_TOKEN": os.getenv('ANGEL_ONE_PUBLIC_TOKEN', ''),
        "REFRESH_TOKEN": os.getenv('ANGEL_ONE_REFRESH_TOKEN', '')
    }

# Load configuration with validation
try:
    ANGEL_ONE_CONFIG = validate_angel_one_credentials()
except CredentialError as e:
    print(f"WARNING: Angel One credentials not properly configured: {e}")
    print("Please set the following environment variables:")
    print("  ANGEL_ONE_API_KEY=your_api_key_here")
    print("  ANGEL_ONE_CLIENT_ID=your_client_id_here")
    print("  ANGEL_ONE_PIN=your_pin_here")
    print("  ANGEL_ONE_TOTP_SECRET=your_totp_secret_here")
    print("  ANGEL_ONE_ACCESS_TOKEN=your_access_token_here (optional, generated)")
    print("  ANGEL_ONE_PUBLIC_TOKEN=your_public_token_here (optional, generated)")
    print("  ANGEL_ONE_REFRESH_TOKEN=your_refresh_token_here (optional, generated)")
    # If the script is being run directly (like a generator script), exit.
    if __name__ == "__main__" or 'angel_one_token_generator' in sys.modules:
        print("\nExiting due to missing configuration.")
        sys.exit(1)
    else:
        # For the main app, just set a placeholder config to avoid crashing on startup.
        ANGEL_ONE_CONFIG = {key.replace('ANGEL_ONE_', ''): f"your_{key.lower().replace('angel_one_', '')}_here" 
                              for key in required_env_vars}
        ANGEL_ONE_CONFIG.update({ "ACCESS_TOKEN": "", "PUBLIC_TOKEN": "", "REFRESH_TOKEN": ""})

# Trading Configuration
ANGEL_ONE_TRADING_CONFIG = {
    "EXCHANGE": "NSE",
    "PRODUCT": "MIS",  # MIS for intraday, CNC for delivery
    "ORDER_TYPE": "MARKET",
    "VARIETY": "regular",
    "QUANTITY": 50,  # Default quantity for NIFTY options
    "EXPIRY_DATE": "24DEC"  # Will be updated dynamically
}

# Risk Management Configuration
ANGEL_ONE_RISK_CONFIG = {
    "MAX_TRADES_PER_DAY": 5,
    "MAX_POSITION_SIZE": 10000,
    "RISK_PER_TRADE": 0.02,  # 2% of capital per trade
    "STOP_LOSS_PERCENTAGE": 0.02  # 2% stop loss
}

def update_angel_one_config(new_token: str, token_type: str = "access"):
    """
    Update Angel One configuration with new token.

    Args:
        new_token: New token value
        token_type: Type of token (access, public, refresh)
    """
    try:
        # Instead of writing to the file, set the token as an environment variable
        if token_type == "access":
            os.environ['ANGEL_ONE_ACCESS_TOKEN'] = new_token
        elif token_type == "public":
            os.environ['ANGEL_ONE_PUBLIC_TOKEN'] = new_token
        elif token_type == "refresh":
            os.environ['ANGEL_ONE_REFRESH_TOKEN'] = new_token

        print(f"✅ Angel One {token_type} token updated in environment!")

    except Exception as e:
        print(f"❌ Error updating Angel One config: {e}")

def generate_angel_one_token():
    """
    Generate Angel One access token using SmartAPI.

    Returns:
        Dictionary with tokens or None if failed
    """
    try:
        from SmartApi import SmartConnect
        from pyotp import TOTP

        # Initialize SmartAPI
        smart_api = SmartConnect(api_key=ANGEL_ONE_CONFIG["API_KEY"])

        # Generate TOTP
        totp = TOTP(ANGEL_ONE_CONFIG["TOTP_SECRET"])
        totp_value = totp.now()

        # Generate session
        session_data = smart_api.generateSession(
            ANGEL_ONE_CONFIG["CLIENT_ID"],
            ANGEL_ONE_CONFIG["PIN"],
            totp_value
        )

        if session_data['status']:
            tokens = {
                'access_token': session_data['data']['access_token'],
                'public_token': session_data['data']['public_token'],
                'refresh_token': session_data['data']['refresh_token']
            }

            # Update configuration
            update_angel_one_config(tokens['access_token'], "access")
            update_angel_one_config(tokens['public_token'], "public")
            update_angel_one_config(tokens['refresh_token'], "refresh")

            return tokens
        else:
            print(f"❌ Angel One token generation failed: {session_data['message']}")
            return None

    except ImportError:
        print("❌ SmartApi library not installed. Run: pip install smartapi-python")
        return None
    except Exception as e:
        print(f"❌ Error generating Angel One token: {e}")
        return None