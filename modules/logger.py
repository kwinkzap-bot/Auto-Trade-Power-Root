"""
Enhanced logging configuration for NiftyAutoTrader.

This module provides structured logging with different levels, proper formatting,
and integration with trading operations.
"""

import logging
import logging.handlers
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

def setup_logger(
    name: str = "NiftyAutoTrader",
    level: str = "INFO",
    log_file: Optional[str] = None,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
) -> logging.Logger:
    """
    Set up enhanced logging configuration.

    Args:
        name: Logger name
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (optional)
        max_bytes: Maximum size of log file before rotation
        backup_count: Number of backup log files to keep

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)

    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Create formatters
    detailed_formatter = logging.Formatter(
        fmt='%(asctime)s | %(name)s | %(levelname)-8s | %(funcName)s:%(lineno)d | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    simple_formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)

    # File handler with rotation (if log_file specified)
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)
        logger.addHandler(file_handler)

    # Prevent propagation to root logger
    logger.propagate = False

    return logger

def log_trading_event(
    logger: logging.Logger,
    event_type: str,
    symbol: str,
    signal: str,
    price: float,
    **kwargs
) -> None:
    """
    Log a structured trading event.

    Args:
        logger: Logger instance
        event_type: Type of event (SIGNAL, ORDER, EXECUTION, etc.)
        symbol: Trading symbol
        signal: BUY or SELL signal
        price: Current price
        **kwargs: Additional event data
    """
    event_data = {
        'event_type': event_type,
        'symbol': symbol,
        'signal': signal,
        'price': price,
        'dateTime': datetime.now().isoformat(),
        **kwargs
    }

    logger.info(f"TRADING_EVENT: {event_data}")

def log_error_with_context(
    logger: logging.Logger,
    error: Exception,
    context: str,
    **kwargs
) -> None:
    """
    Log an error with additional context information.

    Args:
        logger: Logger instance
        error: Exception that occurred
        context: Description of where the error occurred
        **kwargs: Additional context data
    """
    error_data = {
        'error_type': type(error).__name__,
        'error_message': str(error),
        'context': context,
        **kwargs
    }

    logger.error(f"ERROR_CONTEXT: {error_data}", exc_info=True)

# Create default logger instance
default_logger = setup_logger()
