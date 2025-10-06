# Kotak Neo API Configuration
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

def validate_kotak_credentials() -> Dict[str, Any]:
    """
    Validate that all required Kotak Neo credentials are properly configured.

    Returns:
        Dict containing validated configuration

    Raises:
        ValueError: If any required credentials are missing or invalid
    """
    api_key = os.getenv("KOTAK_API_KEY")
    api_secret = os.getenv("KOTAK_API_SECRET")
    access_token = os.getenv("KOTAK_ACCESS_TOKEN")
    consumer_key = os.getenv("KOTAK_CONSUMER_KEY")
    consumer_secret = os.getenv("KOTAK_CONSUMER_SECRET")

    if not api_key:
        raise ValueError("KOTAK_API_KEY environment variable is required")
    if not api_secret:
        raise ValueError("KOTAK_API_SECRET environment variable is required")
    if not access_token:
        raise ValueError("KOTAK_ACCESS_TOKEN environment variable is required")
    if not consumer_key:
        raise ValueError("KOTAK_CONSUMER_KEY environment variable is required")
    if not consumer_secret:
        raise ValueError("KOTAK_CONSUMER_SECRET environment variable is required")

    # Basic validation of credential format
    if len(api_key) < 10:
        raise ValueError("KOTAK_API_KEY appears to be invalid (too short)")
    if len(api_secret) < 10:
        raise ValueError("KOTAK_API_SECRET appears to be invalid (too short)")
    if len(access_token) < 10:
        raise ValueError("KOTAK_ACCESS_TOKEN appears to be invalid (too short)")
    if len(consumer_key) < 10:
        raise ValueError("KOTAK_CONSUMER_KEY appears to be invalid (too short)")
    if len(consumer_secret) < 10:
        raise ValueError("KOTAK_CONSUMER_SECRET appears to be invalid (too short)")

    return {
        "API_KEY": api_key,
        "API_SECRET": api_secret,
        "ACCESS_TOKEN": access_token,
        "CONSUMER_KEY": consumer_key,
        "CONSUMER_SECRET": consumer_secret
    }

# Load and validate credentials
try:
    KOTAK_NEO_CONFIG = validate_kotak_credentials()
except ValueError as e:
    print(f"WARNING: Kotak Neo credentials not properly configured: {e}")
    print("Please set the following environment variables:")
    print("- KOTAK_API_KEY")
    print("- KOTAK_API_SECRET")
    print("- KOTAK_ACCESS_TOKEN")
    print("- KOTAK_CONSUMER_KEY")
    print("- KOTAK_CONSUMER_SECRET")
    # Use placeholder values for development/testing only
    KOTAK_NEO_CONFIG = {
        "API_KEY": "your_kotak_api_key",
        "API_SECRET": "your_kotak_api_secret",
        "ACCESS_TOKEN": "your_kotak_access_token",
        "CONSUMER_KEY": "your_kotak_consumer_key",
        "CONSUMER_SECRET": "your_kotak_consumer_secret"
    }

# Kotak Neo Trading Configuration
KOTAK_TRADING_CONFIG = {
    "QUANTITY": 75,
    "PRODUCT": "NRML",
    "ORDER_TYPE": "MARKET",
    "EXCHANGE": "NFO",
    "EXPIRY_DATE": "03OCT"
}