"""
NiftyAutoTrader - Main Application Entry Point.

This is the main Flask application entry point that uses the application factory
pattern for better organization and testability.
"""
import os
import sys
from app_factory import create_app
from config.app_config import APP_CONFIG
from modules.exceptions import ConfigurationError

if __name__ == '__main__':
    try:
        # Print startup information
        app = create_app() # This can no longer raise ConfigurationError
        is_production = APP_CONFIG.env == 'production'
        print(f"Starting NIFTY SuperTrend Trader at http://{APP_CONFIG.host}:{APP_CONFIG.port}")
        print(f"Environment: {'Production' if is_production else 'Development'}")
        print(f"Trading: {'ENABLED' if app.app_state.get_trading_enabled() else 'DISABLED'}")
        print(f"Log file: {os.path.join(os.path.dirname(__file__), 'logs', 'nifty_trader.log')}")

        # Disable Flask's reloader if an external debugger (like VS Code's) is active.
        is_debugging = "debugpy" in sys.modules

        app.run(
            debug=APP_CONFIG.debug and not is_debugging,
            host=APP_CONFIG.host,
            port=APP_CONFIG.port,
            use_reloader=not is_debugging
        )

    except KeyboardInterrupt:
        print("\nApplication stopped by user")
        sys.exit(0)
    except Exception as e: # Catches other potential startup errors
        print(f"Failed to start application: {e}")
        sys.exit(1)