"""
Utility functions for NiftyAutoTrader.
"""
import json
import os
from datetime import datetime, time
import re
import logging
from typing import Dict, Any, Optional, List, Tuple

def to_camel_case(snake_str: str) -> str:
    """Converts a snake_case or PascalCase string to camelCase."""
    if '_' in snake_str:
        components = snake_str.split('_')
        return components[0] + ''.join(x.title() for x in components[1:])
    return snake_str[0].lower() + snake_str[1:]

def convert_keys_to_camel_case(d: Any) -> Any:
    """Recursively converts dictionary keys from snake_case to camelCase."""
    if isinstance(d, dict):
        return {to_camel_case(k): convert_keys_to_camel_case(v) for k, v in d.items()}
    if isinstance(d, list):
        return [convert_keys_to_camel_case(i) for i in d]
    return d

def get_success_response(data: Optional[Any] = None, message: str = "Success") -> Dict[str, Any]:
    """Generate a standardized success JSON response with camelCase keys."""
    response = {
        'success': True,
        'message': message,
        'dateTime': get_dateTime()
    }
    if data is not None:
        response['data'] = convert_keys_to_camel_case(data)
    return response

def get_error_response(message: str, code: int = 500) -> Dict[str, Any]:
    """Generate a standardized error JSON response."""
    return {
        'success': False,
        'error': {
            'code': code,
            'message': message
        },
        'dateTime': get_dateTime()
    }

def safe_json_loads(json_string, default=None):
    """
    Safely load a JSON string, returning a default value on failure.
    """
    if json_string is None:
        return default
    try:
        return json.loads(json_string)
    except (json.JSONDecodeError, TypeError):
        return default

def get_dateTime():
    """
    Get the current dateTime in a standardized format.
    """
    return datetime.now().isoformat()

def is_market_open():
    """
    Check if the market is currently open.
    """
    now = datetime.now()
    market_open_time = time(9, 15)
    market_close_time = time(15, 30)
    
    # Monday to Friday (0-4)
    if now.weekday() < 5:
        if market_open_time <= now.time() <= market_close_time:
            return True
    return False

def validate_broker_config(broker, config):
    """Validate broker configuration."""
    required_fields = {
        'KITE': ['API_KEY', 'API_SECRET', 'ACCESS_TOKEN'],
        'DHAN': ['CLIENT_ID', 'ACCESS_TOKEN'],
        'KOTAK': ['API_KEY', 'API_SECRET', 'ACCESS_TOKEN', 'CONSUMER_KEY', 'CONSUMER_SECRET']
    }
    if broker not in required_fields:
        return False
    return all(field in config for field in required_fields[broker])

def update_config_file(broker, token, file_path):
    """Update access token in the specified configuration file."""
    try:
        with open(file_path, 'r') as f:
            content = f.read()

        if broker == 'KITE':
            # Update Kite access token using regex to preserve os.getenv structure
            content = re.sub(r'("ACCESS_TOKEN":\s*os\.getenv\("ZERODHA_ACCESS_TOKEN",\s*").*(")\)',
                             rf'\1{token}\2)', content)
        elif broker == 'DHAN':
            content = re.sub(r'("ACCESS_TOKEN":\s*").*(")', rf'\1{token}\2', content)
        else:
            return False

        with open(file_path, 'w') as f:
            f.write(content)
        return True
    except Exception as e:
        logging.error(f"Failed to update config file {file_path}: {e}")
        return False

def validate_order_params(params):
    """Validate order parameters."""
    errors = {}
    # Add validation logic here
    return errors

def format_signal_data(signal_data):
    """Format signal data for consistency."""
    formatted = {
        'DateTime': signal_data.get('DateTime', get_dateTime()),
        'Signal': signal_data.get('Signal', 'HOLD'),
        'Price': round(signal_data.get('Price', 0), 2),
        'Buy Option': signal_data.get('Buy Option', ''),
        'Sell Option': signal_data.get('Sell Option', '')
    }
    return formatted

def calculate_option_strikes(price: float, signal: str, strike_gap: int = 50) -> Tuple[str, str]:
    """Calculate ATM and OTM option strikes."""
    nearest_strike = round(price / strike_gap) * strike_gap
    if signal == 'BUY':
        buy_option = f"{int(nearest_strike)}CE"
        sell_option = f"{int(nearest_strike + (2 * strike_gap))}CE"
    else:  # SELL
        buy_option = f"{int(nearest_strike)}PE"
        sell_option = f"{int(nearest_strike - (2 * strike_gap))}PE"
    return buy_option, sell_option

def validate_environment_variables(required_vars):
    """Validate that required environment variables are set."""
    errors = {}
    for var in required_vars:
        if var not in os.environ:
            errors[var] = f"Environment variable {var} is not set."
    return errors

def format_currency(amount, decimals=2):
    return f"₹{amount:,.{decimals}f}"

def format_percentage(value, decimals=2):
    return f"{value:.{decimals}f}%"