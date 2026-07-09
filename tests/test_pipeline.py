"""Tests for the omnicart pipeline.

Everything here runs against mocked API responses or small in-memory sample
fixtures -- no live network calls are made.
"""
from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest
import requests

from pipeline import pipeline as pipeline_module
from pipeline.api_client import FakeStoreAPIError, FakeStoreClient
from pipeline.config import BASE_URL, PRODUCT_PATH, REQUEST_TIMEOUT
from pipeline.data_analyzer import (
    average_rating_by_category,
    build_summary,
    cart_value_stats,
    revenue_by_category,
    top_products,
)
from pipeline.data_enricher import build_cart_details, clean_products

# --- Sample fixtures --------------------------------------------------------


@pytest.fixture
def sample_products() -> list[dict]:
    return [
        {
            "id": 1,
            "title": "Backpack",
            "price": 109.95,
            "description": "A sturdy backpack",
            "category": "men's clothing",
            "image": "http://example.com/1.jpg",
            "rating": {"rate": 3.9, "count": 120},
        },
        {
            "id": 2,
            "title": "T-Shirt",
            "price": 22.3,
            "description": "A plain t-shirt",
            "category": "men's clothing",
            "image": "http://example.com/2.jpg",
            "rating": {"rate": 4.1, "count": 259},
        },
        {
            "id": 3,
            "title": "Gold Ring",
            "price": 695.0,
            "description": "A shiny ring",
            "category": "jewelery",
            "image": "http://example.com/3.jpg",
            "rating": {"rate": 4.6, "count": 400},
        },
    ]


@pytest.fixture
def sample_users() -> list[dict]:
    return [
        {
            "id": 1,
            "email": "john@example.com",
            "username": "johnd",
            "name": {"firstname": "John", "lastname": "Doe"},
            "address": {"city": "Kilcoole", "street": "New Road", "number": 7, "zipcode": "12926"},
        }
    ]


@pytest.fixture
def sample_carts() -> list[dict]:
    return [
        {
            "id": 1,
            "userId": 1,
            "date": "2020-03-02",
            "products": [{"productId": 1, "quantity": 2}, {"productId": 2, "quantity": 1}],
        },
        {
            "id": 2,
            "userId": 1,
            "date": "2020-01-02",
            "products": [{"productId": 3, "quantity": 1}],
        },
    ]


def _mock_response(json_data):
    response = MagicMock()
    response.json.return_value = json_data
    response.raise_for_status.return_value = None
    return response


# --- FakeStoreClient ---------------------------------------------------------


class TestFakeStoreClient:
    @pytest.fixture(autouse=True)
    def _no_sleep(self, monkeypatch):
        """Retry tests would otherwise sleep for real between attempts."""
        monkeypatch.setattr("pipeline.api_client.time.sleep", lambda _: None)

    def test_get_products_returns_parsed_json(self, sample_products):
        session = MagicMock()
        session.get.return_value = _mock_response(sample_products)
        client = FakeStoreClient(session=session)

        result = client.get_products()

        assert result == sample_products
        session.get.assert_called_once_with(f"{BASE_URL}/products", timeout=REQUEST_TIMEOUT)

    def test_get_carts_and_users(self, sample_carts, sample_users):
        session = MagicMock()
        session.get.side_effect = [_mock_response(sample_carts), _mock_response(sample_users)]
        client = FakeStoreClient(session=session)

        assert client.get_carts() == sample_carts
        assert client.get_users() == sample_users
        assert session.get.call_count == 2

    def test_get_product_uses_product_path(self, sample_products):
        session = MagicMock()
        session.get.return_value = _mock_response(sample_products[0])
        client = FakeStoreClient(session=session)

        result = client.get_product(1)

        assert result == sample_products[0]
        session.get.assert_called_once_with(
            f"{BASE_URL}{PRODUCT_PATH.format(product_id=1)}", timeout=REQUEST_TIMEOUT
        )

    def test_retries_then_succeeds(self, sample_products):
        session = MagicMock()
        session.get.side_effect = [requests.ConnectionError("boom"), _mock_response(sample_products)]
        client = FakeStoreClient(session=session, max_retries=3, backoff=0.01)

        result = client.get_products()

        assert result == sample_products
        assert session.get.call_count == 2

    def test_raises_fakestore_error_after_max_retries(self):
        session = MagicMock()
        session.get.side_effect = requests.ConnectionError("boom")
        client = FakeStoreClient(session=session, max_retries=3, backoff=0.01)

        with pytest.raises(FakeStoreAPIError):
            client.get_products()

        assert session.get.call_count == 3

    def test_raises_fakestore_error_on_http_error_status(self):
        response = MagicMock()
        response.raise_for_status.side_effect = requests.HTTPError("500 Server Error")
        session = MagicMock()
        session.get.return_value = response
        client = FakeStoreClient(session=session, max_retries=2, backoff=0.01)

        with pytest.raises(FakeStoreAPIError):
            client.get_products()

        assert session.get.call_count == 2


# --- data_enricher -----------------------------------------------------------


