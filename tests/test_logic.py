import unittest
from unittest.mock import patch, MagicMock
from main import StockMonitor

class TestStockMonitor(unittest.TestCase):

    def setUp(self):
        self.monitor = StockMonitor(alpha_vantage_key="test_key", sendgrid_key="test_key")

    @patch('main.requests.get')
    def test_fetch_price_success(self, mock_get):
        # Mock API response
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "Global Quote": {
                "05. price": "100.00",
                "08. previous close": "105.00"
            }
        }
        mock_get.return_value = mock_response

        current, previous = self.monitor.fetch_price("TEST")
        self.assertEqual(current, 100.00)
        self.assertEqual(previous, 105.00)

    def test_analyze_risk_true(self):
        # Drop from 100 to 97 (3% drop) -> Should return True
        self.assertTrue(self.monitor.analyze_risk(97, 100))

    def test_analyze_risk_false(self):
        # Drop from 100 to 99 (1% drop) -> Should return False
        self.assertFalse(self.monitor.analyze_risk(99, 100))
        
        # Rise from 100 to 101 -> Should return False
        self.assertFalse(self.monitor.analyze_risk(101, 100))

    @patch('main.SendGridAPIClient')
    def test_send_alert(self, mock_sg_client):
        mock_sg_instance = list(mock_sg_client.side_effect)[0] if mock_sg_client.side_effect else mock_sg_client.return_value
        # Or more simply, since we just instantiate it:
        mock_sg_instance = mock_sg_client.return_value
        
        mock_response = MagicMock()
        mock_response.status_code = 202
        mock_sg_instance.send.return_value = mock_response

        status_code = self.monitor.send_alert("TEST", 95.00)
        self.assertEqual(status_code, 202)
        mock_sg_instance.send.assert_called_once()

if __name__ == '__main__':
    unittest.main()
