from pyrat.core.ais_service import lookup_ais
from pyrat.core.shodan_service import lookup_shodan


def run_ais_provider(case_manager, query: str) -> dict:
    response = lookup_ais(case_manager, query, provider="stub")
    return {
        "stage": "ais",
        "provider": response.get("provider", "stub"),
        "provider_status": "ok",
        "data_state": "stub",
        "result": response["result"],
        "raw_path": response.get("raw_path"),
        "json_path": response.get("json_path"),
        "error": None,
    }


def run_shodan_provider(case_manager, query: str, shodan_target: str | None = None) -> dict:
    target = shodan_target or query
    response = lookup_shodan(case_manager, target, provider="auto")
    data = response["result"]

    return {
        "stage": "shodan",
        "query": query,
        "effective_target": target,
        "provider": data.get("provider") or response.get("provider") or "unknown",
        "provider_status": data.get("provider_status", "unknown"),
        "data_state": data.get("data_state", "unknown"),
        "result": data,
        "raw_path": response.get("raw_path"),
        "json_path": response.get("json_path"),
        "error": data.get("error"),
    }


def run_anomaly_provider(query: str) -> dict:
    return {
        "stage": "anomaly",
        "provider": "anomaly_stub",
        "provider_status": "unavailable",
        "data_state": "stub",
        "result": {
            "name": query,
            "enabled": False,
            "anomalies": [],
            "notes": "Anomaly detection provider is placeholder-only in this pass.",
            "error": None,
        },
        "raw_path": None,
        "json_path": None,
        "error": None,
    }
