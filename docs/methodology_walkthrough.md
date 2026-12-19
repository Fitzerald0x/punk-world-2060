# Walkthrough: Global Futuristic Style Forecast (v1 vs. v2 Empirical Audit)

## Deliverables
- **v2 Empirical Report (Markdown)**: [global_futuristic_style_forecast_v2.md](file:///Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/global_futuristic_style_forecast_v2.md)
- **v2 Data Exports**: [forecast_2060_v2.json](file:///Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/forecast_2060_v2.json) | [forecast_2060_v2.csv](file:///Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/forecast_2060_v2.csv)
- **Live Empirical Raw Cache (13 OWID/WB/Ember/UN/UNODC/V-Dem/TI datasets, 236 economies)**: [owid_empirical.json](file:///Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/owid_empirical.json)
- **Scripts**: [fetch_owid_data.py](file:///Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/fetch_owid_data.py), [build_forecast_v2.py](file:///Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/build_forecast_v2.py), [compare_v1_v2.py](file:///Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/compare_v1_v2.py)

## Validation Summary (`compare_v1_v2.py`)
- **0 errors** across all 197 countries (196 matched directly to live empirical data).
- Exact 100% probability sums, JSON/CSV/Markdown parity, and strict `≥20pp` outlier verification across **15 outlier countries (16 cities)**.
- **v1 → v2 Discrepancy**: **85/197 countries (43.1%)** changed their `#1` primary genre; mean Total Variation Distance = **19.5pp** (median **18.0pp**).

## Verdict Summary
**v2 is materially more accurate overall**—live empirical data eliminated major subjective biases (Caribbean/Botswana Solarpunk myths, Global South renewable blindspots in Kenya/Nepal/Albania, SF Cyberprep error, Europe vs. Post-Soviet Eurasia conflation, and unsupported African catch-up assumptions)—while exposing **4 specific proxy traps** (stale pre-war Palestine data, Haiti crime-vs-collapse misclassification, Tuvalu low-homicide vs. sea-level cliff, and Ireland tax-haven GDP / Vatican cardinal age).
