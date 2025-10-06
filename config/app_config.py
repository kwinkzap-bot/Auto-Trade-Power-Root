from dataclasses import dataclass
from typing import Dict, List
import os

@dataclass(frozen=True)
class SymbolConfig:
    yfinance: str
    trading: str
    strike_gap: int

@dataclass
class AppConfig:
    current_symbol: str = "NIFTY"
    current_timeframe: str = "5m"
    current_broker: str = "KITE"
    period: str = "1mo"
    atr_period: int = 12
    atr_multiplier: float = 4.5
    rms_length: int = 3
    enable_trading: bool = True
    host: str = "127.0.0.1"
    port: int = 5000
    debug: bool = True
    env: str = os.getenv('APP_ENV', 'development')

AVAILABLE_SYMBOLS: Dict[str, SymbolConfig] = {
    "NIFTY": SymbolConfig("^NSEI", "NIFTY", 100),
    "BANKNIFTY": SymbolConfig("^NSEBANK", "BANKNIFTY", 300),
    "FINNIFTY": SymbolConfig("NIFTY_FIN_SERVICE.NS", "FINNIFTY", 50),
    "RELIANCE": SymbolConfig("RELIANCE.NS", "RELIANCE", 50)
}

AVAILABLE_TIMEFRAMES: List[str] = ["1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h", "1d"]

APP_CONFIG = AppConfig()

def get_current_symbol_config() -> SymbolConfig:
    return AVAILABLE_SYMBOLS[APP_CONFIG.current_symbol]

@dataclass(frozen=True)
class FileConfig:
    signals_file: str = "nifty_signals.csv"
    trade_log_file: str = "trade_log.csv"
    test_orders_file: str = "test_orders.json"
    log_file: str = "logs/nifty_trader.log"

@dataclass(frozen=True)
class LoggingConfig:
    level: str = "INFO"
    format: str = "%(asctime)s - %(levelname)s - %(message)s"

FILE_CONFIG = FileConfig()
LOGGING_CONFIG = LoggingConfig()

# Database Configuration
DATABASE_CONFIG = {  # Dictionary containing database settings
    "URL": "sqlite:///nifty_trader.db",  # SQLite database file (local, no external dependencies)
    "POOL_SIZE": 10,  # Number of persistent database connections
    "MAX_OVERFLOW": 20,  # Additional connections beyond pool size
    "POOL_RECYCLE": 3600,  # Connection recycle time in seconds
    "ECHO": False  # Set to True for SQL query logging
}

# Redis Cache Configuration
CACHE_CONFIG = {  # Dictionary containing Redis cache settings
    "HOST": "localhost",  # Redis server host
    "PORT": 6379,  # Redis server port
    "DB": 0,  # Redis database number
    "PASSWORD": None,  # Redis password (if required)
    "TTL_MARKET_DATA": 3600,  # Market data cache TTL (1 hour)
    "TTL_SIGNAL_HISTORY": 7200,  # Signal history cache TTL (2 hours)
    "TTL_TRADE_HISTORY": 86400,  # Trade history cache TTL (24 hours)
    "TTL_SYSTEM_METRICS": 300,  # System metrics cache TTL (5 minutes)
    "TTL_CONFIG": 3600  # Configuration cache TTL (1 hour)
}

# Performance Optimization Settings
PERFORMANCE_CONFIG = {  # Dictionary containing performance optimization settings
    "ENABLE_DATABASE": True,  # Enable database storage (vs CSV files)
    "ENABLE_CACHE": True,  # Enable Redis caching
    "ENABLE_CONNECTION_POOLING": True,  # Enable database connection pooling
    "BATCH_SIZE": 100,  # Batch size for bulk operations
    "CACHE_HIT_THRESHOLD": 0.8,  # Minimum cache hit rate for optimal performance
    "MAX_MEMORY_USAGE": 0.8,  # Maximum memory usage threshold (80%)
    "HEALTH_CHECK_INTERVAL": 60  # Health check interval in seconds
}

