import requests

API_URL = "https://api.opensanctions.org/entities"  # placeholder until verified


def lookup_vessel(query: str) -> dict:
    params = {
        "q": query,
    }

    try:
        response = requests.get(API_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        matches = data.get("results", [])
        match_found = len(matches) > 0

        result = {
            "name": query,
            "sanctioned": match_found,
            "sanctions_source": "OpenSanctions",
            "match_found": match_found,
            "matches": matches,
            "error": None,
            "provider_status": "ok",
        }

        raw_text = f"OpenSanctions lookup for {query}. Matches found: {len(matches)}"

    except requests.exceptions.RequestException as e:
        result = {
            "name": query,
            "sanctioned": None,
            "sanctions_source": "OpenSanctions",
            "match_found": None,
            "matches": [],
            "error": str(e),
            "provider_status": "error",
        }

        raw_text = f"OpenSanctions lookup failed for {query}: {e}"

    except ValueError as e:
        result = {
            "name": query,
            "sanctioned": None,
            "sanctions_source": "OpenSanctions",
            "match_found": None,
            "matches": [],
            "error": f"Invalid JSON response: {e}",
            "provider_status": "error",
        }

        raw_text = f"OpenSanctions returned invalid JSON for {query}: {e}"

    return {
        "provider": "opensanctions",
        "query": query,
        "result": result,
        "raw_text": raw_text,
    }