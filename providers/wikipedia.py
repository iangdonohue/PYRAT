from urllib.parse import quote


def article_url(title: str) -> str:
    return "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"))


def search(query: str) -> dict:
    import requests
    title = query.replace(" ", "_")
    url = "https://en.wikipedia.org/w/api.php"

    headers = {
        "User-Agent": "PyRat/0.1 (contact: none)",
        "Accept": "application/json",
    }

    params = {
        "action": "query",
        "format": "json",
        "prop": "extracts|pageprops",
        "titles": title,
        "exintro": 1,
        "explaintext": 1,
        "redirects": 1,
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=20)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.RequestException as e:
        raise requests.exceptions.RequestException(
            f"Wikipedia API request failed: {e}"
        ) from e

    pages = data.get("query", {}).get("pages", {})
    page = next(iter(pages.values()), {})

    name = page.get("title")
    description = page.get("extract")
    source_url = article_url(name) if name else None

    return {
        "provider": "wikipedia",
        "query": query,
        "result": {
            "name": name,
            "imo": None,
            "mmsi": None,
            "flag": None,
            "owner": None,
            "operator": None,
            "built": None,
            "ship_type": None,
            "description": description,
            "source_url": source_url,
        },
        "raw_text": str(data),
    }
