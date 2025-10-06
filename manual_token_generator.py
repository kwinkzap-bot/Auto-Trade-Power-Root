#!/usr/bin/env python3
"""
Manual token generator for Zerodha Kite
"""
import os
import webbrowser
from dotenv import load_dotenv
from kiteconnect import KiteConnect

# Load environment variables
load_dotenv()

def generate_token_manually():
    api_key = os.getenv("ZERODHA_API_KEY")
    api_secret = os.getenv("ZERODHA_API_SECRET")
    
    print("=== ZERODHA KITE TOKEN GENERATOR ===")
    print(f"API Key: {api_key}")
    
    if not api_key or not api_secret:
        print("ERROR: Missing API key or secret in .env file")
        return
    
    # Create KiteConnect instance
    kite = KiteConnect(api_key=api_key)
    
    # Generate login URL
    login_url = kite.login_url()
    print(f"\n1. Opening login URL in browser...")
    print(f"   URL: {login_url}")
    
    # Open browser
    webbrowser.open(login_url)
    
    print("\n2. Complete the login process in your browser")
    print("3. After login, you'll be redirected to a page that says 'This site can't be reached'")
    print("4. Copy the 'request_token' from the URL")
    print("   Example URL: http://127.0.0.1:8080/?request_token=ABC123&action=login&status=success")
    print("   Copy only the ABC123 part")
    
    # Get request token from user
    request_token = input("\nEnter the request_token: ").strip()
    
    if not request_token:
        print("ERROR: No request token provided")
        return
    
    try:
        # Generate session
        print(f"\nGenerating session with request_token: {request_token}")
        session = kite.generate_session(request_token, api_secret=api_secret)
        access_token = session["access_token"]
        
        print(f"\nSUCCESS! Generated access token: {access_token}")
        
        # Update .env file
        env_path = ".env"
        if os.path.exists(env_path):
            with open(env_path, 'r') as f:
                content = f.read()
            
            # Update token
            lines = content.split('\n')
            updated = False
            for i, line in enumerate(lines):
                if line.startswith("ZERODHA_ACCESS_TOKEN="):
                    lines[i] = f"ZERODHA_ACCESS_TOKEN={access_token}"
                    updated = True
                    break
            
            if not updated:
                lines.append(f"ZERODHA_ACCESS_TOKEN={access_token}")
            
            with open(env_path, 'w') as f:
                f.write('\n'.join(lines))
            
            print(f"Token updated in .env file!")
            
            # Test the token
            kite.set_access_token(access_token)
            profile = kite.profile()
            print(f"Token verified! User: {profile.get('user_name', 'Unknown')}")
            
        else:
            print("ERROR: .env file not found")
            
    except Exception as e:
        print(f"ERROR: {e}")
        print("Make sure you copied the correct request_token")

if __name__ == "__main__":
    generate_token_manually()