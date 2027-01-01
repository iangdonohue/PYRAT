from pyrat.providers.vessel_stub import search as stub_search
from pyrat.providers.wikidata import search as wikidata_search
from pyrat.providers.wikipedia import search as wikipedia_search
from pyrat.core.storage import save_json, save_text, sanitize_filename


LOCAL_STATIC_VESSEL_REGISTRY = {
    "evergiven": {
        "vessel_name": "Ever Given",
        "imo": "9811000",
        "mmsi": "353136000",
        "flag": "PA",
        "metadata_source": "local_static",
    },
    "ever-given": {
        "vessel_name": "Ever Given",
        "imo": "9811000",
        "mmsi": "353136000",
        "flag": "PA",
        "metadata_source": "local_static",
    },
    "maersk": {
        "vessel_name": "MAERSK SAMPLE",
        "imo": "0000000",
        "mmsi": "000000000",
        "flag": None,
        "metadata_source": "local_static",
    },
}


def _normalize_target(value: str) -> str:
    text = (value or "").strip().lower().replace("_", " ").replace("-", " ")
    text = " ".join(text.split())
    return text.replace(" ", "-")


def _classify_target(value: str) -> str:
    text = (value or "").strip()
    if not text:
        return "unknown"

    digits_only = text.isdigit()
    if digits_only and len(text) == 7:
        return "imo"
    if digits_only and len(text) == 9:
        return "mmsi"
    if any(ch.isalpha() for ch in text):
        return "vessel_name"
    return "unknown"


def _lookup_local_static(query: str) -> dict:
    normalized_target = _normalize_target(query)
    target_type = _classify_target(query)

    matched = None
    if target_type == "vessel_name":
        matched = LOCAL_STATIC_VESSEL_REGISTRY.get(normalized_target)
    elif target_type in {"imo", "mmsi"}:
        for vessel in LOCAL_STATIC_VESSEL_REGISTRY.values():
            if vessel.get(target_type) == str(query).strip():
                matched = vessel
                break

    if matched:
        return {
            "target_type": target_type,
            "normalized_target": normalized_target,
            "recognized": True,
            "recognition_state": "recognized",
            "metadata_source": "local_static",
            "imo": matched.get("imo"),
            "mmsi": matched.get("mmsi"),
            "vessel_name": matched.get("vessel_name"),
            "name": matched.get("vessel_name"),
            "flag": matched.get("flag"),
            "data_state": "local_static",
            "notes": ["Matched local static vessel registry."],
        }

    unknown_source = "unknown" if target_type == "unknown" else "stub"
    return {
        "target_type": target_type,
        "normalized_target": normalized_target,
        "recognized": False,
        "recognition_state": "unknown",
        "metadata_source": unknown_source,
        "imo": str(query).strip() if target_type == "imo" else None,
        "mmsi": str(query).strip() if target_type == "mmsi" else None,
        "vessel_name": query.strip() if target_type == "vessel_name" else None,
        "name": query.strip() if target_type == "vessel_name" else None,
        "flag": None,
        "data_state": unknown_source,
        "notes": ["No local static registry match; returning conservative unresolved identity context."],
    }


def lookup_vessel(case_manager, query: str, provider: str = "stub") -> dict:
    if provider == "stub":
        stub_result = stub_search(query)
        identity = _lookup_local_static(query)
        result = {
            "provider": "stub",
            "query": query,
            "result": {
                **stub_result.get("result", {}),
                **identity,
            },
            "raw_text": "\n".join(
                [
                    f"Stub vessel identity for '{query}'",
                    f"Target Type: {identity.get('target_type')}",
                    f"Normalized Target: {identity.get('normalized_target')}",
                    f"Recognized: {identity.get('recognized')}",
                    f"Metadata Source: {identity.get('metadata_source')}",
                    f"IMO: {identity.get('imo')}",
                    f"MMSI: {identity.get('mmsi')}",
                    f"Vessel Name: {identity.get('vessel_name')}",
                ]
            ),
        }
    elif provider == "wikidata":
        result = wikidata_search(query)
    elif provider == "wikipedia":
        result = wikipedia_search(query)
    else:
        raise ValueError(
            f"Unknown provider: {provider}. Supported: stub, wikidata, wikipedia"
        )

    base = f"vessel_lookup_{sanitize_filename(query)}"
    json_path = str(save_json(case_manager, base + ".json", result))
    raw_path = str(save_text(case_manager, base + ".txt", result["raw_text"]))

    return {
        "provider": provider,
        "query": query,
        "json_path": json_path,
        "raw_path": raw_path,
        "result": result["result"],
    }