"""OrbitGuard — Space Debris Collision Risk Analyzer.

This Streamlit app fetches live TLE data from CelesTrak, propagates orbits with
SGP4, finds conjunctions, estimates collision probability, and highlights
anomalous orbits with Isolation Forest.
"""

from __future__ import annotations

import sys
import os
from pathlib import Path

# Ensure this script's directory is in Python path for imports
_app_dir = Path(__file__).parent.resolve()
if str(_app_dir) not in sys.path:
    sys.path.insert(0, str(_app_dir))

from collections import defaultdict
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data.fetcher import DEFAULT_TLE_URL, fetch_tle_catalog
from ml.risk_model import add_risk_fields, detect_anomalies, extract_orbital_features
from orbital.propagator import compute_positions_at_times, find_conjunctions, get_position
from simulation.monte_carlo import monte_carlo_collision_probability
from utils.helpers import EARTH_RADIUS_KM, format_timestamp, risk_level_from_score, risk_level_style, format_pair_name


st.set_page_config(page_title="OrbitGuard", page_icon="🛰️", layout="wide")


def inject_space_theme() -> None:
    """Inject a custom black-space UI theme with starfield and glass panels."""

    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;800&family=Rajdhani:wght@400;500;600;700&display=swap');

        :root {
            --bg-0: #020308;
            --bg-1: #050816;
            --bg-2: #0a1028;
            --panel: rgba(11, 18, 48, 0.55);
            --panel-strong: rgba(8, 12, 31, 0.82);
            --line: rgba(134, 177, 255, 0.35);
            --text-0: #f4f7ff;
            --text-1: #bac8f9;
            --accent-cyan: #40e6ff;
            --accent-blue: #4f8cff;
            --accent-alert: #ff5f7a;
        }

        .stApp {
            color: var(--text-0);
            font-family: 'Rajdhani', sans-serif;
            background:
                radial-gradient(circle at 15% 20%, rgba(42, 83, 181, 0.22), transparent 35%),
                radial-gradient(circle at 80% 10%, rgba(73, 198, 255, 0.18), transparent 28%),
                radial-gradient(circle at 75% 85%, rgba(123, 65, 225, 0.12), transparent 30%),
                linear-gradient(145deg, var(--bg-0) 0%, var(--bg-1) 42%, var(--bg-2) 100%);
        }

        .stApp::before {
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            opacity: 0.4;
            background-image:
                radial-gradient(2px 2px at 8% 18%, rgba(255,255,255,0.8), transparent 60%),
                radial-gradient(1px 1px at 31% 72%, rgba(255,255,255,0.65), transparent 60%),
                radial-gradient(2px 2px at 67% 35%, rgba(255,255,255,0.7), transparent 62%),
                radial-gradient(1px 1px at 83% 62%, rgba(255,255,255,0.7), transparent 60%),
                radial-gradient(2px 2px at 54% 12%, rgba(255,255,255,0.85), transparent 64%),
                radial-gradient(1px 1px at 14% 88%, rgba(255,255,255,0.66), transparent 60%),
                radial-gradient(2px 2px at 92% 24%, rgba(255,255,255,0.72), transparent 60%);
            animation: orbitguard-twinkle 8s ease-in-out infinite;
            z-index: 0;
        }

        @keyframes orbitguard-twinkle {
            0%, 100% { opacity: 0.28; }
            50% { opacity: 0.5; }
        }

        .block-container {
            max-width: 1400px;
            padding-top: 1.2rem;
            padding-bottom: 2rem;
            position: relative;
            z-index: 1;
        }

        h1, h2, h3 {
            font-family: 'Times New Roman', sans-serif;
            letter-spacing: 0.04em;
            color: var(--text-0);
        }

        .orbitguard-hero {
            background: linear-gradient(130deg, rgba(27, 34, 71, 0.78), rgba(6, 10, 26, 0.93));
            border: 1px solid var(--line);
            border-radius: 20px;
            padding: 1.4rem 1.6rem;
            box-shadow: 0 0 0 1px rgba(117, 173, 255, 0.12), 0 24px 50px rgba(2, 6, 18, 0.45);
            margin-bottom: 1rem;
            animation: orbitguard-rise 750ms ease-out;
        }

        .orbitguard-hero h1 {
            margin: 0;
            font-size: clamp(1.4rem, 2.3vw, 2.3rem);
            line-height: 1.2;
            text-transform: uppercase;
        }

        .orbitguard-hero p {
            margin: 0.55rem 0 0;
            color: var(--text-1);
            font-size: 1.05rem;
        }

        @keyframes orbitguard-rise {
            0% { transform: translateY(10px); opacity: 0; }
            100% { transform: translateY(0); opacity: 1; }
        }

        section[data-testid="stSidebar"] > div {
            background: linear-gradient(165deg, rgba(7, 11, 29, 0.9), rgba(11, 16, 39, 0.78));
            border-right: 1px solid rgba(129, 165, 255, 0.25);
        }

        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span {
            color: var(--text-0);
        }

        section[data-testid="stSidebar"] a {
            color: white !important;
            text-decoration: underline;
            text-underline-offset: 0.18rem;
            font-weight: 200;
        }

        section[data-testid="stSidebar"] a:hover {
            color: #a7ebff !important;
        }

        section[data-testid="stSidebar"] a:visited {
            color: #83ddff !important;
        }

        div[data-testid="stMetric"] {
            background: linear-gradient(150deg, rgba(17, 25, 62, 0.85), rgba(7, 11, 31, 0.93));
            border: 1px solid rgba(115, 170, 255, 0.38);
            border-radius: 14px;
            padding: 0.65rem 0.9rem;
            box-shadow: inset 0 0 18px rgba(70, 131, 255, 0.08), 0 10px 25px rgba(0, 0, 0, 0.32);
        }

        div[data-testid="stMetric"] label,
        div[data-testid="stMetric"] [data-testid="stMetricLabel"] {
            color: #a6bcff;
            font-family: 'Orbitron', sans-serif;
            font-size: 0.82rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }

        div[data-testid="stMetric"] [data-testid="stMetricValue"] {
            color: #ecf3ff;
            font-family: 'Orbitron', sans-serif;
            text-shadow: 0 0 14px rgba(78, 144, 255, 0.28);
        }

        .orbitguard-kpi {
            border: 1px solid rgba(122, 171, 255, 0.35);
            border-radius: 14px;
            background: linear-gradient(145deg, rgba(20, 31, 80, 0.78), rgba(8, 13, 36, 0.92));
            padding: 0.85rem 0.95rem;
            min-height: 100px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.28), inset 0 0 24px rgba(80, 137, 255, 0.07);
        }

        .orbitguard-kpi-label {
            color: #b5c8ff;
            font-family: 'Times New Roman', sans-serif;
            font-size: 0.76rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.4rem;
        }

        .orbitguard-kpi-value {
            color: #ffffff;
            font-family: 'Times New Roman', sans-serif;
            font-size: clamp(1.3rem, 2.5vw, 1.95rem);
            line-height: 1.1;
            text-shadow: 0 0 18px rgba(92, 149, 255, 0.34);
            word-break: break-word;
        }

        .stTabs [data-baseweb="tab-list"] {
            gap: 0.45rem;
            border-bottom: 1px solid rgba(114, 158, 255, 0.24);
        }

        .stTabs [data-baseweb="tab"] {
            color: #b8cbff;
            border-radius: 10px 10px 0 0;
            background: rgba(14, 19, 44, 0.7);
            border: 1px solid rgba(114, 158, 255, 0.2);
            border-bottom: 0;
            font-family: 'Times New Roman', sans-serif;
            letter-spacing: 0.03em;
            padding: 0.35rem 0.85rem;
        }

        .stTabs [aria-selected="true"] {
            color: #f2f7ff;
            background: linear-gradient(145deg, rgba(50, 94, 214, 0.55), rgba(20, 40, 116, 0.85));
            box-shadow: 0 0 16px rgba(73, 131, 255, 0.35);
        }

        div[data-testid="stDataFrame"] {
            border: 1px solid rgba(129, 165, 255, 0.3);
            border-radius: 12px;
            overflow: hidden;
        }

        .stPlotlyChart,
        div[data-testid="stDataFrame"],
        div[data-testid="stAlert"] {
            background: var(--panel);
            border-radius: 14px;
            box-shadow: 0 10px 26px rgba(0, 0, 0, 0.25);
            backdrop-filter: blur(2px);
        }

        .stButton > button {
            border: 1px solid rgba(109, 162, 255, 0.65);
            color: #f4f7ff;
            background: linear-gradient(125deg, rgba(40, 86, 198, 0.95), rgba(15, 34, 103, 0.98));
            font-family: 'Times New Roman', sans-serif;
            letter-spacing: 0.04em;
            border-radius: 10px;
            transition: transform 160ms ease, box-shadow 160ms ease;
        }

        .stButton > button:hover {
            transform: translateY(-1px);
            box-shadow: 0 0 18px rgba(87, 145, 255, 0.35);
        }

        @media (max-width: 900px) {
            .orbitguard-hero {
                padding: 1rem 1rem;
                border-radius: 14px;
            }
            .orbitguard-hero p {
                font-size: 0.95rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def build_time_steps(hours: int, n_objects: int = 100) -> list[datetime]:
    """Create forecast time steps for the selected window.
    
    Adaptively reduces timestep granularity for large catalogs (>300 objects)
    to avoid timeout on free Streamlit tier.
    """

    start = datetime.now(timezone.utc).replace(tzinfo=None)
    end = start + timedelta(hours=hours)
    step_minutes = 20 if n_objects > 300 else 10
    steps: list[datetime] = []
    current = start
    while current <= end:
        steps.append(current)
        current += timedelta(minutes=step_minutes)
    return steps


def current_positions(catalog: list[dict[str, str]], anomaly_df: pd.DataFrame) -> pd.DataFrame:
    """Build a one-timestamp positions table for the globe visualization."""

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    rows: list[dict[str, object]] = []
    for item in catalog:
        try:
            x, y, z = get_position(item["line1"], item["line2"], now)
            altitude = float(np.linalg.norm([x, y, z]) - EARTH_RADIUS_KM)
            rows.append(
                {
                    "name": item["name"],
                    "x": x,
                    "y": y,
                    "z": z,
                    "altitude_km": altitude,
                }
            )
        except Exception:
            continue

    positions = pd.DataFrame(rows)
    if positions.empty:
        return positions

    anomalous_names: set[str] = set()
    risk_lookup = defaultdict(float)
    if not anomaly_df.empty and {"name", "is_anomalous"}.issubset(anomaly_df.columns):
        anomalous_names = set(anomaly_df.loc[anomaly_df["is_anomalous"], "name"].astype(str).tolist())
        for name in anomalous_names:
            risk_lookup[name] = max(risk_lookup[name], 25.0)

    positions["risk_score"] = positions["name"].map(lambda value: risk_lookup.get(value, 0.0))
    positions["risk_level"] = positions["risk_score"].apply(risk_level_from_score)
    positions["is_anomalous"] = positions["name"].astype(str).isin(anomalous_names)
    return positions


def color_for_risk(score: float) -> str:
    """Map a risk score to a marker color."""

    if score >= 70:
        return "#ef5350"
    if score >= 30:
        return "#ffb74d"
    return "#66bb6a"


def make_globe_figure(positions: pd.DataFrame) -> go.Figure:
    """Create the 3D globe plot."""

    lon = np.linspace(0, 2 * np.pi, 60)
    lat = np.linspace(0, np.pi, 30)
    lon_grid, lat_grid = np.meshgrid(lon, lat)
    x = EARTH_RADIUS_KM * np.cos(lon_grid) * np.sin(lat_grid)
    y = EARTH_RADIUS_KM * np.sin(lon_grid) * np.sin(lat_grid)
    z = EARTH_RADIUS_KM * np.cos(lat_grid)

    fig = go.Figure()
    fig.add_trace(
        go.Surface(
            x=x,
            y=y,
            z=z,
            colorscale=[[0, "#081937"], [0.45, "#164a8a"], [1, "#46b6ff"]],
            opacity=0.62,
            showscale=False,
            name="Earth",
        )
    )

    if not positions.empty:
        colors = [color_for_risk(score) for score in positions["risk_score"]]
        sizes = [9 if anomaly else 5 for anomaly in positions["is_anomalous"]]
        hover_text = [
            f"{row.name}<br>Altitude: {row.altitude_km:.1f} km<br>Risk: {row.risk_score:.1f}"
            for row in positions.itertuples(index=False)
        ]

        fig.add_trace(
            go.Scatter3d(
                x=positions["x"],
                y=positions["y"],
                z=positions["z"],
                mode="markers",
                marker=dict(size=sizes, color=colors, opacity=0.9),
                text=hover_text,
                hoverinfo="text",
                name="Objects",
            )
        )

    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        scene=dict(
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            zaxis=dict(visible=False),
            aspectmode="data",
            bgcolor="rgba(0,0,0,0)",
            camera=dict(eye=dict(x=1.5, y=1.4, z=1.2)),
        ),
        template="plotly_dark",
        height=750,
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def style_conjunction_table(df: pd.DataFrame) -> pd.io.formats.style.Styler:
    """Apply lightweight color styling to the risk level column."""

    styled = df.style.format({"min_distance_km": "{:.3f}", "relative_velocity_km_s": "{:.3f}", "risk_score": "{:.1f}"})

    def _style_risk(value: str) -> str:
        return risk_level_style(value)

    if "risk_level" in df.columns:
        styled = styled.map(_style_risk, subset=["risk_level"])
    return styled


def build_conjunction_table(conjunctions: pd.DataFrame, anomaly_df: pd.DataFrame, tle_lookup: dict[str, dict[str, str]], n_simulations: int, n_objects: int = 100) -> pd.DataFrame:
    """Attach Monte Carlo probabilities and UI-friendly labels.
    
    Reduces n_simulations for large catalogs (>300 objects) to stay within
    free-tier time budget on Streamlit Community Cloud.
    """

    if conjunctions.empty:
        return conjunctions.copy()

    adaptive_sims = max(100, n_simulations) if n_objects <= 300 else min(n_simulations, 300)
    top = conjunctions.head(20).copy()
    probabilities: list[float] = []
    for _, row in top.iterrows():
        obj1 = tle_lookup.get(row["obj1"])
        obj2 = tle_lookup.get(row["obj2"])
        if not obj1 or not obj2:
            probabilities.append(0.0)
            continue
        probability = monte_carlo_collision_probability(
            obj1,
            obj2,
            n_simulations=adaptive_sims,
            collision_threshold_km=0.1,
            dt=pd.to_datetime(row["time_of_closest_approach"]).to_pydatetime(),
        )
        probabilities.append(probability)

    top["collision_probability_pct"] = np.array(probabilities) * 100.0
    top["Collision Probability (%)"] = top["collision_probability_pct"].map(lambda value: f"{value:.2f}%")
    top["Time of Closest Approach"] = pd.to_datetime(top["time_of_closest_approach"]).dt.strftime("%Y-%m-%d %H:%M UTC")
    top["Miss Distance (km)"] = top["min_distance_km"]
    top["Risk Level"] = top["risk_level"]
    top["Object 1"] = top["obj1"]
    top["Object 2"] = top["obj2"]
    columns = [
        "Object 1",
        "Object 2",
        "Miss Distance (km)",
        "Time of Closest Approach",
        "Collision Probability (%)",
        "Risk Level",
        "relative_velocity_km_s",
        "risk_score",
    ]
    return top[columns].sort_values(["risk_score", "Miss Distance (km)"], ascending=[False, True]).reset_index(drop=True)


def make_risk_charts(conjunctions: pd.DataFrame) -> tuple[go.Figure, go.Figure, go.Figure]:
    """Build the charts shown in the Risk Analysis tab."""

    if conjunctions.empty:
        return go.Figure(), go.Figure(), go.Figure()

    top = conjunctions.head(20).copy()

    bar = go.Figure(
        data=[
            go.Bar(
                x=top["pair_label"],
                y=top["risk_score"],
                marker_color=[color_for_risk(score) for score in top["risk_score"]],
            )
        ]
    )
    bar.update_layout(title="Top 20 Risky Conjunctions", xaxis_title="Pair", yaxis_title="Risk Score", height=420)

    scatter = go.Figure(
        data=[
            go.Scatter(
                x=top["min_distance_km"],
                y=top["relative_velocity_km_s"],
                mode="markers",
                marker=dict(size=12, color=top["risk_score"], colorscale="Turbo", showscale=True),
                text=top["pair_label"],
            )
        ]
    )
    scatter.update_layout(title="Miss Distance vs Relative Velocity", xaxis_title="Miss Distance (km)", yaxis_title="Relative Velocity (km/s)", height=420)

    hist = go.Figure(data=[go.Histogram(x=conjunctions["min_distance_km"], nbinsx=30, marker_color="#56b6ff")])
    hist.update_layout(title="Distribution of Miss Distances", xaxis_title="Miss Distance (km)", yaxis_title="Count", height=420)

    for chart in (bar, scatter, hist):
        chart.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#e8f1ff"),
            title=dict(font=dict(color="#ffffff", size=20), x=0.02),
            xaxis=dict(
                title_font=dict(color="#ffffff", size=14),
                tickfont=dict(color="#ffffff", size=12),
                gridcolor="rgba(170, 190, 255, 0.14)",
                zerolinecolor="rgba(170, 190, 255, 0.14)",
            ),
            yaxis=dict(
                title_font=dict(color="#ffffff", size=14),
                tickfont=dict(color="#ffffff", size=12),
                gridcolor="rgba(170, 190, 255, 0.14)",
                zerolinecolor="rgba(170, 190, 255, 0.14)",
            ),
        )
    return bar, scatter, hist


def render_kpi_cards(total_objects: int, conjunction_events: int, high_risk_pairs: int, critical_name: str) -> None:
    """Render modern, high-contrast KPI cards for top-level mission stats."""

    cards = [
        ("Total Objects Tracked", f"{total_objects:,}"),
        ("Conjunction Events Found", f"{conjunction_events:,}"),
        ("High Risk Pairs", f"{high_risk_pairs:,}"),
        ("Most Critical Object", str(critical_name)),
    ]

    columns = st.columns(4)
    for col, (label, value) in zip(columns, cards):
        with col:
            st.markdown(
                f"""
                <div class="orbitguard-kpi">
                    <div class="orbitguard-kpi-label">{label}</div>
                    <div class="orbitguard-kpi-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def main() -> None:
    """Render the full dashboard."""

    inject_space_theme()
    st.markdown(
        """
        <section class="orbitguard-hero">
            <h1>OrbitGuard Mission Control</h1>
            <p>Real-time debris intelligence in a cinematic deep-space interface with live conjunction screening, anomaly alerts, and probabilistic collision analysis.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.header("Analysis Controls")
        forecast_hours = st.slider("Forecast window (hours)", 1, 48, 24)
        threshold_km = st.slider("Conjunction threshold (km)", 1.0, 20.0, 5.0, 0.5)
        n_simulations = st.slider("Monte Carlo simulations", 100, 2000, 500, 100)
        max_objects = st.slider("Max objects to analyze", 50, 500, 200, 25)
        if st.button("Refresh live data"):
            st.cache_data.clear()
            st.rerun()

        st.markdown(f"Data source: [{DEFAULT_TLE_URL}]({DEFAULT_TLE_URL})")
        st.markdown(
            "<p style='font-family: Times New Roman, serif; font-size: 1.05rem; font-weight: 700; margin-top: 0.25rem;'>Developed By: Zahra Tufail</p>",
            unsafe_allow_html=True,
        )
        
        if max_objects > 300:
            st.info("⚠️ Large catalog: Time-stepping and Monte Carlo are automatically reduced to avoid timeout on free Streamlit tier.")

    with st.spinner("Fetching TLE data..."):
        catalog = fetch_tle_catalog(limit=max_objects)

    if not catalog:
        st.warning("No catalog data is available right now. Try refreshing live data in a moment.")
        st.stop()

    tle_lookup = {item["name"]: item for item in catalog}

    with st.spinner("Extracting orbital features and detecting anomalies..."):
        features_df = extract_orbital_features(catalog)
        anomaly_df = detect_anomalies(features_df)

    time_steps = build_time_steps(forecast_hours)
    with st.spinner("Propagating orbits and finding conjunctions..."):
        positions_df = compute_positions_at_times(catalog, time_steps)
        conjunctions = find_conjunctions(positions_df, threshold_km=threshold_km)
        conjunctions = add_risk_fields(conjunctions, anomaly_df)

    object_positions = current_positions(catalog, anomaly_df)

    if not conjunctions.empty:
        combined_risk = defaultdict(float)
        for _, row in conjunctions.iterrows():
            combined_risk[str(row["obj1"])] = max(combined_risk[str(row["obj1"])] , float(row["risk_score"]))
            combined_risk[str(row["obj2"])] = max(combined_risk[str(row["obj2"])] , float(row["risk_score"]))
        base_scores = object_positions["risk_score"].to_numpy(dtype=float) if not object_positions.empty else np.array([])
        conjunction_scores = object_positions["name"].map(lambda value: combined_risk.get(str(value), 0.0)).to_numpy(dtype=float) if not object_positions.empty else np.array([])
        if not object_positions.empty:
            object_positions["risk_score"] = np.maximum(base_scores, conjunction_scores)
        object_positions["risk_level"] = object_positions["risk_score"].apply(risk_level_from_score)

    critical_object = object_positions.sort_values("risk_score", ascending=False).head(1)
    critical_name = critical_object.iloc[0]["name"] if not critical_object.empty else "N/A"
    high_risk_pairs = int((conjunctions["risk_score"] >= 70).sum()) if not conjunctions.empty else 0

    render_kpi_cards(len(catalog), len(conjunctions), high_risk_pairs, critical_name)

    tabs = st.tabs(["3D Globe", "Conjunction Table", "Risk Analysis", "Anomalous Objects", "About"])

    with tabs[0]:
        st.subheader("Live 3D Globe")
        st.plotly_chart(make_globe_figure(object_positions), use_container_width=True)

    with tabs[1]:
        st.subheader("Conjunction Table")
        if conjunctions.empty:
            st.info("No conjunctions were detected inside the current threshold and forecast window.")
        else:
            with st.spinner("Computing collision probabilities for top conjunction pairs..."):
                table = build_conjunction_table(conjunctions, anomaly_df, tle_lookup, n_simulations, len(catalog))
            display_table = table[["Object 1", "Object 2", "Miss Distance (km)", "Time of Closest Approach", "Collision Probability (%)", "Risk Level"]].copy()
            st.dataframe(style_conjunction_table(display_table), use_container_width=True, height=520)

    with tabs[2]:
        st.subheader("Risk Analysis")
        if conjunctions.empty:
            st.info("No conjunctions available for charting.")
        else:
            bar, scatter, hist = make_risk_charts(conjunctions)
            st.plotly_chart(bar, use_container_width=True)
            st.plotly_chart(scatter, use_container_width=True)
            st.plotly_chart(hist, use_container_width=True)

    with tabs[3]:
        st.subheader("Anomalous Objects")
        st.write(
            "Anomalous objects are orbits that look unusual compared with the rest of the catalog. High drag and low-altitude orbits are often decaying and can be less predictable."
        )
        if anomaly_df.empty:
            st.info("No anomaly features could be extracted from the current catalog.")
        else:
            flagged = anomaly_df[anomaly_df["is_anomalous"]].copy() if not anomaly_df.empty else pd.DataFrame()
            if flagged.empty:
                st.info("No objects were flagged as anomalous in this catalog. All orbits appear normal.")
            else:
                anomaly_view = flagged[["name", "inclination_deg", "eccentricity", "bstar_drag", "anomaly_score", "is_anomalous"]].copy()
                anomaly_view = anomaly_view.rename(
                    columns={
                        "name": "Name",
                        "inclination_deg": "Inclination (deg)",
                        "eccentricity": "Eccentricity",
                        "bstar_drag": "BSTAR Drag",
                        "anomaly_score": "Anomaly Score",
                        "is_anomalous": "Is Anomalous",
                    }
                )
                anomaly_view["Is Anomalous"] = anomaly_view["Is Anomalous"].map({True: "Yes", False: "No"})
            st.dataframe(anomaly_view.style.format({"Inclination (deg)": "{:.2f}", "Eccentricity": "{:.6f}", "BSTAR Drag": "{:.3e}", "Anomaly Score": "{:.4f}"}), use_container_width=True, height=520)

    with tabs[4]:
        st.subheader("About OrbitGuard")
        st.markdown(
            """
            OrbitGuard combines live TLE data from CelesTrak, SGP4 propagation, Monte Carlo uncertainty sampling,
            and Isolation Forest anomaly detection to highlight potentially dangerous close approaches in Low Earth Orbit.

            **Methodology**
            - SGP4 propagates each cataloged TLE into future positions.
            - Pairwise distances are screened over the selected forecast window.
            - Monte Carlo perturbs TLE parameters to estimate collision probability.
            - Isolation Forest flags unusual or decaying orbital states.
            """
        )
        freshness = st.session_state.get("orbitguard_catalog_timestamp")
        st.caption(f"Data freshness: {format_timestamp(freshness)}")
        st.markdown("GitHub repository: https://github.com/your-username/orbitguard")


if __name__ == "__main__":
    main()
