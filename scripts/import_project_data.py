#!/usr/bin/env python3
"""Import the finalized 2060 Baseline (v2.1), Option A (AGI), Option B (+2.5C),
exports, reports, and reproducible scripts into the canonical workspace."""
import json
import shutil
from pathlib import Path

SRC_BRAIN = Path("/Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c")
SRC_SCRATCH = SRC_BRAIN / "scratch"
ROOT = Path("/Users/hoboi/Documents/The Punk World of 2060")

DIRS = [
    ROOT / "data" / "scenarios",
    ROOT / "data" / "exports",
    ROOT / "docs",
    ROOT / "scripts" / "pipeline",
]
for d in DIRS:
    d.mkdir(parents=True, exist_ok=True)

COPIES = [
    # Canonical JSON datasets for the web app
    (SRC_SCRATCH / "forecast_2060_v2_1.json", ROOT / "data" / "scenarios" / "baseline_2060.json"),
    (SRC_SCRATCH / "forecast_2060_v2_1.json", ROOT / "data" / "forecast.json"),
    (SRC_SCRATCH / "option_a_agi_abundance_2060.json", ROOT / "data" / "scenarios" / "option_a_agi_abundance_2060.json"),
    (SRC_SCRATCH / "option_b_climate_shock_2060.json", ROOT / "data" / "scenarios" / "option_b_climate_shock_2060.json"),
    # CSV & empirical raw data exports
    (SRC_SCRATCH / "forecast_2060_v2_1.csv", ROOT / "data" / "exports" / "baseline_2060_v2_1.csv"),
    (SRC_SCRATCH / "option_a_agi_abundance_2060.csv", ROOT / "data" / "exports" / "option_a_agi_abundance_2060.csv"),
    (SRC_SCRATCH / "option_b_climate_shock_2060.csv", ROOT / "data" / "exports" / "option_b_climate_shock_2060.csv"),
    (SRC_SCRATCH / "owid_empirical.json", ROOT / "data" / "exports" / "owid_empirical.json"),
    # Markdown reports & methodology docs
    (SRC_BRAIN / "global_futuristic_style_forecast_v2_1.md", ROOT / "docs" / "baseline_v2_1_report.md"),
    (SRC_BRAIN / "option_a_agi_abundance_2060.md", ROOT / "docs" / "option_a_agi_abundance_2060.md"),
    (SRC_BRAIN / "option_b_climate_shock_2060.md", ROOT / "docs" / "option_b_climate_shock_2060.md"),
    (SRC_BRAIN / "walkthrough.md", ROOT / "docs" / "methodology_walkthrough.md"),
    # Reproducible modeling scripts
    (SRC_SCRATCH / "build_forecast_v2_1.py", ROOT / "scripts" / "pipeline" / "build_forecast_v2_1.py"),
    (SRC_SCRATCH / "build_scenarios.py", ROOT / "scripts" / "pipeline" / "build_scenarios.py"),
    (SRC_SCRATCH / "fetch_owid_data.py", ROOT / "scripts" / "pipeline" / "fetch_owid_data.py"),
    (SRC_SCRATCH / "fetch_owid_v2_1.py", ROOT / "scripts" / "pipeline" / "fetch_owid_v2_1.py"),
]

copied = 0
for src, dst in COPIES:
    if src.exists():
        shutil.copy2(src, dst)
        copied += 1
        print(f"OK {dst.relative_to(ROOT)} ({dst.stat().st_size / 1024:.1f} KB)")
    else:
        print(f"MISS {src}")

# Audit outlier cities across all 3 scenarios vs cities.json
cities_meta = json.loads((ROOT / "data" / "cities.json").read_text(encoding="utf-8"))
all_needed_cities = set()
for name in ("baseline_2060.json", "option_a_agi_abundance_2060.json", "option_b_climate_shock_2060.json"):
    d = json.loads((ROOT / "data" / "scenarios" / name).read_text(encoding="utf-8"))
    sc_cities = []
    for c in d["countries"]:
        for o in c.get("all_outlier_cities", []):
            sc_cities.append(o["city"])
            all_needed_cities.add(o["city"])
    print(f"Scenario {name}: {len(d['countries'])} countries, {len(sc_cities)} outlier cities")

missing_cities = sorted(all_needed_cities - set(cities_meta.keys()))
print(f"\nCopied {copied}/{len(COPIES)} files. Missing city footprints: {missing_cities}")
