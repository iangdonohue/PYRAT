def _v(value) -> str:
    if value is None:
        return "-"
    text = str(value).strip()
    return text if text else "-"


def _join(values, sep=", ") -> str:
    cleaned = [str(v).strip() for v in (values or []) if str(v).strip()]
    return sep.join(cleaned) if cleaned else "-"


def _seeded_attempts_summary(attempts: list[dict]) -> str:
    parts = []
    for attempt in (attempts or []):
        target = attempt.get("target")
        status = attempt.get("host_lookup_status")
        total = attempt.get("host_lookup_total")
        if target:
            parts.append(f"{target} [{status} total={total}]")
    return _join(parts, sep=" || ")


def _seeded_targets_summary(targets: list) -> str:
    parts = []
    for item in (targets or []):
        if isinstance(item, dict):
            target = item.get("target") or item.get("hostname") or item.get("domain")
            role = item.get("role")
            if target:
                parts.append(f"{target} ({role})" if role else str(target))
        else:
            text = str(item).strip()
            if text:
                parts.append(text)
    return _join(parts, sep="; ")


def render_port_lookup_cli(result: dict) -> str:
    payload = result.get("result", {})
    summary = payload.get("summary", {})
    state = (payload.get("provider_states") or {}).get("port_lookup", {})
    assessment = payload.get("assessment") or {}
    notes = assessment.get("assessment_notes") or []
    errors = payload.get("errors") or []
    return "\n".join([
        f"Target Port Name: {_v(summary.get('target_port_name'))}",
        f"Normalized Port Name: {_v(summary.get('normalized_port_name'))}",
        f"Canonical Name: {_v(summary.get('canonical_name'))}",
        f"Recognized: {_v(summary.get('recognized'))}",
        f"Metadata Source: {_v(summary.get('metadata_source'))}",
        f"Country: {_v(summary.get('country'))}",
        f"Region: {_v(summary.get('region'))}",
        f"Aliases: {_v('; '.join([str(a) for a in (payload.get('port', {}).get('aliases') or []) if a]))}",
        f"Port Notes: {_v((payload.get('port') or {}).get('notes'))}",
        "",
        "[Provider Status]",
        f"Provider: {_v(state.get('provider'))}",
        f"Status: {_v(state.get('provider_status'))}",
        f"Data state: {_v(state.get('data_state'))}",
        f"Error: {_v(state.get('error'))}",
        "",
        "[Assessment]",
        f"Confidence: {_v(assessment.get('confidence'))}",
        f"Data quality: {_v(assessment.get('data_quality'))}",
        f"Notes: {_v(assessment.get('analyst_note'))}",
        f"Assessment Notes: {_v('; '.join([str(n) for n in notes if n]))}",
        f"Errors: {_v('; '.join([str(e) for e in errors if e]))}",
        "",
        f"JSON Path: {result.get('json_path')}",
        f"Raw Path: {result.get('raw_path')}",
    ])


