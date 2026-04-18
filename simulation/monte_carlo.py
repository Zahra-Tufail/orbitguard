"""Monte Carlo collision probability estimation.

The simulation perturbs the mean anomaly and mean motion in the TLE line to
model ephemeris uncertainty. The implementation is intentionally lightweight so
it can run on the Streamlit Community Cloud free tier.
"""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import streamlit as st

from orbital.propagator import get_position
from utils.helpers import clamp


def _perturb_line2(line2: str, mean_anomaly_delta_deg: float, mean_motion_delta: float) -> str:
    """Return a line 2 with perturbed mean anomaly and mean motion fields."""

    padded = line2.ljust(69)
    base_mean_anomaly = _extract_mean_anomaly(padded)
    base_mean_motion = _extract_mean_motion(padded)

    new_mean_anomaly = (base_mean_anomaly + mean_anomaly_delta_deg) % 360.0
    new_mean_motion = max(0.00000001, base_mean_motion + mean_motion_delta)

    mean_anomaly_text = f"{new_mean_anomaly:8.4f}"
    mean_motion_text = f"{new_mean_motion:11.8f}"
    # TLE fixed-width positions in line 2:
    # mean anomaly -> columns 44-51 (43:51), mean motion -> columns 53-63 (52:63).
    return f"{padded[:43]}{mean_anomaly_text}{padded[51:52]}{mean_motion_text}{padded[63:]}"


@st.cache_data(ttl=3600, show_spinner=False)
def monte_carlo_collision_probability(
    obj1_tle: dict[str, str],
    obj2_tle: dict[str, str],
    n_simulations: int = 1000,
    collision_threshold_km: float = 0.1,
    dt: datetime | None = None,
) -> float:
    """Estimate collision probability using vectorized TLE perturbations."""

    if dt is None:
        dt = datetime.now(timezone.utc).replace(tzinfo=None)

    n_simulations = max(1, int(n_simulations))
    rng = np.random.default_rng(42)

    mean_motion_noise_1 = rng.normal(0.0, 1e-6, size=n_simulations)
    mean_motion_noise_2 = rng.normal(0.0, 1e-6, size=n_simulations)
    mean_anomaly_noise_1 = rng.normal(0.0, 0.01, size=n_simulations)
    mean_anomaly_noise_2 = rng.normal(0.0, 0.01, size=n_simulations)

    collisions = 0
    for mm1, mm2, ma1, ma2 in zip(mean_motion_noise_1, mean_motion_noise_2, mean_anomaly_noise_1, mean_anomaly_noise_2):
        perturbed_1 = {
            **obj1_tle,
            "line2": _perturb_line2(obj1_tle["line2"], ma1, mm1),
        }
        perturbed_2 = {
            **obj2_tle,
            "line2": _perturb_line2(obj2_tle["line2"], ma2, mm2),
        }

        try:
            pos1 = np.array(get_position(perturbed_1["line1"], perturbed_1["line2"], dt), dtype=float)
            pos2 = np.array(get_position(perturbed_2["line1"], perturbed_2["line2"], dt), dtype=float)
            if float(np.linalg.norm(pos1 - pos2)) < collision_threshold_km:
                collisions += 1
        except Exception:
            continue

    probability = collisions / n_simulations
    return float(clamp(probability, 0.0, 1.0))


def _extract_mean_motion(line2: str) -> float:
    """Extract the mean motion field from a TLE line 2."""

    try:
        return float(line2[52:63])
    except Exception:
        return 0.0


def _extract_mean_anomaly(line2: str) -> float:
    """Extract the mean anomaly field from a TLE line 2."""

    try:
        return float(line2[43:51])
    except Exception:
        return 0.0
