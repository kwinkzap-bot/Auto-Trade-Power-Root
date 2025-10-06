"""
Web Routes for NiftyAutoTrader.

This module contains all web interface routes for the trading application.
"""

from flask import Blueprint, render_template, current_app
from functools import wraps
import traceback

web_bp = Blueprint('web', __name__)

def handle_template_errors(page_name):
    """A decorator to handle template rendering errors and logging."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                return f(*args, **kwargs)
            except Exception as e:
                tb = traceback.format_exc()
                current_app.logger.error(f"Error rendering {page_name} page: {e}\n{tb}")
                return f"Error loading {page_name} page: {e}", 500
        return decorated_function
    return decorator

@web_bp.route('/')
@handle_template_errors('dashboard')
def dashboard():
    """
    Main dashboard page.

    Returns:
        Rendered dashboard template
    """
    return render_template('dashboard.html')

@web_bp.route('/trading')
@handle_template_errors('trading')
def trading():
    """
    Trading interface page.

    Returns:
        Rendered trading template
    """
    return render_template('trading.html')

@web_bp.route('/signals')
@handle_template_errors('signals')
def signals():
    """
    Signal analysis page.

    Returns:
        Rendered signals template
    """
    return render_template('signals.html')

@web_bp.route('/orders')
@handle_template_errors('orders')
def orders():
    """
    Orders management page.

    Returns:
        Rendered orders template
    """
    return render_template('orders.html')

@web_bp.route('/settings')
@handle_template_errors('settings')
def settings():
    """
    Settings page.

    Returns:
        Rendered settings template
    """
    return render_template('settings.html')

@web_bp.route('/logs')
@handle_template_errors('logs')
def logs():
    """
    Logs viewer page.

    Returns:
        Rendered logs template
    """
    return render_template('logs.html')

@web_bp.route('/help')
@handle_template_errors('help')
def help():
    """
    Help and documentation page.

    Returns:
        Rendered help template
    """
    return render_template('help.html')

@web_bp.route('/status')
@handle_template_errors('status')
def status():
    """
    System status page.

    Returns:
        Rendered status template
    """
    return render_template('status.html')

def register_web_routes(app):
    """Register web routes with the Flask application."""
    app.register_blueprint(web_bp)
