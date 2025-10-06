import logging
from config.dhan_config import DHAN_CONFIG, DHAN_TRADING_CONFIG

class DhanOrderCloser:
    def __init__(self):
        try:
            from dhanhq import dhanhq
            self.dhan = dhanhq(DHAN_CONFIG["CLIENT_ID"], DHAN_CONFIG["ACCESS_TOKEN"])
        except ImportError:
            logging.error("dhanhq library not installed")
            self.dhan = None
    
    def get_security_id(self, symbol):
        """Get security ID for option symbol - placeholder implementation"""
        return "52175"  # Placeholder
    
    def close_last_order(self):
        """Close the last open order"""
        try:
            if not self.dhan:
                return {'success': False, 'error': 'Dhan API not initialized'}
            
            from trading_operations.order_manager import OrderManager
            manager = OrderManager()
            orders = manager.get_all_orders()
            
            # Find last open Dhan order
            open_orders = [o for o in orders if o['status'] == 'OPEN' and o.get('broker') == 'DHAN']
            if not open_orders:
                return {'success': False, 'error': 'No open Dhan orders found'}
            
            last_order = open_orders[-1]
            return self.close_specific_order(last_order['order_id'])
            
        except Exception as e:
            logging.error(f"Dhan close last order error: {e}")
            return {'success': False, 'error': str(e)}
    
    def close_specific_order(self, order_id):
        """Close specific order by ID"""
        try:
            from trading_operations.order_manager import OrderManager
            manager = OrderManager()
            orders = manager.get_all_orders()
            
            # Find the order
            target_order = None
            for order in orders:
                if order['order_id'] == order_id and order.get('broker') == 'DHAN':
                    target_order = order
                    break
            
            if not target_order:
                return {'success': False, 'error': f'Dhan order {order_id} not found'}
            
            if target_order['status'] == 'CLOSED':
                return {'success': False, 'error': 'Order already closed'}
            
            # Determine opposite transaction type
            original_type = 'SELL'  # Assuming original was SELL
            close_type = 'BUY'  # Close with BUY
            
            # Place closing order
            close_response = self.dhan.place_order(
                security_id=self.get_security_id(target_order['symbol']),
                exchange_segment=self.dhan.FNO,
                transaction_type=self.dhan.BUY,
                quantity=target_order['quantity'],
                order_type=self.dhan.MARKET,
                product_type=self.dhan.INTRA,
                price=0
            )
            
            if close_response['status'] == 'success':
                close_order_id = close_response['data']['orderId']
                
                # Update original order status
                manager.update_order_status(order_id, 'CLOSED')
                
                # Save closing order
                manager.save_order({
                    'order_id': close_order_id,
                    'symbol': target_order['symbol'],
                    'strike': target_order['strike'],
                    'type': target_order['type'],
                    'quantity': target_order['quantity'],
                    'nifty_price': target_order['nifty_price'],
                    'status': 'CLOSED',
                    'broker': 'DHAN',
                    'parent_order_id': order_id
                })
                
                return {
                    'success': True,
                    'close_order_id': close_order_id,
                    'original_order_id': order_id,
                    'symbol': target_order['symbol']
                }
            else:
                return {'success': False, 'error': close_response.get('remarks', 'Close order failed')}
                
        except Exception as e:
            logging.error(f"Dhan close specific order error: {e}")
            return {'success': False, 'error': str(e)}