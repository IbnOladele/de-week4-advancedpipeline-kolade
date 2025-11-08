from __future__ import annotations
import requests
import logging
from typing import Dict, Any


logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

class APIClient:
    """
    A class that handles API communication

    Attributes:
    base_url (str): The base URL for all API requests.
    """

    # base_url = ConfigManager.get_url
    def __init__(self, base_url: str) -> None:
        self.base_url: str = base_url
        logger.debug("APIClient initialized with base_url=%s", self.base_url)

    def get_all_products(self)->Dict:
        """
        A function that gets all products from the API

        Returns:
            Dict[str, Any]: Parsed JSON response from the API.

        Raises:
            requests.exceptions.RequestException: For any network-related errors.
            RuntimeError: For specific HTTP error codes (e.g., 404, 500)
        """
        endpoint = f'{self.base_url}/products'
        logger.info("Requesting all products from endpoint: %s", endpoint)

        try:
            response = requests.get(endpoint)
            logger.debug("Received response with status code: %s", response.status_code)
            if response.status_code == 200:
                data: Dict[str, Any] = response.json()
                logger.debug("Products retrieved successfully: %d items")
                return data

            elif response.status_code == 400:
                logger.error("Bad Request: The server could not understand the request.")
                raise RuntimeError("Bad Request (400)")

            elif response.status_code == 401:
                logger.error("Unauthorized: Authentication failed or missing credentials.")
                raise RuntimeError("Unauthorized (401)")

            elif response.status_code == 403:
                logger.error("Forbidden: You do not have permission to access this resource.")
                raise RuntimeError("Forbidden (403)")

            elif response.status_code == 404:
                logger.error("Not Found: The requested resource could not be found.")
                raise RuntimeError("Not Found (404)")

            elif response.status_code >= 500:
                logger.error("Server Error: The server encountered an error (%s).", response.status_code)
                raise RuntimeError(f"Server Error ({response.status_code})")

            else:
                logger.warning("Unexpected status code received: %s", response.status_code)
                raise RuntimeError(f"Unexpected status code: {response.status_code}")

        except requests.exceptions.RequestException as e:
            logger.exception("Failed to fetch products due to network error: %s", e)
            raise


    def get_all_users(self)->Dict:
        """
        A function that gets all users from the API

        Returns:
            Dict[str, Any]: Parsed JSON response from the API.

        Raises:
            requests.exceptions.RequestException: For any network-related errors.
            RuntimeError: For specific HTTP error codes (e.g., 404, 500).
        """
        endpoint = f'{self.base_url}/users'
        logger.info("Requesting all users from endpoint: %s", endpoint)

        try:
            response = requests.get(endpoint)
            logger.debug("Received response with status code: %s", response.status_code)
            if response.status_code == 200:
                data: Dict[str, Any] = response.json()
                logger.debug("Users retrieved successfully: %d items")
                return data

            elif response.status_code == 400:
                logger.error("Bad Request: The server could not understand the request.")
                raise RuntimeError("Bad Request (400)")

            elif response.status_code == 401:
                logger.error("Unauthorized: Authentication failed or missing credentials.")
                raise RuntimeError("Unauthorized (401)")

            elif response.status_code == 403:
                logger.error("Forbidden: You do not have permission to access this resource.")
                raise RuntimeError("Forbidden (403)")

            elif response.status_code == 404:
                logger.error("Not Found: The requested resource could not be found.")
                raise RuntimeError("Not Found (404)")

            elif response.status_code >= 500:
                logger.error("Server Error: The server encountered an error (%s).", response.status_code)
                raise RuntimeError(f"Server Error ({response.status_code})")

            else:
                logger.warning("Unexpected status code received: %s", response.status_code)
                raise RuntimeError(f"Unexpected status code: {response.status_code}")

        except requests.exceptions.RequestException as e:
            logger.exception("Failed to fetch users due to network error: %s", e)
            raise
