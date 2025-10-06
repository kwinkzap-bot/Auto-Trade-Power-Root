import webbrowser
import os
import sys
from config.kotak_neo_config import generate_kotak_neo_token
import webbrowser
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.kotak_neo_config import KOTAK_NEO_CONFIG

def generate_kotak_neo_token():
    """Generate Kotak Neo access token"""
    
    print("🚀 Kotak Neo - Access Token Generator")
    print("=" * 50)
    
    # Kotak Neo login URL
    login_url = "https://neoapi.kotaksecurities.com/"
    
    print(f"📱 Opening Kotak Neo login page...")
    webbrowser.open(login_url)
    
    print("\n✅ Steps:")
    print("1. Login with your Kotak Neo credentials")
    print("2. Go to API section")
    print("3. Generate/Copy your access token")
    
    try:
        access_token = input("\n🔑 Paste access_token here: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n❌ Input cancelled by user")
        return None
    
    if access_token:
        print(f"\n🎉 Access Token Received:")
        print(f"📝 {access_token}")
        
        update_kotak_neo_config(access_token)
        return access_token
    else:
        print("\n❌ No token provided")
        return None

def update_kotak_neo_config(new_token):
    """Update kotak_neo_config.py with new token"""
    try:
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'kotak_neo_config.py')
        
        with open(config_path, 'r') as f:
            content = f.read()
        
        import re
        # Use regex to replace ACCESS_TOKEN value regardless of formatting
        pattern = r'("ACCESS_TOKEN"\s*:\s*")[^"]*(",?)'
        replacement = f'\\1{new_token}\\2'
        content = re.sub(pattern, replacement, content)
        
        with open(config_path, 'w') as f:
            f.write(content)
        
        print(f"\n✅ kotak_neo_config.py updated!")
        
    except Exception as e:
        print(f"\n⚠️ Couldn't update config: {e}")

if __name__ == "__main__":
    generate_kotak_neo_token()
    input("\nPress Enter to exit...")