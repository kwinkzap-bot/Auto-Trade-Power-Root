#!/usr/bin/env python3
"""
Test Zerodha API credentials
"""
import os
from dotenv import load_dotenv
from kiteconnect import KiteConnect

# Load environment variables
load_dotenv()

def test_credentials():
    api_key = os.getenv("ZERODHA_API_KEY")
    api_secret = os.getenv("ZERODHA_API_SECRET")
    
    print(f"API Key: {api_key}")
    print(f"API Secret: {api_secret[:10]}...{api_secret[-4:] if api_secret else 'None'}")
    
    if not api_key or not api_secret:
        print("ERROR: Missing API key or secret in .env file")
        return
    
    try:
        # Test 1: Create KiteConnect instance
        kite = KiteConnect(api_key=api_key)
        print("[OK] KiteConnect instance created successfully")
        
        # Test 2: Generate login URL
        login_url = kite.login_url()
        print(f"[OK] Login URL generated: {login_url[:50]}...")
        
        # Test 3: Try to generate a session with a dummy token (this will fail but shows if API key is valid)
        try:
            kite.generate_session("dummy_token", api_secret=api_secret)
        except Exception as e:
            if "Invalid api_key" in str(e):
                print("[ERROR] API Key is invalid")
                return False
            elif "Invalid request_token" in str(e) or "request_token" in str(e):
                print("[OK] API Key and Secret are valid (request_token error expected)")
                return True
            else:
                print(f"[?] Unexpected error: {e}")
                return False
                
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    test_credentials()