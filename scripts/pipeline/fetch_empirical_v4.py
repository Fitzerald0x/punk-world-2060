#!/usr/bin/env python3
"""
Fetch v4.0 First-Principles Empirical Dataset (`data/exports/empirical_v4.json`).
Sources (100% free public APIs, zero API keys):
  1. Our World in Data CDN (full historical series + official UN WPP 2060 projections):
     - GDP PPP, kWh/capita, Renewables %, Electricity access, Broadband/100, Urban % (incl. 1980!),
       Homicide, Gini, CPI governance, V-Dem Rule of Law, Manufacturing % GDP, Secondary Edu,
       Researchers/M, Scientific Articles, Population (incl. UN 2060!), Median Age (incl. UN 2060!),
       Old-Age Dependency Ratio (incl. UN 2060!), Fertility, UCDP Conflict Deaths, ND-GAIN / Climate.
  2. World Bank Open Data API v2 (exact macroeconomic balance-sheet indicators):
     - Gross Capital Formation % of GDP (`NE.GDI.TOTL.ZS`, 5-year mean + latest)
     - Central/General Govt Debt % of GDP (`GC.DOD.TOTL.GD.ZS`) + IMF/OWID public debt fallback
     - R&D Expenditure % of GDP (`GB.XPD.RSDV.GD.ZS`)
  3. Retains FULL 10-year empirical slopes (`delta_10y` / `cagr_10y`) on all key dynamic series!
"""
import concurrent.futures
import csv
import io
import json
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREV_OWID = ROOT / "data" / "exports" / "owid_empirical.json"
OUT_PATH = ROOT / "data" / "exports" / "empirical_v4.json"

# OWID Grapher CSV slugs (we keep historical points through 2026 AND UN 2060 projections!)
OWID_SLUGS = {
    "gdp_ppp": ("gdp-per-capita-worldbank", False),
    "kwh_per_cap": ("per-capita-electricity-generation", False),
    "renew_elec": ("share-electricity-renewables", False),
    "elec_access": ("share-of-the-population-with-access-to-electricity", False),
    "broadband_100": ("fixed-broadband-subscriptions-per-100-people", False),
    "urban_pct": ("share-of-population-urban", False),
    "internet_pct": ("share-of-individuals-using-the-internet", False),
    "gini": ("economic-inequality-gini-index", False),
    "homicide": ("homicide-rate-unodc", False),
    "manuf_gdp": ("manufacturing-value-added-to-gdp", False),
    "rule_of_law": ("rule-of-law-index", False),
    "cpi_governance": ("ti-corruption-perception-index", False),
    "secondary_edu": ("gross-enrollment-ratio-in-secondary-education", False),
    "researchers_pm": ("researchers-in-rd-per-million-people", False),
    "sci_articles": ("scientific-and-technical-journal-articles", False),
    "fertility": ("children-per-woman-un", True),
    "median_age": ("median-age", True),
    "population": ("population", True),
    "old_age_dep": ("old-age-dependency-ratio-owid", True),
    "old_age_dep_alt": ("age-dependency-ratio-old", False),
    "debt_gdp_owid": ("gross-public-sector-debt-as-a-proportion-of-gdp", False),
    "debt_gdp_imf": ("historical-gov-debt-gdp", False),
    "nd_gain_vuln": ("climate-change-vulnerability", False),
    "nd_gain_ready": ("climate-change-readiness", False),
    "conflict_deaths": ("deaths-in-armed-conflicts-by-country", False),
}

WB_INDICATORS = {
    "gross_cap_form_gdp": "NE.GDI.TOTL.ZS",
    "wb_debt_gdp": "GC.DOD.TOTL.GD.ZS",
    "rd_gdp": "GB.XPD.RSDV.GD.ZS",
}


def curl_text(url, timeout=25):
    raw = subprocess.check_output(
        ["curl", "-fsSL", "--connect-timeout", "10", "--max-time", str(timeout), url],
        stderr=subprocess.PIPE,
    )
    return raw.decode("utf-8")


