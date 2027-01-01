from pyrat.core.storage import sanitize_filename, save_json, save_text
from pyrat.providers.port_stub import lookup as lookup_port_stub
from pyrat.core.vessel_service import lookup_vessel
from pyrat.providers.ais_timeline_sample import lookup as lookup_ais_timeline_sample
from pyrat.core.ais_quality import _evaluate_ais_gap


def _normalize_target(value: str) -> str:
    text = (value or "").strip().lower().replace("_", " ").replace("-", " ")
    text = " ".join(text.split())
    return text.replace(" ", "-")


def orchestrate_vessel_anomaly(case_manager, target: str, debug: bool = False) -> dict:
    def debug_log(message: str) -> None:
        if debug:
            print(message)

    normalized_target = _normalize_target(target)
    debug_log(f"[vessel.anomaly] target={target}")
    debug_log("[vessel.anomaly] stage=vessel_identity_lookup")
    vessel_identity_stage = lookup_vessel(case_manager, target, provider="stub")
    vessel_identity = vessel_identity_stage.get("result", {})

    identity_target_type = vessel_identity.get("target_type", "unknown")
    identity_normalized_target = vessel_identity.get("normalized_target", normalized_target)
    identity_recognized = bool(vessel_identity.get("recognized"))
    identity_metadata_source = vessel_identity.get("metadata_source", "unknown")

    debug_log("[vessel.anomaly] stage=ais_gap_provider_status")
    ais_timeline_stage = lookup_ais_timeline_sample(vessel_identity)
    ais_timeline_history = ais_timeline_stage.get("history")
    ais_is_sample = ais_timeline_stage.get("data_state") == "local_static_sample"

    ais_gap_analysis = _evaluate_ais_gap(ais_timeline_history, gap_threshold_hours=24, is_sample=ais_is_sample)
    ais_gap_provider_status = ais_timeline_stage.get("provider_status", "unknown")
    history_available = ais_gap_analysis.get("data_availability") == "history_available"
    if history_available and ais_is_sample:
        anomaly_status = "evaluated_sample_local"
        anomaly_data_state = "local_static_sample"
        assessment_data_quality = "sample_local"
    elif history_available:
        anomaly_status = "evaluated"
        anomaly_data_state = "live_provider"
        assessment_data_quality = "history_available"
    else:
        anomaly_status = "no_action_missing_history"
        anomaly_data_state = "conservative_provider_status"
        assessment_data_quality = "limited_missing_ais_history"

    anomaly_categories = [
        "ais_gap_analysis_v1",
        "route_deviation_monitoring_pending",
        "port_call_sequence_monitoring_pending",
    ]
    notes = [
        "Anomaly v1 remains conservative with explicit provider-status handling.",
        "AIS-gap path is implemented and currently reports missing timeline/history when data is unavailable.",
        "Workflow is prepared for later route anomaly and port-call anomaly integration.",
    ]

    result = {
        "query": target,
        "target": target,
        "normalized_target": identity_normalized_target,
        "target_type": identity_target_type,
        "recognized": identity_recognized,
        "metadata_source": identity_metadata_source,
        "imo": vessel_identity.get("imo"),
        "mmsi": vessel_identity.get("mmsi"),
        "vessel_name": vessel_identity.get("vessel_name") or vessel_identity.get("name"),
        "mode": "anomaly",
        "debug": {"enabled": debug},
        "identity": vessel_identity,
        "anomaly": {
            "status": anomaly_status,
            "anomaly_categories": anomaly_categories,
            "provider": "vessel_anomaly_stub",
            "provider_status": "ok",
            "data_state": anomaly_data_state,
            "ais_gap_analysis": ais_gap_analysis,
            "notes": notes,
            "errors": [],
        },
        "provider_states": {
            "identity": {
                "provider": vessel_identity_stage.get("provider", "stub"),
                "provider_status": "ok",
                "data_state": vessel_identity.get("data_state", "stub"),
                "error": None,
            },
            "anomaly": {
                "provider": "vessel_anomaly_stub",
                "provider_status": "ok",
                "data_state": anomaly_data_state,
                "error": None,
            },
            "ais_gap": {
                "provider": "ais_timeline_history",
                "provider_status": ais_gap_provider_status,
                "data_state": ais_timeline_stage.get("data_state", ais_gap_analysis.get("data_availability")),
                "error": None,
            }
        },
        "assessment": {
            "confidence": "low",
            "data_quality": assessment_data_quality,
            "analyst_note": "Vessel anomaly uses conservative AIS-gap analysis in v1.",
            "assessment_notes": notes
            + [
                f"Identity target_type={identity_target_type} recognized={identity_recognized} metadata_source={identity_metadata_source}."
            ]
            + (ais_timeline_stage.get("notes") or [])
            + (ais_gap_analysis.get("analysis_notes") or []),
        },
        "errors": [],
    }

    base = f"vessel_anomaly_{sanitize_filename(target)}"
    debug_log(f"[vessel.anomaly] writing report base={base}")
    raw_text = "\n".join(
        [
            f"Vessel Anomaly Report for: {target}",
            f"Target: {target}",
            f"Target Type: {identity_target_type}",
            f"Normalized Target: {identity_normalized_target}",
            f"Recognized: {identity_recognized}",
            f"Metadata Source: {identity_metadata_source}",
            f"IMO: {vessel_identity.get('imo')}",
            f"MMSI: {vessel_identity.get('mmsi')}",
            f"Vessel Name: {vessel_identity.get('vessel_name') or vessel_identity.get('name')}",
            "[AIS-Gap Analysis]",
            f"AIS Gap Status: {ais_gap_analysis.get('ais_gap_status')}",
            f"Gap Threshold: {ais_gap_analysis.get('gap_threshold')}",
            f"Data Availability: {ais_gap_analysis.get('data_availability')}",
            f"Timeline Source: {ais_gap_analysis.get('timeline_source')}",
            f"Last Signal Time: {ais_gap_analysis.get('last_signal_time')}",
            "Analysis Notes:",
            *[f"- {note}" for note in (ais_gap_analysis.get("analysis_notes") or [])],
        ]
    )

    return {
        "json_path": str(save_json(case_manager, base + ".json", result)),
        "raw_path": str(save_text(case_manager, base + ".txt", raw_text)),
        "result": result,
        "summary": {
            "target": target,
            "target_type": identity_target_type,
            "normalized_target": identity_normalized_target,
            "recognized": identity_recognized,
            "metadata_source": identity_metadata_source,
            "imo": vessel_identity.get("imo"),
            "mmsi": vessel_identity.get("mmsi"),
            "vessel_name": vessel_identity.get("vessel_name") or vessel_identity.get("name"),
            "anomaly_status": anomaly_status,
            "data_state": anomaly_data_state,
            "ais_gap_status": ais_gap_analysis.get("ais_gap_status"),
            "data_availability": ais_gap_analysis.get("data_availability"),
            "timeline_source": ais_gap_analysis.get("timeline_source"),
        },
    }


