"""Central configuration for the omnicart pipeline.

All tunables and paths live here so the rest of the codebase never hardcodes
a URL, timeout, or file location.
"""
from __future__ import annotations

from pathlib import Path

# --- API connection -------------------------------------------------------
BASE_URL = "https://fakestoreapi.com"
REQUEST_TIMEOUT = 15          # seconds
MAX_RETRIES = 3
RETRY_BACKOFF = 1.5           # seconds; grows each attempt

# --- API endpoint paths ----------------------------------------------------
PRODUCTS_PATH = "/products"
CARTS_PATH = "/carts"
USERS_PATH = "/users"
PRODUCT_PATH = "/products/{product_id}"

# --- Output locations --------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output"

PRODUCTS_CSV = OUTPUT_DIR / "products.csv"
CART_DETAILS_CSV = OUTPUT_DIR / "cart_details.csv"
SUMMARY_JSON = OUTPUT_DIR / "summary.json"
