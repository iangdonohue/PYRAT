from datetime import datetime, timedelta, timezone


def lookup(vessel_identity: dict | None) -> dict:
    """Return tiny local/static/sample AIS timeline history for known vessels only."""
    vessel_identity = vessel_identity or {}
    normalized_target = str(vessel_identity.get("normalized_target") or "").strip().lower()
    imo = str(vessel_identity.get("imo") or "").strip()
    mmsi = str(vessel_identity.get("mmsi") or "").strip()

    now = datetime.now(timezone.utc)

    # Small explicit sample set only (not live data).
    sample_vessels = {
        "evergiven": {
            "history": [
                {"timestamp": (now - timedelta(hours=2)).isoformat().replace("+00:00", "Z")},
                {"timestamp": (now - timedelta(hours=5)).isoformat().replace("+00:00", "Z")},
            ],
            "sample_profile": "recent_signal",
        },
        "maersk": {
            "history": [
                {"timestamp": (now - timedelta(hours=72)).isoformat().replace("+00:00", "Z")},
                {"timestamp": (now - timedelta(hours=80)).isoformat().replace("+00:00", "Z")},
            ],
            "sample_profile": "stale_signal",
        },
    }

    if normalized_target == "evergiven" or imo == "9811000" or mmsi == "353136000":
        sample = sample_vessels["evergiven"]
        return {
            "provider": "ais_timeline_sample",
            "provider_status": "ok_sample_local",
            "data_state": "local_static_sample",
            "history": sample["history"],
            "sample_profile": sample["sample_profile"],
            "notes": [
                "AIS timeline source is local/static sample data for controlled v1.5 evaluation.",
                "No live AIS feed is used in this path.",
            ],
        }

    if normalized_target == "maersk" or imo == "0000000" or mmsi == "000000000":
        sample = sample_vessels["maersk"]
        return {
            "provider": "ais_timeline_sample",
            "provider_status": "ok_sample_local",
            "data_state": "local_static_sample",
            "history": sample["history"],
            "sample_profile": sample["sample_profile"],
            "notes": [
                "AIS timeline source is local/static sample data for controlled v1.5 evaluation.",
                "No live AIS feed is used in this path.",
            ],
        }

    return {
        "provider": "ais_timeline_sample",
        "provider_status": "unavailable_live_provider_missing",
        "data_state": "unknown",
        "history": None,
        "sample_profile": None,
        "notes": [
            "No local/static sample AIS timeline exists for this target.",
            "Live/provider AIS timeline integration is not available yet.",
        ],
    }
