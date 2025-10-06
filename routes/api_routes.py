import os
import json
from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
from flask import current_app
from config.app_config import APP_CONFIG

api_blueprint = Blueprint('api', __name__)

# Define the path for the watchlist file
WATCHLIST_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'watchlist.json')

def get_watchlist_data():
    """Helper function to read watchlist data from the JSON file."""
    if not os.path.exists(WATCHLIST_FILE):
        return []
    try:
        with open(WATCHLIST_FILE, 'r') as f:
            return json.load(f)
    except (IOError, json.JSONDecodeError):
        return []

def save_watchlist_data(data):
    """Helper function to save watchlist data to the JSON file."""
    try:
        # Ensure the data directory exists
        os.makedirs(os.path.dirname(WATCHLIST_FILE), exist_ok=True)
        with open(WATCHLIST_FILE, 'w') as f:
            json.dump(data, f, indent=4)
        return True
    except IOError:
        return False

@api_blueprint.route('/watchlist', methods=['GET', 'POST', 'DELETE'])
def handle_watchlist():
    """
    Handle watchlist operations.
    GET: Returns the current watchlist.
    POST: Adds a new symbol to the watchlist.
    DELETE: Removes a symbol from the watchlist.
    """
    if request.method == 'GET':
        watchlist = get_watchlist_data()
        return jsonify({"success": True, "data": watchlist})

    if request.method == 'POST':
        data = request.get_json()
        if not data or 'symbol' not in data:
            return jsonify({"success": False, "message": "Symbol is required."}), 400

        symbol = data['symbol'].upper()
        watchlist = get_watchlist_data()

        if symbol not in watchlist:
            watchlist.append(symbol)
            if save_watchlist_data(watchlist):
                return jsonify({"success": True, "message": f"{symbol} added to watchlist."})
            else:
                return jsonify({"success": False, "message": "Failed to save watchlist."}), 500
        else:
            return jsonify({"success": False, "message": f"{symbol} is already in the watchlist."}), 409

    if request.method == 'DELETE':
        data = request.get_json()
        if not data or 'symbol' not in data:
            return jsonify({"success": False, "message": "Symbol is required."}), 400

        symbol = data['symbol'].upper()
        watchlist = get_watchlist_data()

        if symbol in watchlist:
            watchlist.remove(symbol)
            if save_watchlist_data(watchlist):
                return jsonify({"success": True, "message": f"{symbol} removed from watchlist."})
            else:
                return jsonify({"success": False, "message": "Failed to save watchlist."}), 500
        else:
            return jsonify({"success": False, "message": f"{symbol} not found in watchlist."}), 404

    # Fallback for other methods
    return jsonify({"success": False, "message": "Method not allowed."}), 405

@api_blueprint.route('/signal-details', methods=['GET'])
def get_signal_details():
    """
    Provides the latest trading signal details by calling the TradingService.
    """
    try:
        # Access the trading_service from the application context
        trading_service = current_app.trading_service
        
        # Get symbol and timeframe from request arguments, with defaults
        symbol = request.args.get('symbol', APP_CONFIG.current_symbol)
        timeframe = request.args.get('timeframe', APP_CONFIG.current_timeframe)

        # Call the service method to get dynamic signal details
        response_data = trading_service.get_signal_details(symbol, timeframe)
        
        # The service method already returns a dictionary in the correct format.
        # We just need to jsonify it.
        return jsonify(response_data), response_data.get('status_code', 200)
        
    except Exception as e:
        current_app.logger.error(f"Error in /signal-details endpoint: {e}")
        return jsonify({"success": False, "message": "An internal server error occurred."}), 500

@api_blueprint.route('/symbols', methods=['GET'])
def get_symbols():
    """
    Returns the list of available symbols and the current default.
    """
    try:
        from config.app_config import AVAILABLE_SYMBOLS
        symbols_data = {
            "available": list(AVAILABLE_SYMBOLS.keys()),
            "current": APP_CONFIG.current_symbol
        }
        return jsonify({"success": True, "data": symbols_data})
    except Exception as e:
        current_app.logger.error(f"Error in /symbols endpoint: {e}")
        return jsonify({"success": False, "message": "Could not load symbols."}), 500

@api_blueprint.route('/timeframes', methods=['GET'])
def get_timeframes():
    """
    Returns the list of available timeframes and the current default.
    """
    try:
        from config.app_config import AVAILABLE_TIMEFRAMES
        timeframes_data = {
            "available": AVAILABLE_TIMEFRAMES,
            "current": APP_CONFIG.current_timeframe
        }
        return jsonify({"success": True, "data": timeframes_data})
    except Exception as e:
        current_app.logger.error(f"Error in /timeframes endpoint: {e}")
        return jsonify({"success": False, "message": "Could not load timeframes."}), 500

@api_blueprint.route('/generate-token', methods=['POST'])
def generate_token():
    """Generates a login URL for the specified broker."""
    try:
        data = request.get_json()
        broker = data.get('broker')
        if not broker:
            return jsonify({"success": False, "message": "Broker is required."}), 400

        trading_service = current_app.trading_service
        response_data = trading_service.generate_broker_token(broker)
        return jsonify(response_data), response_data.get('status_code', 200)
    except Exception as e:
        current_app.logger.error(f"Error in /generate-token endpoint: {e}")
        return jsonify({"success": False, "message": "An internal server error occurred."}), 500

