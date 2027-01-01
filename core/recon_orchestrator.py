import ipaddress
import socket

from pyrat.core.recon_providers import run_ais_provider, run_anomaly_provider, run_shodan_provider
from pyrat.core.sanctions_service import lookup_sanctions
from pyrat.core.storage import sanitize_filename, save_json, save_text
from pyrat.core.vessel_service import lookup_vessel


def _build_exposure_notes(shodan_data: dict, shodan_status: str) -> list[str]:
    common_web_ports = {80, 443, 8080, 8443}
    ics_ot_ports = {102, 502, 1911, 1962, 2404, 44818, 47808, 20000}
    unusual_admin_ports = {21, 22, 23, 3389, 5900, 9200, 2375, 2376, 27017}

    ports = set(shodan_data.get("ports") or [])
    matches = shodan_data.get("matches") or []
    notes: list[str] = []

    if shodan_status != "ok":
        notes.append("Shodan service intelligence is unavailable or errored for this run.")
        return notes

    if not matches:
        notes.append("No Shodan-exposed services observed in this snapshot.")
        return notes

    if ports and ports.issubset(common_web_ports):
        notes.append("Only common web ports are exposed; likely standard internet-facing service footprint.")

    if ports.intersection(ics_ot_ports):
        notes.append("ICS/OT-relevant ports are present; possible industrial control exposure should be reviewed.")

    if ports.intersection(unusual_admin_ports):
        notes.append("Administrative/service ports are exposed; potential elevated remote-access attack surface.")

    if not notes:
        notes.append("Exposed services were identified; perform targeted service-level validation.")

    return notes


def _resolve_target(target: str) -> tuple[str | None, str | None]:
    value = (target or "").strip()
    if not value:
        return None, "empty_target"
    try:
        ipaddress.ip_address(value)
        return value, None
    except ValueError:
        pass
    try:
        return socket.gethostbyname(value), None
    except Exception as exc:  # pragma: no cover
        return None, str(exc)


def orchestrate_recon(case_manager, query: str, debug: bool = False) -> dict:
    def debug_log(message: str) -> None:
        if debug:
            print(message)

    resolved_ip, resolve_error = _resolve_target(query)
    if resolved_ip:
        debug_log(f"[resolver] {query} -> {resolved_ip}")
    else:
        debug_log(f"[resolver] {query} unresolved ({resolve_error})")

    shodan_target = resolved_ip or query
    debug_log(f"[shodan] querying {shodan_target}")

    lookup = lookup_vessel(case_manager, query, provider="wikidata")
    ais_stage = run_ais_provider(case_manager, query)
    sanctions = lookup_sanctions(case_manager, query, provider="opensanctions")
    shodan_stage = run_shodan_provider(case_manager, query, shodan_target=shodan_target)
    anomaly_stage = run_anomaly_provider(query)

    lookup_data = lookup.get("result", {})
    ais_data = ais_stage.get("result", {})
    sanctions_data = sanctions.get("result", {})
    shodan_data = shodan_stage.get("result", {})
    anomaly_data = anomaly_stage.get("result", {})

    sanctions_provider_status = sanctions_data.get("provider_status", "unknown")
    shodan_status = shodan_stage.get("provider_status", "unknown")
    shodan_state = shodan_stage.get("data_state", "unknown")

    debug_log(f"[shodan] status={shodan_status}")
    debug_log(f"[sanctions] status={sanctions_provider_status}")
    debug_log(f"[ais] status={ais_stage.get('provider_status', 'unknown')}")

    summary = {
        "name": lookup_data.get("name") or ais_data.get("name") or sanctions_data.get("name") or query,
        "target": query,
        "resolved_ip": resolved_ip,
        "imo": lookup_data.get("imo"),
        "mmsi": ais_data.get("mmsi") or lookup_data.get("mmsi"),
        "flag": lookup_data.get("flag"),
        "destination": ais_data.get("destination"),
        "last_seen": ais_data.get("last_seen"),
        "sanctioned": sanctions_data.get("sanctioned"),
        "sanctions_source": sanctions_data.get("sanctions_source"),
        "sanctions_provider_status": sanctions_provider_status,
        "shodan_matches": len(shodan_data.get("matches", [])),
        "risk_notes": [],
    }

    exposure_notes = _build_exposure_notes(shodan_data, shodan_status)
    summary["risk_notes"] = exposure_notes

    if shodan_status == "ok" and shodan_data.get("matches"):
        data_quality = "moderate"
    elif shodan_status == "ok":
        data_quality = "mixed"
    else:
        data_quality = "limited"

    analyst_notes = [
        "Identity enrichment is partially real. AIS and anomaly remain stubbed.",
        "Shodan and sanctions provider status are explicit in output.",
    ]
    analyst_notes.extend(exposure_notes)

    assessment = {
        "confidence": "low",
        "data_quality": data_quality,
        "source_types": {
            "lookup": "real_or_enriched",
            "ais": ais_stage.get("data_state", "stub"),
            "sanctions": "real_provider" if sanctions_provider_status == "ok" else "provider_error",
            "shodan": shodan_state,
            "anomaly": anomaly_stage.get("data_state", "stub"),
        },
        "analyst_note": " ".join(analyst_notes),
        "service_exposure_notes": exposure_notes,
    }

    provider_states = {
        "lookup": {
            "provider": lookup.get("provider", "wikidata"),
            "provider_status": "ok",
            "data_state": "real_or_enriched",
            "error": None,
        },
        "ais": {
            "provider": ais_stage.get("provider"),
            "provider_status": ais_stage.get("provider_status"),
            "data_state": ais_stage.get("data_state"),
            "error": ais_stage.get("error"),
        },
        "sanctions": {
            "provider": sanctions.get("provider", "opensanctions"),
            "provider_status": sanctions_provider_status,
            "data_state": "real" if sanctions_provider_status == "ok" else "error",
            "error": sanctions_data.get("error"),
        },
        "shodan": {
            "provider": shodan_stage.get("provider"),
            "provider_status": shodan_status,
            "data_state": shodan_state,
            "error": shodan_stage.get("error"),
        },
        "anomaly": {
            "provider": anomaly_stage.get("provider"),
            "provider_status": anomaly_stage.get("provider_status"),
            "data_state": anomaly_stage.get("data_state"),
            "error": anomaly_stage.get("error"),
        },
    }

    recon_result = {
        "query": query,
        "target": query,
        "resolved_ip": resolved_ip,
        "resolution_error": resolve_error,
        "lookup": lookup_data,
        "ais": ais_data,
        "sanctions": sanctions_data,
        "shodan": shodan_data,
        "anomaly": anomaly_data,
        "provider_states": provider_states,
        "summary": summary,
        "assessment": assessment,
    }

    base = f"vessel_recon_{sanitize_filename(query)}"
    json_path = str(save_json(case_manager, base + ".json", recon_result))
    raw_text = "\n".join([
        f"Recon Report for: {query}",
        f"Target: {query}",
        f"Resolved IP: {resolved_ip}",
    ])
    raw_path = str(save_text(case_manager, base + ".txt", raw_text))

    return {
        "json_path": json_path,
        "raw_path": raw_path,
        "summary": summary,
        "result": recon_result,
    }
