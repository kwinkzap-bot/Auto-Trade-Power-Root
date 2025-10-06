"""
Dynamic Token Manager for NiftyAutoTrader.

This module provides automatic token management including:
- Token validation and expiry checking
- Automatic token refresh
- Dynamic .env file updates
- Multi-broker token handling
"""

import os
import time
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import threading

from kiteconnect import KiteConnect
from modules.exceptions import CredentialError, APIError
from config.kite_config import ZERODHA_CONFIG
from config.dhan_config import DHAN_CONFIG
from config.kotak_neo_config import KOTAK_NEO_CONFIG
from config.angel_one_config import ANGEL_ONE_CONFIG

class TokenManager:
    """
    Dynamic token manager for automatic token refresh and validation.

    Handles token lifecycle management across all supported brokers.
    """

    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.token_cache = {}  # Cache for token validation results
        self.refresh_lock = threading.Lock()
        self.env_file_path = os.path.join(os.path.dirname(__file__), '..', '.env')

        # Token expiry times (in seconds)
        self.token_expiry_times = {
            'KITE': 24 * 60 * 60,  # 24 hours
            'DHAN': 24 * 60 * 60,  # 24 hours
            'KOTAK_NEO': 24 * 60 * 60,  # 24 hours
            'ANGEL_ONE': 24 * 60 * 60,  # 24 hours
        }

    def get_valid_token(self, broker: str) -> Optional[str]:
        """
        Get a valid access token for the broker, refreshing if necessary.

        Args:
            broker: Broker name (KITE, DHAN, KOTAK_NEO, ANGEL_ONE)

        Returns:
            Valid access token or None if unavailable
        """
        broker = broker.upper()

        try:
            # Check if token is cached and still valid
            if self._is_token_cached_and_valid(broker):
                return self.token_cache[broker]['token']

            # Check if token in .env is valid
            env_token = self._get_token_from_env(broker)
            if env_token and self._validate_token(broker, env_token):
                self._cache_token(broker, env_token)
                return env_token

            # Try to refresh token automatically
            refreshed_token = self._refresh_token_automatically(broker)
            if refreshed_token:
                self._update_env_with_token(broker, refreshed_token)
                self._cache_token(broker, refreshed_token)
                return refreshed_token

            self.logger.warning(f"No valid token available for {broker}")
            return None

        except Exception as e:
            self.logger.error(f"Error getting valid token for {broker}: {e}")
            return None

    def _is_token_cached_and_valid(self, broker: str) -> bool:
        """Check if token is cached and still valid."""
        if broker not in self.token_cache:
            return False

        cache_entry = self.token_cache[broker]
        expiry_time = cache_entry['dateTime'] + self.token_expiry_times.get(broker, 3600)

        return time.time() < expiry_time

    def _get_token_from_env(self, broker: str) -> Optional[str]:
        """Get token from .env file."""
        try:
            env_key = f"{broker.upper()}_ACCESS_TOKEN"

            if os.path.exists(self.env_file_path):
                with open(self.env_file_path, 'r') as f:
                    for line in f:
                        if line.startswith(f"{env_key}="):
                            return line.split('=', 1)[1].strip()

            return None

        except Exception as e:
            self.logger.error(f"Error reading token from .env for {broker}: {e}")
            return None

    def _validate_token(self, broker: str, token: str) -> bool:
        """
        Validate token with broker API.

        Args:
            broker: Broker name
            token: Access token to validate

        Returns:
            True if token is valid, False otherwise
        """
        try:
            if broker == 'KITE':
                kite = KiteConnect(api_key=ZERODHA_CONFIG["API_KEY"])
                kite.set_access_token(token)
                # Try to get profile to validate token
                profile = kite.profile()
                return profile is not None

            elif broker == 'DHAN':
                from dhanhq import dhanhq
                dhan = dhanhq(DHAN_CONFIG["CLIENT_ID"], token)
                profile = dhan.get_fund_limits()
                return profile.get('status') == 'success'

            elif broker == 'ANGEL_ONE':
                from SmartApi import SmartConnect
                smart_api = SmartConnect(api_key=ANGEL_ONE_CONFIG["API_KEY"])
                smart_api.setAccessToken(token)
                smart_api.setPublicToken(ANGEL_ONE_CONFIG.get("PUBLIC_TOKEN", ""))
                profile = smart_api.getProfile(ANGEL_ONE_CONFIG["REFRESH_TOKEN"])
                return profile.get('status', False)

            elif broker == 'KOTAK_NEO':
                # Kotak Neo token validation would go here
                # For now, assume valid if token exists
                return bool(token)

            return False

        except Exception as e:
            self.logger.warning(f"Token validation failed for {broker}: {e}")
            return False

    def _refresh_token_automatically(self, broker: str) -> Optional[str]:
        """
        Attempt to refresh token automatically.

        Args:
            broker: Broker name

        Returns:
            New access token or None if refresh failed
        """
        try:
            with self.refresh_lock:
                if broker == 'KITE':
                    # Kite's V3 API does not use refresh tokens in the same way.
                    # The daily login is required. The best automation here is a robust
                    # notification to the user to re-authenticate.
                    self.logger.warning("Kite token has expired or is invalid. Manual re-login is required.")
                    # self.alerting_service.send_alert("Kite token expired. Please log in again.")
                    return None

                elif broker == 'DHAN':
                    # Dhan tokens typically need manual refresh
                    self.logger.warning("Dhan token has expired. Manual re-login is required.")
                    # self.alerting_service.send_alert("Dhan token expired. Please log in again.")
                    return None

                elif broker == 'ANGEL_ONE':
                    # Angel One supports refresh tokens
                    refresh_token = ANGEL_ONE_CONFIG.get("REFRESH_TOKEN")
                    if not refresh_token:
                        self.logger.error("Angel One refresh token not found in config.")
                        return None

                    from SmartApi import SmartConnect
                    smart_api = SmartConnect(api_key=ANGEL_ONE_CONFIG["API_KEY"])
                    self.logger.info("Attempting to refresh Angel One token...")
                    
                    # This is the actual refresh logic
                    token_data = smart_api.generateToken(refresh_token)
                    if token_data.get('status') and token_data.get('data'):
                        new_access_token = token_data['data']['jwtToken']
                        self.logger.info("Successfully refreshed Angel One access token.")
                        return new_access_token
                    else:
                        self.logger.error(f"Angel One token refresh failed: {token_data.get('message')}")
                        return None

                elif broker == 'KOTAK_NEO':
                    # Kotak Neo token refresh logic
                    self.logger.info("Kotak Neo token refresh requires manual intervention")
                    return None

                return None

        except Exception as e:
            self.logger.error(f"Token refresh failed for {broker}: {e}")
            return None

    def _update_env_with_token(self, broker: str, token: str) -> bool:
        """
        Update .env file with new token.

        Args:
            broker: Broker name
            token: New access token

        Returns:
            True if updated successfully
        """
        try:
            env_key = f"{broker.upper()}_ACCESS_TOKEN"

            # Read existing .env file
            env_content = ""
            if os.path.exists(self.env_file_path):
                with open(self.env_file_path, 'r') as f:
                    env_content = f.read()

            # Update or add the token
            lines = env_content.split('\n')
            updated = False
            for i, line in enumerate(lines):
                if line.startswith(f"{env_key}="):
                    lines[i] = f"{env_key}={token}"
                    updated = True
                    break

            if not updated:
                lines.append(f"{env_key}={token}")

            # Write back to .env file
            with open(self.env_file_path, 'w') as f:
                f.write('\n'.join(lines))

            self.logger.info(f"Updated {env_key} in .env file dynamically")
            return True

        except Exception as e:
            self.logger.error(f"Failed to update .env file with token: {e}")
            return False

    def _cache_token(self, broker: str, token: str) -> None:
        """Cache token with dateTime."""
        self.token_cache[broker] = {
            'token': token,
            'dateTime': time.time()
        }

    def invalidate_token(self, broker: str) -> None:
        """
        Invalidate cached token for a broker.

        Args:
            broker: Broker name
        """
        if broker in self.token_cache:
            del self.token_cache[broker]
            self.logger.info(f"Invalidated cached token for {broker}")

    def get_token_status(self, broker: str) -> Dict[str, Any]:
        """
        Get token status information.

        Args:
            broker: Broker name

        Returns:
            Dictionary with token status information
        """
        broker = broker.upper()
        env_token = self._get_token_from_env(broker)

        return {
            'broker': broker,
            'has_env_token': bool(env_token),
            'is_cached': broker in self.token_cache,
            'cache_age': time.time() - self.token_cache.get(broker, {}).get('dateTime', 0) if broker in self.token_cache else 0,
            'expiry_time': self.token_expiry_times.get(broker, 3600),
            'is_valid': self._validate_token(broker, env_token) if env_token else False
        }

    def force_token_refresh(self, broker: str, new_token: str) -> bool:
        """
        Force update token in cache and .env file.

        Args:
            broker: Broker name
            new_token: New access token

        Returns:
            True if updated successfully
        """
        try:
            broker = broker.upper()

            # Validate the new token
            if not self._validate_token(broker, new_token):
                self.logger.error(f"Invalid token provided for {broker}")
                return False

            # Update .env file
            if self._update_env_with_token(broker, new_token):
                # Update cache
                self._cache_token(broker, new_token)
                self.logger.info(f"Successfully refreshed token for {broker}")
                return True
            else:
                self.logger.error(f"Failed to update .env file for {broker}")
                return False

        except Exception as e:
            self.logger.error(f"Error forcing token refresh for {broker}: {e}")
            return False
