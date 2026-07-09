"""Orchestrates the omnicart ETL pipeline: extract -> enrich -> analyze -> save.

Run directly as a script (`python -m pipeline.pipeline`) or import
`run_pipeline` to drive it programmatically (e.g. from tests, with a fake
client injected).
"""
from __future__ import annotations

import json
import logging

import pandas as pd

from pipeline.api_client import FakeStoreAPIError, FakeStoreClient
from pipeline.config import CART_DETAILS_CSV, OUTPUT_DIR, PRODUCTS_CSV, SUMMARY_JSON
from pipeline.data_analyzer import build_summary
from pipeline.data_enricher import build_cart_details, clean_products

logger = logging.getLogger(__name__)


def save_outputs(products_df: pd.DataFrame, cart_details_df: pd.DataFrame, summary: dict) -> None:
    """Write the enriched tables to CSV and the analysis summary to JSON."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    products_df.to_csv(PRODUCTS_CSV, index=False)
    cart_details_df.to_csv(CART_DETAILS_CSV, index=False)
    with open(SUMMARY_JSON, "w") as f:
        json.dump(summary, f, indent=2)

    logger.info(
        "Saved outputs: %s, %s, %s",
        PRODUCTS_CSV.name,
        CART_DETAILS_CSV.name,
        SUMMARY_JSON.name,
    )


def run_pipeline(client: FakeStoreClient | None = None) -> dict:
    """Run the full ETL pipeline and return the analysis summary dict.

    A `client` can be injected (e.g. a mocked one in tests) to avoid hitting
    the live API; otherwise a default `FakeStoreClient` is used.
    """
    client = client or FakeStoreClient()

    logger.info("Extracting data from Fake Store API")
    products = client.get_products()
    carts = client.get_carts()
    users = client.get_users()
    logger.info("Extracted %d products, %d carts, %d users", len(products), len(carts), len(users))

    logger.info("Enriching data")
    products_df = clean_products(products)
    cart_details_df = build_cart_details(carts, products_df, users)

    logger.info("Analyzing data")
    summary = build_summary(products_df, cart_details_df)

    logger.info("Saving outputs")
    save_outputs(products_df, cart_details_df, summary)

    logger.info("Pipeline complete")
    return summary


def main() -> None:
    """CLI entry point: configure logging and run the pipeline."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        run_pipeline()
    except FakeStoreAPIError:
        logger.exception("Pipeline failed")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
