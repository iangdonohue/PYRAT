LOCAL_PORT_METADATA = {
    "rotterdam": {
        "canonical_name": "rotterdam",
        "country": "Netherlands",
        "region": "South Holland",
        "notes": "Static local metadata entry for second-pass port scaffolding.",
        "aliases": ["port of rotterdam"],
    },
    "singapore": {
        "canonical_name": "singapore",
        "country": "Singapore",
        "region": "Singapore",
        "notes": "Static local metadata entry for second-pass port scaffolding.",
        "aliases": ["port of singapore"],
    },
    "long-beach": {
        "canonical_name": "long-beach",
        "country": "United States",
        "region": "California",
        "notes": "Static local metadata entry for second-pass port scaffolding.",
        "aliases": ["long beach", "long_beach", "port of long beach"],
    },
    "los-angeles": {
        "canonical_name": "los-angeles",
        "country": "United States",
        "region": "California",
        "notes": "Static local metadata entry for second-pass port scaffolding.",
        "aliases": ["los angeles", "los_angeles", "port of los angeles"],
    },
}


def _slugify_port_name(port_name: str) -> str:
    value = (port_name or "").strip().lower().replace("_", " ").replace("-", " ")
    value = " ".join(value.split())
    return value.replace(" ", "-")


def _build_alias_index() -> dict:
    alias_index = {}
    for canonical, entry in LOCAL_PORT_METADATA.items():
        alias_index[_slugify_port_name(canonical)] = canonical
        for alias in entry.get("aliases", []):
            alias_index[_slugify_port_name(alias)] = canonical
    return alias_index


ALIAS_INDEX = _build_alias_index()


def _normalize_port_name(port_name: str) -> str:
    return _slugify_port_name(port_name)


def _resolve_canonical_port_name(port_name: str) -> str:
    normalized = _normalize_port_name(port_name)
    return ALIAS_INDEX.get(normalized, normalized)


def lookup(port_name: str) -> dict:
    normalized = _normalize_port_name(port_name)
    canonical_name = _resolve_canonical_port_name(port_name)
    local_metadata = LOCAL_PORT_METADATA.get(canonical_name)
    recognized = local_metadata is not None

    if recognized:
        country = local_metadata.get("country")
        region = local_metadata.get("region")
        aliases = local_metadata.get("aliases") or []
        notes = local_metadata.get("notes")
        data_state = "local_static"
        metadata_source = "local_registry"
    else:
        country = None
        region = None
        aliases = []
        notes = "Port metadata provider is placeholder-only in this pass."
        data_state = "stub"
        metadata_source = "none"

    return {
        "provider": "port_stub",
        "query": port_name,
        "result": {
            "target_port_name": port_name,
            "normalized_port_name": normalized,
            "canonical_name": canonical_name,
            "recognized": recognized,
            "metadata_source": metadata_source,
            "country": country,
            "region": region,
            "unlocode": None,
            "aliases": aliases,
            "coordinates": {"lat": None, "lon": None},
            "notes": notes,
            "error": None,
            "provider": "port_stub",
            "provider_status": "ok",
            "data_state": data_state,
        },
        "raw_text": (
            f"Stub port lookup for {port_name} "
            f"(normalized: {normalized}, canonical: {canonical_name}, recognized: {recognized})"
        ),
    }
