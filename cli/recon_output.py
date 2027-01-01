def _join_values(values: list[str] | None) -> str:
    if not values:
        return "-"
    cleaned = [str(v) for v in values if v]
    return ", ".join(cleaned) if cleaned else "-"


def _first_non_empty(values: list) -> str:
    for value in values:
        if value:
            return str(value)
    return "-"


def _collect_unique(matches: list[dict], key: str, limit: int = 8) -> list[str]:
    seen = []
    for match in matches:
        value = match.get(key)
        if not value:
            continue
        value = str(value)
        if value not in seen:
            seen.append(value)
        if len(seen) >= limit:
            break
    return seen


def _service_rows(matches: list[dict], limit: int = 6) -> list[str]:
    rows = []
    for match in matches[:limit]:
        port = match.get("port")
        transport = match.get("transport") or match.get("protocol") or "-"
        service = match.get("service") or "-"
        product = match.get("product") or ""
        version = match.get("version") or ""
        banner = match.get("banner_summary") or ""

        product_version = " ".join([p for p in [product, version] if p]).strip()
        details = product_version if product_version else "-"
        if banner:
            details = f"{details}; {banner}" if details != "-" else banner

        rows.append(f"- {port}/{transport} {service} | {details}")
    return rows


def render_recon_cli(result: dict) -> str:
    recon_result = result.get("result", {})
    summary = recon_result.get("summary", {})
    provider_states = recon_result.get("provider_states", {})
    shodan = recon_result.get("shodan", {})
    assessment = recon_result.get("assessment", {})

    target = recon_result.get("target") or recon_result.get("query") or summary.get("target") or "-"
    resolved_ip = recon_result.get("resolved_ip") or summary.get("resolved_ip") or "-"

    shodan_matches = shodan.get("matches") or []
    shodan_total = shodan.get("total", len(shodan_matches))
    shodan_ports = shodan.get("ports") or sorted({m.get("port") for m in shodan_matches if m.get("port") is not None})

    hostnames = []
    domains = []
    tags = []
    for match in shodan_matches:
        hostnames.extend(match.get("hostnames") or [])
        domains.extend(match.get("domains") or [])
        tags.extend(match.get("tags") or [])

    geos = _collect_unique(shodan_matches, "location_label", limit=4)
    products = []
    for match in shodan_matches:
        product = match.get("product")
        version = match.get("version")
        product_version = " ".join([p for p in [str(product) if product else "", str(version) if version else ""] if p]).strip()
        if product_version and product_version not in products:
            products.append(product_version)
        if len(products) >= 8:
            break

    transports = []
    for match in shodan_matches:
        transport = match.get("transport") or match.get("protocol")
        if transport:
            value = str(transport)
            if value not in transports:
                transports.append(value)
        if len(transports) >= 6:
            break

    shodan_status = provider_states.get("shodan", {}).get("provider_status", "unknown")
    sanctions_status = provider_states.get("sanctions", {}).get("provider_status", "unknown")
    ais_status = provider_states.get("ais", {}).get("provider_status", "unknown")

    lines = [
        f"Target: {target}",
        f"Resolved IP: {resolved_ip}",
        "",
        "[Shodan]",
        f"Status: {shodan_status}",
        f"Matches: {shodan_total}",
        f"Ports: {_join_values([str(p) for p in shodan_ports])}",
        f"Org: {_first_non_empty([shodan.get('org')] + [m.get('org') for m in shodan_matches])}",
        f"ASN: {_first_non_empty([shodan.get('asn')] + [m.get('asn') for m in shodan_matches])}",
        f"Geo: {_join_values(geos)}",
        f"Hostnames: {_join_values(sorted(set(hostnames)))}",
        f"Domains: {_join_values(sorted(set(domains)))}",
        f"Products: {_join_values(products)}",
        f"Transport/Protocol: {_join_values(transports)}",
        f"Tags: {_join_values(sorted(set([str(t) for t in tags if t])))}",
        "Service Summary:",
        *_service_rows(shodan_matches),
        "",
        "[Sanctions]",
        f"Status: {sanctions_status}",
        "",
        "[AIS]",
        f"Status: {ais_status}",
        "",
        "[Assessment]",
        f"Confidence: {assessment.get('confidence', '-')}",
        f"Data quality: {assessment.get('data_quality', '-')}",
        f"Notes: {assessment.get('analyst_note', '-')}",
        f"Exposure notes: {_join_values(assessment.get('service_exposure_notes') or [])}",
        "",
        f"JSON Path: {result.get('json_path')}",
        f"Raw Path: {result.get('raw_path')}",
    ]
    return "\n".join(lines)


def render_vessel_anomaly_cli(result: dict) -> str:
    payload = result.get("result", {})
    anomaly = payload.get("anomaly") or {}
    provider_state = (payload.get("provider_states") or {}).get("anomaly") or {}
    ais_gap_provider_state = (payload.get("provider_states") or {}).get("ais_gap") or {}
    ais_gap_analysis = anomaly.get("ais_gap_analysis") or {}
    assessment = payload.get("assessment") or {}
    assessment_notes = assessment.get("assessment_notes") or []
    errors = payload.get("errors") or anomaly.get("errors") or []

    return "\n".join([
        f"Target: {payload.get('target') or payload.get('query') or '-'}",
        f"Target Type: {payload.get('target_type') or '-'}",
        f"Normalized Target: {payload.get('normalized_target') or '-'}",
        f"Recognized: {payload.get('recognized')}",
        f"Metadata Source: {payload.get('metadata_source') or '-'}",
        f"IMO: {payload.get('imo') or '-'}",
        f"MMSI: {payload.get('mmsi') or '-'}",
        f"Vessel Name: {payload.get('vessel_name') or '-'}",
        f"Anomaly Status: {anomaly.get('status') or '-'}",
        f"Anomaly Categories: {_join_values(anomaly.get('anomaly_categories') or [])}",
        f"Data State: {anomaly.get('data_state') or '-'}",
        f"Provider: {provider_state.get('provider') or anomaly.get('provider') or '-'}",
        f"Provider Status: {provider_state.get('provider_status') or anomaly.get('provider_status') or '-'}",
        f"Notes: {_join_values(anomaly.get('notes') or [])}",
        f"Errors: {_join_values([str(e) for e in errors if e])}",
        "",
        "[AIS-Gap Analysis]",
        f"AIS Gap Status: {ais_gap_analysis.get('ais_gap_status') or '-'}",
        f"Gap Threshold: {ais_gap_analysis.get('gap_threshold') or '-'}",
        f"Data Availability: {ais_gap_analysis.get('data_availability') or '-'}",
        f"Timeline Source: {ais_gap_analysis.get('timeline_source') or '-'}",
        f"Last Signal Time: {ais_gap_analysis.get('last_signal_time') or '-'}",
        f"Provider: {ais_gap_provider_state.get('provider') or '-'}",
        f"Provider Status: {ais_gap_provider_state.get('provider_status') or '-'}",
        f"Analysis Notes: {_join_values(ais_gap_analysis.get('analysis_notes') or [])}",
        "",
        "[Assessment]",
        f"Confidence: {assessment.get('confidence', '-')}",
        f"Data quality: {assessment.get('data_quality', '-')}",
        f"Analyst note: {assessment.get('analyst_note', '-')}",
        f"Assessment Notes: {_join_values(assessment_notes)}",
        "",
        f"JSON Path: {result.get('json_path')}",
        f"Raw Path: {result.get('raw_path')}",
    ])
