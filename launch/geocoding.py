import hashlib
import json
import logging
import ssl
from urllib.parse import urlencode
from urllib.request import urlopen

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"

try:
    import certifi
    _SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    _SSL_CONTEXT = None


def geocode_address(address):
    """Return (lat, lng) for a text address, or None if it can't be found."""
    address = (address or "").strip()
    if not address:
        return None

    api_key = settings.GOOGLE_MAPS_GEOCODING_API_KEY or settings.GOOGLE_MAPS_API_KEY
    if not api_key:
        logger.warning("No Google geocoding API key configured")
        return None

    cache_key = "geocode:" + hashlib.md5(address.lower().encode()).hexdigest()
    cached = cache.get(cache_key)
    if cached == "miss":
        return None
    if cached:
        return tuple(cached)

    url = GEOCODE_URL + "?" + urlencode({"address": address, "key": api_key})
    try:
        with urlopen(url, timeout=10, context=_SSL_CONTEXT) as resp:
            data = json.load(resp)
    except Exception as exc:
        logger.warning("Geocoding request failed for %r: %s", address, exc)
        return None

    status = data.get("status")
    if status == "ZERO_RESULTS":
        cache.set(cache_key, "miss", 60 * 60)  # only cache true misses
        return None
    if status != "OK" or not data.get("results"):
        logger.warning(
            "Geocoding %r returned %s %s",
            address, status, data.get("error_message", ""),
        )
        return None

    loc = data["results"][0]["geometry"]["location"]
    coords = (float(loc["lat"]), float(loc["lng"]))
    cache.set(cache_key, coords, 60 * 60 * 24)
    return coords