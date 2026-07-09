"""HTTP client for the Fake Store API (https://fakestoreapi.com).

Wraps the raw REST endpoints in a small, testable class that:
  * retries transient failures with a simple backoff,
  * enforces a request timeout,
  * raises a clear exception instead of returning bad data.
"""
from __future__ import annotations

import logging
import time
from typing import Any

import requests

from pipeline.config import (
    BASE_URL,
    CARTS_PATH,
    MAX_RETRIES,
    PRODUCT_PATH,
    PRODUCTS_PATH,
    REQUEST_TIMEOUT,
    RETRY_BACKOFF,
    USERS_PATH,
)

logger = logging.getLogger(__name__)


class FakeStoreAPIError(RuntimeError):
    """Raised when the Fake Store API can't be reached or returns an error status."""


class FakeStoreClient:
    """A thin, retrying client for the Fake Store API."""

    def __init__(
        self,
        base_url: str = BASE_URL,
        timeout: int = REQUEST_TIMEOUT,
        max_retries: int = MAX_RETRIES,
        backoff: float = RETRY_BACKOFF,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff = backoff
        # Reuse one session (connection pooling) unless the caller injects one (tests do).
        self.session = session or requests.Session()

    def _get(self, path: str) -> Any:
        """GET {base_url}{path} with retries. Returns parsed JSON or raises."""
        url = f"{self.base_url}{path}"
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug("GET %s (attempt %d/%d)", url, attempt, self.max_retries)
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()
                return response.json()
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                logger.warning("Request to %s failed on attempt %d: %s", url, attempt, exc)
                if attempt < self.max_retries:
                    time.sleep(self.backoff * attempt)

        raise FakeStoreAPIError(
            f"Failed to GET {url} after {self.max_retries} attempts: {last_error}"
        ) from last_error

    # --- public endpoints -------------------------------------------------
    def get_products(self) -> list[dict]:
        """Return all products."""
        return self._get(PRODUCTS_PATH)

    def get_carts(self) -> list[dict]:
        """Return all carts."""
        return self._get(CARTS_PATH)

    def get_users(self) -> list[dict]:
        """Return all users."""
        return self._get(USERS_PATH)

    def get_product(self, product_id: int) -> dict:
        """Return a single product by id."""
        return self._get(PRODUCT_PATH.format(product_id=product_id))
