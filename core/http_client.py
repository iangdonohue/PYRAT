import requests

def get(url: str, *, params: dict | None = None) -> tuple[int, str]:
    headers = {
        "User-Agent": "PyRat/0.1 (+https://example.invalid)",
        "Accept": "text/html,application/xhtml+xml"
    }
    response = requests.get(url, params=params, headers=headers, timeout=20)
    response.raise_for_status()
    return response.status_code, response.text