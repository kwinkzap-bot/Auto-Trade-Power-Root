#!/usr/bin/env python3
"""
Quick token test script
"""
import os
from dotenv import load_dotenv
from kiteconnect import KiteConnect

# Load environment variables
load_dotenv()

def test_token():
    api_key = os.getenv("ZERODHA_API_KEY")
    access_token = os.getenv("ZERODHA_ACCESS_TOKEN")
    
    print(f"API Key: {api_key}")
    print(f"Access Token: {access_token}")
    
    if not api_key or not access_token:
        print("ERROR: Missing credentials in .env file")
        return
    
    try:
        kite = KiteConnect(api_key=api_key)
        kite.set_access_token(access_token)
        
        # Test with profile
        profile = kite.profile()
        print(f"SUCCESS: Token is valid")
        print(f"User: {profile.get('user_name')}")
        print(f"Email: {profile.get('email')}")
        
    except Exception as e:
        print(f"ERROR: Token test failed - {e}")
        print("Please generate a new token using the dashboard")

if __name__ == "__main__":
    test_token()