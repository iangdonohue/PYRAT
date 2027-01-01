from pyrat.providers.api_client import APIClient

class ProviderAPIClient(APIClient):
    def __init__(self, api_key):
        super().__init__(api_key)
        self.base_url = "https://api.provider.com"