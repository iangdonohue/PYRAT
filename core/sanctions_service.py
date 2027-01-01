from pyrat.providers.sanctions.opensanctions import lookup_vessel as os_lookup
from pyrat.core.storage import save_json, save_text, sanitize_filename


def lookup_sanctions(case_manager, query: str, provider: str = "stub") -> dict:
    if provider == "opensanctions":
        result = os_lookup(query)
    else:
        result = {
            "provider": "sanctions_stub",
            "query": query,
            "result": {
                "name": query,
                "sanctioned": False,
                "sanctions_source": "Stub",
                "match_found": False,
                "matches": [],
                "error": None,
                "provider_status": "ok",
            },
            "raw_text": f"Stub sanctions lookup for {query}",
        }

    base = f"vessel_sanctions_{sanitize_filename(query)}"

    json_path = str(save_json(case_manager, base + ".json", result["result"]))
    raw_path = str(save_text(case_manager, base + ".txt", result["raw_text"]))

    return {
        "provider": provider,
        "query": query,
        "json_path": json_path,
        "raw_path": raw_path,
        "result": result["result"],
    }