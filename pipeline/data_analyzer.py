import pandas as pd
from api_client import APIClient
from data_enricher import DataEnricher
from config import ConfigManager


class DataAnalyzer:
    def __init__(self, df):
        self.df = df

    def get_insights(self):
        total_revenue= self.df.groupby('username')['revenue'].sum()
        total_revenue = total_revenue.reset_index(name='total_revenue')

        products_sold = self.df.groupby('username')['quantity'].sum()
        products_sold = products_sold.reset_index(name='products_sold')

        avg_prod_price = self.df.groupby('username')['price'].mean()
        avg_prod_price = avg_prod_price.reset_index(name='avg_prod_price')

        merged1 = pd.merge(total_revenue, products_sold, on='username', how='left')
        df_merged = pd.merge(merged1, avg_prod_price, on='username', how='left')

        return df_merged



if __name__ == '__main__':
    config = ConfigManager()  # instance of config manager
    client = APIClient(config.get_url)  # Instance of API Client
    product_data = client.get_all_products()  # DataFrame containing product data
    user_data = client.get_all_users()
    clean = DataEnricher(product_data, user_data)

    df = clean.enricher()
    data = DataAnalyzer(df)
    print(data.get_insights())
    # print(clean.add_revenue())

        