def render_port_recon_cli(result: dict) -> str:
    payload = result.get("result", {})
    states = payload.get("provider_states") or {}
    shodan_state = states.get("shodan") or {}
    shodan_host_lookup_state = states.get("shodan_host_lookup") or {}
    shodan_hook = payload.get("shodan_hook") or {}
    seeded_infra = payload.get("seeded_infrastructure") or {}
    seeded_intel = seeded_infra.get("host_lookup_intelligence") or {}
    seeded_interpretation = seeded_infra.get("interpretation") or []
    seeded_attempts = seeded_infra.get("attempts") or []
    seeded_cached = seeded_infra.get("last_known_good_cached") or {}
    infra_hook = payload.get("infrastructure_hook") or {}
    lookup_state = states.get("port_lookup") or {}
    assessment = payload.get("assessment") or {}
    notes = assessment.get("assessment_notes") or []
    errors = payload.get("errors") or []

    out = [
        f"Target Port Name: {_v(payload.get('target_port_name'))}",
        f"Normalized Port Name: {_v(payload.get('normalized_port_name'))}",
        f"Canonical Name: {_v(payload.get('canonical_name'))}",
        f"Recognized: {_v(payload.get('recognized'))}",
        f"Metadata Source: {_v(payload.get('metadata_source'))}",
        f"Country: {_v((payload.get('port') or {}).get('country'))}",
        f"Region: {_v((payload.get('port') or {}).get('region'))}",
        f"Aliases: {_v('; '.join([str(a) for a in (payload.get('port', {}).get('aliases') or []) if a]))}",
        f"Seeded Infrastructure Targets: {_seeded_targets_summary((payload.get('port', {}).get('seeded_infrastructure_targets') or []))}",
        "",
        "[Lookup Provider]",
        f"Provider: {_v(lookup_state.get('provider'))}",
        f"Status: {_v(lookup_state.get('provider_status'))}",
        f"Data state: {_v(lookup_state.get('data_state'))}",
        f"Error: {_v(lookup_state.get('error'))}",
        "",
        "[Shodan Hook]",
        f"Provider: {_v(shodan_state.get('provider'))}",
        f"Status: {_v(shodan_state.get('provider_status'))}",
        f"Data state: {_v(shodan_state.get('data_state'))}",
        f"Error: {_v(shodan_state.get('error'))}",
        f"Query: {_v(shodan_hook.get('query'))}",
        f"Results Total: {_v(shodan_hook.get('results_total'))}",
        f"Summary: {_v(shodan_hook.get('summary'))}",
        f"Caveat: {_v(shodan_hook.get('caveat'))}",
        "",
        "[Seeded Infrastructure Correlation]",
        f"Seeded Infrastructure Target: {_v(seeded_infra.get('seeded_target'))}",
        f"Seeded Targets Considered: {_join(seeded_infra.get('seeded_targets_considered') or [])}",
        f"Seeded Targets Attempted: {_join(seeded_infra.get('attempted_targets') or [])}",
        f"Successful Seeded Target: {_v(seeded_infra.get('successful_seeded_target'))}",
        f"Successful Seeded Target Role: {_v(seeded_infra.get('successful_seeded_target_role'))}",
        f"All Seeded Attempts Failed: {_v(seeded_infra.get('all_seeded_attempts_failed'))}",
        f"Seeded Cache Status: {_v(seeded_infra.get('cache_status'))}",
        f"Resolved Infrastructure IP: {_v(seeded_infra.get('resolved_ip'))}",
        f"Shodan Host Lookup Status: {_v(seeded_infra.get('host_lookup_status'))}",
        f"Host Lookup Data state: {_v(shodan_host_lookup_state.get('data_state'))}",
        f"Host Lookup Error: {_v(shodan_host_lookup_state.get('error'))}",
        f"Host Lookup Results Total: {_v(seeded_infra.get('host_lookup_total'))}",
        f"Host Lookup Ports: {_join([str(p) for p in (seeded_intel.get('ports') or [])])}",
        f"Host Lookup Org: {_v(seeded_intel.get('org'))}",
        f"Host Lookup ASN: {_v(seeded_intel.get('asn'))}",
        f"Host Lookup Geo: {_join(seeded_intel.get('geo') or [])}",
        f"Host Lookup Hostnames: {_join(seeded_intel.get('hostnames') or [])}",
        f"Host Lookup Domains: {_join(seeded_intel.get('domains') or [])}",
        f"Host Lookup Transport/Protocol: {_join(seeded_intel.get('transport_protocol') or [])}",
        f"Host Lookup Service Summary: {_join(seeded_intel.get('service_summary') or [], sep=' || ')}",
        f"Host Lookup Summary: {_v(seeded_infra.get('summary'))}",
        f"Interpretation: {_join(seeded_interpretation, sep=' || ')}",
        f"Caveat: {_v(seeded_infra.get('caveat'))}",
        f"Attempt Sequence: {_seeded_attempts_summary(seeded_attempts)}",
        "",
        "[Seeded Infrastructure Cached Last-Known-Good]",
        f"Cached Timestamp (UTC): {_v(seeded_cached.get('timestamp_utc'))}",
        f"Cached Seeded Target: {_v(seeded_cached.get('seeded_target'))}",
        f"Cached Seeded Target Role: {_v(seeded_cached.get('seeded_target_role'))}",
        f"Cached Resolved IP: {_v(seeded_cached.get('resolved_ip'))}",
        f"Cached Host Lookup Status: {_v(seeded_cached.get('host_lookup_status'))}",
        f"Cached Host Lookup Total: {_v(seeded_cached.get('host_lookup_total'))}",
        f"Cached Ports: {_join([str(p) for p in (seeded_cached.get('ports') or [])])}",
        f"Cached Org: {_v(seeded_cached.get('org'))}",
        f"Cached ASN: {_v(seeded_cached.get('asn'))}",
        f"Cached Geo: {_join(seeded_cached.get('geo') or [])}",
        f"Cached Caveat: {_v(seeded_cached.get('caveat'))}",
        "",
        "[Infrastructure Hook]",
        f"Hook: {_v(infra_hook.get('hook_name'))}",
        f"Enabled: {_v(infra_hook.get('enabled'))}",
        f"Status: {_v(infra_hook.get('status'))}",
        f"Notes: {_v(infra_hook.get('notes'))}",
        "",
        "[Assessment]",
        f"Confidence: {_v(assessment.get('confidence'))}",
        f"Data quality: {_v(assessment.get('data_quality'))}",
        f"Notes: {_v(assessment.get('analyst_note'))}",
        f"Assessment Notes: {_v('; '.join([str(n) for n in notes if n]))}",
        f"Errors: {_v('; '.join([str(e) for e in errors if e]))}",
        "",
        f"JSON Path: {result.get('json_path')}",
        f"Raw Path: {result.get('raw_path')}",
    ]
    if (payload.get("debug") or {}).get("enabled"):
        out.extend(["", "[Debug]", f"Mode: {_v(payload.get('mode'))}"])
    return "\n".join(out)