# Alerting Configuration
ALERTING_CONFIG = {  # Dictionary containing alerting settings
    "ENABLE_EMAIL_ALERTS": False,  # Enable email notifications
    "ENABLE_SMS_ALERTS": False,  # Enable SMS notifications
    "ENABLE_SLACK_ALERTS": False,  # Enable Slack notifications
    "ENABLE_DISCORD_ALERTS": False,  # Enable Discord notifications
    "EMAIL_SMTP_SERVER": "smtp.gmail.com",  # SMTP server for email
    "EMAIL_PORT": 587,  # SMTP port
    "EMAIL_USERNAME": "",  # Email username
    "EMAIL_PASSWORD": "",  # Email password or app password
    "EMAIL_FROM": "",  # From email address
    "EMAIL_TO": "",  # To email address
    "SMS_ACCOUNT_SID": "",  # Twilio Account SID
    "SMS_AUTH_TOKEN": "",  # Twilio Auth Token
    "SMS_FROM_NUMBER": "",  # Twilio phone number
    "SMS_TO_NUMBER": "",  # Recipient phone number
    "SLACK_WEBHOOK_URL": "",  # Slack webhook URL
    "DISCORD_WEBHOOK_URL": "",  # Discord webhook URL
    "CPU_THRESHOLD": 80,  # CPU usage threshold for alerts (%)
    "MEMORY_THRESHOLD": 80,  # Memory usage threshold for alerts (%)
    "RESPONSE_TIME_THRESHOLD": 1000,  # Response time threshold for alerts (ms)
    "ALERT_COOLDOWN": 300  # Cooldown period between alerts (seconds)
}

# Risk Management Configuration
RISK_CONFIG = {  # Dictionary containing risk management settings
    'MAX_PORTFOLIO_RISK': 0.02,  # Maximum portfolio risk (2%)
    'MAX_SINGLE_POSITION_RISK': 0.005,  # Maximum risk per position (0.5%)
    'MAX_DAILY_LOSS': 0.05,  # Maximum daily loss (5%)
    'RISK_PER_TRADE': 1.0,  # Risk per trade as percentage of portfolio (1%)
    'DEFAULT_PORTFOLIO_VALUE': 100000,  # Default portfolio value for calculations
    'KELLY_FRACTION': 0.5,  # Fraction of Kelly Criterion to use (50% for safety)
    'MIN_KELLY_POSITION': 0.001,  # Minimum Kelly position size (0.1%)
    'VOLATILITY_LOOKBACK': 20,  # Days for volatility calculation
    'TARGET_VOLATILITY': 0.15,  # Target annualized volatility (15%)
    'RISK_FREE_RATE': 0.06,  # Risk-free rate for Sharpe ratio (6%)
    'CONFIDENCE_LEVEL': 0.95,  # Confidence level for VaR (95%)
    'MAX_CONCENTRATION': 0.10,  # Maximum concentration in single sector (10%)
    'CORRELATION_THRESHOLD': 0.7,  # Correlation threshold for diversification
    'DRAWDOWN_LIMIT': 0.20,  # Maximum drawdown limit (20%)
    'EMERGENCY_STOP_LOSS': 0.10  # Emergency stop-loss trigger (10%)
}

@dataclass(frozen=True)
class SuperTrendConfig:
    atr_period: int = 12
    atr_multiplier: float = 4.5
    rms_length: int = 3
    confirmation_periods: int = 3

SUPER_TREND_CONFIG = SuperTrendConfig()

@dataclass(frozen=True)
class DatabaseConfig:
    url: str = "sqlite:///nifty_trader.db"
    pool_size: int = 10
    max_overflow: int = 20
    pool_recycle: int = 3600
    echo: bool = False

@dataclass(frozen=True)
class CacheConfig:
    host: str = "localhost"
    port: int = 6379
    db: int = 0
    password: str = None
    ttl_market_data: int = 3600
    ttl_signal_history: int = 7200
    ttl_trade_history: int = 86400
    ttl_system_metrics: int = 300
    ttl_config: int = 3600

@dataclass(frozen=True)
class PerformanceConfig:
    enable_database: bool = True
    enable_cache: bool = True
    enable_connection_pooling: bool = True
    batch_size: int = 100
    cache_hit_threshold: float = 0.8
    max_memory_usage: float = 0.8
    health_check_interval: int = 60

DATABASE_CONFIG = DatabaseConfig()
CACHE_CONFIG = CacheConfig()
PERFORMANCE_CONFIG = PerformanceConfig()