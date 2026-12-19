#!/usr/bin/env python3
"""Download MapLibre GL JS v5 and Natural Earth 50m countries GeoJSON into local project folders."""
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path("/Users/hoboi/Documents/The Punk World of 2060")
VENDOR = ROOT / "vendor"
DATA = ROOT / "data"
VENDOR.mkdir(parents=True, exist_ok=True)
DATA.mkdir(parents=True, exist_ok=True)

ASSETS = [
    ("https://unpkg.com/maplibre-gl@5/dist/maplibre-gl.js", VENDOR / "maplibre-gl.js"),
    ("https://unpkg.com/maplibre-gl@5/dist/maplibre-gl.css", VENDOR / "maplibre-gl.css"),
    (
        "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson",
        DATA / "ne_50m_countries_raw.geojson",
    ),
]

for url, dest in ASSETS:
    print(f"Downloading {dest.name}...")
    subprocess.check_call(["curl", "-fsSL", "--max-time", "45", "-o", str(dest), url])
    size_kb = dest.stat().st_size / 1024
    print(f"  OK {dest.name} ({size_kb:.1f} KB)")

# Verify GeoJSON
gj = json.loads((DATA / "ne_50m_countries_raw.geojson").read_text(encoding="utf-8"))
print(f"Natural Earth 50m features: {len(gj.get('features', []))}")

# Copy latest forecast v2.1 from prior conversation brain scratch
src_forecast = Path("/Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/forecast_2060_v2_1.json")
if src_forecast.exists():
    shutil.copy2(src_forecast, DATA / "forecast.json")
    fc = json.loads((DATA / "forecast.json").read_text(encoding="utf-8"))
    print(f"Copied forecast.json: version={fc['metadata']['version']}, countries={len(fc['countries'])}")
else:
    print("WARNING: source forecast_2060_v2_1.json not found at expected path.")
