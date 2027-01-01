import re
import requests
from typing import Dict

def search(query: str) -> Dict:
    query = query.strip().replace(" ", "+")
    base_url = "https://www.vesselfinder.com/vessels"
    params = {"name": query}
    response_text, _ = get(base_url, params=params)
    pattern = r'<div class="search-result__name">(?P<name>[^<]+)</div>\s+<div class="search-result__imo">IMO (?P<imo>[0-9]{7})</div>\s+<div class="search-result__mmsi">MMSI (?P<mmsi>[0-9]{9})</div>'
    matches = re.findall(pattern, response_text)
    if not matches:
        return {
            "provider": "vesselfinder_scrape",
            "query": query,
            "url": f"{base_url}?{params.urlencode()}",
            "http_status": 200,
            "extracted": {},
            "notes": "No vessels found.",
            "timestamp_utc": datetime.utcnow().isoformat()
        }
    name, imo, mmsi = matches[0]
    return {
        "provider": "vesselfinder_scrape",
        "query": query,
        "url": f"{base_url}?{params.urlencode()}",
        "http_status": 200,
        "extracted": {
            "name": name,
            "imo": imo,
            "mmsi": mmsi
        },
        "notes": "Vessel found.",
        "timestamp_utc": datetime.utcnow().isoformat()
    }