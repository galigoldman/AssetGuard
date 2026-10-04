import unittest
from unittest.mock import patch, MagicMock
from main import StockMonitor

class TestStockMonitor(unittest.TestCase):
    def setUp(self):
        self.monitor = StockMonitor(alpha_vantage_key="TEST_KEY", sendgrid_key="TEST_SG_KEY")

    @patch('yfinance.Ticker')
    def test_fetch_price_success(self, mock_ticker):
        # Mock successful yfinance response
        mock_instance = mock_ticker.return_value
        
        # Create a mock for the history DataFrame and its Close series
        mock_history = MagicMock()
        mock_close = MagicMock()
        
        # Configure the 'Close' column access
        mock_history.__getitem__.return_value = mock_close
        
        # Configure iloc to return specific prices for -1 (current) and -2 (previous)
        # Using a side_effect function to handle different indices
        def iloc_side_effect(arg):
            if arg == -1:
                return 100.00
            elif arg == -2:
                return 102.00
            return 0.0
            
        mock_close.iloc.__getitem__.side_effect = iloc_side_effect
        
        # Make sure len(history) >= 2
        mock_history.__len__.return_value = 5
        
        mock_instance.history.return_value = mock_history

        price, prev_close = self.monitor.fetch_price("IBM")
        self.assertEqual(price, 100.00)
        self.assertEqual(prev_close, 102.00)

    def test_analyze_movement_drop(self):
        # Drop from 100 to 97 (3% drop), Threshold 2% -> Should return DROP
        triggered, alert_type = self.monitor.analyze_movement(97, 100, 5.0, 2.0)
        self.assertTrue(triggered)
        self.assertEqual(alert_type, 'DROP')

    def test_analyze_movement_rise(self):
        # Rise from 100 to 106 (6% rise), Threshold 5% -> Should return RISE
        triggered, alert_type = self.monitor.analyze_movement(106, 100, 5.0, 2.0)
        self.assertTrue(triggered)
        self.assertEqual(alert_type, 'RISE')
        
    def test_analyze_movement_stable(self):
         # Rise 1%, Drop 1% -> Should return False
         triggered, _ = self.monitor.analyze_movement(101, 100, 5.0, 2.0)
         self.assertFalse(triggered)

    @patch('main.SendGridAPIClient')
    def test_send_alert(self, mock_sg_client):
        mock_sg_instance = mock_sg_client.return_value
        mock_response = MagicMock()
        mock_response.status_code = 202
        mock_sg_instance.send.return_value = mock_response
    
        # Mock app.app_context for database access in send_alert
        # We need to mock 'main.app' and 'main.db' imports
        with patch('main.app.app_context') as mock_app_context, \
             patch('main.db.session.add'), \
             patch('main.db.session.commit'):
             
             status_code = self.monitor.send_alert("TEST", 95.00, 100.00, "test@example.com", 'DROP', 1)
             self.assertEqual(status_code, 202)

if __name__ == '__main__':
    unittest.main()
