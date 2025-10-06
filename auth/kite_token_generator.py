from kiteconnect import KiteConnect
import webbrowser
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.kite_config import ZERODHA_CONFIG

def update_kite_config(new_token):
    """Update kite_config.py with new token"""
    try:
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'kite_config.py')
        
        with open(config_path, 'r') as f:
            content = f.read()
        
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if '"ACCESS_TOKEN":' in line:
                lines[i] = f'    "ACCESS_TOKEN": "{new_token}",'
                break
        
        with open(config_path, 'w') as f:
            f.write('\n'.join(lines))
        
        print(f"\n✅ kite_config.py updated!")
        
    except Exception as e:
        print(f"\n⚠️ Couldn't update config: {e}")

def generate_kite_token():
    """Generate Kite access token"""
    
    print("🚀 Zerodha Kite - Access Token Generator")
    print("=" * 50)
    
    kite = KiteConnect(api_key=ZERODHA_CONFIG["API_KEY"])
    login_url = kite.login_url()
    
    print(f"📱 Opening Zerodha login page...")
    webbrowser.open(login_url)
    
    print("\n✅ Steps:")
    print("1. Login with your Zerodha credentials")
    print("2. Copy the 'request_token' from the URL")
    
    request_token = input("\n🔑 Paste request_token here: ").strip()
    
    try:
        data = kite.generate_session(request_token, api_secret=ZERODHA_CONFIG["API_SECRET"])
        access_token = data["access_token"]
        
        print(f"\n🎉 SUCCESS! New Access Token:")
        print(f"📝 {access_token}")
        
        update_kite_config(access_token)
        return access_token
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return None

if __name__ == "__main__":
    generate_kite_token()
    input("\nPress Enter to exit...")