import os
import requests
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from dotenv import load_dotenv
import ssl
import certifi

# Fix for MacOS SSL Certificate issues with urllib (used by SendGrid)
# Requests works because it uses its own CA bundle, but SendGrid uses standard lib
try:
    def create_custom_ssl_context():
        return ssl.create_default_context(cafile=certifi.where())
    ssl._create_default_https_context = create_custom_ssl_context
except AttributeError:
    pass

load_dotenv()

from app import app, db, User, StockPreference, AlertHistory
import time

class StockMonitor:
    def __init__(self, alpha_vantage_key=None, sendgrid_key=None):
        self.alpha_vantage_key = alpha_vantage_key or os.getenv('ALPHA_VANTAGE_API_KEY')
        self.sendgrid_key = sendgrid_key or os.getenv('SENDGRID_API_KEY')
        self.from_email = os.getenv('FROM_EMAIL')

    def fetch_price(self, symbol):
        """Fetches the latest close price and previous close price using yfinance."""
        try:
            import yfinance as yf
            
            # Fetch 5 days of history to ensure we get at least 2 trading days
            ticker = yf.Ticker(symbol)
            history = ticker.history(period="5d")
            
            if len(history) < 2:
                print(f"Not enough data for symbol: {symbol}")
                return None, None

            # Get the exact last close (Current Price)
            current_price = history['Close'].iloc[-1]
            
            # Get the previous trading day's close
            previous_close = history['Close'].iloc[-2]
            
            return float(current_price), float(previous_close)
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}")
            return None, None

    def analyze_movement(self, current_price, previous_close, rise_threshold, drop_threshold):
        """
        Returns (triggered, alert_type)
        triggered: Boolean
        alert_type: 'RISE', 'DROP', or None
        """
        if previous_close == 0:
            return False, None
            
        change_percent = ((current_price - previous_close) / previous_close) * 100
        
        if change_percent <= -1 * drop_threshold:
            return True, 'DROP'
        elif change_percent >= rise_threshold:
            return True, 'RISE'
            
        return False, None

    def send_alert(self, symbol, price, prev_price, to_email, alert_type, user_id):
        """Sends an email alert and logs to history."""
        if not self.sendgrid_key:
            print("SendGrid API Key not found.")
            return

        change_pct = ((price - prev_price) / prev_price) * 100
        direction = "UP" if change_pct > 0 else "DOWN"
        color = "green" if change_pct > 0 else "red"
        
        subject = f'AssetGuard Alert: {symbol} {direction} ({change_pct:.2f}%)'
        content = f"""
        <div style="font-family: sans-serif; padding: 20px; border: 1px solid #eee; border-radius: 8px;">
            <h2 style="color: {color};">{symbol} Alert: {alert_type}</h2>
            <p style="font-size: 16px;">
                The stock has moved significantly.
            </p>
            <ul style="font-size: 16px;">
                <li><strong>Current Price:</strong> ${price}</li>
                <li><strong>Previous Close:</strong> ${prev_price}</li>
                <li><strong>Change:</strong> <span style="color: {color};">{change_pct:.2f}%</span></li>
            </ul>
        </div>
        """

        message = Mail(
            from_email=self.from_email,
            to_emails=to_email,
            subject=subject,
            html_content=content
        )
        
        try:
            sg = SendGridAPIClient(self.sendgrid_key)
            response = sg.send(message)
            print(f"Email sent to {to_email} ({alert_type})! Status Code: {response.status_code}")
            
            # Log to History
            with app.app_context(): # Ensure we are in context if called from script
                history = AlertHistory(
                    user_id=user_id,
                    symbol=symbol,
                    price=price,
                    change_percent=change_pct,
                    alert_type=alert_type
                )
                db.session.add(history)
                db.session.commit()
                print("Alert logged to database.")

            return response.status_code
        except Exception as e:
            print(f"Error sending email to {to_email}: {e}")
            pass

    def send_verification_email(self, to_email, user_id, verification_url):
        """Sends a verification email with a real-time stock fact."""
        if not self.sendgrid_key:
            print("SendGrid API Key not found.")
            return 500

        # Fetch Real-Time Fact (AAPL)
        try:
            import yfinance as yf
            ticker = yf.Ticker("AAPL")
            current_price = ticker.history(period="1d")['Close'].iloc[-1]
            fact_text = f"Fun Fact: Apple (AAPL) is currently trading at ${current_price:.2f}"
            price_color = "green"
        except Exception as e:
            print(f"Error fetching verification fact: {e}")
            fact_text = "Fun Fact: could not fetch real-time price."
            price_color = "gray"

        subject = 'Verify your AssetGuard Account'
        content = f"""
        <div style="font-family: sans-serif; padding: 20px; border: 1px solid #eee; border-radius: 8px;">
            <h2 style="color: #2c3e50;">Welcome to AssetGuard!</h2>
            <p style="font-size: 16px;">
                You are verifying your account for the first time. 
                This confirms that your <strong>Email Alerts</strong> and our <strong>Real-Time Stock Data</strong> connection are both working.
            </p>
            
            <div style="background-color: #f8f9fa; padding: 15px; border-left: 4px solid {price_color}; margin: 20px 0;">
                <strong>📊 Real-Time Check:</strong><br>
                {fact_text}
            </div>

            <p style="text-align: center; margin-top: 30px;">
                <a href="{verification_url}" style="background-color: #007bff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; font-weight: bold;">Verify Account Now</a>
            </p>
            
            <p style="font-size: 12px; color: #999; margin-top: 30px;">
                After this verification, you will only receive alerts when your specific stock thresholds are crossed.
            </p>
        </div>
        """

        message = Mail(
            from_email=self.from_email,
            to_emails=to_email,
            subject=subject,
            html_content=content
        )
        
        try:
            sg = SendGridAPIClient(self.sendgrid_key)
            response = sg.send(message)
            print(f"Verification email sent to {to_email}")
            return response.status_code
        except Exception as e:
            print(f"Error sending verification email: {e}")
            return 500

def run_checks():
    monitor = StockMonitor()
    with app.app_context():
        users = User.query.all()
        print(f"Checking stocks for {len(users)} users...")
        
        for user in users:
            prefs = [p for p in user.stock_preferences if p.is_active]
            if not prefs:
                continue
                
            print(f"User {user.email} watching: {[p.symbol for p in prefs]}")
            
            for pref in prefs:
                price, prev = monitor.fetch_price(pref.symbol)
                
                if price is None:
                    continue
                    
                triggered, alert_type = monitor.analyze_movement(price, prev, pref.rise_threshold, pref.drop_threshold)
                
                if triggered:
                    print(f"    {alert_type} DETECTED! Sending alert...")
                    monitor.send_alert(pref.symbol, price, prev, user.email, alert_type, user.id)
                else:
                    print(f"    {pref.symbol}: Stable ({((price-prev)/prev)*100:.2f}%)")
                    
                time.sleep(12) 

if __name__ == "__main__":
    run_checks()