def orchestrate_port_anomaly(case_manager, target: str, debug: bool = False) -> dict:
    def debug_log(message: str) -> None:
        if debug:
            print(message)

    normalized_target = _normalize_target(target)
    debug_log(f"[port.anomaly] target={target}")
    debug_log("[port.anomaly] stage=lookup")
    lookup = lookup_port_stub(target)
    lookup_result = lookup.get("result", {})
    recognized = bool(lookup_result.get("recognized"))
    canonical_name = lookup_result.get("canonical_name") or normalized_target

    debug_log("[port.anomaly] stage=provider_stub")
    anomaly_categories = [
        "port_call_pattern_monitoring_pending",
        "berth_congestion_signal_pending",
        "schedule_irregularity_monitoring_pending",
    ]

    notes = [
        "Port anomaly v1 uses conservative namespace scaffolding only; no live anomaly detections are performed.",
        "Workflow is prepared for later AIS gap, route anomaly, and port-call anomaly integration.",
    ]
    if recognized:
        notes.append("Target matched local static registry metadata; anomaly namespace remains stub-only.")
        data_state = "local_static_stub"
    else:
        notes.append("Target is not recognized in local static registry; anomaly namespace remains safe stub-only.")
        data_state = "stub"

    result = {
        "query": target,
        "target": target,
        "normalized_target": normalized_target,
        "canonical_name": canonical_name,
        "recognized": recognized,
        "mode": "anomaly",
        "debug": {"enabled": debug},
        "anomaly": {
            "status": "not_detected_v1_stub",
            "anomaly_categories": anomaly_categories,
            "provider": "port_anomaly_stub",
            "provider_status": "ok",
            "data_state": data_state,
            "notes": notes,
            "errors": [],
        },
        "provider_states": {
            "port_lookup": {
                "provider": lookup_result.get("provider", "port_stub"),
                "provider_status": lookup_result.get("provider_status", "ok"),
                "data_state": lookup_result.get("data_state", "stub"),
                "error": lookup_result.get("error"),
            },
            "anomaly": {
                "provider": "port_anomaly_stub",
                "provider_status": "ok",
                "data_state": data_state,
                "error": None,
            },
        },
        "assessment": {
            "confidence": "low",
            "data_quality": data_state,
            "analyst_note": "Port anomaly namespace is scaffold-only in v1.",
            "assessment_notes": notes,
        },
        "errors": [],
    }

    base = f"port_anomaly_{sanitize_filename(target)}"
    debug_log(f"[port.anomaly] writing report base={base}")
    raw_text = "\n".join(
        [
            f"Port Anomaly Report for: {target}",
            f"Target: {target}",
            f"Normalized Target: {normalized_target}",
            f"Recognized: {recognized}",
            "Anomaly provider is v1 stub-only; no live anomaly detections are emitted.",
        ]
    )

    return {
        "json_path": str(save_json(case_manager, base + ".json", result)),
        "raw_path": str(save_text(case_manager, base + ".txt", raw_text)),
        "result": result,
        "summary": {
            "target": target,
            "normalized_target": normalized_target,
            "canonical_name": canonical_name,
            "recognized": recognized,
            "anomaly_status": "not_detected_v1_stub",
            "data_state": data_state,
        },
    }
