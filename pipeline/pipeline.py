import json
from api_client import APIClient
from data_enricher import DataEnricher
from config import ConfigManager
from data_analyzer import DataAnalyzer


# if __name__ == '__main__':
class Pipeline:
    def __init__(self):
        pass

    @property
    def pipeline(self):
        config = ConfigManager()  # instance of config manager
        client = APIClient(config.get_url)  # Instance of API Client
        product_data = client.get_all_products()  # DataFrame containing product data
        user_data = client.get_all_users()      # DataFrame containing user data
        clean = DataEnricher(product_data, user_data)       # Instance of Data enricher

        df = clean.enricher()
        data = DataAnalyzer(df)
        cleaned_data = data.get_insights()
        cleaned_dict = cleaned_data.to_dict(orient='records')
        with open('seller_performance_report.json', 'w') as outfile:
            json.dump(cleaned_dict, outfile, indent=4)
