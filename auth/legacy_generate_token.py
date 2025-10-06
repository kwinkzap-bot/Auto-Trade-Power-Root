from kiteconnect import KiteConnect
import webbrowser
import os

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.kite_config import ZERODHA_CONFIG

API_KEY = ZERODHA_CONFIG["API_KEY"]
API_SECRET = ZERODHA_CONFIG["API_SECRET"]

def generate_access_token():
    """Easy one-click access token generator"""
    
    print("🚀 NIFTY AutoTrader - Access Token Generator")
    print("=" * 50)
    
    # Create KiteConnect instance
    kite = KiteConnect(api_key=API_KEY)
    
    # Generate login URL
    login_url = kite.login_url()
    print("📱 Opening Zerodha login page...")
    
    # Auto-open browser
    webbrowser.open(login_url)
    
    print("\n✅ Steps:")
    print("1. Login with your Zerodha credentials")
    print("2. After login, you'll see 'This site can't be reached' - IGNORE THIS!")
    print("3. Copy the 'request_token' from the URL")
    print("\n📋 URL will look like:")
    print("http://localhost:8080/callback?request_token=XXXXXX&action=login")
    print("👆 Copy only the XXXXXX part")
    
    # Get request token from user
    request_token = input("\n🔑 Paste request_token here: ").strip()
    
    try:
        # Generate access token
        data = kite.generate_session(request_token, api_secret=API_SECRET)
        access_token = data["access_token"]
        
        print("\n🎉 SUCCESS! New Access Token Generated:")
        print(f"📝 {access_token[:10]}...{access_token[-4:]}")
        print("💾 Full token saved to config file")
        
        # Auto-update config.py
        update_local_config_file(access_token)
        
        return access_token
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("💡 Make sure you copied the correct request_token")
        return None

def update_local_config_file(new_token):
    """Automatically update config.py with new token"""
    try:
        # Read current config
        with open('config.py', 'r') as f:
            content = f.read()
        
        # Replace old token with new token
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if '"ACCESS_TOKEN":' in line:
                lines[i] = f'    "ACCESS_TOKEN": "{new_token}"'
                break
        
        # Write updated config
        with open('config.py', 'w') as f:
            f.write('\n'.join(lines))
        
        print("\n✅ config.py updated automatically!")
        print("🚀 You can now run: python nifty_supertrend_trader.py")
        
    except Exception as e:
        print(f"\n⚠️  Couldn't auto-update config.py: {e}")
        print("📝 Please manually update ACCESS_TOKEN in config.py")

if __name__ == "__main__":
    generate_access_token()
    input("\nPress Enter to exit...")