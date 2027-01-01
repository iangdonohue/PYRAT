import requests

class APIClient:
    def __init__(self, api_key):
        self.api_key = api_key

    def get(self, url):
        headers = {"Authorization": f"Bearer {self.api_key}"}
        return requests.get(url, headers=headers)