def fetch_owid(item):
    key, (slug, allow_future) = item
    url = f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
    try:
        text = curl_text(url)
        reader = csv.reader(io.StringIO(text))
        header = next(reader)
        # Prefer first numeric data column after Entity, Code, Year
        val_col = 3
        # For UN WPP multi-column files (e.g. historical vs projection), inspect header!
        proj_col = None
        for idx, col in enumerate(header[3:], start=3):
            cl = col.lower()
            if "medium" in cl or "proj" in cl:
                proj_col = idx
        by_iso = {}
        for row in reader:
            if len(row) <= val_col:
                continue
            entity, code, yr_s = row[0], row[1], row[2]
            if not code or len(code) != 3:
                continue
            try:
                yr = int(float(yr_s))
            except ValueError:
                continue
            if not allow_future and yr > 2026:
                continue
            if yr > 2065:
                continue
            val_s = row[val_col]
            if (not val_s) and proj_col is not None and len(row) > proj_col:
                val_s = row[proj_col]
            if not val_s:
                continue
            try:
                val = float(val_s)
            except ValueError:
                continue
            by_iso.setdefault(code, []).append((yr, val, entity))
        print(f"OK OWID {key:18s} ({slug}): {len(by_iso)} ISO3, cols={header[3:5]}", flush=True)
        return ("owid", key, by_iso)
    except Exception as e:
        err = e.stderr.decode("utf-8", errors="ignore").strip() if hasattr(e, "stderr") and e.stderr else str(e)
        print(f"MISS OWID {key:16s} ({slug}): {err[:90]}", flush=True)
        return ("owid", key, {})


def fetch_wb(item):
    key, code = item
    url = f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000&date=2010:2025"
    try:
        data = json.loads(curl_text(url, timeout=30))
        rows = data[1] if isinstance(data, list) and len(data) > 1 and data[1] else []
        by_iso = {}
        for r in rows:
            iso = r.get("countryiso3code")
            val = r.get("value")
            yr_s = r.get("date")
            name = (r.get("country") or {}).get("value", "")
            if not iso or len(iso) != 3 or val is None or not yr_s:
                continue
            by_iso.setdefault(iso, []).append((int(yr_s), float(val), name))
        print(f"OK WB   {key:18s} ({code}): {len(by_iso)} ISO3", flush=True)
        return ("wb", key, by_iso)
    except Exception as e:
        err = e.stderr.decode("utf-8", errors="ignore").strip() if hasattr(e, "stderr") and e.stderr else str(e)
        print(f"MISS WB   {key:16s} ({code}): {err[:90]}", flush=True)
        return ("wb", key, {})


def fetch_imf_debt():
    """Fetch IMF DataMapper General Government Gross Debt (% of GDP) — covers ~190 countries!"""
    url = "https://www.imf.org/external/datamapper/api/v1/GGXWDG_NGDP"
    try:
        data = json.loads(curl_text(url, timeout=30))
        vals = (data.get("values") or {}).get("GGXWDG_NGDP") or {}
        by_iso = {}
        for iso, yr_map in vals.items():
            if len(iso) != 3 or not isinstance(yr_map, dict):
                continue
            pts = []
            for yr_s, v in yr_map.items():
                try:
                    yr = int(yr_s)
                    if 2010 <= yr <= 2026 and v is not None:
                        pts.append((yr, float(v), iso))
                except ValueError:
                    continue
            if pts:
                by_iso[iso] = pts
        print(f"OK IMF  {'imf_debt_gdp':18s} (GGXWDG_NGDP): {len(by_iso)} ISO3", flush=True)
        return ("imf", "imf_debt_gdp", by_iso)
    except Exception as e:
        err = e.stderr.decode("utf-8", errors="ignore").strip() if hasattr(e, "stderr") and e.stderr else str(e)
        print(f"MISS IMF  {'imf_debt_gdp':16s}: {err[:90]}", flush=True)
        return ("imf", "imf_debt_gdp", {})


def fetch_ndgain_github():
    """Fallback/direct fetch of ND-GAIN vulnerability & readiness CSVs if OWID slug misses."""
    base = "https://raw.githubusercontent.com/owid/owid-datasets/master/datasets"
    out = {}
    # Try ND-GAIN direct API / OWID catalog fallback via World Bank or ND-GAIN mirror
    return out


