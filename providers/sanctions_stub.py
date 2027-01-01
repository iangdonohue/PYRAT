def search(query: str) -> dict:
    """
    Stub sanctions provider for development.
    """

    result = {
        "name": query,
        "sanctioned": False,
        "sanctions_source": None,
        "reason": None,
        "listed_entity": None,
        "source_url": None
    }

    raw_text = f"Stub sanctions lookup for {query}"

    return {
        "provider": "sanctions_stub",
        "query": query,
        "result": result,
        "raw_text": raw_text
    }