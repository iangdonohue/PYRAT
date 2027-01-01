import random
import string

def search(query: str) -> dict:
    """
    Perform a stub search for vessel information.

    Args:
        query (str): The query to search for.

    Returns:
        dict: A dictionary containing the search result.
    """
    name = f"Vessel {random.choice(string.ascii_uppercase)}{random.randint(1, 100)}"
    result = {"name": name, "imo": None, "mmsi": None, "flag": None}
    raw_text = f"stub provider output for '{query}':\nName: {name}"
    return {
        "provider": "stub",
        "query": query,
        "result": result,
        "raw_text": raw_text
    }