"""
Angel One Order Closer for NiftyAutoTrader.

This module handles order closing operations for Angel One SmartAPI.
"""

import logging
from typing import Dict, Any
from modules.angel_one_trader import AngelOneTrader
from modules.utils import get_success_response, get_error_response

class AngelOneOrderCloser:
    """Order closing handler for Angel One broker."""

    def __init__(self):
        """Initialize Angel One order closer."""
        self.trader = AngelOneTrader()

    def close_last_order(self) -> Dict[str, Any]:
        """
        Close the last placed order.

        Returns:
            Dictionary with close result
        """
        try:
            # Get recent orders and close the last one
            orders = self.trader.get_orders()

            if not orders:
                return get_error_response('No orders found to close', 404)

            # Sort by order time (most recent first)
            recent_orders = sorted(orders, key=lambda x: x.get('orderdate', ''), reverse=True)

            for order in recent_orders:
                if order.get('status') in ['open', 'pending']:
                    # Place opposite order to close position
                    symbol = order['tradingsymbol']
                    transaction_type = "SELL" if order['transactiontype'] == "BUY" else "BUY"
                    quantity = order['quantity']

                    close_order_id = self.trader.place_order(symbol, transaction_type, quantity)

                    if close_order_id:
                        return get_success_response({
                            'closed_order_id': order['orderid'],
                            'close_order_id': close_order_id,
                            'symbol': symbol,
                            'quantity': quantity
                        })

            return get_error_response('No open orders found to close', 404)

        except Exception as e:
            logging.error(f"Error closing last order: {e}")
            return get_error_response('Internal server error', 500)

    def close_specific_order(self, order_id: str) -> Dict[str, Any]:
        """
        Close a specific order by ID.

        Args:
            order_id: Order ID to close

        Returns:
            Dictionary with close result
        """
        try:
            orders = self.trader.get_orders()

            target_order = None
            for order in orders:
                if order.get('orderid') == order_id:
                    target_order = order
                    break

            if not target_order:
                return get_error_response('Order not found', 404)

            if target_order.get('status') not in ['open', 'pending']:
                return get_error_response('Order is not open', 400)

            # Place opposite order to close position
            symbol = target_order['tradingsymbol']
            transaction_type = "SELL" if target_order['transactiontype'] == "BUY" else "BUY"
            quantity = target_order['quantity']

            close_order_id = self.trader.place_order(symbol, transaction_type, quantity)

            if close_order_id:
                return get_success_response({
                    'closed_order_id': order_id,
                    'close_order_id': close_order_id,
                    'symbol': symbol,
                    'quantity': quantity
                })
            else:
                return get_error_response('Failed to place closing order', 500)

        except Exception as e:
            logging.error(f"Error closing specific order {order_id}: {e}")
            return get_error_response('Internal server error', 500)

    def close_all_positions(self) -> Dict[str, Any]:
        """
        Close all open positions.

        Returns:
            Dictionary with close result
        """
        try:
            self.trader.close_existing_positions()
            return get_success_response({'message': 'All positions closed'})

        except Exception as e:
            logging.error(f"Error closing all positions: {e}")
            return get_error_response('Internal server error', 500)
