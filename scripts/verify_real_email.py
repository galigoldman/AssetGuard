import os
import sys

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from main import StockMonitor
from dotenv import load_dotenv

# Load env vars
load_dotenv()

def test_real_email():
    print("--- Testing Real Email Delivery ---")
    
    api_key = os.getenv('SENDGRID_API_KEY')
    if not api_key:
        print("ERROR: SENDGRID_API_KEY is not set in .env")
        return

    from_email = os.getenv('FROM_EMAIL')
    if not from_email:
        print("ERROR: FROM_EMAIL is not set in .env")
        return

    print(f"Using API Key: {api_key[:4]}...{api_key[-4:]}")
    print(f"From Email: {from_email}")

    monitor = StockMonitor()
    
    # Target User
    to_email = "galigold2002@gmail.com"
    dummy_user_id = 1
    
    print(f"\nAttempting to send REAL email to: {to_email}")
    
    try:
        # Signature: send_alert(self, symbol, price, previous_close, to_email, alert_type, user_id)
        status = monitor.send_alert(
            symbol="TEST-TOKEN", 
            price=123.45, 
            previous_close=100.00, 
            to_email=to_email, 
            alert_type="RISE", 
            user_id=dummy_user_id
        )
        print(f"\nSendGrid Response Code: {status}")
        if status in [200, 202]:
            print("SUCCESS! Email accepted by SendGrid.")
        else:
            print("FAILED. Check SendGrid dashboard.")
            
    except Exception as e:
        print(f"EXCEPTION: {e}")

if __name__ == "__main__":
    test_real_email()
