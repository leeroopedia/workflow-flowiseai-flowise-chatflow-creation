"""
Base HTTP client for Flowise API communication.

Provides a configured requests session with authentication,
base URL handling, and error management.
"""

import logging
from typing import Any, Dict, Optional

import requests

logger = logging.getLogger(__name__)


class FlowiseClient:
    """HTTP client for the Flowise REST API.

    Args:
        base_url: Flowise server URL (e.g., "http://localhost:3000").
        api_key: Optional API key for authenticated access.
        username: Optional username for basic auth.
        password: Optional password for basic auth.
        timeout: Request timeout in seconds.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:3000",
        api_key: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        timeout: int = 30,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_base = f"{self.base_url}/api/v1"
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
        })

        if api_key:
            self.session.headers["Authorization"] = f"Bearer {api_key}"
        if username and password:
            self.session.auth = (username, password)

    def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """Send a GET request.

        Args:
            path: API path relative to /api/v1.
            params: Optional query parameters.

        Returns:
            Parsed JSON response data.

        Raises:
            requests.HTTPError: If the server returns an error status.
        """
        url = f"{self.api_base}{path}"
        logger.debug("GET %s params=%s", url, params)
        response = self.session.get(url, params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def post(self, path: str, json: Optional[Dict[str, Any]] = None) -> Any:
        """Send a POST request.

        Args:
            path: API path relative to /api/v1.
            json: Request body as a dictionary.

        Returns:
            Parsed JSON response data.

        Raises:
            requests.HTTPError: If the server returns an error status.
        """
        url = f"{self.api_base}{path}"
        logger.debug("POST %s", url)
        response = self.session.post(url, json=json, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def put(self, path: str, json: Optional[Dict[str, Any]] = None) -> Any:
        """Send a PUT request.

        Args:
            path: API path relative to /api/v1.
            json: Request body as a dictionary.

        Returns:
            Parsed JSON response data.

        Raises:
            requests.HTTPError: If the server returns an error status.
        """
        url = f"{self.api_base}{path}"
        logger.debug("PUT %s", url)
        response = self.session.put(url, json=json, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def delete(self, path: str) -> Any:
        """Send a DELETE request.

        Args:
            path: API path relative to /api/v1.

        Returns:
            Parsed JSON response data.

        Raises:
            requests.HTTPError: If the server returns an error status.
        """
        url = f"{self.api_base}{path}"
        logger.debug("DELETE %s", url)
        response = self.session.delete(url, timeout=self.timeout)
        response.raise_for_status()
        return response.json()
