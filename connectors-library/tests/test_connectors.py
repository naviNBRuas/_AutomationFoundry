import json
import logging
import unittest
import urllib.error
import urllib.request
from io import StringIO
from unittest.mock import MagicMock, patch
import sys

# Add src to path if not installed
sys.path.append("src")

from connectors_library.connectors import ConnectorError, HttpPostConnector, StdoutConnector


class TestStdoutConnector(unittest.TestCase):
    def test_prints_json(self):
        connector = StdoutConnector()
        payload = {"key": "value"}
        
        with patch('sys.stdout', new=StringIO()) as fake_out:
            connector.send(payload)
            self.assertEqual(fake_out.getvalue().strip(), json.dumps(payload))

    def test_serialization_error(self):
        connector = StdoutConnector()
        payload = {"key": {1, 2, 3}}  # Set not serializable
        
        with self.assertRaises(ConnectorError) as cm:
            connector.send(payload)
        self.assertIn("Serialization failed", str(cm.exception))


class TestHttpPostConnector(unittest.TestCase):
    @patch("urllib.request.urlopen")
    def test_success(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response
        
        connector = HttpPostConnector("http://test.com")
        payload = {"foo": "bar"}
        
        connector.send(payload)
        
        self.assertEqual(mock_urlopen.call_count, 1)
        args, kwargs = mock_urlopen.call_args
        req = args[0]
        
        self.assertEqual(req.full_url, "http://test.com")
        self.assertEqual(req.data, json.dumps(payload).encode("utf-8"))
        self.assertEqual(req.headers["Content-type"], "application/json")

    @patch("urllib.request.urlopen")
    def test_custom_headers_timeout(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.status = 201
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response
        
        connector = HttpPostConnector(
            "http://test.com", 
            headers={"Authorization": "Bearer token"}, 
            timeout=5.0
        )
        
        connector.send({"a": 1})
        
        self.assertEqual(mock_urlopen.call_args[1]["timeout"], 5.0)
        
        req = mock_urlopen.call_args[0][0]
        self.assertEqual(req.headers["Authorization"], "Bearer token")
        self.assertEqual(req.headers["Content-type"], "application/json")

    @patch("urllib.request.urlopen")
    def test_network_error(self, mock_urlopen):
        mock_urlopen.side_effect = urllib.error.URLError("Connection refused")
        
        connector = HttpPostConnector("http://test.com")
        
        with self.assertRaises(ConnectorError) as cm:
            connector.send({"a": 1})
        self.assertIn("Failed to send to http://test.com", str(cm.exception))

    @patch("urllib.request.urlopen")
    def test_http_error(self, mock_urlopen):
        error = urllib.error.HTTPError(
            "http://test.com", 500, "Internal Server Error", {}, None
        )
        mock_urlopen.side_effect = error
        
        connector = HttpPostConnector("http://test.com")
        
        with self.assertRaises(ConnectorError):
            connector.send({"a": 1})

if __name__ == '__main__':
    unittest.main()