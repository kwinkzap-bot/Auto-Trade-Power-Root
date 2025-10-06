"""
Constants for NiftyAutoTrader application.
"""
from enum import Enum

class SignalType(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"

class BrokerType(Enum):
    KITE = "KITE"
    DHAN = "DHAN"
    ANGEL_ONE = "ANGEL_ONE"
    KOTAK_NEO = "KOTAK_NEO"

class OrderType(Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    SL = "SL"
    SL_M = "SL-M"

class OptionType(Enum):
    CE = "CE"
    PE = "PE"

# Market timings
MARKET_OPEN_TIME = (9, 15)  # 9:15 AM
MARKET_CLOSE_TIME = (15, 30)  # 3:30 PM

# API Rate Limits
DEFAULT_RATE_LIMIT = 100  # requests per minute
KITE_RATE_LIMIT = 200
DHAN_RATE_LIMIT = 100

# Default values
DEFAULT_STRIKE_GAP = 50
DEFAULT_ATR_PERIOD = 12
DEFAULT_ATR_MULTIPLIER = 4.5
DEFAULT_RMS_LENGTH = 3

# File extensions
SUPPORTED_LOG_FORMATS = ['.log', '.txt']
SUPPORTED_DATA_FORMATS = ['.csv', '.json', '.xlsx']