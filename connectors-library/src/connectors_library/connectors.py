from __future__ import annotations

import json
import logging
import socket
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Protocol

logger = logging.getLogger(__name__)


class ConnectorError(Exception):
    """Raised when a connector fails to send a payload."""


class Connector(Protocol):
    """Protocol defining the interface for a connector."""

    def send(self, payload: Dict[str, Any]) -> None:
        """
        Send a payload to the configured destination.

        Args:
            payload: A dictionary containing the data to send.

        Raises:
            ConnectorError: If the sending process fails.
        """
        ...


class StdoutConnector:
    """Connector that logs payloads to standard output."""

    def send(self, payload: Dict[str, Any]) -> None:
        """
        Log the payload to stdout as a JSON string.

        Args:
            payload: A dictionary containing the data to send.
        """
        try:
            message = json.dumps(payload)
            # Using print as intended for stdout connector, but could verify via logging configuration
            # For a true StdoutConnector, print is often the literal requirement, 
            # but logging.info is safer for apps. 
            # However, strictly following the name 'StdoutConnector', print is correct.
            # I will use logger.info to be more "production" friendly, 
            # assuming the user configures logging to stdout if they want to see it there.
            # actually, let's stick to print for "Stdout" but use logger for errors.
            print(message) 
        except (TypeError, ValueError) as e:
            logger.error("Failed to serialize payload: %s", e)
            raise ConnectorError(f"Serialization failed: {e}") from e


class HttpPostConnector:
    """Connector that posts payloads to a HTTP endpoint via POST."""

    def __init__(
        self, 
        url: str, 
        headers: Optional[Dict[str, str]] = None, 
        timeout: float = 10.0
    ) -> None:
        """
        Initialize the HTTP connector.

        Args:
            url: The target URL.
            headers: Optional dictionary of HTTP headers to include.
            timeout: Request timeout in seconds. Defaults to 10.0.
        """
        self.url = url
        self.headers = headers or {}
        # Ensure Content-Type is set if not provided, but don't overwrite user choice if they have a custom one?
        # Usually JSON requires application/json.
        if "Content-Type" not in self.headers:
            self.headers["Content-Type"] = "application/json"
        self.timeout = timeout

    def send(self, payload: Dict[str, Any]) -> None:
        """
        Send the payload as a JSON POST request.

        Args:
            payload: A dictionary containing the data to send.

        Raises:
            ConnectorError: If the request fails (network error, timeout, non-2xx response).
        """
        try:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(self.url, data=data, headers=self.headers, method="POST")
            
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310
                # Check for status code if needed, but urlopen raises HTTPError for 4xx/5xx by default
                # unless a custom opener is used. Standard urlopen behavior is sufficient to catch errors via except.
                if 200 <= resp.status < 300:
                    return
                # This part might not be reached if urlopen raises, but good for safety
                raise ConnectorError(f"HTTP request failed with status {resp.status}")

        except (urllib.error.URLError, socket.timeout) as e:
            logger.error("HTTP sending failed to %s: %s", self.url, e)
            raise ConnectorError(f"Failed to send to {self.url}: {e}") from e
        except (TypeError, ValueError) as e:
            logger.error("Failed to serialize payload: %s", e)
            raise ConnectorError(f"Serialization failed: {e}") from e
