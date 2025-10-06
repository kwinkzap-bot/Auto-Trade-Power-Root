"""
Angel One Order Placer for NiftyAutoTrader.

This module handles order placement operations for Angel One SmartAPI.
"""

import logging
from typing import Dict, Any, Optional
from config.angel_one_config import ANGEL_ONE_CONFIG, ANGEL_ONE_TRADING_CONFIG
from config.app_config import get_current_symbol_config
from modules.angel_one_trader import AngelOneTrader
from modules.utils import get_success_response, get_error_response

class AngelOneOrderPlacer:
    """Order placement handler for Angel One broker."""

    def __init__(self):
        """Initialize Angel One order placer."""
        self.trader = AngelOneTrader()

    def place_atm_order(self, option_type: str = "PE", transaction_type: str = "SELL",
                       quantity: int = None) -> Dict[str, Any]:
        """
        Place order at At-The-Money strike.

        Args:
            option_type: CE or PE
            transaction_type: BUY or SELL
            quantity: Order quantity

        Returns:
            Dictionary with order result
        """
        try:
            # This would need to calculate ATM strike based on current price
            # For now, use a placeholder strike
            atm_strike = "24500"  # Would be calculated from current NIFTY price

            symbol_config = get_current_symbol_config()
            expiry_date = ANGEL_ONE_TRADING_CONFIG["EXPIRY_DATE"]
            symbol = f"{symbol_config.trading}{expiry_date}{atm_strike}{option_type}"

            order_id = self.trader.place_order(
                symbol=symbol,
                transaction_type=transaction_type,
                quantity=quantity or ANGEL_ONE_TRADING_CONFIG["QUANTITY"]
            )

            if order_id:
                return get_success_response({
                    'order_id': order_id,
                    'symbol': symbol,
                    'transaction_type': transaction_type,
                    'quantity': quantity or ANGEL_ONE_TRADING_CONFIG["QUANTITY"],
                    'price': 0  # Market order
                })
            else:
                return get_error_response('Order placement failed', 500)

        except Exception as e:
            logging.error(f"Error placing ATM order: {e}")
            return get_error_response('Internal server error', 500)

    def place_custom_order(self, strike: str, option_type: str, transaction_type: str,
                          quantity: int = None) -> Dict[str, Any]:
        """
        Place order at custom strike.

        Args:
            strike: Strike price
            option_type: CE or PE
            transaction_type: BUY or SELL
            quantity: Order quantity

        Returns:
            Dictionary with order result
        """
        try:
            symbol_config = get_current_symbol_config()
            expiry_date = ANGEL_ONE_TRADING_CONFIG["EXPIRY_DATE"]
            symbol = f"{symbol_config.trading}{expiry_date}{strike}{option_type}"

            order_id = self.trader.place_order(
                symbol=symbol,
                transaction_type=transaction_type,
                quantity=quantity or ANGEL_ONE_TRADING_CONFIG["QUANTITY"]
            )

            if order_id:
                return get_success_response({
                    'order_id': order_id,
                    'symbol': symbol,
                    'transaction_type': transaction_type,
                    'quantity': quantity or ANGEL_ONE_TRADING_CONFIG["QUANTITY"],
                    'price': 0  # Market order
                })
            else:
                return get_error_response('Order placement failed', 500)

        except Exception as e:
            logging.error(f"Error placing custom order: {e}")
            return get_error_response('Internal server error', 500)
