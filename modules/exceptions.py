"""
Custom exception classes for NiftyAutoTrader.

This module defines specific exception types for different trading-related errors,
making error handling more precise and debugging easier.
"""

class TradingError(Exception):
    """Base exception for all trading-related errors."""
    pass

class CredentialError(TradingError):
    """Raised when API credentials are missing or invalid."""
    pass

class APIError(TradingError):
    """Raised when external API calls fail."""
    pass

class SignalProcessingError(TradingError):
    """Raised when signal processing fails."""
    pass

class OrderExecutionError(TradingError):
    """Raised when order placement or execution fails."""
    pass

class DataFetchError(TradingError):
    """Raised when data fetching from external sources fails."""
    pass

class ConfigurationError(TradingError):
    """Raised when configuration is invalid or missing."""
    pass

class RiskManagementError(TradingError):
    """Raised when risk management rules are violated."""
    pass
