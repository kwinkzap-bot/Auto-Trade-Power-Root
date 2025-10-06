"""
Risk Management Module for NiftyAutoTrader.

This module provides advanced risk management features including:
- Dynamic position sizing using Kelly Criterion
- Volatility-based position sizing
- Risk-adjusted position limits
- Portfolio risk management
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from config.app_config import RISK_CONFIG

@dataclass
class PositionSizingResult:
    """Result of position sizing calculation."""
    symbol: str
    position_size: float
    max_position: float
    risk_amount: float
    kelly_fraction: float
    volatility_adjustment: float
    confidence_level: float

@dataclass
class RiskMetrics:
    """Risk metrics for a trading position."""
    var_95: float  # Value at Risk at 95% confidence
    expected_shortfall: float  # Expected shortfall
    max_drawdown: float
    sharpe_ratio: float
    sortino_ratio: float
    volatility: float

class RiskManager:
    """
    Advanced risk management system for automated trading.

    Provides dynamic position sizing, risk metrics calculation,
    and portfolio risk management capabilities.
    """

    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.risk_config = RISK_CONFIG

        # Risk limits
        self.max_portfolio_risk = self.risk_config.get('MAX_PORTFOLIO_RISK', 0.02)  # 2% max risk
        self.max_single_position_risk = self.risk_config.get('MAX_SINGLE_POSITION_RISK', 0.005)  # 0.5% max per position
        self.max_daily_loss = self.risk_config.get('MAX_DAILY_LOSS', 0.05)  # 5% max daily loss

        # Kelly Criterion parameters
        self.kelly_fraction = self.risk_config.get('KELLY_FRACTION', 0.5)  # Use half Kelly
        self.min_kelly_position = self.risk_config.get('MIN_KELLY_POSITION', 0.001)  # 0.1% minimum

        # Volatility adjustment
        self.volatility_lookback = self.risk_config.get('VOLATILITY_LOOKBACK', 20)  # 20-day lookback
        self.target_volatility = self.risk_config.get('TARGET_VOLATILITY', 0.15)  # 15% target volatility

    def calculate_kelly_criterion(self,
                                 win_probability: float,
                                 win_loss_ratio: float,
                                 current_portfolio_value: float) -> float:
        """
        Calculate position size using Kelly Criterion.

        Args:
            win_probability: Probability of winning trade (0-1)
            win_loss_ratio: Average win/loss ratio
            current_portfolio_value: Current portfolio value

        Returns:
            Position size as fraction of portfolio
        """
        try:
            if win_probability <= 0 or win_probability >= 1:
                self.logger.warning(f"Invalid win probability: {win_probability}")
                return self.min_kelly_position

            if win_loss_ratio <= 0:
                self.logger.warning(f"Invalid win/loss ratio: {win_loss_ratio}")
                return self.min_kelly_position

            # Kelly formula: K = (bp - q) / b
            # Where: b = odds (win_loss_ratio), p = win probability, q = loss probability
            kelly = (win_probability * win_loss_ratio - (1 - win_probability)) / win_loss_ratio

            # Apply fraction of Kelly for safety
            kelly_position = kelly * self.kelly_fraction

            # Ensure minimum position size
            kelly_position = max(kelly_position, self.min_kelly_position)

            # Cap at maximum single position risk
            kelly_position = min(kelly_position, self.max_single_position_risk)

            self.logger.info(f"Kelly position calculated: {kelly_position:.4f} "
                           f"(full Kelly: {kelly:.4f}, fraction: {self.kelly_fraction})")

            return kelly_position

        except Exception as e:
            self.logger.error(f"Error calculating Kelly Criterion: {e}")
            return self.min_kelly_position

    def calculate_volatility_adjustment(self,
                                      historical_prices: pd.Series,
                                      current_price: float) -> float:
        """
        Calculate volatility-based position adjustment.

        Args:
            historical_prices: Historical price series
            current_price: Current price

        Returns:
            Volatility adjustment factor (0-1)
        """
        try:
            if len(historical_prices) < self.volatility_lookback:
                self.logger.warning("Insufficient historical data for volatility calculation")
                return 1.0

            # Calculate daily returns
            returns = historical_prices.pct_change().dropna()

            # Calculate realized volatility (annualized)
            volatility = returns.std() * np.sqrt(252)  # 252 trading days

            # Calculate adjustment factor
            # Reduce position size if volatility is high
            if volatility > self.target_volatility:
                adjustment = self.target_volatility / volatility
                adjustment = max(adjustment, 0.1)  # Minimum 10% of normal size
            else:
                adjustment = 1.0

            self.logger.info(f"Volatility adjustment: {adjustment:.4f} "
                           f"(current vol: {volatility:.4f}, target: {self.target_volatility:.4f})")

            return adjustment

        except Exception as e:
            self.logger.error(f"Error calculating volatility adjustment: {e}")
            return 1.0

    def calculate_dynamic_position_size(self,
                                      symbol: str,
                                      current_portfolio_value: float,
                                      win_probability: float,
                                      win_loss_ratio: float,
                                      historical_prices: Optional[pd.Series] = None,
                                      current_price: float = 0.0) -> PositionSizingResult:
        """
        Calculate dynamic position size combining Kelly Criterion and volatility adjustment.

        Args:
            symbol: Trading symbol
            current_portfolio_value: Current portfolio value
            win_probability: Probability of winning trade
            win_loss_ratio: Average win/loss ratio
            historical_prices: Historical price data for volatility calculation
            current_price: Current price for volatility calculation

        Returns:
            PositionSizingResult with calculated position details
        """
        try:
            # Calculate Kelly position
            kelly_position = self.calculate_kelly_criterion(
                win_probability, win_loss_ratio, current_portfolio_value
            )

            # Calculate volatility adjustment
            volatility_adjustment = 1.0
            if historical_prices is not None and current_price > 0:
                volatility_adjustment = self.calculate_volatility_adjustment(
                    historical_prices, current_price
                )

            # Apply volatility adjustment
            adjusted_position = kelly_position * volatility_adjustment

            # Calculate actual position size and risk amount
            position_size = adjusted_position * current_portfolio_value
            risk_amount = position_size * self.max_single_position_risk

            # Calculate confidence level based on win probability
            confidence_level = win_probability

            result = PositionSizingResult(
                symbol=symbol,
                position_size=position_size,
                max_position=current_portfolio_value * self.max_single_position_risk,
                risk_amount=risk_amount,
                kelly_fraction=kelly_position,
                volatility_adjustment=volatility_adjustment,
                confidence_level=confidence_level
            )

            self.logger.info(f"Dynamic position sizing for {symbol}: "
                           f"Size: {position_size:.2f}, Risk: {risk_amount:.2f}, "
                           f"Kelly: {kelly_position:.4f}, Vol Adj: {volatility_adjustment:.4f}")

            return result

        except Exception as e:
            self.logger.error(f"Error calculating dynamic position size: {e}")
            # Return conservative fallback
            return PositionSizingResult(
                symbol=symbol,
                position_size=current_portfolio_value * self.min_kelly_position,
                max_position=current_portfolio_value * self.max_single_position_risk,
                risk_amount=current_portfolio_value * self.min_kelly_position * self.max_single_position_risk,
                kelly_fraction=self.min_kelly_position,
                volatility_adjustment=1.0,
                confidence_level=0.5
            )

    def calculate_risk_metrics(self,
                             returns: pd.Series,
                             confidence_level: float = 0.95) -> RiskMetrics:
        """
        Calculate comprehensive risk metrics for a position or portfolio.

        Args:
            returns: Series of returns
            confidence_level: Confidence level for VaR calculation

        Returns:
            RiskMetrics object with calculated metrics
        """
        try:
            if len(returns) < 10:
                self.logger.warning("Insufficient data for risk metrics calculation")
                return RiskMetrics(0, 0, 0, 0, 0, 0)

            # Value at Risk (VaR)
            var_95 = np.percentile(returns, (1 - confidence_level) * 100)

            # Expected Shortfall (CVaR)
            expected_shortfall = returns[returns <= var_95].mean()

            # Maximum Drawdown
            cumulative = (1 + returns).cumprod()
            running_max = cumulative.expanding().max()
            drawdown = (cumulative - running_max) / running_max
            max_drawdown = drawdown.min()

            # Sharpe Ratio (assuming risk-free rate of 0 for simplicity)
            mean_return = returns.mean()
            volatility = returns.std()
            sharpe_ratio = mean_return / volatility if volatility > 0 else 0

            # Sortino Ratio (downside deviation)
            downside_returns = returns[returns < 0]
            downside_deviation = downside_returns.std()
            sortino_ratio = mean_return / downside_deviation if downside_deviation > 0 else 0

            # Annualized volatility
            annualized_volatility = volatility * np.sqrt(252)

            metrics = RiskMetrics(
                var_95=abs(var_95),  # Return positive value
                expected_shortfall=abs(expected_shortfall),
                max_drawdown=abs(max_drawdown),
                sharpe_ratio=sharpe_ratio,
                sortino_ratio=sortino_ratio,
                volatility=annualized_volatility
            )

            self.logger.info(f"Risk metrics calculated - VaR95: {metrics.var_95:.4f}, "
                           f"MaxDD: {metrics.max_drawdown:.4f}, Sharpe: {metrics.sharpe_ratio:.4f}")

            return metrics

        except Exception as e:
            self.logger.error(f"Error calculating risk metrics: {e}")
            return RiskMetrics(0, 0, 0, 0, 0, 0)

    def check_portfolio_risk_limits(self,
                                  current_positions: Dict[str, float],
                                  portfolio_value: float) -> Dict[str, bool]:
        """
        Check if current portfolio positions exceed risk limits.

        Args:
            current_positions: Dict of symbol -> position_value
            portfolio_value: Total portfolio value

        Returns:
            Dict of risk limit checks (True = within limits)
        """
        try:
            total_risk = 0
            results = {}

            for symbol, position_value in current_positions.items():
                position_risk = position_value / portfolio_value

                # Check single position limit
                within_single_limit = position_risk <= self.max_single_position_risk
                total_risk += position_risk

                results[f"{symbol}_single_limit"] = within_single_limit

            # Check total portfolio risk
            within_portfolio_limit = total_risk <= self.max_portfolio_risk
            results["portfolio_total_risk"] = within_portfolio_limit

            # Log warnings for breaches
            for check, within_limit in results.items():
                if not within_limit:
                    self.logger.warning(f"Risk limit breach: {check}")

            return results

        except Exception as e:
            self.logger.error(f"Error checking portfolio risk limits: {e}")
            return {"error": False}

    def get_portfolio_value(self) -> Optional[float]:
        """
        Get current portfolio value.

        Returns:
            Current portfolio value or None if unavailable
        """
        try:
            # This would typically get the value from a portfolio manager or database
            # For now, return a default value or None
            return self.risk_config.get('DEFAULT_PORTFOLIO_VALUE', 100000)

        except Exception as e:
            self.logger.error(f'Error getting portfolio value: {e}')
            return None

    def calculate_position_size(self, base_quantity: int, risk_per_trade: float,
                              option_type: str, transaction_type: str) -> int:
        """
        Calculate position size based on risk parameters.

        Args:
            base_quantity: Base quantity from configuration
            risk_per_trade: Risk amount per trade
            option_type: Option type (CE/PE)
            transaction_type: Transaction type (BUY/SELL)

        Returns:
            Adjusted quantity based on risk assessment
        """
        try:
            # For options trading, we need to consider the premium and risk
            # This is a simplified calculation - in practice, you'd need current option prices

            # Adjust for option type and transaction type
            risk_multiplier = 1.0
            if transaction_type.upper() == 'SELL':
                # Selling options has limited risk (premium received)
                risk_multiplier = 0.5  # More conservative for selling
            elif transaction_type.upper() == 'BUY':
                # Buying options has unlimited risk
                risk_multiplier = 0.2  # Much more conservative for buying

            # Calculate maximum quantity based on risk
            # Assuming average option premium of ₹50-200 per contract
            avg_premium = 100  # This should come from market data
            max_loss_per_contract = avg_premium if transaction_type.upper() == 'SELL' else avg_premium * 5  # Conservative estimate

            if max_loss_per_contract > 0:
                max_quantity_risk = int(risk_per_trade / max_loss_per_contract)
                adjusted_quantity = min(base_quantity, max_quantity_risk)
                adjusted_quantity = max(adjusted_quantity, 1)  # Minimum 1 contract
            else:
                adjusted_quantity = base_quantity

            # Apply risk multiplier
            adjusted_quantity = int(adjusted_quantity * risk_multiplier)
            adjusted_quantity = max(adjusted_quantity, 1)  # Ensure at least 1

            self.logger.info(f'Position size calculation: base={base_quantity}, '
                           f'risk_per_trade={risk_per_trade:.2f}, adjusted={adjusted_quantity}, '
                           f'type={option_type}_{transaction_type}')

            return adjusted_quantity

        except Exception as e:
            self.logger.error(f'Error calculating position size: {e}')
            return base_quantity
