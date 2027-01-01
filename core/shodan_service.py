from pyrat.core.config import get_shodan_api_key
from pyrat.providers.shodan_stub import search as shodan_stub_search
from pyrat.providers.shodan_api import search as shodan_api_search
from pyrat.core.storage import save_json, save_text, sanitize_filename


def lookup_shodan(case_manager, query: str, provider: str = "stub") -> dict:
    api_key = get_shodan_api_key()
    selected_provider = provider

    if provider == "auto":
        selected_provider = "shodan"

    if selected_provider == "shodan":
        if not api_key:
            result = {
                "provider": "shodan",
                "query": query,
                "result": {
                    "name": query,
                    "matches": [],
                    "total": 0,
                    "ports": [],
                    "services": [],
                    "notes": "Shodan API key is not configured",
                    "error": "Missing PYRAT_SHODAN_API_KEY/SHODAN_API_KEY",
                    "provider": "shodan",
                    "provider_status": "unavailable",
                    "data_state": "unavailable",
                    "configuration_status": "missing",
                },
                "raw_text": f"Shodan provider unavailable for {query}: missing PYRAT_SHODAN_API_KEY or SHODAN_API_KEY",
            }
        else:
            result = shodan_api_search(query, api_key)
            result["result"]["configuration_status"] = "configured"

    elif selected_provider == "stub":
        result = shodan_stub_search(query)
        result["result"]["provider"] = "shodan_stub"
        result["result"]["provider_status"] = "ok"
        result["result"]["data_state"] = "stub"
        result["result"]["configuration_status"] = "not_required_stub"
        result["result"]["error"] = None
        result["result"]["total"] = len(result["result"].get("matches", []))
        result["result"]["ports"] = sorted({m.get("port") for m in result["result"].get("matches", []) if m.get("port") is not None})
        result["result"]["services"] = sorted({m.get("service") for m in result["result"].get("matches", []) if m.get("service")})

    else:
        raise ValueError(f"Unknown Shodan provider: {provider}. Supported: auto, stub, shodan")

    base = f"vessel_shodan_{sanitize_filename(query)}"
    json_path = str(save_json(case_manager, base + ".json", result["result"]))
    raw_path = str(save_text(case_manager, base + ".txt", result["raw_text"]))

    return {
        "provider": selected_provider,
        "query": query,
        "json_path": json_path,
        "raw_path": raw_path,
        "result": result["result"],
    }
