"""
Signal Processing Module for NiftyAutoTrader.

This module handles the processing of trading signals using the PowerRoot SuperTrend indicator.
It fetches market data, calculates technical indicators, and generates buy/sell signals.

Classes:
    SignalProcessor: Main class for processing trading signals

Functions:
    get_signals: Extract signals from dataframe
    analyze_supertrend: Analyze SuperTrend indicator and generate signals
    get_live_signal: Get current live signal from market data
"""

import pandas as pd  # Import pandas for data manipulation and analysis
import numpy as np  # Import numpy for numerical operations
import yfinance as yf  # Import yfinance for fetching stock market data
import time  # Import time module for dateTime operations
import logging  # Import logging for error and info messages
from datetime import datetime  # Import datetime for date/time operations
from typing import Optional, Dict, Any
from .indicators import PowerRootSupertrend
from config.app_config import get_current_symbol_config, SUPER_TREND_CONFIG, APP_CONFIG
from .exceptions import SignalProcessingError, DataFetchError
from constants import SignalType

class SignalProcessor:
    """
    Processes trading signals using the PowerRoot SuperTrend indicator.

    This class fetches market data from Yahoo Finance, calculates the PowerRoot SuperTrend
    indicator, and generates buy/sell signals based on trend changes.

    Attributes:
        symbol (str): Trading symbol (default: "^NSEI" for NIFTY index)
        period (str): Data period to fetch (default: "1mo")
        timeframe (str): Timeframe for candlestick data (default: "5m")
        atr_period (int): ATR period for SuperTrend calculation (default: 12)
        atr_multiplier (float): ATR multiplier for SuperTrend sensitivity (default: 4.5)
        cached_data (Optional[pd.DataFrame]): Cached market data
        last_fetch_time (Optional[float]): dateTime of last data fetch
        cached_supertrend (Optional[pd.DataFrame]): Cached SuperTrend calculations
        last_supertrend_calc (Optional[int]): Hash of last SuperTrend calculation
    """

    def __init__(self, symbol: str = "^NSEI", period: str = "1mo", timeframe: str = "5m") -> None:
        """
        Initialize signal processor with trading parameters.

        Args:
            symbol: Trading symbol (e.g., "^NSEI" for NIFTY, "RELIANCE.NS" for stocks)
            period: Data period to fetch (e.g., "1mo", "1d", "1y")
            timeframe: Timeframe for candlestick data (e.g., "5m", "15m", "1h")
        """
        self.symbol = symbol
        self.period = period
        self.timeframe = timeframe
        self.atr_period = SUPER_TREND_CONFIG.atr_period
        self.atr_multiplier = SUPER_TREND_CONFIG.atr_multiplier
        self.cached_data = None
        self.last_fetch_time = None
        self.cached_supertrend = None
        self.last_supertrend_calc = None

    def update_settings(self, symbol: Optional[str] = None, timeframe: Optional[str] = None, atr_period: Optional[int] = None, atr_multiplier: Optional[float] = None):
        """
        Update the settings for the signal processor.

        Args:
            symbol (str, optional): The new yfinance symbol. Defaults to None.
            timeframe (str, optional): The new timeframe. Defaults to None.
            atr_period (int, optional): The new ATR period. Defaults to None.
            atr_multiplier (float, optional): The new ATR multiplier. Defaults to None.
        """
        if symbol:
            self.symbol = symbol
        if timeframe:
            self.timeframe = timeframe
        if atr_period:
            self.atr_period = atr_period
        if atr_multiplier:
            self.atr_multiplier = atr_multiplier
    
    def get_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract trading signals from SuperTrend dataframe.

        Analyzes SuperTrend indicator changes to generate buy/sell signals
        with corresponding option strikes.

        Args:
            df: DataFrame containing SuperTrend indicator data

        Returns:
            DataFrame with signal data including DateTime, Signal, Price,
            Buy Option, and Sell Option columns
        """
        signal_changes = df['Supertrend'].diff() != 0
        change_indices = df[signal_changes].index[1:]

        signals = []
        for idx in change_indices:
            signal = SignalType.SELL.value if df.loc[idx, 'Supertrend'] else SignalType.BUY.value
            price = round(df.loc[idx, 'Close'], 2)

            # Calculate option strikes with dynamic gap
            symbol_config = get_current_symbol_config()
            strike_gap = symbol_config.strike_gap
            nearest_strike = round(price / 50) * 50
            if signal == SignalType.BUY.value:
                buy_option = f"{int(nearest_strike)}CE"
                sell_option = f"{int(nearest_strike + strike_gap)}CE"
            else:
                buy_option = f"{int(nearest_strike)}PE"
                sell_option = f"{int(nearest_strike - strike_gap)}PE"

            signal_data = {
                'dateTime': idx.strftime('%d-%b-%Y %H:%M:%S'),
                'Signal': signal,
                'Price': price,
                'buyOption': buy_option,
                'sellOption': sell_option
            }
            signals.append(signal_data)

        return pd.DataFrame(signals)
    
    def analyze_supertrend(self) -> pd.DataFrame:
        """
        Analyze SuperTrend indicator and generate comprehensive signal data.

        Fetches historical market data, calculates PowerRoot SuperTrend indicator,
        and generates buy/sell signals with option strikes.

        Returns:
            DataFrame containing signal analysis with columns:
            DateTime, Signal, Price, Buy Option, Sell Option

        Raises:
            SignalProcessingError: If signal processing fails
            DataFetchError: If data fetching fails
        """
        try:
            logging.info(f"Fetching {self.symbol} data for period {self.period}")
            
            # Retry logic for data fetching
            df = None
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    stock = yf.Ticker(self.symbol)
                    df = stock.history(period=self.period, interval=self.timeframe)
                    if not df.empty:
                        break
                    logging.warning(f"Empty data on attempt {attempt + 1}/{max_retries}")
                except Exception as e:
                    logging.warning(f"Data fetch attempt {attempt + 1}/{max_retries} failed: {str(e)}")
                
                if attempt < max_retries - 1:
                    time.sleep(2)  # Wait 2 seconds before retry
            
            if df is None or df.empty:
                logging.error("No data retrieved from Yahoo Finance after retries")
                raise DataFetchError("No data retrieved from Yahoo Finance after retries")

            # Power Root SuperTrend
            power_data = PowerRootSupertrend(df, self.atr_period, self.atr_multiplier)
            df['Supertrend'] = power_data['Supertrend']
            df['Final_Lowerband'] = power_data['Final Lowerband']
            df['Final_Upperband'] = power_data['Final Upperband']

            signals_df = self.get_signals(df)
            
            # Sort by datetime in descending order (newest first)
            if not signals_df.empty:
                signals_df['datetime_sort'] = pd.to_datetime(signals_df['dateTime'], format='%d-%b-%Y %H:%M:%S')
                signals_df = signals_df.sort_values('datetime_sort', ascending=False).drop('datetime_sort', axis=1).reset_index(drop=True)

            # Remove consecutive duplicate signals (after sorting)
            if not signals_df.empty:
                filtered_signals = [signals_df.iloc[0].to_dict()]
                for i in range(1, len(signals_df)):
                    if signals_df.iloc[i]['Signal'] != signals_df.iloc[i-1]['Signal']:
                        filtered_signals.append(signals_df.iloc[i].to_dict())
                signals_df = pd.DataFrame(filtered_signals)

            return signals_df

        except DataFetchError:
            raise
        except Exception as e:
            logging.error(f"Critical error in analyze_supertrend: {str(e)}")
            raise SignalProcessingError(f"SuperTrend analysis failed: {str(e)}")

    def _fetch_and_cache_data(self) -> Optional[pd.DataFrame]:
        """Fetch market data from yfinance and cache it."""
        current_time = time.time()
        # Use cached data if it's recent (less than 4 minutes old)
        if self.cached_data is not None and self.last_fetch_time and (current_time - self.last_fetch_time) < 240:
            return self.cached_data

        # Fetch new data
        stock = yf.Ticker(self.symbol)
        df = stock.history(period=self.period, interval=self.timeframe)

        if df.empty:
            raise DataFetchError("No live data retrieved from Yahoo Finance")

        # Update cache
        self.cached_data = df
        self.last_fetch_time = current_time
        return df

    def _calculate_supertrend(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate SuperTrend indicator and cache the result."""
        data_hash = hash(str(df.index[-1]))
        if self.cached_supertrend is None or self.last_supertrend_calc != data_hash:
            power_data = PowerRootSupertrend(df, self.atr_period, self.atr_multiplier)
            self.cached_supertrend = power_data
            self.last_supertrend_calc = data_hash
        else:
            power_data = self.cached_supertrend

        df['Supertrend'] = power_data['Supertrend']
        df['Final_Lowerband'] = power_data['Final Lowerband']
        df['Final_Upperband'] = power_data['Final Upperband']
        return df

    def _confirm_signal(self, df: pd.DataFrame, latest_idx: pd.Timestamp, current_signal: str) -> bool:
        """Confirm the new signal against the previous candle and bands."""
        if len(df) < 2:
            return True  # Not enough data to confirm, so we allow it

        prev_idx = df.index[-2]
        prev_signal = SignalType.SELL.value if df.loc[prev_idx, 'Supertrend'] else SignalType.BUY.value

        # Only perform confirmation if the signal has just changed
        if current_signal != prev_signal:
            current_close = df.loc[latest_idx, 'Close']
            if current_signal == SignalType.BUY.value:
                lower_band = df.loc[latest_idx, 'Final_Lowerband']
                if not np.isnan(lower_band) and current_close <= lower_band:
                    logging.info(f"BUY signal not confirmed: Close ({current_close}) is not above Lowerband ({lower_band})")
                    return False
            else:  # SELL signal
                upper_band = df.loc[latest_idx, 'Final_Upperband']
                if not np.isnan(upper_band) and current_close >= upper_band:
                    logging.info(f"SELL signal not confirmed: Close ({current_close}) is not below Upperband ({upper_band})")
                    return False
        return True

    def _generate_signal_output(self, latest_idx: pd.Timestamp, current_signal: str, current_price: float) -> Dict[str, Any]:
        """Generate the final signal dictionary with option strikes."""
        strike_gap = get_current_symbol_config().strike_gap
        nearest_strike = round(current_price / 50) * 50

        if current_signal == SignalType.BUY.value:
            buy_option = f"{int(nearest_strike)}CE"
            sell_option = f"{int(nearest_strike + strike_gap)}CE"
        else:
            buy_option = f"{int(nearest_strike)}PE"
            sell_option = f"{int(nearest_strike - strike_gap)}PE"

        return {
            'dateTime': latest_idx.strftime('%d-%b-%Y %H:%M:%S'),
            'Signal': current_signal,
            'Price': current_price,
            'buyOption': buy_option,
            'sellOption': sell_option
        }

    def get_live_signal(self, existing_signals: Optional[list] = None) -> Optional[Dict[str, Any]]:
        """
        Get current live signal from market data with caching and confirmation.

        This method orchestrates fetching data, calculating indicators, and confirming
        a new trading signal.

        Args:
            existing_signals: List of previous signals for comparison.

        Returns:
            A dictionary with live signal data, or None if no new confirmed signal.

        Raises:
            SignalProcessingError: If signal processing fails.
            DataFetchError: If data fetching fails.
        """
        try:
            # 1. Pre-check: Only run at 5-minute intervals.
            if datetime.now().minute % 5 != 0:
                return None

            # 2. Fetch Data: Get latest market data, using cache if possible.
            df = self._fetch_and_cache_data()
            if df is None:
                return None

            # 3. Prepare Data: Exclude the current incomplete candle for calculation.
            df_for_calc = df[:-1]
            if len(df_for_calc) < self.atr_period + 10:
                logging.warning("Insufficient data for signal calculation.")
                return None

            # 4. Calculate Indicator: Compute SuperTrend on the complete data.
            df_with_indicator = self._calculate_supertrend(df_for_calc)

            # 5. Identify Current Signal: Determine signal from the last complete candle.
            latest_idx = df_with_indicator.index[-1]
            current_signal = SignalType.SELL.value if df_with_indicator.loc[latest_idx, 'Supertrend'] else SignalType.BUY.value

            # 6. Check for New Signal: If signal hasn't changed, do nothing.
            if existing_signals and len(existing_signals) > 0 and existing_signals[-1]['Signal'] == current_signal:
                logging.info(f"Duplicate {current_signal} signal ignored - same as previous signal")
                return None

            # 7. Confirm Signal: Apply confirmation logic to prevent false signals.
            if not self._confirm_signal(df_with_indicator, latest_idx, current_signal):
                return None

            # 8. Generate Output: If signal is new and confirmed, create the output dict.
            current_price = round(df_with_indicator.loc[latest_idx, 'Close'], 2)
            return self._generate_signal_output(latest_idx, current_signal, current_price)

        except DataFetchError:
            raise
        except Exception as e:
            logging.error(f"Error getting live signal: {str(e)}")
            raise SignalProcessingError(f"Live signal processing failed: {str(e)}")