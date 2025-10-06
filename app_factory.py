"""
Flask Application Factory for NiftyAutoTrader.

This module creates and configures the Flask application with proper
separation of concerns and clean architecture.
"""

import os
import threading
from flask import Flask
from flask_sock import Sock
from pathlib import Path

from modules.logger import setup_logger
from modules.exceptions import ConfigurationError
from config.app_config import APP_CONFIG, FILE_CONFIG, LOGGING_CONFIG
from services.trading_service import TradingService
from services.monitoring_service import MonitoringService

class AppState:
    """Thread-safe application state manager."""

    def __init__(self):
        self.enable_trading = APP_CONFIG.enable_trading
        self.trader = None
        self.current_signal_data = None
        self.daily_trades = 0
        self._lock = threading.Lock()

    def get_trading_enabled(self):
        with self._lock:
            return self.enable_trading

    def set_trader(self, trader):
        with self._lock:
            self.trader = trader

    def get_trader(self):
        with self._lock:
            return self.trader

    def set_signal_data(self, data):
        with self._lock:
            self.current_signal_data = data

    def get_signal_data(self):
        with self._lock:
            return self.current_signal_data

    def increment_trades(self):
        with self._lock:
            self.daily_trades += 1

    def get_daily_trades(self):
        with self._lock:
            return self.daily_trades

def create_app() -> Flask:
    """
    Create and configure Flask application.

    Returns:
        Configured Flask application

    Raises:
        ConfigurationError: If configuration is invalid
    """
    # Get the project root directory
    project_root = Path(__file__).parent
    app = Flask(__name__, template_folder=str(project_root / 'templates'), static_folder=str(project_root / 'static'))
    sock = Sock(app)

    # Set up logging
    logger = setup_logger(
        name="NiftyAutoTrader",
        level=LOGGING_CONFIG.level,
        log_file=os.path.join(os.path.dirname(__file__), FILE_CONFIG.log_file)
    )

    # Create application state
    app_state = AppState()

    # Initialize services
    trading_service = TradingService(logger)
    monitoring_service = MonitoringService(logger, app_state)

    # Store services in app context
    app.trading_service = trading_service
    app.monitoring_service = monitoring_service
    app.app_state = app_state
    app.logger = logger

    # Register routes
    from routes.api_routes import api_blueprint
    from routes.web_routes import register_web_routes

    app.register_blueprint(api_blueprint, url_prefix='/api')
    register_web_routes(app)

    # # Initialize monitoring service
    # try:
    #     monitoring_service.initialize()
    #     monitoring_service.start_monitoring()
    # except Exception as e:
    #     logger.error(f"Failed to initialize monitoring service: {e}")
        # This is not a critical failure, so we log it but don't raise an exception.

    logger.info("Application initialized successfully")

    @sock.route('/ws')
    def ws(ws):
        while True:
            data = ws.receive()
            ws.send(data)

    return app