from pyrat.providers.ais_stub import search as ais_stub_search
from pyrat.core.storage import save_json, save_text, sanitize_filename

def lookup_ais(case_manager, query: str, provider: str = "stub") -> dict:
    if provider == "stub":
        result = ais_stub_search(query)
    else:
        raise ValueError("Unknown AIS provider: {}. Supported: stub".format(provider))
    
    base = f"vessel_ais_{sanitize_filename(query)}"
    json_path = save_json(case_manager, base + ".json", result["result"])
    raw_path = save_text(case_manager, base + ".txt", result["raw_text"])
    
    return {
        "provider": provider,
        "query": query,
        "json_path": json_path,
        "raw_path": raw_path,
        "result": result["result"]
    }