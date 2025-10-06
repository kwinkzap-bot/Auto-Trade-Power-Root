import webbrowser
import os
import re
from dhanhq import dhanhq

def generate_dhan_token():
    """Generate Dhan access token"""
    try:
        # Dhan login URL
        login_url = "https://web.dhan.co/login"
        print(f"Opening Dhan login page: {login_url}")
        webbrowser.open(login_url)
        
        print("\n" + "="*50)
        print("DHAN TOKEN GENERATION STEPS:")
        print("="*50)
        print("1. Login to your Dhan account")
        print("2. Go to Settings > API Management")
        print("3. Generate new access token")
        print("4. Copy the access token")
        print("="*50)
        
        # Get access token from user
        access_token = input("\nPaste your Dhan access token here: ").strip()
        
        if not access_token:
            print("❌ No access token provided!")
            return False
        
        # Test the token
        client_id = "1105679706"  # From config
        dhan = dhanhq(client_id, access_token)
        
        # Test API call
        profile = dhan.get_fund_limits()
        if profile['status'] == 'success':
            print("✅ Token validated successfully!")
            
            # Update config file
            config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'dhan_config.py')
            
            with open(config_path, 'r') as f:
                content = f.read()
            
            # Replace access token
            pattern = r'"ACCESS_TOKEN":\s*"[^"]*"'
            replacement = f'"ACCESS_TOKEN": "{access_token}"'
            updated_content = re.sub(pattern, replacement, content)
            
            with open(config_path, 'w') as f:
                f.write(updated_content)
            
            print(f"✅ Access token updated in config file!")
            return True
        else:
            print("❌ Token validation failed!")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    generate_dhan_token()