class TestDataEnricher:
    def test_clean_products_flattens_rating_and_adds_price_tier(self, sample_products):
        df = clean_products(sample_products)

        assert list(df["rating_rate"]) == [3.9, 4.1, 4.6]
        assert list(df["rating_count"]) == [120, 259, 400]
        assert list(df["price_tier"]) == ["premium", "budget", "premium"]

    def test_clean_products_empty_returns_empty_frame_with_columns(self):
        df = clean_products([])

        assert df.empty
        assert "price_tier" in df.columns

    def test_build_cart_details_computes_line_and_cart_totals(self, sample_carts, sample_products, sample_users):
        products_df = clean_products(sample_products)
        details = build_cart_details(sample_carts, products_df, sample_users)

        assert len(details) == 3  # 2 line items in cart 1, 1 in cart 2

        cart_1_rows = details[details["cart_id"] == 1]
        assert set(cart_1_rows["line_total"]) == {219.9, 22.3}
        assert cart_1_rows["cart_total"].iloc[0] == pytest.approx(242.2)

        cart_2_rows = details[details["cart_id"] == 2]
        assert cart_2_rows["cart_total"].iloc[0] == pytest.approx(695.0)

    def test_build_cart_details_joins_user_location(self, sample_carts, sample_products, sample_users):
        products_df = clean_products(sample_products)
        details = build_cart_details(sample_carts, products_df, sample_users)

        assert (details["user_city"] == "Kilcoole").all()
        assert (details["user_street"] == "New Road").all()

    def test_build_cart_details_empty_returns_empty_frame_with_columns(self, sample_products, sample_users):
        products_df = clean_products(sample_products)
        details = build_cart_details([], products_df, sample_users)

        assert details.empty
        assert "cart_total" in details.columns


# --- data_analyzer -------------------------------------------------------------


class TestDataAnalyzer:
    @pytest.fixture
    def products_df(self, sample_products):
        return clean_products(sample_products)

    @pytest.fixture
    def cart_details_df(self, sample_carts, products_df, sample_users):
        return build_cart_details(sample_carts, products_df, sample_users)

    def test_revenue_by_category(self, cart_details_df):
        result = revenue_by_category(cart_details_df)

        assert result == {"men's clothing": pytest.approx(242.2), "jewelery": pytest.approx(695.0)}

    def test_average_rating_by_category(self, products_df):
        result = average_rating_by_category(products_df)

        assert result["men's clothing"] == pytest.approx(4.0)
        assert result["jewelery"] == pytest.approx(4.6)

    def test_top_products_ranked_by_revenue(self, cart_details_df, products_df):
        result = top_products(cart_details_df, products_df, n=2)

        assert len(result) == 2
        assert result[0]["title"] == "Gold Ring"
        assert result[0]["revenue"] == pytest.approx(695.0)
        assert result[1]["title"] == "Backpack"

    def test_cart_value_stats(self, cart_details_df):
        result = cart_value_stats(cart_details_df)

        assert result["min"] == pytest.approx(242.2)
        assert result["max"] == pytest.approx(695.0)
        assert result["mean"] == pytest.approx((242.2 + 695.0) / 2)

    def test_build_summary_combines_all_facets(self, products_df, cart_details_df):
        summary = build_summary(products_df, cart_details_df)

        assert set(summary.keys()) == {
            "revenue_by_category",
            "average_rating_by_category",
            "top_products",
            "cart_value_stats",
        }
        # Every value must be JSON-serialisable, since it's written straight to summary.json.
        json.dumps(summary)

    def test_analyzer_functions_handle_empty_input(self):
        empty_products = clean_products([])
        empty_carts = build_cart_details([], empty_products, [])

        assert revenue_by_category(empty_carts) == {}
        assert average_rating_by_category(empty_products) == {}
        assert top_products(empty_carts, empty_products) == []
        assert cart_value_stats(empty_carts) == {}


# --- pipeline.py ---------------------------------------------------------------


class FakeClient:
    """A stand-in for FakeStoreClient that returns canned data with no network I/O."""

    def __init__(self, products, carts, users):
        self._products = products
        self._carts = carts
        self._users = users

    def get_products(self):
        return self._products

    def get_carts(self):
        return self._carts

    def get_users(self):
        return self._users


class TestRunPipeline:
    @pytest.fixture(autouse=True)
    def _redirect_outputs_to_tmp(self, monkeypatch, tmp_path):
        """Point the pipeline's output paths at a tmp dir instead of the real output/."""
        monkeypatch.setattr(pipeline_module, "OUTPUT_DIR", tmp_path)
        monkeypatch.setattr(pipeline_module, "PRODUCTS_CSV", tmp_path / "products.csv")
        monkeypatch.setattr(pipeline_module, "CART_DETAILS_CSV", tmp_path / "cart_details.csv")
        monkeypatch.setattr(pipeline_module, "SUMMARY_JSON", tmp_path / "summary.json")
        self.tmp_path = tmp_path

    def test_run_pipeline_writes_expected_files(self, sample_products, sample_carts, sample_users):
        client = FakeClient(sample_products, sample_carts, sample_users)

        summary = pipeline_module.run_pipeline(client=client)

        assert (self.tmp_path / "products.csv").exists()
        assert (self.tmp_path / "cart_details.csv").exists()
        assert (self.tmp_path / "summary.json").exists()

        saved_summary = json.loads((self.tmp_path / "summary.json").read_text())
        assert saved_summary == summary
        assert summary["cart_value_stats"]["max"] == pytest.approx(695.0)

    def test_run_pipeline_uses_default_client_when_none_given(self, monkeypatch, sample_products, sample_carts, sample_users):
        fake_client = FakeClient(sample_products, sample_carts, sample_users)
        monkeypatch.setattr(pipeline_module, "FakeStoreClient", lambda: fake_client)

        summary = pipeline_module.run_pipeline()

        assert "revenue_by_category" in summary


class TestMain:
    def test_main_runs_pipeline_successfully(self, monkeypatch):
        monkeypatch.setattr(pipeline_module, "run_pipeline", MagicMock(return_value={}))

        pipeline_module.main()  # should not raise

    def test_main_exits_nonzero_on_api_error(self, monkeypatch):
        monkeypatch.setattr(
            pipeline_module,
            "run_pipeline",
            MagicMock(side_effect=FakeStoreAPIError("unreachable")),
        )

        with pytest.raises(SystemExit) as exc_info:
            pipeline_module.main()

        assert exc_info.value.code == 1
