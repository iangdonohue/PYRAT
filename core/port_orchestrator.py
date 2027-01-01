from pyrat.core.storage import sanitize_filename, save_json, save_text
from pyrat.core.config import get_shodan_api_key
from pyrat.providers.port_stub import lookup as lookup_port_stub
from pyrat.providers.shodan_api import search as shodan_live_search
import socket
import json
from datetime import datetime, timezone


LOCAL_PORT_REGISTRY = {
    "rotterdam": {
        "canonical_name": "rotterdam",
        "country": "Netherlands",
        "region": "South Holland",
        "notes": "Local static registry entry (non-live metadata).",
        "aliases": ["port of rotterdam"],
        "seeded_infrastructure_targets": [
            {"target": "www.portofrotterdam.com", "role": "authority", "priority": 1},
            {"target": "www.portbase.com", "role": "operator", "priority": 2},
            {"target": "www.portxl.org", "role": "public_portal", "priority": 3},
        ],
    },
    "singapore": {
        "canonical_name": "singapore",
        "country": "Singapore",
        "region": "Singapore",
        "notes": "Local static registry entry (non-live metadata).",
        "aliases": ["port of singapore"],
        "seeded_infrastructure_targets": [
            {"target": "www.mpa.gov.sg", "role": "authority", "priority": 1},
            {"target": "www.psa.com", "role": "operator", "priority": 2},
        ],
    },
    "long-beach": {
        "canonical_name": "long-beach",
        "country": "United States",
        "region": "California",
        "notes": "Local static registry entry (non-live metadata).",
        "aliases": ["long beach", "long_beach", "port of long beach"],
        "seeded_infrastructure_targets": [],
    },
    "los-angeles": {
        "canonical_name": "los-angeles",
        "country": "United States",
        "region": "California",
        "notes": "Local static registry entry (non-live metadata).",
        "aliases": ["los angeles", "los_angeles", "port of los angeles"],
        "seeded_infrastructure_targets": [],
    },
}


def _normalize_port_name(port_name: str) -> str:
    value = (port_name or "").strip().lower()
    value = value.replace("_", " ").replace("-", " ")
    value = " ".join(value.split())
    return value.replace(" ", "-")


def _build_alias_index() -> dict:
    alias_index = {}
    for canonical, entry in LOCAL_PORT_REGISTRY.items():
        alias_index[_normalize_port_name(canonical)] = canonical
        for alias in entry.get("aliases", []):
            alias_index[_normalize_port_name(alias)] = canonical
    return alias_index


LOCAL_PORT_ALIAS_INDEX = _build_alias_index()


def _seeded_infra_cache_path(case_manager):
    case_dir = case_manager.get_active_case_dir()
    data_dir = case_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "seeded_infrastructure_last_known_good.json"


def _load_seeded_infra_cache(case_manager) -> dict:
    path = _seeded_infra_cache_path(case_manager)
    if not path.exists():
        return {"version": 1, "records": {}}
    try:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        if isinstance(payload, dict) and isinstance(payload.get("records"), dict):
            return payload
    except Exception:
        pass
    return {"version": 1, "records": {}}