def render_port_anomaly_cli(result: dict) -> str:
    payload = result.get("result", {})
    anomaly = payload.get("anomaly") or {}
    provider_states = payload.get("provider_states") or {}
    anomaly_state = provider_states.get("anomaly") or {}
    lookup_state = provider_states.get("port_lookup") or {}
    assessment = payload.get("assessment") or {}
    notes = assessment.get("assessment_notes") or []
    errors = payload.get("errors") or anomaly.get("errors") or []

    return "\n".join([
        f"Target: {_v(payload.get('target') or payload.get('query'))}",
        f"Normalized Target: {_v(payload.get('normalized_target'))}",
        f"Canonical Name: {_v(payload.get('canonical_name'))}",
        f"Recognized: {_v(payload.get('recognized'))}",
        f"Anomaly Status: {_v(anomaly.get('status'))}",
        f"Anomaly Categories: {_join(anomaly.get('anomaly_categories') or [])}",
        f"Data State: {_v(anomaly.get('data_state'))}",
        f"Provider: {_v(anomaly_state.get('provider') or anomaly.get('provider'))}",
        f"Provider Status: {_v(anomaly_state.get('provider_status') or anomaly.get('provider_status'))}",
        f"Notes: {_join(anomaly.get('notes') or [])}",
        f"Errors: {_join([str(e) for e in errors if e])}",
        "",
        "[Lookup Provider]",
        f"Provider: {_v(lookup_state.get('provider'))}",
        f"Status: {_v(lookup_state.get('provider_status'))}",
        f"Data state: {_v(lookup_state.get('data_state'))}",
        f"Error: {_v(lookup_state.get('error'))}",
        "",
        "[Assessment]",
        f"Confidence: {_v(assessment.get('confidence'))}",
        f"Data quality: {_v(assessment.get('data_quality'))}",
        f"Analyst note: {_v(assessment.get('analyst_note'))}",
        f"Assessment Notes: {_join(notes)}",
        "",
        f"JSON Path: {result.get('json_path')}",
        f"Raw Path: {result.get('raw_path')}",
    ])
