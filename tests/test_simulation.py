import unittest
from unittest.mock import patch, MagicMock
from app import app, db, User, StockPreference, AlertHistory
from main import run_checks, StockMonitor

class TestSimulation(unittest.TestCase):
    def setUp(self):
        # Ensure we are using the real DB (not in memory) if we want to test existing users
        # But simulation usually implies testing the LOGIC with MOCK data effectively.
        # User asked: "check that our API works for each user".
        # So we should iterate over REAL users in the DB and simulate checks for them.
        self.app_context = app.app_context()
        self.app_context.push()

    def tearDown(self):
        self.app_context.pop()

    @patch('main.StockMonitor.send_alert')
    @patch('main.StockMonitor.fetch_price')
    def test_force_crash_simulation(self, mock_fetch, mock_alert):
        """Simulates a massive market crash to trigger ALL drop alerts."""
        print("\n--- STARTING MARKET CRASH SIMULATION ---")
        
        # Mock price to always return a massive drop
        # Current: 50, Previous: 100 -> 50% Drop
        mock_fetch.return_value = (50.0, 100.0)
        
        # Mock alert sending to just print/return success
        mock_alert.return_value = 202

        # Run the actual main loop logic
        run_checks()
        
        # Verify results
        users_count = User.query.count()
        prefs_count = StockPreference.query.filter_by(is_active=True).count()
        print(f"Simulated checking {users_count} users and {prefs_count} active stocks.")
        
        # In a real crash, every active stock preference should trigger a call to send_alert
        # with 'DROP' type.
        self.assertEqual(mock_alert.call_count, prefs_count, 
                         f"Expected {prefs_count} alerts (one for each active stock), but got {mock_alert.call_count}")

    @patch('main.StockMonitor.send_alert')
    @patch('main.StockMonitor.fetch_price')
    def test_force_boom_simulation(self, mock_fetch, mock_alert):
        """Simulates a massive market boom to trigger ALL rise alerts."""
        print("\n--- STARTING MARKET BOOM SIMULATION ---")
        
        # Mock price to always return a massive rise
        # Current: 150, Previous: 100 -> 50% Rise
        mock_fetch.return_value = (150.0, 100.0)
        mock_alert.return_value = 202

        run_checks()
        
        prefs_count = StockPreference.query.filter_by(is_active=True).count()
        self.assertEqual(mock_alert.call_count, prefs_count,
                        f"Expected {prefs_count} alerts (one for each active stock), but got {mock_alert.call_count}")

if __name__ == '__main__':
    unittest.main()
