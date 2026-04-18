"""Orbital feature extraction, anomaly detection, and risk scoring."""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from utils.helpers import clamp, parse_tle_eccentricity, parse_tle_exponential, risk_level_from_score


def extract_orbital_features(catalog: Iterable[dict[str, str]] | pd.DataFrame) -> pd.DataFrame:
    """Extract a compact feature matrix from a TLE catalog."""

    if isinstance(catalog, pd.DataFrame):
        records = catalog.to_dict(orient="records")
    else:
        records = list(catalog)

    rows: list[dict[str, float | str]] = []
    for item in records:
        line1 = item.get("line1", "")
        line2 = item.get("line2", "")
        try:
            rows.append(
                {
                    "name": item.get("name", "Unknown"),
                    "inclination_deg": float(line2[8:16]),
                    "eccentricity": parse_tle_eccentricity(line2[26:33]),
                    "mean_motion_rev_per_day": float(line2[52:63]),
                    "bstar_drag": parse_tle_exponential(line1[53:61]),
                }
            )
        except Exception:
            continue

    return pd.DataFrame(rows)


def detect_anomalies(features_df: pd.DataFrame) -> pd.DataFrame:
    """Detect orbital anomalies with Isolation Forest."""

    if features_df.empty:
        result = features_df.copy()
        result["anomaly_score"] = []
        result["is_anomalous"] = []
        return result

    numeric_cols = ["inclination_deg", "eccentricity", "mean_motion_rev_per_day", "bstar_drag"]
    data = features_df[numeric_cols].fillna(0.0).astype(float)

    if len(data) < 2:
        result = features_df.copy()
        result["anomaly_score"] = 0.0
        result["is_anomalous"] = False
        return result

    contamination = min(0.05, max(0.01, 1.0 / len(data)))
    model = IsolationForest(contamination=contamination, random_state=42)
    model.fit(data)

    result = features_df.copy()
    result["anomaly_score"] = model.decision_function(data)
    result["is_anomalous"] = model.predict(data) == -1
    return result.sort_values(["is_anomalous", "anomaly_score"], ascending=[False, True]).reset_index(drop=True)


def compute_risk_score(conjunction_row: pd.Series | dict[str, object], anomaly_df: pd.DataFrame) -> float:
    """Compute a 0-100 risk score for one conjunction pair."""

    row = conjunction_row if isinstance(conjunction_row, pd.Series) else pd.Series(conjunction_row)
    min_dist = float(row.get("min_distance_km", 5.0))
    rel_vel = float(row.get("relative_velocity_km_s", 0.0))
    obj1 = str(row.get("obj1", ""))
    obj2 = str(row.get("obj2", ""))

    base = 100.0 * max(0.0, 1.0 - min_dist / 5.0)
    velocity_weight = 0.7 + 0.3 * min(rel_vel / 15.0, 1.0)

    anomaly_bonus = 0.0
    if not anomaly_df.empty and "name" in anomaly_df.columns:
        lookup = anomaly_df.set_index("name")
        for obj_name in (obj1, obj2):
            if obj_name in lookup.index:
                anomaly_row = lookup.loc[obj_name]
                if isinstance(anomaly_row, pd.DataFrame):
                    anomaly_row = anomaly_row.iloc[0]
                score = float(anomaly_row.get("anomaly_score", 0.0))
                is_anomalous = bool(anomaly_row.get("is_anomalous", False))
                anomaly_bonus += 12.0 if is_anomalous else 0.0
                anomaly_bonus += max(0.0, (0.15 - score) * 40.0)

    risk = base * velocity_weight + anomaly_bonus
    return float(clamp(risk, 0.0, 100.0))


def add_risk_fields(conjunctions_df: pd.DataFrame, anomaly_df: pd.DataFrame) -> pd.DataFrame:
    """Attach risk score and risk label columns to a conjunction table."""

    if conjunctions_df.empty:
        return conjunctions_df.copy()

    result = conjunctions_df.copy()
    result["risk_score"] = result.apply(lambda row: compute_risk_score(row, anomaly_df), axis=1)
    result["risk_level"] = result["risk_score"].apply(risk_level_from_score)
    return result.sort_values(["risk_score", "min_distance_km"], ascending=[False, True]).reset_index(drop=True)
