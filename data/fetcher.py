"""Fetch and parse live TLE catalogs from CelesTrak.

The app keeps the raw TLE records lightweight and only loads the first few
hundred objects so the Streamlit deployment remains responsive.
"""

from __future__ import annotations

from typing import List
from datetime import datetime, timezone

import requests
import streamlit as st
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DEFAULT_TLE_URL = "https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=tle"
FALLBACK_TLE_URLS = [
    "https://www.celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=tle",
    "https://celestrak.org/NORAD/elements/gp.php?GROUP=stations&FORMAT=tle",
    "https://www.celestrak.org/NORAD/elements/gp.php?GROUP=stations&FORMAT=tle",
    "https://celestrak.org/NORAD/elements/gp.php?GROUP=visual&FORMAT=tle",
    "https://www.celestrak.org/NORAD/elements/gp.php?GROUP=visual&FORMAT=tle",
]

# Required headers for CelesTrak text endpoints.
HEADERS = {
    "User-Agent": "OrbitGuard/1.0 (+https://celestrak.org)",
    "Accept": "text/plain, */*",
}


def _normalize_lines(raw_text: str) -> List[str]:
    """Remove blank lines and trailing whitespace from TLE text."""

    return [line.rstrip() for line in raw_text.splitlines() if line.strip()]


def _build_retry_session() -> requests.Session:
    """Create a requests session with conservative retries and backoff."""

    session = requests.Session()
    retry = Retry(
        total=3,
        connect=3,
        read=3,
        status=3,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def _parse_tle_catalog(raw_text: str, limit: int) -> list[dict[str, str]]:
    """Parse raw TLE text into structured object records."""

    lines = _normalize_lines(raw_text)
    catalog: list[dict[str, str]] = []
    for index in range(0, len(lines) - 2, 3):
        if len(catalog) >= limit:
            break

        name, line1, line2 = lines[index : index + 3]
        if not (line1.startswith("1 ") and line2.startswith("2 ")):
            continue

        catalog.append({"name": name.strip(), "line1": line1.strip(), "line2": line2.strip()})
    return catalog


@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_tle_catalog_cached(url: str, limit: int) -> list[dict[str, str]]:
    """Fetch one TLE URL and cache only successful, non-empty catalogs."""

    with _build_retry_session() as session:
        response = session.get(url, headers=HEADERS, timeout=(10, 35))
        response.raise_for_status()

    catalog = _parse_tle_catalog(response.text, limit)
    if not catalog:
        raise RuntimeError(f"Received empty or malformed TLE catalog from {url}")
    return catalog


def fetch_tle_catalog(url: str = DEFAULT_TLE_URL, limit: int = 500) -> list[dict[str, str]]:
    """Fetch a TLE catalog and return a list of object dictionaries.

    Each dictionary contains ``name``, ``line1``, and ``line2``. Malformed
    triplets are skipped instead of crashing the app.
    Tries fallback URL if primary fails and avoids caching empty failures.
    """

    urls_to_try = [url]
    if url == DEFAULT_TLE_URL:
        urls_to_try.extend(FALLBACK_TLE_URLS)
    last_error: Exception | None = None

    for attempt_url in urls_to_try:
        try:
            catalog = _fetch_tle_catalog_cached(attempt_url, limit)
            st.session_state["orbitguard_last_catalog"] = catalog
            st.session_state["orbitguard_catalog_timestamp"] = datetime.now(timezone.utc).replace(tzinfo=None)
            return catalog
        except Exception as exc:
            last_error = exc
            continue

    # All URLs failed
    try:
        if last_error is not None:
            st.error(f"Unable to fetch live TLE data from CelesTrak ({last_error}). Trying cached data...")
        else:
            st.error("Unable to fetch live TLE data from CelesTrak. Trying cached data...")
    except Exception:
        pass  # In case st.error fails outside Streamlit context
    
    fallback = st.session_state.get("orbitguard_last_catalog", [])
    if fallback:
        try:
            st.info("✓ Using the most recent cached catalog from this session.")
        except Exception:
            pass
    return fallback[:limit]
