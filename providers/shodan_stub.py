def search(query: str) -> dict:
    result = {
        "name": query,
        "matches": [
            {
                "ip": "203.0.113.10",
                "port": 443,
                "service": "https",
                "org": "Example Maritime Communications",
                "banner": "Intellian VSAT Terminal",
                "location": "Port Said",
                "source_url": None,
            },
            {
                "ip": "198.51.100.25",
                "port": 8080,
                "service": "http",
                "org": "Example Port Systems",
                "banner": "Marine traffic control interface",
                "location": "Alexandria",
                "source_url": None,
            },
        ],
        "notes": "Stub Shodan result for development",
    }

    raw_text = f"Stub Shodan data for {query}"

    return {
        "provider": "shodan_stub",
        "query": query,
        "result": result,
        "raw_text": raw_text,
    }