@api_blueprint.route('/complete-token', methods=['POST'])
def complete_token():
    """Completes the token setup using the request token from the broker."""
    try:
        data = request.get_json()
        broker = data.get('broker')
        token = data.get('token')
        if not broker or not token:
            return jsonify({"success": False, "message": "Broker and token are required."}), 400

        trading_service = current_app.trading_service
        response_data = trading_service.complete_token_setup(broker, token)
        return jsonify(response_data), response_data.get('status_code', 200)
    except Exception as e:
        current_app.logger.error(f"Error in /complete-token endpoint: {e}")
        return jsonify({"success": False, "message": "An internal server error occurred."}), 500

@api_blueprint.route('/place-order', methods=['POST'])
def place_order():
    """Places a trading order."""
    try:
        order_params = request.get_json()
        if not order_params:
            return jsonify({"success": False, "message": "Order parameters are required."}), 400

        # In a real app, daily_trades would be tracked in a persistent state
        daily_trades = 0 # Placeholder

        trading_service = current_app.trading_service
        response_data = trading_service.place_order(order_params, daily_trades)
        return jsonify(response_data), response_data.get('status_code', 200)
    except Exception as e:
        error_message = str(e)
        current_app.logger.error(f"Error in /place-order endpoint: {error_message}")
        
        # Check for specific authentication error message from the service layer
        if 'api_key' in error_message.lower() or 'access_token' in error_message.lower() or 'unauthorized' in error_message.lower():
            return jsonify({"success": False, "message": "Authentication failed. Please regenerate your broker token."}), 401
            
        return jsonify({"success": False, "message": "An internal server error occurred while placing the order."}), 500

@api_blueprint.route('/close-order', methods=['POST'])
def close_order():
    """Closes a trading order."""
    try:
        order_params = request.get_json()
        if not order_params:
            return jsonify({"success": False, "message": "Order parameters are required."}), 400

        trading_service = current_app.trading_service
        response_data = trading_service.close_order(order_params)
        return jsonify(response_data), response_data.get('status_code', 200)
    except Exception as e:
        current_app.logger.error(f"Error in /close-order endpoint: {e}")
        return jsonify({"success": False, "message": "An internal server error occurred."}), 500

@api_blueprint.route('/orders', methods=['GET'])
def get_orders():
    """Retrieves all orders."""
    try:
        trading_service = current_app.trading_service
        response_data = trading_service.get_orders()
        return jsonify(response_data), response_data.get('status_code', 200)
    except Exception as e:
        current_app.logger.error(f"Error in /orders endpoint: {e}")
        return jsonify({"success": False, "message": "An internal server error occurred."}), 500

@api_blueprint.route('/change-symbol', methods=['POST'])
def change_symbol():
    """Changes the current trading symbol."""
    try:
        data = request.get_json()
        new_symbol = data.get('symbol')
        if not new_symbol:
            return jsonify({"success": False, "message": "Symbol is required."}), 400

        trading_service = current_app.trading_service
        response_data = trading_service.change_symbol(new_symbol)
        return jsonify(response_data), response_data.get('status_code', 200)
    except Exception as e:
        current_app.logger.error(f"Error in /change-symbol endpoint: {e}")
        return jsonify({"success": False, "message": "An internal server error occurred."}), 500

@api_blueprint.route('/change-timeframe', methods=['POST'])
def change_timeframe():
    """Changes the current trading timeframe."""
    try:
        data = request.get_json()
        new_timeframe = data.get('timeframe')
        if not new_timeframe:
            return jsonify({"success": False, "message": "Timeframe is required."}), 400

        trading_service = current_app.trading_service
        response_data = trading_service.change_timeframe(new_timeframe)
        return jsonify(response_data), response_data.get('status_code', 200)
    except Exception as e:
        current_app.logger.error(f"Error in /change-timeframe endpoint: {e}")
        return jsonify({"success": False, "message": "An internal server error occurred."}), 500

@api_blueprint.route('/trading-status', methods=['GET'])
def get_trading_status():
    """Gets the current trading status."""
    try:
        trading_service = current_app.trading_service
        response_data = trading_service.get_trading_status()
        return jsonify(response_data), response_data.get('status_code', 200)
    except Exception as e:
        current_app.logger.error(f"Error in /trading-status endpoint: {e}")
        return jsonify({"success": False, "message": "An internal server error occurred."}), 500

@api_blueprint.route('/brokers', methods=['GET'])
def get_brokers():
    """Gets the list of available brokers."""
    try:
        trading_service = current_app.trading_service
        response_data = trading_service.get_available_brokers()
        return jsonify(response_data), response_data.get('status_code', 200)
    except Exception as e:
        current_app.logger.error(f"Error in /brokers endpoint: {e}")
        return jsonify({"success": False, "message": "An internal server error occurred."}), 500

@api_blueprint.route('/change-broker', methods=['POST'])
def change_broker():
    """Changes the current trading broker."""
    try:
        data = request.get_json()
        new_broker = data.get('broker')
        if not new_broker:
            return jsonify({"success": False, "message": "Broker is required."}), 400

        trading_service = current_app.trading_service
        response_data = trading_service.change_broker(new_broker)
        return jsonify(response_data), response_data.get('status_code', 200)
    except Exception as e:
        current_app.logger.error(f"Error in /change-broker endpoint: {e}")
        return jsonify({"success": False, "message": "An internal server error occurred."}), 500