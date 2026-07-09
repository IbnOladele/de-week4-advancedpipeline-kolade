"""Cleaning and enrichment of raw Fake Store API data with pandas.

Turns the raw JSON payloads from :class:`pipeline.api_client.FakeStoreClient`
into two tidy DataFrames:

  * a cleaned products table (flat rating columns, a price tier), and
  * a cart-details table (one row per cart line item, with line/cart totals
    and the owning user's location joined in).
"""
from __future__ import annotations

import pandas as pd

# Price tier boundaries (inclusive upper bound), in USD.
PRICE_TIER_BUDGET_MAX = 25
PRICE_TIER_MID_MAX = 100


def clean_products(products: list[dict]) -> pd.DataFrame:
    """Flatten raw product records and add a `price_tier` column.

    The API nests rating under `rating: {rate, count}`; this flattens it to
    `rating_rate` / `rating_count` columns and buckets `price` into
    'budget' (<= $25), 'mid' (<= $100), or 'premium' (> $100).
    """
    if not products:
        return pd.DataFrame(
            columns=["id", "title", "price", "description", "category", "image", "rating_rate", "rating_count", "price_tier"]
        )

    df = pd.json_normalize(products)
    df = df.rename(columns={"rating.rate": "rating_rate", "rating.count": "rating_count"})

    df["price_tier"] = pd.cut(
        df["price"],
        bins=[-float("inf"), PRICE_TIER_BUDGET_MAX, PRICE_TIER_MID_MAX, float("inf")],
        labels=["budget", "mid", "premium"],
    ).astype(str)

    return df


def build_cart_details(carts: list[dict], products_df: pd.DataFrame, users: list[dict]) -> pd.DataFrame:
    """Explode carts into line items and enrich with product and user data.

    Each cart has a `products` list of `{productId, quantity}`. This explodes
    that into one row per line item, joins in the product's price/category to
    compute `line_total` (price * quantity) and each cart's `cart_total`, and
    joins in the owning user's city/street from `users`.
    """
    if not carts:
        return pd.DataFrame(
            columns=[
                "cart_id", "user_id", "date", "product_id", "quantity",
                "price", "category", "line_total", "cart_total",
                "user_city", "user_street",
            ]
        )

    line_items = pd.json_normalize(
        carts,
        record_path="products",
        meta=["id", "userId", "date"],
    ).rename(columns={"id": "cart_id", "userId": "user_id", "productId": "product_id"})

    line_items = line_items.merge(
        products_df[["id", "price", "category"]].rename(columns={"id": "product_id"}),
        on="product_id",
        how="left",
    )
    line_items["line_total"] = line_items["price"] * line_items["quantity"]

    cart_totals = line_items.groupby("cart_id")["line_total"].sum().rename("cart_total")
    line_items = line_items.merge(cart_totals, on="cart_id", how="left")

    users_df = pd.json_normalize(users).rename(columns={"id": "user_id"})
    users_df["user_city"] = users_df["address.city"]
    users_df["user_street"] = users_df["address.street"]

    line_items = line_items.merge(
        users_df[["user_id", "user_city", "user_street"]],
        on="user_id",
        how="left",
    )

    return line_items[
        [
            "cart_id", "user_id", "date", "product_id", "quantity",
            "price", "category", "line_total", "cart_total",
            "user_city", "user_street",
        ]
    ]
