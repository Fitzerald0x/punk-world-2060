#!/usr/bin/env python3
"""Fetch real empirical country datasets from Our World in Data CDN (World Bank, Ember, UN, UNODC, V-Dem)."""
import concurrent.futures
import csv
import io
import json
import subprocess
from pathlib import Path

OUT_PATH = Path("/Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/owid_empirical.json")

SLUGS = {
    "gdp_ppp": "gdp-per-capita-worldbank",
    "renew_elec": "share-electricity-renewables",
    "elec_access": "share-of-the-population-with-access-to-electricity",
    "urban_pct": "share-of-population-urban",
    "internet_pct": "share-of-individuals-using-the-internet",
    "gini": "economic-inequality-gini-index",
    "homicide": "homicide-rate-unodc",
    "rd_gdp": "research-and-development-expenditure-as-a-share-of-gdp",
    "median_age": "median-age",
    "manuf_gdp": "manufacturing-value-added-to-gdp",
    "rule_of_law": "rule-of-law-index",
    "cpi_governance": "ti-corruption-perception-index",
    "secondary_edu": "gross-enrollment-ratio-in-secondary-education",
    "fertility": "children-per-woman-un",
}


def fetch_slug(item):
    key, slug = item
    url = f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
    try:
        raw = subprocess.check_output(
            ["curl", "-fsSL", "--connect-timeout", "8", "--max-time", "20", url],
            stderr=subprocess.PIPE,
        )
        text = raw.decode("utf-8")
        reader = csv.reader(io.StringIO(text))
        header = next(reader)
        # Standard OWID CSV: Entity, Code, Year, <metric>, ...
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
        print(f"OK {key:15s} ({slug}): {len(by_iso)} countries, col='{header[val_col]}'", flush=True)
        return key, by_iso
    except Exception as e:
        err = e.stderr.decode("utf-8", errors="ignore").strip() if hasattr(e, "stderr") and e.stderr else str(e)
        print(f"MISS {key:15s} ({slug}): {err[:100]}", flush=True)
        return key, {}


def main():
    countries = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(fetch_slug, SLUGS.items()))

    for key, by_iso in results:
        for iso3, vals in by_iso.items():
            vals.sort(key=lambda x: x[0])
            latest_yr, latest_val, entity = vals[-1]
            rec = countries.setdefault(iso3, {"name": entity, "metrics": {}})
            rec["metrics"][key] = round(latest_val, 3)
            rec["metrics"][f"{key}_yr"] = latest_yr

            # Compute 10-year annualized growth / velocity for key series
            if key == "gdp_ppp":
                past = [v for y, v, _ in vals if latest_yr - 12 <= y <= latest_yr - 7 and v > 0]
                if past and latest_val > 0:
                    # Find closest point ~10 yrs before latest
                    ref_yr, ref_val, _ = min(
                        ((y, v, e) for y, v, e in vals if v > 0 and latest_yr - 12 <= y <= latest_yr - 6),
                        key=lambda t: abs((latest_yr - t[0]) - 10),
                    )
                    span = latest_yr - ref_yr
                    if span >= 5:
                        cagr = ((latest_val / ref_val) ** (1.0 / span) - 1.0) * 100.0
                        rec["metrics"]["gdp_cagr_10y"] = round(cagr, 3)
                # Also store 1990/1995 historical snapshot for SK/Vietnam/Africa benchmarking
                hist90 = [v for y, v, _ in vals if 1989 <= y <= 1993]
                if hist90:
                    rec["metrics"]["gdp_ppp_1990"] = round(hist90[0], 1)

            if key == "renew_elec":
                past = [(y, v) for y, v, _ in vals if latest_yr - 10 <= y <= latest_yr - 5]
                if past:
                    ref_yr, ref_val = min(past, key=lambda t: abs((latest_yr - t[0]) - 8))
                    rec["metrics"]["renew_elec_delta"] = round(latest_val - ref_val, 2)

            if key == "elec_access":
                past = [(y, v) for y, v, _ in vals if latest_yr - 12 <= y <= latest_yr - 6]
                if past:
                    ref_yr, ref_val = min(past, key=lambda t: abs((latest_yr - t[0]) - 10))
                    rec["metrics"]["elec_access_delta10y"] = round(latest_val - ref_val, 2)

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(countries, f, indent=2, ensure_ascii=False)
    print(f"Saved {len(countries)} ISO-3 economies to {OUT_PATH}")


if __name__ == "__main__":
    main()
