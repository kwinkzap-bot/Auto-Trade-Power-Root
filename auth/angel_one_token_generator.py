"""
Angel One Token Generator for NiftyAutoTrader.

This module handles Angel One SmartAPI token generation and authentication.
"""

import os
import sys
import time
from config.angel_one_config import generate_angel_one_token, ANGEL_ONE_CONFIG

def main():
    """Main function to generate Angel One token."""
    print("🚀 Angel One SmartAPI - Access Token Generator")
    print("=" * 60)

    try:
        print("🔑 Generating Angel One access token...")
        print(f"📊 Client ID: {ANGEL_ONE_CONFIG['CLIENT_ID']}")
        print("⏳ Please wait...\n")

        tokens = generate_angel_one_token()

        if tokens:
            print("✅ Token generation successful!")
            print(f"🔐 Access Token: {tokens['access_token'][:20]}...")
            print(f"🔐 Public Token: {tokens['public_token'][:20]}...")
            print(f"🔐 Refresh Token: {tokens['refresh_token'][:20]}...")
            print("\n💾 Tokens have been saved to angel_one_config.py")
            print("🔄 You can now use Angel One for trading!")
        else:
            print("❌ Token generation failed!")
            print("Please check your credentials and try again.")

    except Exception as e:
        print(f"❌ Error: {e}")
        print("Please ensure all environment variables are set correctly.")

    input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()
