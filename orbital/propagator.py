"""SGP4 propagation and conjunction search utilities.

Positions are returned in the TEME/ECI-like frame provided by the SGP4 Python
library. Distances are computed in kilometers.
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterable

import numpy as np
import pandas as pd
from sgp4.api import Satrec, jday

from utils.helpers import EARTH_RADIUS_KM, format_pair_name


def get_position(line1: str, line2: str, dt: datetime) -> tuple[float, float, float]:
    """Return the ECI position in kilometers for one TLE at a given time."""

    sat = Satrec.twoline2rv(line1, line2)
    jd, fr = jday(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second + dt.microsecond / 1e6)
    error_code, position, _velocity = sat.sgp4(jd, fr)
    if error_code != 0:
        raise ValueError(f"SGP4 propagation failed with error code {error_code}")
    return float(position[0]), float(position[1]), float(position[2])


def get_state_vector(line1: str, line2: str, dt: datetime) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return the position and velocity state vector in kilometers and km/s."""

    sat = Satrec.twoline2rv(line1, line2)
    jd, fr = jday(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second + dt.microsecond / 1e6)
    error_code, position, velocity = sat.sgp4(jd, fr)
    if error_code != 0:
        raise ValueError(f"SGP4 propagation failed with error code {error_code}")
    return (
        float(position[0]),
        float(position[1]),
        float(position[2]),
    ), (
        float(velocity[0]),
        float(velocity[1]),
        float(velocity[2]),
    )


def compute_positions_at_times(catalog: Iterable[dict[str, str]] | pd.DataFrame, time_steps: list[datetime]) -> pd.DataFrame:
    """Compute positions for every object in *catalog* across *time_steps*.

    The returned DataFrame includes the requested ``name``, ``time``, ``x``,
    ``y``, and ``z`` columns, plus velocity components for downstream risk
    scoring.
    """

    if isinstance(catalog, pd.DataFrame):
        records = catalog.to_dict(orient="records")
    else:
        records = list(catalog)

    rows: list[dict[str, object]] = []
    for item in records:
        name = item.get("name", "Unknown")
        line1 = item.get("line1", "")
        line2 = item.get("line2", "")
        for current_time in time_steps:
            try:
                position, velocity = get_state_vector(line1, line2, current_time)
                rows.append(
                    {
                        "name": name,
                        "time": current_time,
                        "x": position[0],
                        "y": position[1],
                        "z": position[2],
                        "vx": velocity[0],
                        "vy": velocity[1],
                        "vz": velocity[2],
                    }
                )
            except Exception:
                continue

    columns = ["name", "time", "x", "y", "z", "vx", "vy", "vz"]
    return pd.DataFrame(rows, columns=columns)


def find_conjunctions(positions_df: pd.DataFrame, threshold_km: float = 5.0) -> pd.DataFrame:
    """Identify object pairs whose minimum separation is below ``threshold_km``.

    The implementation uses NumPy broadcasting across time, so it avoids nested
    Python loops over the pairwise object combinations.
    """

    if positions_df.empty:
        return pd.DataFrame(
            columns=[
                "obj1",
                "obj2",
                "min_distance_km",
                "time_of_closest_approach",
                "relative_velocity_km_s",
                "pair_label",
            ]
        )

    required = {"name", "time", "x", "y", "z", "vx", "vy", "vz"}
    missing = required.difference(positions_df.columns)
    if missing:
        raise ValueError(f"positions_df is missing required columns: {sorted(missing)}")

    times = sorted(pd.to_datetime(positions_df["time"]).unique())
    names = sorted(positions_df["name"].astype(str).unique())

    indexed = positions_df.copy()
    indexed["time"] = pd.to_datetime(indexed["time"])
    indexed = indexed.set_index(["time", "name"]).sort_index()

    def _pivot(column: str) -> np.ndarray:
        frame = indexed[column].unstack("name").reindex(index=times, columns=names)
        return frame.to_numpy(dtype=float)

    pos = np.stack([_pivot(axis) for axis in ("x", "y", "z")], axis=-1)
    vel = np.stack([_pivot(axis) for axis in ("vx", "vy", "vz")], axis=-1)

    diff = pos[:, :, None, :] - pos[:, None, :, :]
    distances = np.linalg.norm(diff, axis=-1)

    time_index_of_min = np.argmin(distances, axis=0)
    min_distances = np.take_along_axis(distances, time_index_of_min[None, :, :], axis=0)[0]

    upper_i, upper_j = np.triu_indices(len(names), k=1)
    pair_min_dist = min_distances[upper_i, upper_j]
    pair_time_idx = time_index_of_min[upper_i, upper_j]

    closest_times = np.take(np.array(times, dtype=object), pair_time_idx)
    pair_velocities = vel[pair_time_idx, upper_i, :] - vel[pair_time_idx, upper_j, :]
    pair_relative_velocity = np.linalg.norm(pair_velocities, axis=1)

    conjunctions = pd.DataFrame(
        {
            "obj1": np.array(names, dtype=object)[upper_i],
            "obj2": np.array(names, dtype=object)[upper_j],
            "min_distance_km": pair_min_dist,
            "time_of_closest_approach": closest_times,
            "relative_velocity_km_s": pair_relative_velocity,
        }
    )

    conjunctions = conjunctions[conjunctions["min_distance_km"] < threshold_km].copy()
    conjunctions["pair_label"] = conjunctions.apply(lambda row: format_pair_name(row["obj1"], row["obj2"]), axis=1)
    return conjunctions.sort_values(["min_distance_km", "relative_velocity_km_s"], ascending=[True, False]).reset_index(drop=True)
