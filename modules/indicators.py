import pandas as pd
import numpy as np
from typing import Tuple

def rms(series: pd.Series, length: int) -> pd.Series:
    """Calculate Root Mean Square of a series."""
    return np.sqrt(series.rolling(window=length).apply(lambda x: np.mean(x**2)))

def PowerRootSupertrend(df: pd.DataFrame, atr_period: int, multiplier: float, rms_length: int = 3) -> pd.DataFrame:
    """Calculate PowerRoot SuperTrend indicator (Pine Script conversion)."""
    high = df['High'].values
    low = df['Low'].values
    close = df['Close'].values
    
    # Calculate RMS of close prices
    source = rms(df['Close'], rms_length).values
    
    # Calculate ATR
    price_diffs = [df['High'] - df['Low'], df['High'] - df['Close'].shift(), df['Close'].shift() - df['Low']]
    true_range = pd.concat(price_diffs, axis=1).abs().max(axis=1)
    atr = true_range.ewm(alpha=1/atr_period, min_periods=atr_period).mean().values
    
    # Initialize arrays
    upper_level = source + multiplier * atr
    lower_level = source - multiplier * atr
    trend_direction = np.ones(len(df), dtype=int)
    trend_value = np.zeros(len(df))
    
    # Pine Script logic conversion
    for i in range(1, len(df)):
        # Ensure continuity of bands
        if not np.isnan(lower_level[i-1]):
            if lower_level[i] > lower_level[i-1] or source[i-1] < lower_level[i-1]:
                lower_level[i] = lower_level[i]
            else:
                lower_level[i] = lower_level[i-1]
                
        if not np.isnan(upper_level[i-1]):
            if upper_level[i] < upper_level[i-1] or source[i-1] > upper_level[i-1]:
                upper_level[i] = upper_level[i]
            else:
                upper_level[i] = upper_level[i-1]
        
        # Determine trend direction (Pine Script logic)
        if np.isnan(atr[i-1]):
            trend_direction[i] = 1
        elif trend_value[i-1] == upper_level[i-1]:
            trend_direction[i] = -1 if source[i] > upper_level[i] else 1
        else:
            trend_direction[i] = 1 if source[i] < lower_level[i] else -1
        
        # Set trend value
        trend_value[i] = lower_level[i] if trend_direction[i] == -1 else upper_level[i]
    
    # Convert to boolean for consistency
    supertrend = trend_direction == 1
    final_upperband = np.where(supertrend, np.nan, upper_level)
    final_lowerband = np.where(~supertrend, np.nan, lower_level)
    
    return pd.DataFrame({
        'Supertrend': supertrend,
        'Final Lowerband': final_lowerband,
        'Final Upperband': final_upperband
    }, index=df.index)