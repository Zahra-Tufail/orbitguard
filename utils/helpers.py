"""Shared helper utilities for OrbitGuard.

The helpers in this module keep TLE parsing, formatting, and scoring logic in
one place so the rest of the project stays readable.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

EARTH_RADIUS_KM = 6371.0


def clamp(value: float, low: float, high: float) -> float:
    """Clamp *value* into the inclusive range [low, high]."""

    return max(low, min(high, value))


def parse_tle_eccentricity(raw: str) -> float:
    """Parse the implied-decimal eccentricity field from a TLE line 2."""

    raw = raw.strip()
    if not raw:
        return 0.0
    return float(f"0.{raw}")


def parse_tle_exponential(raw: str) -> float:
    """Parse TLE exponential notation such as `` 29673-4``.

    The TLE format stores a mantissa with an implied decimal point and a signed
    exponent without the ``e`` character. Malformed values are mapped to 0.0.
    """

    text = raw.strip()
    if not text:
        return 0.0

    try:
        sign = -1.0 if text[0] == "-" else 1.0
        if text[0] in "+-":
            text = text[1:]

        if len(text) < 2:
            return 0.0

        mantissa = text[:-2].strip()
        exponent = text[-2:]
        mantissa_value = float(f"0.{mantissa}") if mantissa else 0.0
        exp_sign = -1 if exponent[0] == "-" else 1
        exp_value = int(exponent[1]) if exponent[1].isdigit() else 0
        return sign * mantissa_value * (10 ** (exp_sign * exp_value))
    except Exception:
        return 0.0


def format_timestamp(value: datetime | None) -> str:
    """Return a friendly UTC timestamp string."""

    if value is None:
        return "Unknown"
    return value.strftime("%Y-%m-%d %H:%M UTC")


def risk_level_from_score(score: float) -> str:
    """Convert a 0-100 risk score into a qualitative label."""

    if score >= 70:
        return "High"
    if score >= 30:
        return "Medium"
    return "Low"


def risk_level_style(level: str) -> str:
    """Return a CSS style string for a risk level label."""

    level = (level or "").lower()
    if level == "high":
        return "background-color: #c62828; color: white; font-weight: 700;"
    if level == "medium":
        return "background-color: #ef6c00; color: white; font-weight: 700;"
    return "background-color: #2e7d32; color: white; font-weight: 700;"


def format_pair_name(obj1: str, obj2: str) -> str:
    """Build a readable pair label."""

    return f"{obj1} × {obj2}"


def safe_float(value: Any, default: float = 0.0) -> float:
    """Safely coerce a value to float."""

    try:
        return float(value)
    except Exception:
        return default
