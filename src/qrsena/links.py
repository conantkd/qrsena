"""Build and recognize Google review links."""

from __future__ import annotations

import re
from urllib.parse import parse_qs, quote, urlparse

WRITE_REVIEW_URL = "https://search.google.com/local/writereview?placeid={place_id}"

# Place IDs are URL-safe base64-like strings, usually starting with "ChIJ".
_PLACE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{20,}$")


def review_link(place_id: str) -> str:
    """Return the direct "write a review" link for a Google Place ID.

    Find a business's Place ID with Google's Place ID Finder:
    https://developers.google.com/maps/documentation/places/web-service/place-id
    """
    place_id = place_id.strip()
    if not _PLACE_ID_RE.match(place_id):
        raise ValueError(
            f"{place_id!r} does not look like a Google Place ID (for example 'ChIJN1t_tDeuEmsRUsoyG83frY4')."
        )
    return WRITE_REVIEW_URL.format(place_id=quote(place_id, safe=""))


def resolve_link(value: str) -> str:
    """Accept a Place ID or a URL and return the link to encode in the QR.

    - A Place ID becomes a direct review link.
    - Any http(s) URL (g.page/r/.../review, a writereview link, a website) is kept as is.
    """
    value = value.strip()
    if value.startswith(("http://", "https://")):
        return value
    return review_link(value)


def describe_link(url: str) -> str:
    """Classify a link, to warn when it is not a direct review link."""
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if host == "g.page" and parsed.path.rstrip("/").endswith("/review"):
        return "google_review"
    if host == "search.google.com" and "writereview" in parsed.path and "placeid" in parse_qs(parsed.query):
        return "google_review"
    if "google." in host and "/maps" in parsed.path:
        return "google_maps"
    return "other"


_GOOGLE_HOST_RE = re.compile(r"^(?:[a-z0-9-]+\.)*google\.(?:[a-z]{2,3}|co\.[a-z]{2}|com\.[a-z]{2})$")
_GOOGLE_SHORT_HOSTS = {"g.page", "maps.app.goo.gl", "g.co"}


def is_google_link(url: str) -> bool:
    """True if the URL points at a Google domain (g.page, maps.app.goo.gl, *.google.<tld>).

    The public web app only accepts these, so it cannot be used to make QR codes
    that lead to phishing or other unrelated sites.
    """
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or parsed.username or parsed.password or parsed.port:
        return False
    host = (parsed.hostname or "").lower()
    return host in _GOOGLE_SHORT_HOSTS or bool(_GOOGLE_HOST_RE.match(host))
