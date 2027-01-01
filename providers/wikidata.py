import json
import os
import re
from datetime import datetime, timezone
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .wikipedia import article_url


class ReferenceError(Exception):
    """A public reference could not be retrieved or matched."""


def lookup_reference(qid: str) -> dict:
    """Read one Wikidata item by exact ID, without name guessing."""
    qid = qid.strip().upper()
    if not re.fullmatch(r"Q[1-9][0-9]{0,11}", qid):
        raise ReferenceError("Expected a Wikidata item ID such as Q3964.")
    contact = os.getenv("PYRAT_WIKIMEDIA_CONTACT", "").strip()
    if contact and (not contact.isascii() or not contact.isprintable()):
        raise ReferenceError("Use a single printable ASCII contact URL or address.")
    agent = "PYRAT/0.1 (interactive maritime reference" + (f"; {contact}" if contact else "") + ")"
    url = f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json"
    request = Request(url, headers={"User-Agent": agent, "Accept": "application/json"})
    try:
        with urlopen(request, timeout=15) as response:
            data = json.load(response)
    except HTTPError as exc:
        if exc.code == 404:
            raise ReferenceError(f"No Wikidata item found for {qid}.") from None
        if exc.code in (429, 503):
            wait = exc.headers.get("Retry-After")
            hint = f"Wait {wait} seconds." if wait and wait.isdecimal() else "Try again later."
            raise ReferenceError(f"Wikidata busy or rate limited ({exc.code}). {hint}") from None
        raise ReferenceError(f"Wikidata returned HTTP {exc.code}. Check API access.") from None
    except TimeoutError:
        raise ReferenceError("Wikidata timed out. Try again later.") from None
    except (OSError, HTTPException) as exc:
        if isinstance(getattr(exc, "reason", None), TimeoutError):
            raise ReferenceError("Wikidata timed out. Try again later.") from None
        raise ReferenceError("Cannot reach Wikidata. Check network and TLS access.") from None
    except ValueError:
        raise ReferenceError("Wikidata did not return valid JSON.") from None

    try:
        item = data["entities"][qid]
        if item["id"] != qid:
            raise ReferenceError("Wikidata returned a different item ID.")
        name = item["labels"]["en"]["value"]
        description = item.get("descriptions", {}).get("en", {}).get("value")
        title = item.get("sitelinks", {}).get("enwiki", {}).get("title")
        if not name or not all(isinstance(v, str) and v.isprintable()
                               for v in (name, description, title) if v is not None):
            raise ValueError
    except (KeyError, TypeError, AttributeError, ValueError):
        raise ReferenceError(f"No usable English record for {qid}.") from None
    return {
        "provider": "Wikidata",
        "wikidata_id": qid,
        "name": name,
        "description": description,
        "source_url": f"https://www.wikidata.org/wiki/{qid}",
        "wikipedia_url": article_url(title) if title else None,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }

def search(query: str) -> dict:
    import requests
    url = "https://query.wikidata.org/sparql"

    headers = {
        "User-Agent": "PyRat/0.1 (contact: none)",
        "Accept": "application/sparql-results+json",
    }

    timeout = 20

    query_string = """
    SELECT ?item ?itemLabel ?itemDescription WHERE {
      ?item rdfs:label "%s"@en.
      SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
    }
    LIMIT 1
    """ % query

    response = requests.get(
        url,
        headers=headers,
        params={"query": query_string, "format": "json"},
        timeout=timeout,
    )

    data = response.json()
    bindings = data.get("results", {}).get("bindings", [])

    if not bindings:
        return {
            "provider": "wikidata",
            "query": query,
            "result": {
                "name": None,
                "imo": None,
                "mmsi": None,
                "flag": None,
                "wikidata_id": None,
                "description": None,
                "source_url": None,
            },
            "raw_text": f"No Wikidata result found for query: {query}",
        }

    first = bindings[0]
    item_url = first.get("item", {}).get("value")
    qid = item_url.rsplit("/", 1)[-1] if item_url else None

    return {
        "provider": "wikidata",
        "query": query,
        "result": {
            "name": first.get("itemLabel", {}).get("value"),
            "imo": None,
            "mmsi": None,
            "flag": None,
            "wikidata_id": qid,
            "description": first.get("itemDescription", {}).get("value"),
            "source_url": item_url,
        },
        "raw_text": str(data),
    }
