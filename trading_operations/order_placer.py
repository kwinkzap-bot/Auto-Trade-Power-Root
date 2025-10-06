import logging
import pandas as pd
import os
from datetime import datetime
from kiteconnect import KiteConnect
import time
from kiteconnect.exceptions import NetworkException, TokenException
import requests
from dotenv import load_dotenv
from config.kite_config import TRADING_CONFIG, get_current_expiry
from config.app_config import get_current_symbol_config
from modules.exceptions import APIError, OrderExecutionError, CredentialError

# Load environment variables
load_dotenv()

class OrderPlacer:
    def __init__(self):
        pass
    
    def _get_kite_instance(self):
        # Force reload environment variables
        load_dotenv(override=True)
        
        # Get fresh credentials from environment
        api_key = os.getenv("ZERODHA_API_KEY")
        access_token = os.getenv("ZERODHA_ACCESS_TOKEN")
        
        print(f"DEBUG: API Key: {api_key}")
        print(f"DEBUG: Access Token: {access_token[:10]}...{access_token[-4:] if access_token else 'None'}")
        
        if not api_key or not access_token:
            raise CredentialError("Missing API key or access token in environment")
            
        kite = KiteConnect(api_key=api_key, timeout=10)
        kite.set_access_token(access_token)
        
        # Test the connection
        try:
            profile = kite.profile()
            print(f"DEBUG: Token valid, user: {profile.get('user_name', 'Unknown')}")
        except Exception as e:
            print(f"DEBUG: Token validation failed: {e}")
            raise CredentialError(f"Invalid token: {e}")
            
        return kite
    
    def place_custom_order(self, strike, option_type='PE', transaction_type='BUY', quantity=None):
        max_retries = 3
        retry_delay = 2  # seconds

        for attempt in range(max_retries):
            try:
                # Construct symbol
                trading_symbol = get_current_symbol_config().trading
                kite = self._get_kite_instance()
                symbol = self.get_option_symbol(kite, trading_symbol, strike, option_type)
                if not symbol:
                    expiry_date = get_current_expiry(trading_symbol)
                    symbol = f"{trading_symbol}{expiry_date}{int(strike)}{option_type}"
                
                print(f"DEBUG: Strike = {strike}, Type = {option_type}, Transaction = {transaction_type}")
                print(f"DEBUG: Symbol = {symbol}")
                
                # Place real order (kite already created above)
                order_quantity = quantity or TRADING_CONFIG["QUANTITY"]
                
                order_id = kite.place_order(
                    variety=kite.VARIETY_REGULAR,
                    order_type=kite.ORDER_TYPE_MARKET,
                    product=TRADING_CONFIG["PRODUCT"],
                    exchange=TRADING_CONFIG["EXCHANGE"],
                    tradingsymbol=symbol,
                    transaction_type=transaction_type,
                    quantity=order_quantity,
                    tag='ATM_Trade'
                )
                
                logging.info(f"Order placed on attempt {attempt + 1}: {symbol}, ID: {order_id}")
                return {'success': True, 'order_id': order_id, 'symbol': symbol}
                
            except (requests.exceptions.ReadTimeout, NetworkException) as e:
                logging.warning(f"Order placement timeout on attempt {attempt + 1}/{max_retries}: {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                else:
                    logging.error("Order placement failed after all retries due to timeout.")
                    raise APIError(f"Broker API timeout after {max_retries} attempts: {e}")
            except TokenException as e:
                logging.error(f"Authentication error during order placement: {e}")
                # Re-raise as a CredentialError for the service layer to handle
                raise CredentialError(f"Authentication failed: {e}")
            except Exception as e:
                logging.error(f"Order placement error on attempt {attempt + 1}: {e}")
                # Re-raise immediately for non-timeout errors
                raise OrderExecutionError(f"Failed to place order: {e}")
    
    def place_atm_order(self, option_type='PE', transaction_type='BUY', quantity=None):
        # Calculate ATM strike (simplified)
        atm_strike = 24800  # You can make this dynamic if needed
        return self.place_custom_order(atm_strike, option_type, transaction_type, quantity)
    
    def get_option_symbol(self, kite_client, index_name, strike_price, option_type, expiry_date=None):
        """Fetches the specific option trading symbol for the given strike and expiry."""
        
        # 1. Get the full instrument dump for the F&O segment (NFO)
        # This is a large file; running it once and storing it is faster.
        instrument_dump = kite_client.instruments('NFO')
        instrument_df = pd.DataFrame(instrument_dump)

        # 2. Filter for Nifty options
        nifty_options = instrument_df[
            (instrument_df['name'] == index_name.upper()) &
            (instrument_df['instrument_type'] == option_type.upper()) &
            (instrument_df['strike'] == strike_price)
        ].copy()

        if nifty_options.empty:
            print(f"Error: No option contracts found for {index_name} at strike {strike_price}{option_type}.")
            return None

        # 3. Find the nearest expiry if not specified
        if not expiry_date:
            nifty_options['expiry'] = pd.to_datetime(nifty_options['expiry'])
            
            # Filter for expiries on or after today
            today = datetime.now().date()
            valid_expiries = nifty_options[nifty_options['expiry'].dt.date >= today]
            
            if valid_expiries.empty:
                print("Error: No valid upcoming expiries found.")
                return None

            # Sort by expiry date to get the nearest one (typically weekly)
            nearest_expiry_symbol = valid_expiries.sort_values(by='expiry').iloc[0]['tradingsymbol']
        else:
            # Filter by specific expiry date (if provided)
            target_expiry = pd.to_datetime(expiry_date).strftime('%Y-%m-%d')
            specific_expiry_option = nifty_options[nifty_options['expiry'] == target_expiry]
            
            if specific_expiry_option.empty:
                print(f"Error: No contract found for specified expiry {expiry_date}.")
                return None
            
            nearest_expiry_symbol = specific_expiry_option.iloc[0]['tradingsymbol']

        return nearest_expiry_symbol