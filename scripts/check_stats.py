import os
import sys
from datetime import datetime, date

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, db, AlertHistory

def check_usage():
    with app.app_context():
        # 1. Check Emails Sent (from AlertHistory)
        # Note: This assumes 1 Alert = 1 Email (which is true in our logic)
        total_alerts = AlertHistory.query.count()
        
        today = date.today()
        # Filter for today (SQLite datetime string matching might need care, but let's try python side filter for simplicity if small db)
        # Or just use the timestamp column if it's a datetime object
        today_alerts = AlertHistory.query.filter(db.func.date(AlertHistory.timestamp) == today).count()
        
        print("\n=== USAGE REPORT ===")
        print(f"Total Emails Sent (Lifetime): {total_alerts}")
        print(f"Emails Sent Today ({today}): {today_alerts}")
        
        # 2. Limits Information
        print("\n=== LIMITS ===")
        print("SendGrid (Free Tier):")
        print("  - Limit: 100 emails / day")
        print(f"  - Remaining Today: {max(0, 100 - today_alerts)}")
        
        print("\nAlpha Vantage (Free Key):")
        print("  - Limit: 25 requests / day")
        print("  - Note: Each stock check uses 1 request.")
        print("  - Note: If you have > 5 stocks active, you will hit this limit in just 5 checks!")

if __name__ == "__main__":
    check_usage()
