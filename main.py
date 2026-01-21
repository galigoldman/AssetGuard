import os
import requests
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from dotenv import load_dotenv

load_dotenv()

class StockMonitor:
    def __init__(self, alpha_vantage_key=None, sendgrid_key=None):
        self.alpha_vantage_key = alpha_vantage_key or os.getenv('ALPHA_VANTAGE_API_KEY')
        self.sendgrid_key = sendgrid_key or os.getenv('SENDGRID_API_KEY')
        self.from_email = os.getenv('FROM_EMAIL')
        self.to_email = os.getenv('TO_EMAIL')

    def fetch_price(self, symbol):
        """Fetches the latest close price and previous close price for a symbol."""
        url = f'https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={self.alpha_vantage_key}'
        response = requests.get(url)
        data = response.json()
        
        # Check for error or empty response
        if 'Global Quote' not in data or not data['Global Quote']:
            raise ValueError(f"Could not fetch data for symbol: {symbol}")

        quote = data['Global Quote']
        current_price = float(quote['05. price'])
        previous_close = float(quote['08. previous close'])
        
        return current_price, previous_close

    def analyze_risk(self, current_price, previous_close):
        """Returns True if the stock has dropped by more than 2%."""
        if previous_close == 0:
            return False
            
        change_percent = (previous_close - current_price) / previous_close
        return change_percent > 0.02

    def send_alert(self, symbol, price):
        """Sends an email alert via SendGrid."""
        if not self.sendgrid_key:
            print("SendGrid API Key not found.")
            return

        message = Mail(
            from_email=self.from_email,
            to_emails=self.to_email,
            subject=f'AssetGuard Alert: {symbol} Drop',
            html_content=f'<strong>Warning!</strong> {symbol} has dropped significantly. Current price: {price}'
        )
        
        try:
            sg = SendGridAPIClient(self.sendgrid_key)
            response = sg.send(message)
            print(f"Email sent! Status Code: {response.status_code}")
            return response.status_code
        except Exception as e:
            print(f"Error sending email: {e}")
            raise e

if __name__ == "__main__":
    # Example usage (commented out to prevent execution on import)
    # monitor = StockMonitor()
    # try:
    #     price, prev = monitor.fetch_price('IBM')
    #     if monitor.analyze_risk(price, prev):
    #         monitor.send_alert('IBM', price)
    # except Exception as e:
    #     print(e)
    pass
