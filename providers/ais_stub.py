def search(query: str) -> dict:
    result = {
        "name": query,
        "imo": None,
        "mmsi": "123456789",
        "lat": 25.7617,
        "lon": -80.1918,
        "speed": 12.5,
        "course": 270,
        "heading": 270,
        "destination": "Port Said",
        "last_seen": "2026-03-09T00:00:00Z",
        "source_url": None,
    }

    raw_text = f"Stub AIS data for {query}"

    return {
        "provider": "ais_stub",
        "query": query,
        "result": result,
        "raw_text": raw_text,
    }