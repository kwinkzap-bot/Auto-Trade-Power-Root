"""
Master token generator for all brokers
Run this to generate tokens for Kite, Dhan, and Kotak Neo
"""
from auth.kite_token_generator import generate_kite_token
from auth.dhan_token_generator import generate_dhan_token
from auth.kotak_neo_token_generator import generate_kotak_neo_token

def main():
    print("🚀 NIFTY AutoTrader - Master Token Generator")
    print("=" * 60)
    
    while True:
        print("\nSelect broker:")
        print("1. Zerodha Kite")
        print("2. Dhan")
        print("3. Kotak Neo")
        print("4. Generate All")
        print("5. Exit")
        
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == "1":
            try:
                generate_kite_token()
            except Exception as e:
                print(f"\n❌ Error generating Kite token: {e}")
        elif choice == "2":
            try:
                generate_dhan_token()
            except Exception as e:
                print(f"\n❌ Error generating Dhan token: {e}")
        elif choice == "3":
            try:
                generate_kotak_neo_token()
            except Exception as e:
                print(f"\n❌ Error generating Kotak Neo token: {e}")
        elif choice == "4":
            print("\n🔄 Generating tokens for all brokers...")
            try:
                generate_kite_token()
            except Exception as e:
                print(f"\n❌ Error generating Kite token: {e}")
            print("\n" + "="*50)
            try:
                generate_dhan_token()
            except Exception as e:
                print(f"\n❌ Error generating Dhan token: {e}")
            print("\n" + "="*50)
            try:
                generate_kotak_neo_token()
            except Exception as e:
                print(f"\n❌ Error generating Kotak Neo token: {e}")
        elif choice == "5":
            print("\n👋 Goodbye!")
            break
        else:
            print("\n❌ Invalid choice. Please try again.")
        
        print("\n" + "="*60)

if __name__ == "__main__":
    main()