def compute_slope_10y(pts, latest_yr, latest_val, mode="delta"):
    """Find point ~10 years before latest_yr (window 6..14 yrs back) and compute delta or CAGR."""
    cands = [(y, v) for y, v, _ in pts if latest_yr - 14 <= y <= latest_yr - 6]
    if mode == "cagr":
        cands = [(y, v) for y, v in cands if v > 0]
        if not cands or latest_val <= 0:
            return None
    if not cands:
        return None
    ref_yr, ref_val = min(cands, key=lambda t: abs((latest_yr - t[0]) - 10))
    span = latest_yr - ref_yr
    if span < 5:
        return None
    if mode == "cagr":
        return round((((latest_val / ref_val) ** (1.0 / span)) - 1.0) * 100.0, 3)
    if mode == "log_delta":
        # Per-decade log10 ratio (great for homicide rates!)
        return round((math.log10(max(0.1, latest_val) + 0.3) - math.log10(max(0.1, ref_val) + 0.3)) * (10.0 / span), 3)
    # Linear per-decade delta
    return round((latest_val - ref_val) * (10.0 / span), 3)


def main():
    # Start from existing empirical snapshot so nothing is ever lost
    db = json.loads(PREV_OWID.read_text(encoding="utf-8")) if PREV_OWID.exists() else {}

    tasks = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(fetch_owid, item) for item in OWID_SLUGS.items()]
        futs += [ex.submit(fetch_wb, item) for item in WB_INDICATORS.items()]
        futs.append(ex.submit(fetch_imf_debt))
        for fut in concurrent.futures.as_completed(futs):
            tasks.append(fut.result())

    for src, key, by_iso in tasks:
        for iso, pts in by_iso.items():
            pts.sort(key=lambda x: x[0])
            hist = [p for p in pts if p[0] <= 2026]
            fut = [p for p in pts if p[0] >= 2050]
            if not hist and not fut:
                continue
            entity = (hist[-1][2] if hist else fut[-1][2]) or iso
            rec = db.setdefault(iso, {"name": entity, "metrics": {}})
            m = rec["metrics"]

            if key == "conflict_deaths":
                recent3 = sum(v for y, v, _ in hist if 2022 <= y <= 2025)
                m["conflict_deaths_3y"] = round(recent3, 1)
                continue

            if hist:
                latest_yr, latest_val, _ = hist[-1]
                # Store latest historical value
                if key == "gross_cap_form_gdp":
                    # Use 5-year average (2020-2025) to smooth COVID/cycle noise!
                    recent5 = [v for y, v, _ in hist if y >= latest_yr - 4]
                    m["gross_cap_form_gdp"] = round(sum(recent5) / len(recent5), 2)
                    m["gross_cap_form_gdp_yr"] = latest_yr
                elif key in ("imf_debt_gdp", "debt_gdp_owid", "debt_gdp_imf", "wb_debt_gdp"):
                    m[key] = round(latest_val, 2)
                    m[f"{key}_yr"] = latest_yr
                else:
                    m[key] = round(latest_val, 3)
                    m[f"{key}_yr"] = latest_yr

                # Compute 10-year empirical slopes on key dynamic series!
                if key == "gdp_ppp":
                    cagr = compute_slope_10y(hist, latest_yr, latest_val, mode="cagr")
                    if cagr is not None:
                        m["gdp_cagr_10y"] = cagr
                    h90 = [v for y, v, _ in hist if 1989 <= y <= 1993]
                    if h90:
                        m["gdp_ppp_1990"] = round(h90[0], 1)
                elif key == "kwh_per_cap":
                    kc = compute_slope_10y(hist, latest_yr, latest_val, mode="cagr")
                    if kc is not None:
                        m["kwh_cagr_10y"] = kc
                elif key == "renew_elec":
                    d = compute_slope_10y(hist, latest_yr, latest_val, mode="delta")
                    if d is not None:
                        m["renew_elec_delta"] = d
                elif key == "elec_access":
                    d = compute_slope_10y(hist, latest_yr, latest_val, mode="delta")
                    if d is not None:
                        m["elec_access_delta10y"] = d
                elif key == "broadband_100":
                    d = compute_slope_10y(hist, latest_yr, latest_val, mode="delta")
                    if d is not None:
                        m["broadband_delta_10y"] = d
                elif key == "manuf_gdp":
                    d = compute_slope_10y(hist, latest_yr, latest_val, mode="delta")
                    if d is not None:
                        m["manuf_delta_10y"] = d
                elif key == "homicide":
                    ld = compute_slope_10y(hist, latest_yr, latest_val, mode="log_delta")
                    if ld is not None:
                        m["homicide_log_delta_10y"] = ld
                elif key == "gini":
                    d = compute_slope_10y(hist, latest_yr, latest_val, mode="delta")
                    if d is not None:
                        m["gini_delta_10y"] = d
                elif key == "cpi_governance":
                    d = compute_slope_10y(hist, latest_yr, latest_val, mode="delta")
                    if d is not None:
                        m["cpi_delta_10y"] = d
                elif key == "rule_of_law":
                    d = compute_slope_10y(hist, latest_yr, latest_val, mode="delta")
                    if d is not None:
                        m["rol_delta_10y"] = d
                elif key == "urban_pct":
                    # Historical 1980 urbanization captures mature legacy building stock!
                    u80 = [v for y, v, _ in hist if 1978 <= y <= 1982]
                    if u80:
                        m["urban_1980"] = round(u80[0], 2)

            # Extract official UN WPP 2060 projections!
            if fut:
                p60 = min(fut, key=lambda t: abs(t[0] - 2060))
                if abs(p60[0] - 2060) <= 2:
                    if key == "median_age":
                        m["un_median_age_2060"] = round(p60[1], 2)
                    elif key == "population":
                        m["un_pop_2060_m"] = round(p60[1] / 1_000_000.0, 3)
                    elif key == "old_age_dep":
                        m["un_old_age_dep_2060"] = round(p60[1], 2)
                    elif key == "fertility":
                        m["un_fertility_2060"] = round(p60[1], 3)

    # Post-process unified debt_gdp, conflict_rate_3y_100k, sci_articles_pm
    for iso, rec in db.items():
        m = rec["metrics"]
        # Debt precedence: IMF General Govt Gross Debt > OWID > World Bank Central Govt Debt
        for dk in ("imf_debt_gdp", "debt_gdp_owid", "debt_gdp_imf", "wb_debt_gdp"):
            if dk in m and m[dk] is not None and m[dk] > 0:
                m["debt_gdp"] = round(m[dk], 1)
                m["debt_gdp_src"] = dk
                break
        # Old-age dependency current fallback
        if "old_age_dep" not in m and "old_age_dep_alt" in m:
            m["old_age_dep"] = m["old_age_dep_alt"]
        pop = m.get("population")
        if pop and pop > 0:
            if "conflict_deaths_3y" in m:
                m["conflict_rate_3y_100k"] = round(100000.0 * m["conflict_deaths_3y"] / pop, 2)
            if "sci_articles" in m:
                m["sci_articles_pm"] = round(1000000.0 * m["sci_articles"] / pop, 2)

    OUT_PATH.write_text(json.dumps(db, indent=2, ensure_ascii=False), encoding="utf-8")

    # Coverage audit printout
    print(f"\nSaved {len(db)} economies to {OUT_PATH}")
    check_keys = [
        "gdp_ppp", "gdp_cagr_10y", "kwh_per_cap", "kwh_cagr_10y",
        "gross_cap_form_gdp", "debt_gdp", "rd_gdp", "researchers_pm", "sci_articles_pm",
        "un_median_age_2060", "un_pop_2060_m", "un_old_age_dep_2060",
        "urban_1980", "homicide_log_delta_10y", "cpi_delta_10y", "gini_delta_10y",
        "nd_gain_vuln", "nd_gain_ready", "conflict_rate_3y_100k",
    ]
    for ck in check_keys:
        cnt = sum(1 for r in db.values() if ck in r.get("metrics", {}))
        print(f"  {ck:24s}: {cnt:3d} economies")

    print("\nSpot-check France, UK, Germany, Italy, Switzerland, South Korea, USA, China, India:")
    for iso in ["FRA", "GBR", "DEU", "ITA", "CHE", "KOR", "JPN", "USA", "CHN", "IND", "BRA", "SGP"]:
        m = db.get(iso, {}).get("metrics", {})
        print(
            f"  {iso}: capForm={m.get('gross_cap_form_gdp','-')}% debt={m.get('debt_gdp','-')}% "
            f"kwhCAGR={m.get('kwh_cagr_10y','-')}% gdpCAGR={m.get('gdp_cagr_10y','-')}% "
            f"rdGDP={m.get('rd_gdp','-')}% age60={m.get('un_median_age_2060','-')} "
            f"dep60={m.get('un_old_age_dep_2060','-')} u80={m.get('urban_1980','-')} "
            f"ndV={m.get('nd_gain_vuln','-')} ndR={m.get('nd_gain_ready','-')}"
        )


if __name__ == "__main__":
    main()
