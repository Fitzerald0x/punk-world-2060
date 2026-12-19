#!/usr/bin/env python3
"""Fetch supplemental live OWID datasets for v2.1 guardrails:
  - Per-capita electricity consumption (kWh/person)
  - Fixed broadband subscriptions per 100 people
  - UCDP armed conflict deaths (recent 3-year sum + rate)
  - R&D / scientific output proxy (researchers per million / articles)
"""
import concurrent.futures
import csv
import io
import json
import subprocess
from pathlib import Path

BASE_PATH = Path("/Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/owid_empirical.json")

EXTRA_SLUGS = {
    "kwh_per_cap": "per-capita-electricity-generation",
    "broadband_100": "fixed-broadband-subscriptions-per-100-people",
    "conflict_deaths": "deaths-in-armed-conflicts-based-on-where-they-occurred",
    "researchers_pm": "researchers-in-rd-per-million-people",
    "sci_articles": "scientific-and-technical-journal-articles",
    "population": "population",
}


def fetch_slug(item):
    key, slug = item
    url = f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
    try:
        raw = subprocess.check_output(
            ["curl", "-fsSL", "--connect-timeout", "8", "--max-time", "20", url],
            stderr=subprocess.PIPE,
        )
        reader = csv.reader(io.StringIO(raw.decode("utf-8")))
        header = next(reader)
        val_col = 3
        by_iso = {}
        for row in reader:
            if len(row) <= val_col:
                continue
            entity, code, yr_s, val_s = row[0], row[1], row[2], row[val_col]
            if not code or len(code) != 3 or not val_s:
                continue
            try:
                yr = int(float(yr_s))
                val = float(val_s)
            except ValueError:
                continue
            if yr > 2026:
                continue
            by_iso.setdefault(code, []).append((yr, val, entity))
        print(f"OK {key:16s} ({slug}): {len(by_iso)} countries, col='{header[val_col]}'", flush=True)
        return key, by_iso
    except Exception as e:
        err = e.stderr.decode("utf-8", errors="ignore").strip() if hasattr(e, "stderr") and e.stderr else str(e)
        print(f"MISS {key:16s} ({slug}): {err[:100]}", flush=True)
        return key, {}


def main():
    db = json.loads(BASE_PATH.read_text(encoding="utf-8"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(fetch_slug, EXTRA_SLUGS.items()))

    for key, by_iso in results:
        for iso3, vals in by_iso.items():
            vals.sort(key=lambda x: x[0])
            latest_yr, latest_val, entity = vals[-1]
            rec = db.setdefault(iso3, {"name": entity, "metrics": {}})
            if key == "conflict_deaths":
                # Sum recent 3 years (2022-2025) to capture active acute conflict!
                recent3 = sum(v for y, v, _ in vals if y >= 2022)
                rec["metrics"]["conflict_deaths_3y"] = round(recent3, 1)
                rec["metrics"]["conflict_deaths_latest_yr"] = latest_yr
            else:
                rec["metrics"][key] = round(latest_val, 3)
                rec["metrics"][f"{key}_yr"] = latest_yr

    # Compute per-capita conflict rate (per 100k over 3y) & scientific articles per million
    for iso3, rec in db.items():
        m = rec["metrics"]
        pop = m.get("population")
        if pop and pop > 0:
            if "conflict_deaths_3y" in m:
                m["conflict_rate_3y_100k"] = round(100000.0 * m["conflict_deaths_3y"] / pop, 2)
            if "sci_articles" in m:
                m["sci_articles_pm"] = round(1000000.0 * m["sci_articles"] / pop, 2)

    BASE_PATH.write_text(json.dumps(db, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Updated {BASE_PATH} ({len(db)} economies).")

    # Quick spot check on our key test cases!
    print("\nSpot-check new v2.1 empirical indicators:")
    for iso in ["PSE", "HTI", "SDN", "MMR", "UKR", "ZAF", "BRA", "NGA", "USA", "ARE", "QAT", "SGP", "CHE", "IRL", "JPN", "KOR", "VAT", "TUV", "MDV"]:
        m = db.get(iso, {}).get("metrics", {})
        print(
            f"  {iso}: kwh={m.get('kwh_per_cap', '-')}, bb100={m.get('broadband_100', '-')}, "
            f"conf3y_100k={m.get('conflict_rate_3y_100k', '-')}, res_pm={m.get('researchers_pm', '-')}, "
            f"sci_pm={m.get('sci_articles_pm', '-')}"
        )


if __name__ == "__main__":
    main()