def _save_seeded_infra_cache(case_manager, payload: dict) -> None:
    path = _seeded_infra_cache_path(case_manager)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def _build_seeded_infra_cache_record(port_name: str, seeded_infra: dict) -> dict:
    intel = seeded_infra.get("host_lookup_intelligence") or {}
    return {
        "target_port_name": port_name,
        "seeded_target": seeded_infra.get("seeded_target"),
        "seeded_target_role": seeded_infra.get("successful_seeded_target_role"),
        "resolved_ip": seeded_infra.get("resolved_ip"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "host_lookup_status": seeded_infra.get("host_lookup_status"),
        "host_lookup_total": seeded_infra.get("host_lookup_total"),
        "ports": intel.get("ports") or [],
        "org": intel.get("org"),
        "asn": intel.get("asn"),
        "geo": intel.get("geo") or [],
        "caveat": "Cached last-known-good seeded exploratory correlation; historical signal only and not authoritative ownership attribution.",
    }


def _resolve_local_metadata(port_name: str) -> tuple[str, dict | None]:
    normalized = _normalize_port_name(port_name)
    canonical = LOCAL_PORT_ALIAS_INDEX.get(normalized, normalized)
    return canonical, LOCAL_PORT_REGISTRY.get(canonical)


def _build_shodan_exploratory_query(canonical_name: str, aliases: list[str]) -> str:
    terms = [canonical_name, *(aliases or [])]
    deduped: list[str] = []
    for term in terms:
        text = str(term).strip()
        if not text:
            continue
        if text not in deduped:
            deduped.append(text)

    query_terms = []
    for term in deduped:
        if " " in term:
            query_terms.append(f'"{term}"')
        else:
            query_terms.append(term)

    return " OR ".join(query_terms)


def _run_shodan_exploratory_hook(canonical_name: str, aliases: list[str], debug_log) -> dict:
    query = _build_shodan_exploratory_query(canonical_name, aliases)
    default_caveat = (
        "Exploratory name-based infrastructure search only; results are not authoritative attribution to the port."
    )

    if not query:
        return {
            "provider": "shodan",
            "enabled": False,
            "status": "skipped",
            "data_state": "not_run",
            "error": "empty_query",
            "query": None,
            "results_total": 0,
            "summary": "No exploratory Shodan query terms were available.",
            "caveat": default_caveat,
        }

    api_key = get_shodan_api_key()
    if not api_key:
        return {
            "provider": "shodan",
            "enabled": True,
            "status": "unavailable",
            "data_state": "unavailable",
            "error": "Missing PYRAT_SHODAN_API_KEY/SHODAN_API_KEY",
            "query": query,
            "results_total": 0,
            "summary": "Shodan exploratory hook could not run because API key is missing.",
            "caveat": default_caveat,
        }

    debug_log(f"[port.recon][shodan] exploratory query={query}")
    provider_response = shodan_live_search(query, api_key)
    provider_result = provider_response.get("result", {})
    provider_status = provider_result.get("provider_status", "unknown")
    data_state = provider_result.get("data_state", "unknown")
    error = provider_result.get("error")
    total = int(provider_result.get("total") or 0)

    error_text = str(error or "")
    lowered_error = error_text.lower()

    if provider_status == "error" and (
        "403" in lowered_error or "forbidden" in lowered_error or "access denied" in lowered_error
    ):
        provider_status = "restricted"
        data_state = "access_limited"
        error = "Shodan search endpoint not available with current API key"
        total = 0
        summary = "Exploratory name-based search requires elevated Shodan API access."
        caveat = "Host-level Shodan lookups remain supported; search-based queries are restricted."
    elif provider_status == "ok" and total > 0:
        summary = f"Exploratory name-based Shodan query returned {total} result(s)."
        caveat = default_caveat
    elif provider_status == "ok":
        summary = "Exploratory name-based Shodan query returned no matches."
        caveat = default_caveat
    elif provider_status == "error":
        summary = "Exploratory name-based Shodan query failed."
        caveat = default_caveat
    else:
        summary = "Exploratory name-based Shodan query completed with limited signal."
        caveat = default_caveat

    return {
        "provider": "shodan",
        "enabled": True,
        "status": provider_status,
        "data_state": data_state,
        "error": error,
        "query": query,
        "results_total": total,
        "summary": summary,
        "caveat": caveat,
    }


def _run_seeded_infrastructure_host_lookup(local_metadata: dict | None, debug_log) -> dict:
    def _normalize_seeded_targets(raw_targets: list) -> list[dict]:
        normalized = []
        for idx, item in enumerate(raw_targets or []):
            if isinstance(item, dict):
                target = str(item.get("target") or item.get("hostname") or item.get("domain") or "").strip()
                role = str(item.get("role") or "").strip() or None
                priority = int(item.get("priority") or (idx + 1))
            else:
                target = str(item or "").strip()
                role = None
                priority = idx + 1

            if not target:
                continue

            normalized.append({
                "target": target,
                "role": role,
                "priority": priority,
            })

        normalized.sort(key=lambda x: int(x.get("priority") or 9999))
        return normalized

    def _uniq(values: list[str], limit: int = 8) -> list[str]:
        out: list[str] = []
        for value in values:
            text = str(value or "").strip()
            if not text:
                continue
            if text not in out:
                out.append(text)
            if len(out) >= limit:
                break
        return out

    def _service_summary_rows(matches: list[dict], limit: int = 5) -> list[str]:
        rows: list[str] = []
        for match in (matches or [])[:limit]:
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
            rows.append(f"{port}/{transport} {service} | {details}")
        return rows

    def _build_host_intelligence(provider_result: dict) -> dict:
        matches = provider_result.get("matches") or []
        ports = sorted({m.get("port") for m in matches if m.get("port") is not None})

        hostnames: list[str] = []
        domains: list[str] = []
        transports: list[str] = []
        geos: list[str] = []
        org = None
        asn = None

        for match in matches:
            if not org and match.get("org"):
                org = str(match.get("org"))
            if not asn and match.get("asn"):
                asn = str(match.get("asn"))

            hostnames.extend([str(h) for h in (match.get("hostnames") or []) if h])
            domains.extend([str(d) for d in (match.get("domains") or []) if d])

            transport = match.get("transport") or match.get("protocol")
            if transport:
                transports.append(str(transport))

            geo = match.get("location_label")
            if geo:
                geos.append(str(geo))

        return {
            "ports": ports,
            "org": org,
            "asn": asn,
            "geo": _uniq(geos, limit=4),
            "hostnames": _uniq(hostnames, limit=8),
            "domains": _uniq(domains, limit=8),
            "transport_protocol": _uniq(transports, limit=6),
            "service_summary": _service_summary_rows(matches, limit=5),
        }

    def _classify_host_lookup_status(provider_status: str, error: str | None, total: int) -> tuple[str, bool]:
        status = str(provider_status or "unknown").lower()
        error_text = str(error or "").lower()

        if status == "ok" and total > 0:
            return "success", True
        if status == "ok":
            return "no_data", False
        if status == "error" and (
            "403" in error_text or "forbidden" in error_text or "access denied" in error_text
        ):
            return "access_limited", False
        if status in {"error", "unavailable"}:
            return status, False
        return status, False

    default_caveat = (
        "Seeded exploratory infrastructure correlation only; this does not establish authoritative ownership attribution."
    )
    seeded_target_entries = _normalize_seeded_targets(list((local_metadata or {}).get("seeded_infrastructure_targets") or []))
    seeded_targets = [entry.get("target") for entry in seeded_target_entries if entry.get("target")]

    if not seeded_targets:
        return {
            "enabled": False,
            "status": "no_seeded_target",
            "seeded_target": None,
            "resolved_ip": None,
            "seeded_targets_considered": [],
            "seeded_targets_considered_detailed": [],
            "attempts": [],
            "attempted_targets": [],
            "successful_seeded_target": None,
            "successful_seeded_target_role": None,
            "all_seeded_attempts_failed": None,
            "host_lookup_status": "not_run",
            "data_state": "not_run",
            "summary": "No seeded infrastructure target is configured for this recognized port.",
            "error": None,
            "caveat": default_caveat,
            "host_lookup_total": 0,
            "host_lookup_intelligence": {
                "ports": [],
                "org": None,
                "asn": None,
                "geo": [],
                "hostnames": [],
                "domains": [],
                "transport_protocol": [],
                "service_summary": [],
            },
        }

    api_key = get_shodan_api_key()
    if not api_key:
        return {
            "enabled": True,
            "status": "unavailable",
            "seeded_target": None,
            "resolved_ip": None,
            "seeded_targets_considered": seeded_targets,
            "seeded_targets_considered_detailed": seeded_target_entries,
            "attempts": [],
            "attempted_targets": [],
            "successful_seeded_target": None,
            "successful_seeded_target_role": None,
            "all_seeded_attempts_failed": None,
            "host_lookup_status": "unavailable",
            "data_state": "unavailable",
            "summary": "Seeded infrastructure targets are configured, but Shodan host lookups could not run because API key is missing.",
            "error": "Missing PYRAT_SHODAN_API_KEY/SHODAN_API_KEY",
            "caveat": default_caveat,
            "host_lookup_total": 0,
            "host_lookup_intelligence": {
                "ports": [],
                "org": None,
                "asn": None,
                "geo": [],
                "hostnames": [],
                "domains": [],
                "transport_protocol": [],
                "service_summary": [],
            },
        }

    attempts: list[dict] = []
    successful_payload: dict | None = None
    final_attempt_payload: dict | None = None

    for target_entry in seeded_target_entries:
        seeded_target = target_entry.get("target")
        seeded_role = target_entry.get("role")
        debug_log(f"[port.recon][seeded_infra] target={seeded_target}")
        attempt = {
            "target": seeded_target,
            "role": seeded_role,
            "resolved_ip": None,
            "host_lookup_status": "not_run",
            "data_state": "not_run",
            "host_lookup_total": 0,
            "error": None,
            "summary": "Target not attempted.",
        }

        try:
            resolved_ip = socket.gethostbyname(seeded_target)
            attempt["resolved_ip"] = resolved_ip
        except Exception as e:
            attempt["host_lookup_status"] = "resolution_failed"
            attempt["data_state"] = "error"
            attempt["error"] = str(e)
            attempt["summary"] = "Seeded target DNS resolution failed; host lookup not run."
            attempts.append(attempt)
            final_attempt_payload = attempt
            continue

        debug_log(f"[port.recon][seeded_infra] resolved_ip={resolved_ip}")
        provider_response = shodan_live_search(resolved_ip, api_key)
        provider_result = provider_response.get("result", {})
        provider_status = provider_result.get("provider_status", "unknown")
        data_state = provider_result.get("data_state", "unknown")
        error = provider_result.get("error")
        total = int(provider_result.get("total") or 0)

        attempt["host_lookup_status"] = provider_status
        attempt["data_state"] = data_state
        attempt["host_lookup_total"] = total
        attempt["error"] = error

        classified_status, is_useful_success = _classify_host_lookup_status(provider_status, error, total)
        attempt["host_lookup_status"] = classified_status

        if is_useful_success:
            attempt["summary"] = f"Seeded target host lookup returned {total} result(s)."
            attempts.append(attempt)
            successful_payload = {
                "seeded_target": seeded_target,
                "successful_seeded_target_role": seeded_role,
                "resolved_ip": resolved_ip,
                "host_lookup_status": classified_status,
                "data_state": data_state,
                "error": error,
                "host_lookup_total": total,
                "host_lookup_intelligence": _build_host_intelligence(provider_result),
                "status": "ok",
                "summary": f"Seeded infrastructure host lookup succeeded using '{seeded_target}' with {total} result(s).",
            }
            break
        elif classified_status == "no_data":
            attempt["summary"] = "Seeded target host lookup returned 0 results; continuing to next seeded target."
        elif classified_status == "access_limited":
            attempt["summary"] = "Seeded target host lookup is access-limited with current API key; continuing to next seeded target when available."
        elif classified_status in {"error", "unavailable"}:
            attempt["summary"] = "Seeded target host lookup failed; continuing to next seeded target when available."
        else:
            attempt["summary"] = "Seeded target host lookup produced limited signal; continuing to next seeded target when available."

        attempts.append(attempt)
        final_attempt_payload = attempt

    empty_intel = {
        "ports": [],
        "org": None,
        "asn": None,
        "geo": [],
        "hostnames": [],
        "domains": [],
        "transport_protocol": [],
        "service_summary": [],
    }

    if successful_payload is not None:
        return {
            "enabled": True,
            "status": successful_payload.get("status"),
            "seeded_target": successful_payload.get("seeded_target"),
            "resolved_ip": successful_payload.get("resolved_ip"),
            "seeded_targets_considered": seeded_targets,
            "seeded_targets_considered_detailed": seeded_target_entries,
            "attempts": attempts,
            "attempted_targets": [a.get("target") for a in attempts if a.get("target")],
            "successful_seeded_target": successful_payload.get("seeded_target"),
            "successful_seeded_target_role": successful_payload.get("successful_seeded_target_role"),
            "all_seeded_attempts_failed": False,
            "host_lookup_status": successful_payload.get("host_lookup_status"),
            "data_state": successful_payload.get("data_state"),
            "summary": successful_payload.get("summary"),
            "error": successful_payload.get("error"),
            "caveat": default_caveat,
            "host_lookup_total": successful_payload.get("host_lookup_total"),
            "host_lookup_intelligence": successful_payload.get("host_lookup_intelligence") or empty_intel,
        }

    failed_summary = "All seeded infrastructure target attempts failed or returned no usable host results."
    failed_status = str((final_attempt_payload or {}).get("host_lookup_status") or "error")
    failed_data_state = str((final_attempt_payload or {}).get("data_state") or "error")
    failed_error = (final_attempt_payload or {}).get("error")

    return {
        "enabled": True,
        "status": "all_failed",
        "seeded_target": (final_attempt_payload or {}).get("target"),
        "resolved_ip": (final_attempt_payload or {}).get("resolved_ip"),
        "seeded_targets_considered": seeded_targets,
        "seeded_targets_considered_detailed": seeded_target_entries,
        "attempts": attempts,
        "attempted_targets": [a.get("target") for a in attempts if a.get("target")],
        "successful_seeded_target": None,
        "successful_seeded_target_role": None,
        "all_seeded_attempts_failed": True,
        "host_lookup_status": failed_status,
        "data_state": failed_data_state,
        "summary": failed_summary,
        "error": failed_error,
        "caveat": default_caveat,
        "host_lookup_total": int((final_attempt_payload or {}).get("host_lookup_total") or 0),
        "host_lookup_intelligence": empty_intel,
    }


def _interpret_seeded_infrastructure_correlation(seeded_infra: dict) -> list[str]:
    notes: list[str] = []
    status = str(seeded_infra.get("status") or seeded_infra.get("host_lookup_status") or "").lower()
    intel = seeded_infra.get("host_lookup_intelligence") or {}
    org = str(intel.get("org") or "")
    service_rows = [str(row) for row in (intel.get("service_summary") or []) if row]

    if status == "ok":
        notes.append(
            "Seeded exploratory host correlation succeeded; treat this as directional signal only, not proof of ownership."
        )

        cdn_edge_indicators = ["cloudflare", "cdn", "edge", "cloudfront", "akamai", "fastly"]
        combined_text = " ".join([org, *service_rows]).lower()
        if any(token in combined_text for token in cdn_edge_indicators):
            notes.append(
                "Observed infrastructure appears CDN/edge-hosted; this may reflect delivery/hosting layers rather than directly owned port infrastructure."
            )

        notes.append(
            "Attribution confidence remains limited even when host correlation succeeds; corroborate with independent infrastructure evidence."
        )
    elif status in {"error", "unavailable", "all_failed"}:
        notes.append(
            "Seeded exploratory host correlation attempt did not yield usable host results; further validation is needed."
        )
        notes.append(
            "Attribution confidence remains limited; do not treat this path as authoritative ownership evidence."
        )
    elif status == "not_run":
        notes.append(
            "No seeded exploratory host correlation was attempted because the target was not recognized in the local registry."
        )
        notes.append(
            "Attribution confidence remains limited; no host-level seeded correlation signal is available for this target."
        )
    else:
        notes.append(
            "Seeded exploratory host correlation completed with limited signal; attribution confidence remains limited."
        )

    return notes


def orchestrate_port_lookup(case_manager, port_name: str, debug: bool = False) -> dict:
    def debug_log(message: str) -> None:
        if debug:
            print(message)

    debug_log(f"[port.lookup] target={port_name}")
    provider_response = lookup_port_stub(port_name)
    debug_log("[port.lookup] provider=port_stub")

    provider_port_data = provider_response.get("result", {})
    canonical_name, local_metadata = _resolve_local_metadata(port_name)
    normalized_name = _normalize_port_name(port_name)
    recognized = local_metadata is not None

    if recognized:
        metadata_source = "local_registry"
        data_state = "local_static"
        country = local_metadata.get("country")
        region = local_metadata.get("region")
        aliases = local_metadata.get("aliases") or []
        seeded_infrastructure_targets = local_metadata.get("seeded_infrastructure_targets") or []
        notes = local_metadata.get("notes")
    else:
        metadata_source = "none"
        data_state = provider_port_data.get("data_state", "stub")
        country = provider_port_data.get("country")
        region = provider_port_data.get("region")
        aliases = provider_port_data.get("aliases") or []
        seeded_infrastructure_targets = []
        notes = provider_port_data.get("notes") or "Port metadata provider is placeholder-only in this pass."

    port_data = {
        **provider_port_data,
        "target_port_name": provider_port_data.get("target_port_name") or port_name,
        "normalized_port_name": normalized_name,
        "canonical_name": canonical_name,
        "recognized": recognized,
        "metadata_source": metadata_source,
        "country": country,
        "region": region,
        "aliases": aliases,
        "seeded_infrastructure_targets": seeded_infrastructure_targets,
        "notes": notes,
        "data_state": data_state,
    }

    if recognized:
        confidence = "moderate"
        data_quality = "local_static"
        analyst_note = "Port matched a small local static metadata registry."
        assessment_notes = [
            "Recognition is based on a local static registry only.",
            "Metadata is not a live source and should be treated as scaffold context.",
        ]
    else:
        confidence = "low"
        data_quality = "stub"
        analyst_note = "Port is unrecognized in local static metadata; stub fallback remains active."
        assessment_notes = [
            "Normalization and alias resolution ran, but no local metadata entry matched.",
            "No live external provider lookups are performed in this pass.",
        ]

    summary = {
        "target_port_name": port_data.get("target_port_name") or port_name,
        "normalized_port_name": port_data.get("normalized_port_name"),
        "canonical_name": port_data.get("canonical_name"),
        "recognized": recognized,
        "metadata_source": port_data.get("metadata_source"),
        "country": port_data.get("country"),
        "region": port_data.get("region"),
    }
    result = {
        "query": port_name,
        "mode": "lookup",
        "debug": {"enabled": debug},
        "summary": summary,
        "port": port_data,
        "provider_states": {
            "port_lookup": {
                "provider": port_data.get("provider", "port_stub"),
                "provider_status": port_data.get("provider_status", "unknown"),
                "data_state": port_data.get("data_state", "unknown"),
                "error": port_data.get("error"),
            }
        },
        "assessment": {
            "confidence": confidence,
            "data_quality": data_quality,
            "analyst_note": analyst_note,
            "assessment_notes": assessment_notes,
        },
        "errors": [port_data.get("error")] if port_data.get("error") else [],
    }

    base = f"port_lookup_{sanitize_filename(port_name)}"
    debug_log(f"[port.lookup] writing report base={base}")

    return {
        "json_path": str(save_json(case_manager, base + ".json", result)),
        "raw_path": str(save_text(case_manager, base + ".txt", provider_response.get("raw_text", ""))),
        "summary": summary,
        "result": result,
    }


def orchestrate_port_recon(case_manager, port_name: str, debug: bool = False) -> dict:
    def debug_log(message: str) -> None:
        if debug:
            print(message)

    debug_log(f"[port.recon] target={port_name}")
    debug_log("[port.recon] stage=lookup")
    lookup_payload = orchestrate_port_lookup(case_manager, port_name, debug=debug).get("result", {})
    port_data = lookup_payload.get("port", {})
    canonical_name = str(port_data.get("canonical_name") or _normalize_port_name(port_name))

    cache_payload = _load_seeded_infra_cache(case_manager)
    cache_records = cache_payload.get("records") or {}
    cached_last_known_good = cache_records.get(canonical_name)

    debug_log("[port.recon] stage=provider_placeholders")
    recognized = bool(port_data.get("recognized"))

    if recognized:
        debug_log("[port.recon] stage=shodan_exploratory_hook")
        shodan_hook = _run_shodan_exploratory_hook(
            canonical_name=port_data.get("canonical_name") or "",
            aliases=port_data.get("aliases") or [],
            debug_log=debug_log,
        )
        debug_log("[port.recon] stage=seeded_infrastructure_host_lookup")
        seeded_infra = _run_seeded_infrastructure_host_lookup(local_metadata=LOCAL_PORT_REGISTRY.get(port_data.get("canonical_name")), debug_log=debug_log)
    else:
        shodan_hook = {
            "provider": "shodan",
            "enabled": False,
            "status": "not_run",
            "data_state": "not_implemented",
            "error": None,
            "query": None,
            "results_total": 0,
            "summary": "Exploratory Shodan hook runs only for recognized local-registry ports.",
            "caveat": "No exploratory Shodan query was run for this target.",
        }
        seeded_infra = {
            "enabled": False,
            "status": "not_run",
            "seeded_target": None,
            "resolved_ip": None,
            "seeded_targets_considered": [],
            "seeded_targets_considered_detailed": [],
            "attempts": [],
            "attempted_targets": [],
            "successful_seeded_target": None,
            "successful_seeded_target_role": None,
            "all_seeded_attempts_failed": None,
            "host_lookup_status": "not_run",
            "data_state": "not_run",
            "summary": "Seeded infrastructure host lookup runs only for recognized local-registry ports.",
            "error": None,
            "caveat": "No seeded exploratory infrastructure correlation was run for this target.",
            "host_lookup_total": 0,
            "host_lookup_intelligence": {
                "ports": [],
                "org": None,
                "asn": None,
                "geo": [],
                "hostnames": [],
                "domains": [],
                "transport_protocol": [],
                "service_summary": [],
            },
        }

    if recognized and str(seeded_infra.get("host_lookup_status") or "").lower() == "success":
        cached_last_known_good = _build_seeded_infra_cache_record(port_name=canonical_name, seeded_infra=seeded_infra)
        cache_records[canonical_name] = cached_last_known_good
        cache_payload["records"] = cache_records
        _save_seeded_infra_cache(case_manager, cache_payload)
        seeded_infra["cache_status"] = "updated_from_live_success"
    elif cached_last_known_good:
        seeded_infra["cache_status"] = "loaded_last_known_good"
    else:
        seeded_infra["cache_status"] = "none"

    seeded_infra["last_known_good_cached"] = cached_last_known_good

    seeded_infra_interpretation = _interpret_seeded_infrastructure_correlation(seeded_infra)

    if recognized:
        confidence = "moderate"
        data_quality = "local_static"
        analyst_note = "Port recon includes matched local static metadata and scaffolded provider states."
        assessment_notes = [
            "Port name matched a local static registry entry after normalization/alias resolution.",
            "Infrastructure/Shodan hook remains scaffold-only in this pass.",
        ]
    else:
        confidence = "low"
        data_quality = "stub"
        analyst_note = "Port recon is still scaffolded; local registry did not recognize this target."
        assessment_notes = [
            "No local static metadata match found for the normalized target.",
            "Infrastructure/Shodan hook remains scaffold-only in this pass.",
        ]

    recon_result = {
        "query": port_name,
        "mode": "recon",
        "debug": {"enabled": debug},
        "target_port_name": port_data.get("target_port_name") or port_name,
        "normalized_port_name": port_data.get("normalized_port_name"),
        "canonical_name": port_data.get("canonical_name"),
        "recognized": recognized,
        "metadata_source": port_data.get("metadata_source"),
        "port": port_data,
        "provider_states": {
            **(lookup_payload.get("provider_states") or {}),
            "shodan": {
                "provider": "shodan",
                "provider_status": shodan_hook.get("status"),
                "data_state": shodan_hook.get("data_state"),
                "error": shodan_hook.get("error"),
            },
            "shodan_host_lookup": {
                "provider": "shodan",
                "provider_status": seeded_infra.get("host_lookup_status"),
                "data_state": seeded_infra.get("data_state"),
                "error": seeded_infra.get("error"),
            },
        },
        "infrastructure_hook": {
            "hook_name": "shodan_port_infra",
            "enabled": bool(seeded_infra.get("enabled")),
            "status": seeded_infra.get("status"),
            "notes": "Seeded exploratory infrastructure correlation via host-based Shodan lookup when a target is configured.",
        },
        "shodan_hook": {
            "enabled": bool(shodan_hook.get("enabled")),
            "status": shodan_hook.get("status"),
            "data_state": shodan_hook.get("data_state"),
            "provider": shodan_hook.get("provider"),
            "query": shodan_hook.get("query"),
            "results_total": shodan_hook.get("results_total"),
            "summary": shodan_hook.get("summary"),
            "caveat": shodan_hook.get("caveat"),
            "error": shodan_hook.get("error"),
            "notes": "Port-level exploratory Shodan hook.",
        },
        "seeded_infrastructure": {
            "enabled": bool(seeded_infra.get("enabled")),
            "status": seeded_infra.get("status"),
            "seeded_target": seeded_infra.get("seeded_target"),
            "resolved_ip": seeded_infra.get("resolved_ip"),
            "seeded_targets_considered": seeded_infra.get("seeded_targets_considered") or [],
            "seeded_targets_considered_detailed": seeded_infra.get("seeded_targets_considered_detailed") or [],
            "attempts": seeded_infra.get("attempts") or [],
            "attempted_targets": seeded_infra.get("attempted_targets") or [],
            "successful_seeded_target": seeded_infra.get("successful_seeded_target"),
            "successful_seeded_target_role": seeded_infra.get("successful_seeded_target_role"),
            "all_seeded_attempts_failed": seeded_infra.get("all_seeded_attempts_failed"),
            "cache_status": seeded_infra.get("cache_status"),
            "last_known_good_cached": seeded_infra.get("last_known_good_cached"),
            "host_lookup_status": seeded_infra.get("host_lookup_status"),
            "host_lookup_total": seeded_infra.get("host_lookup_total"),
            "host_lookup_intelligence": seeded_infra.get("host_lookup_intelligence") or {},
            "summary": seeded_infra.get("summary"),
            "caveat": seeded_infra.get("caveat"),
            "error": seeded_infra.get("error"),
            "interpretation": seeded_infra_interpretation,
            "notes": "Seeded exploratory infrastructure correlation path using Shodan host lookup.",
        },
        "assessment": {
            "confidence": confidence,
            "data_quality": data_quality,
            "analyst_note": analyst_note,
            "assessment_notes": [
                *assessment_notes,
                shodan_hook.get("summary"),
                shodan_hook.get("caveat"),
                seeded_infra.get("summary"),
                seeded_infra.get("caveat"),
                *seeded_infra_interpretation,
            ],
        },
        "errors": lookup_payload.get("errors") or [],
    }

    base = f"port_recon_{sanitize_filename(port_name)}"
    debug_log(f"[port.recon] writing report base={base}")

    return {
        "json_path": str(save_json(case_manager, base + ".json", recon_result)),
        "raw_path": str(
            save_text(
                case_manager,
                base + ".txt",
                "\n".join(
                    [
                        f"Port Recon Report for: {port_name}",
                        f"Shodan exploratory status: {shodan_hook.get('status')}",
                        f"Shodan exploratory query: {shodan_hook.get('query')}",
                        f"Shodan exploratory results_total: {shodan_hook.get('results_total')}",
                        f"Shodan caveat: {shodan_hook.get('caveat')}",
                        f"Seeded infrastructure target: {seeded_infra.get('seeded_target')}",
                        f"Seeded targets considered: {', '.join([str(t) for t in (seeded_infra.get('seeded_targets_considered') or [])])}",
                        f"Seeded targets attempted: {', '.join([str(t) for t in (seeded_infra.get('attempted_targets') or [])])}",
                        f"Successful seeded target: {seeded_infra.get('successful_seeded_target')}",
                        f"Successful seeded target role: {seeded_infra.get('successful_seeded_target_role')}",
                        f"All seeded attempts failed: {seeded_infra.get('all_seeded_attempts_failed')}",
                        f"Seeded cache status: {seeded_infra.get('cache_status')}",
                        f"Cached last-known-good timestamp: {(seeded_infra.get('last_known_good_cached') or {}).get('timestamp_utc')}",
                        f"Cached seeded target: {(seeded_infra.get('last_known_good_cached') or {}).get('seeded_target')}",
                        f"Cached seeded target role: {(seeded_infra.get('last_known_good_cached') or {}).get('seeded_target_role')}",
                        f"Cached resolved IP: {(seeded_infra.get('last_known_good_cached') or {}).get('resolved_ip')}",
                        f"Cached host lookup status: {(seeded_infra.get('last_known_good_cached') or {}).get('host_lookup_status')}",
                        f"Cached ports: {', '.join([str(p) for p in (((seeded_infra.get('last_known_good_cached') or {}).get('ports')) or [])])}",
                        f"Cached org: {(seeded_infra.get('last_known_good_cached') or {}).get('org')}",
                        f"Cached ASN: {(seeded_infra.get('last_known_good_cached') or {}).get('asn')}",
                        f"Cached geo: {', '.join([str(g) for g in (((seeded_infra.get('last_known_good_cached') or {}).get('geo')) or [])])}",
                        f"Resolved infrastructure IP: {seeded_infra.get('resolved_ip')}",
                        f"Shodan host lookup status: {seeded_infra.get('host_lookup_status')}",
                        f"Host lookup ports: {', '.join([str(p) for p in ((seeded_infra.get('host_lookup_intelligence') or {}).get('ports') or [])])}",
                        f"Host lookup org: {(seeded_infra.get('host_lookup_intelligence') or {}).get('org')}",
                        f"Host lookup ASN: {(seeded_infra.get('host_lookup_intelligence') or {}).get('asn')}",
                        f"Host lookup geo: {', '.join([str(g) for g in ((seeded_infra.get('host_lookup_intelligence') or {}).get('geo') or [])])}",
                        f"Host lookup hostnames: {', '.join([str(h) for h in ((seeded_infra.get('host_lookup_intelligence') or {}).get('hostnames') or [])])}",
                        f"Host lookup domains: {', '.join([str(d) for d in ((seeded_infra.get('host_lookup_intelligence') or {}).get('domains') or [])])}",
                        f"Host lookup transport/protocol: {', '.join([str(t) for t in ((seeded_infra.get('host_lookup_intelligence') or {}).get('transport_protocol') or [])])}",
                        f"Host lookup services: {' || '.join([str(s) for s in ((seeded_infra.get('host_lookup_intelligence') or {}).get('service_summary') or [])])}",
                        f"Host lookup summary: {seeded_infra.get('summary')}",
                        f"Infrastructure interpretation: {' || '.join(seeded_infra_interpretation)}",
                        f"Infrastructure caveat: {seeded_infra.get('caveat')}",
                    ]
                ),
            )
        ),
        "summary": {
            "target_port_name": recon_result.get("target_port_name"),
            "normalized_port_name": recon_result.get("normalized_port_name"),
            "canonical_name": recon_result.get("canonical_name"),
            "recognized": recon_result.get("recognized"),
            "metadata_source": recon_result.get("metadata_source"),
            "country": port_data.get("country"),
            "region": port_data.get("region"),
        },
        "result": recon_result,
    }
