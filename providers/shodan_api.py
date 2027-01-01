import ipaddress

import shodan


def _short_banner_summary(banner: str | None, max_len: int = 120) -> str | None:
    if not banner:
        return None

    lines = [line.strip() for line in str(banner).splitlines() if line and line.strip()]
    if not lines:
        return None

    summary = " ".join(lines[:2]).strip()
    if len(summary) > max_len:
        return summary[: max_len - 3].rstrip() + "..."
    return summary


def _is_ip_target(query: str) -> bool:
    try:
        ipaddress.ip_address(query.strip())
        return True
    except ValueError:
        return False


def _normalize_match(item: dict) -> dict:
    location = item.get("location") or {}
    city = location.get("city")
    region = location.get("region_code")
    country = location.get("country_name")
    location_parts = [part for part in [city, region, country] if part]

    return {
        "ip": item.get("ip_str") or item.get("ip"),
        "ip_str": item.get("ip_str") or item.get("ip"),
        "port": item.get("port"),
        "transport": item.get("transport"),
        "protocol": item.get("_shodan", {}).get("protocol") or item.get("transport"),
        "service": item.get("_shodan", {}).get("module") or item.get("service"),
        "product": item.get("product"),
        "version": item.get("version"),
        "org": item.get("org"),
        "asn": item.get("asn"),
        "hostnames": item.get("hostnames") or [],
        "domains": item.get("domains") or [],
        "tags": item.get("tags") or [],
        "location": {
            "city": city,
            "region": region,
            "country": country,
            "lat": location.get("latitude"),
            "lon": location.get("longitude"),
        },
        "location_label": ", ".join(location_parts) if location_parts else None,
        "banner_summary": _short_banner_summary(item.get("data")),
        "banner": item.get("data"),
    }


def _build_host_matches(host_data: dict) -> list[dict]:
    host_entries = host_data.get("data") or []
    base_location = host_data.get("location") or {}

    matches = []
    for entry in host_entries:
        merged = {
            **entry,
            "ip_str": host_data.get("ip_str") or entry.get("ip_str"),
            "org": host_data.get("org") or entry.get("org"),
            "asn": host_data.get("asn") or entry.get("asn"),
            "hostnames": host_data.get("hostnames") or entry.get("hostnames") or [],
            "domains": host_data.get("domains") or entry.get("domains") or [],
            "tags": host_data.get("tags") or entry.get("tags") or [],
            "location": host_data.get("location") or entry.get("location") or {},
        }
        matches.append(_normalize_match(merged))

    if not matches:
        matches.append(
            _normalize_match(
                {
                    "ip_str": host_data.get("ip_str"),
                    "org": host_data.get("org"),
                    "asn": host_data.get("asn"),
                    "hostnames": host_data.get("hostnames") or [],
                    "domains": host_data.get("domains") or [],
                    "tags": host_data.get("tags") or [],
                    "location": base_location,
                }
            )
        )

    return matches


def _as_error(query: str, notes: str, error: str, route: str) -> dict:
    return {
        "provider": "shodan",
        "query": query,
        "result": {
            "name": query,
            "matches": [],
            "total": 0,
            "ports": [],
            "services": [],
            "notes": notes,
            "error": error,
            "provider": "shodan",
            "provider_status": "error",
            "data_state": "error",
            "route": route,
        },
        "raw_text": f"Shodan lookup failed for {query} via {route}: {error}",
    }


def search(query: str, api_key: str) -> dict:
    route = "host" if _is_ip_target(query) else "search"

    try:
        api = shodan.Shodan(api_key)
    except Exception as e:
        return _as_error(query, "Shodan client initialization failed", str(e), route)

    try:
        if route == "host":
            host_data = api.host(query.strip())
            normalized_matches = _build_host_matches(host_data)
            total = len(normalized_matches)
        else:
            search_data = api.search(query)
            normalized_matches = [_normalize_match(item) for item in search_data.get("matches", [])]
            total = search_data.get("total", len(normalized_matches))
    except shodan.APIError as e:
        return _as_error(query, "Shodan provider request failed", str(e), route)
    except Exception as e:
        return _as_error(query, "Unexpected Shodan provider error", str(e), route)

    ports = sorted({m.get("port") for m in normalized_matches if m.get("port") is not None})
    services = sorted({m.get("service") for m in normalized_matches if m.get("service")})

    return {
        "provider": "shodan",
        "query": query,
        "result": {
            "name": query,
            "matches": normalized_matches,
            "total": total,
            "ports": ports,
            "services": services,
            "notes": "Shodan live provider result",
            "error": None,
            "provider": "shodan",
            "provider_status": "ok",
            "data_state": "real",
            "route": route,
        },
        "raw_text": f"Shodan live lookup for {query} via {route}. Matches returned: {len(normalized_matches)}",
    }
