from __future__ import annotations
import pandas as pd
import logging
from typing import Any, Tuple

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

class DataEnricher:
    """
    A class to enrich the data from the API.
    """
    def __init__(self, product_data: Any, user_data: Any) -> None:
        """
        Initializes the DataEnricher with product and user data.

        Args:
            product_data: JSON-like product payload (list of dicts or similar).
            user_data: JSON-like user payload (list of dicts or similar).
        """
        self.product_data = product_data
        self.user_data = user_data

        #DataFrame placeholders
        self.df1 = pd.DataFrame()
        self.df2 = pd.DataFrame()
        self.product_cols: pd.DataFrame | None = None
        self.user_cols: pd.DataFrame | None = None

        logger.debug(
            "DataEnricher initialized with product_data type=%s, user_data type=%s",
            type(product_data), type(user_data)
        )

      #DataFrame containing user data
    def convert_dataframe(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Converts raw product and user data into pandas DataFrames.

        Returns:
            Tuple containing:
                - df1: DataFrame of products.
                - df2: DataFrame of users.
        """
        logger.debug("Converting raw input data to DataFrames.")
        self.df1 = pd.DataFrame(self.product_data)         #New variable
        self.df2 = pd.DataFrame(self.user_data)

        logger.info(
            "Conversion complete: product_df=%s, user_df=%s",
            self.df1.shape, self.df2.shape
        )

        return self.df1, self.df2

    def product_columns(self)->pd.DataFrame:
        """
        Processes and normalizes product columns.

        - Extracts 'id', 'price', 'category', and 'rating' fields.
        - Expands nested 'rating' dicts into individual columns.
        - Renames unpacked keys: 'rate' -> 'rating', 'count' -> 'quantity'.
        - Drops the original nested 'rating' column.

        Returns:
            DataFrame containing processed product columns.
        """
        logger.debug("Extracting and normalizing product columns.")

        select_col1 = self.df1[['id', 'price', 'category', 'rating']].copy()

        select_col1["rating"] = select_col1["rating"].apply(
            lambda x: x if isinstance(x, dict) else {}
        )       # Ensure all entries are dicts (handle None or NaN safely)

        rating_df = pd.json_normalize(select_col1["rating"])  # Use pandas.json_normalize to unpack the dicts

        rating_df = rating_df.rename(
            columns={"rate": "rating", "count": "quantity"})  # Rename columns to match your desired output

        product_cols = pd.concat([select_col1, rating_df], axis=1)  # Add them back to the main DataFrame

        product_cols.drop(columns=["rating"], inplace=True)  # Drop the old 'rating' column if you don’t need it anymore
        self.product_cols = product_cols
        logger.info("Product columns processed: shape=%s", product_cols.shape)
        return product_cols


    def user_columns(self)->pd.DataFrame:
        """
        Processes and normalizes user columns.

        - Extracts 'id', 'username', and 'name' fields.
        - Expands nested 'name' dicts into 'firstname' and 'lastname'.
        - Drops the original nested 'name' column.

        Returns:
            DataFrame containing processed user columns.
        """
        logger.debug("Extracting and normalizing user columns.")

        select_col2 = self.df2[['id', 'username', 'name']].copy()

        select_col2["name"] = select_col2["name"].apply(
            lambda x: x if isinstance(x, dict) else {}
        )           # Ensure all entries are dicts (handle None or NaN safely)

        rating_df = pd.json_normalize(select_col2["name"])  # Use pandas.json_normalize to unpack the dicts

        rating_df = rating_df.rename(
            columns={"firstname": "firstname", "lastname": "lastname"})  # Rename columns to match your desired output

        user_cols = pd.concat([select_col2, rating_df], axis=1)  # Add them back to the main DataFrame

        user_cols.drop(columns=["name"], inplace=True)  # Drop the old 'rating' column if you don’t need it anymore
        self.user_cols = user_cols
        logger.info("User columns processed: shape=%s", user_cols.shape)
        return user_cols

    def merge_df(self) -> pd.DataFrame:
        """
        Merges processed product and user DataFrames using a left join on 'id'.

        Returns:
            Merged DataFrame with NaN rows dropped.
        """
        logger.debug("Merging product and user DataFrames.")
        df_merged = pd.merge(self.product_cols, self.user_cols, on='id', how='left')
        clean_df= df_merged.dropna()
        logger.info("DataFrames merged successfully: shape=%s", clean_df.shape)
        return clean_df

    def add_revenue(self) -> pd.DataFrame:
        """
        Calculates a 'revenue' column as price * quantity.

        Returns:
            DataFrame with an additional 'revenue' column.
        """
        logger.debug("Calculating revenue for merged DataFrame.")
        df = self.merge_df()
        df['revenue'] = df['price'] * df['quantity']
        logger.info("Revenue calculated successfully.")
        return df

    def enricher(self) -> pd.DataFrame:
        """
        Full data enrichment pipeline.

        Steps:
        1. Converts input lists to DataFrames.
        2. Normalizes product and user data.
        3. Performs a left join to merge datasets.
        4. Calculates revenue for each product.

        Returns:
            Final enriched DataFrame with all processed fields.
        """
        logger.debug("Running full enrichment pipeline.")
        self.convert_dataframe()
        self.product_columns()
        self.user_columns()
        revenue_df = self.add_revenue()
        logger.info("Data enrichment pipeline completed successfully.")
        return revenue_df
