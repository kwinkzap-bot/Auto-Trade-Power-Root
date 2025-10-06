#!/usr/bin/env python3
"""
Comprehensive Kite API diagnostics
"""
import os
import requests
from dotenv import load_dotenv
from kiteconnect import KiteConnect

# Load environment variables
load_dotenv()

def diagnose_kite_api():
    api_key = os.getenv("ZERODHA_API_KEY")
    api_secret = os.getenv("ZERODHA_API_SECRET")
    access_token = os.getenv("ZERODHA_ACCESS_TOKEN")
    
    print("=== KITE API DIAGNOSTICS ===")
    print(f"API Key: {api_key}")
    print(f"API Secret: {api_secret[:10]}...{api_secret[-4:] if api_secret else 'None'}")
    print(f"Access Token: {access_token[:10]}...{access_token[-4:] if access_token else 'None'}")
    print()
    
    # Test 1: Basic API Key validation
    print("1. Testing API Key...")
    try:
        kite = KiteConnect(api_key=api_key)
        login_url = kite.login_url()
        print(f"   [OK] API Key is valid - Login URL generated")
    except Exception as e:
        print(f"   [ERROR] API Key invalid: {e}")
        return
    
    # Test 2: Test API Secret with dummy token
    print("\n2. Testing API Secret...")
    try:
        kite.generate_session("dummy_token", api_secret=api_secret)
    except Exception as e:
        if "Invalid api_key" in str(e):
            print(f"   [ERROR] API Key/Secret mismatch: {e}")
            return
        elif "request_token" in str(e) or "Token is invalid" in str(e):
            print(f"   [OK] API Secret is valid (expected token error)")
        else:
            print(f"   [?] Unexpected error: {e}")
    
    # Test 3: Test Access Token
    print("\n3. Testing Access Token...")
    if not access_token:
        print("   [ERROR] No access token found")
        return
    
    try:
        kite.set_access_token(access_token)
        profile = kite.profile()
        print(f"   [OK] Access token is valid!")
        print(f"   User: {profile.get('user_name', 'Unknown')}")
        print(f"   Email: {profile.get('email', 'Unknown')}")
        return True
    except Exception as e:
        print(f"   [ERROR] Access token invalid: {e}")
    
    # Test 4: Check if it's a rate limiting issue
    print("\n4. Testing rate limits...")
    try:
        # Make a simple request to check if it's rate limiting
        response = requests.get(f"https://api.kite.trade/user/profile", 
                              headers={"Authorization": f"token {api_key}:{access_token}"},
                              timeout=10)
        print(f"   HTTP Status: {response.status_code}")
        if response.status_code == 429:
            print("   [ERROR] Rate limited - wait and try again")
        elif response.status_code == 403:
            print("   [ERROR] Token/API key authentication failed")
        else:
            print(f"   Response: {response.text[:100]}...")
    except Exception as e:
        print(f"   [ERROR] Request failed: {e}")
    
    # Test 5: Suggestions
    print("\n=== SUGGESTIONS ===")
    print("1. Verify your Zerodha app has the following permissions:")
    print("   - Read user profile")
    print("   - Read funds and margins")
    print("   - Place and modify orders")
    print("2. Make sure you're using the correct API key and secret from the same app")
    print("3. Try generating a fresh token using the Zerodha Kite Connect developer console")
    print("4. Check if your Zerodha account is active and not suspended")
    
    return False

if __name__ == "__main__":
    diagnose_kite_api()