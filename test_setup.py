#!/usr/bin/env python
"""Diagnostic script to test OrbitGuard setup."""

import sys
import os

sys.path.insert(0, os.getcwd())

print("\n" + "="*60)
print("ORBITGUARD DIAGNOSTIC TEST")
print("="*60 + "\n")

# Test 1: Python version
print(f"[1] Python version: {sys.version}")

# Test 2: Working directory
print(f"[2] Working directory: {os.getcwd()}")

# Test 3: File structure
print("\n[3] Checking file structure...")
required_files = {
    "app.py": os.path.isfile("app.py"),
    "data/fetcher.py": os.path.isfile("data/fetcher.py"),
    "orbital/propagator.py": os.path.isfile("orbital/propagator.py"),
    "ml/risk_model.py": os.path.isfile("ml/risk_model.py"),
    "simulation/monte_carlo.py": os.path.isfile("simulation/monte_carlo.py"),
    "utils/helpers.py": os.path.isfile("utils/helpers.py"),
    "requirements.txt": os.path.isfile("requirements.txt"),
}
for file, exists in required_files.items():
    status = "OK" if exists else "MISSING"
    print(f"    {file}: {status}")

all_exist = all(required_files.values())
if not all_exist:
    print("\n    ERROR: Some files are missing!")
    sys.exit(1)

# Test 4: Import modules
print("\n[4] Testing imports...")
try:
    from data.fetcher import fetch_tle_catalog, DEFAULT_TLE_URL
    print("    ✓ data.fetcher imported")
except Exception as e:
    print(f"    ✗ data.fetcher failed: {e}")
    sys.exit(1)

try:
    from orbital.propagator import compute_positions_at_times, find_conjunctions
    print("    ✓ orbital.propagator imported")
except Exception as e:
    print(f"    ✗ orbital.propagator failed: {e}")
    sys.exit(1)

try:
    from ml.risk_model import detect_anomalies, extract_orbital_features
    print("    ✓ ml.risk_model imported")
except Exception as e:
    print(f"    ✗ ml.risk_model failed: {e}")
    sys.exit(1)

try:
    from simulation.monte_carlo import monte_carlo_collision_probability
    print("    ✓ simulation.monte_carlo imported")
except Exception as e:
    print(f"    ✗ simulation.monte_carlo failed: {e}")
    sys.exit(1)

try:
    from utils.helpers import EARTH_RADIUS_KM
    print("    ✓ utils.helpers imported")
except Exception as e:
    print(f"    ✗ utils.helpers failed: {e}")
    sys.exit(1)

# Test 5: Dependencies
print("\n[5] Testing dependencies...")
deps = {
    "streamlit": "streamlit",
    "numpy": "np",
    "pandas": "pd",
    "sgp4": "sgp4",
    "plotly": "plotly",
    "sklearn": "sklearn",
    "requests": "requests",
}

for name, import_name in deps.items():
    try:
        __import__(import_name)
        print(f"    ✓ {name} installed")
    except ImportError:
        print(f"    ✗ {name} NOT installed")
        sys.exit(1)

# Test 6: Streamlit
print("\n[6] Testing Streamlit...")
try:
    import streamlit as st
    print(f"    ✓ Streamlit {st.__version__} ready")
except Exception as e:
    print(f"    ✗ Streamlit failed: {e}")
    sys.exit(1)

print("\n" + "="*60)
print("ALL TESTS PASSED!")
print("="*60)
print("\nYou can now run:")
print("    streamlit run app.py")
print("\n")
