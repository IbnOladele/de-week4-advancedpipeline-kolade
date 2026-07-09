"""Analysis over the enriched products / cart-details DataFrames.

Each function computes one facet of the analysis; `build_summary` combines
them into a single JSON-serialisable dict for the pipeline to save.
"""
from __future__ import annotations

import pandas as pd

DEFAULT_TOP_N = 5


def revenue_by_category(cart_details_df: pd.DataFrame) -> dict[str, float]:
    """Total revenue (sum of line_total) per product category."""
    if cart_details_df.empty:
        return {}
    return cart_details_df.groupby("category")["line_total"].sum().round(2).to_dict()


def average_rating_by_category(products_df: pd.DataFrame) -> dict[str, float]:
    """Mean product rating per category."""
    if products_df.empty:
        return {}
    return products_df.groupby("category")["rating_rate"].mean().round(2).to_dict()


def top_products(
    cart_details_df: pd.DataFrame,
    products_df: pd.DataFrame,
    n: int = DEFAULT_TOP_N,
) -> list[dict]:
    """Top `n` products by total revenue sold across all carts.

    Each result includes the product id, title, units sold, and revenue.
    """
    if cart_details_df.empty:
        return []

    sold = (
        cart_details_df.groupby("product_id")
        .agg(quantity_sold=("quantity", "sum"), revenue=("line_total", "sum"))
        .reset_index()
    )
    sold = sold.merge(products_df[["id", "title"]].rename(columns={"id": "product_id"}), on="product_id", how="left")
    sold = sold.sort_values("revenue", ascending=False).head(n)
    sold["revenue"] = sold["revenue"].round(2)

    return sold[["product_id", "title", "quantity_sold", "revenue"]].to_dict(orient="records")


def cart_value_stats(cart_details_df: pd.DataFrame) -> dict[str, float]:
    """Summary statistics (mean/median/min/max/std) of per-cart totals."""
    if cart_details_df.empty:
        return {}

    cart_totals = cart_details_df.drop_duplicates("cart_id")["cart_total"]
    return {
        "mean": round(cart_totals.mean(), 2),
        "median": round(cart_totals.median(), 2),
        "min": round(cart_totals.min(), 2),
        "max": round(cart_totals.max(), 2),
        "std": round(cart_totals.std(ddof=0), 2),
    }


def build_summary(products_df: pd.DataFrame, cart_details_df: pd.DataFrame, top_n: int = DEFAULT_TOP_N) -> dict:
    """Combine every analysis facet into a single summary dict."""
    return {
        "revenue_by_category": revenue_by_category(cart_details_df),
        "average_rating_by_category": average_rating_by_category(products_df),
        "top_products": top_products(cart_details_df, products_df, n=top_n),
        "cart_value_stats": cart_value_stats(cart_details_df),
    }
