#!/usr/bin/env python3
"""
Supplemental v4.0 empirical fetcher using verified live endpoints:
  1. IMF DataMapper API:
     - `NID_NGDP` (Total Investment / Gross Capital Formation % of GDP, 5-year avg)
     - `GGXCNL_NGDP` (General Govt Fiscal Balance % of GDP, 5-year avg)
     - `GGXWDN_NGDP` (General Govt Net Debt % of GDP)
  2. OWID Grapher CSV:
     - `research-spending-gdp` (R&D Expenditure % of GDP)
     - `age-dependency-ratio-projected-to-2100` (Official UN WPP 2060 Old-Age Dependency Ratio)
     - `population-with-un-projections` (Official UN WPP 2060 Population)
  3. University of Notre Dame ND-GAIN Country Index:
     - Dynamically resolves official ZIP from gain.nd.edu download page -> `vulnerability.csv` & `readiness.csv`
"""
import csv
import io
import json
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "exports" / "empirical_v4.json"


def curl_bytes(url, timeout=30):
    return subprocess.check_output(
        ["curl", "-fsSL", "-A", "Mozilla/5.0", "--connect-timeout", "10", "--max-time", str(timeout), url],
        stderr=subprocess.PIPE,
    )


def fetch_imf_series(db, indicator, out_key, avg_years=5):
    url = f"https://www.imf.org/external/datamapper/api/v1/{indicator}"
    try:
        data = json.loads(curl_bytes(url, timeout=30).decode("utf-8"))
        vals = (data.get("values") or {}).get(indicator) or {}
        hit = 0
        for iso, yr_map in vals.items():
            if len(iso) != 3 or iso not in db or not isinstance(yr_map, dict):
                continue
            pts = []
            for yr_s, v in yr_map.items():
                try:
                    yr = int(yr_s)
                    if 2015 <= yr <= 2025 and v is not None:
                        pts.append((yr, float(v)))
                except (ValueError, TypeError):
                    continue
            if not pts:
                continue
            pts.sort()
            if avg_years > 1:
                latest_yr = pts[-1][0]
                rec = [v for y, v in pts if y >= latest_yr - (avg_years - 1)]
                val = sum(rec) / len(rec)
            else:
                val = pts[-1][1]
            db[iso]["metrics"][out_key] = round(val, 2)
            db[iso]["metrics"][f"{out_key}_yr"] = pts[-1][0]
            hit += 1
        print(f"OK IMF {out_key:22s} ({indicator}): {hit} ISO3")
    except Exception as e:
        print(f"MISS IMF {out_key:20s} ({indicator}): {str(e)[:90]}")


def fetch_owid_csv(slug):
    url = f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
    text = curl_bytes(url, timeout=30).decode("utf-8")
    reader = csv.reader(io.StringIO(text))
    header = next(reader)
    rows = list(reader)
    return header, rows


def main():
    db = json.loads(DB_PATH.read_text(encoding="utf-8"))

    # 1. IMF Macro Balance Sheet (Investment % GDP, Fiscal Balance % GDP, Net Debt % GDP)
    fetch_imf_series(db, "NID_NGDP", "gross_cap_form_gdp", avg_years=5)
    fetch_imf_series(db, "GGXCNL_NGDP", "fiscal_balance_gdp", avg_years=5)
    fetch_imf_series(db, "GGXWDN_NGDP", "imf_net_debt_gdp", avg_years=1)

    # 2. OWID R&D % GDP (`research-spending-gdp`)
    try:
        hdr, rows = fetch_owid_csv("research-spending-gdp")
        by_iso = {}
        for row in rows:
            if len(row) > 3 and len(row[1]) == 3 and row[3]:
                try:
                    yr, val = int(float(row[2])), float(row[3])
                    if yr <= 2026:
                        by_iso.setdefault(row[1], []).append((yr, val))
                except ValueError:
                    continue
        hit = 0
        for iso, pts in by_iso.items():
            if iso in db:
                pts.sort()
                db[iso]["metrics"]["rd_gdp"] = round(pts[-1][1], 3)
                db[iso]["metrics"]["rd_gdp_yr"] = pts[-1][0]
                hit += 1
        print(f"OK OWID rd_gdp: {hit} ISO3 (col={hdr[3]})")
    except Exception as e:
        print("MISS OWID rd_gdp:", str(e)[:90])

    # 3. Official UN WPP 2060 Old-Age Dependency Ratio (`age-dependency-ratio-projected-to-2100`)
    for slug in ("age-dependency-ratio-projected-to-2100", "age-dependency-breakdown"):
        try:
            hdr, rows = fetch_owid_csv(slug)
            # Find old-age column
            old_cols = [i for i, c in enumerate(hdr[3:], start=3) if "old" in c.lower() or "65" in c.lower()]
            if not old_cols:
                old_cols = list(range(3, len(hdr)))
            by_iso_60 = {}
            for row in rows:
                if len(row) <= 3 or len(row[1]) != 3:
                    continue
                try:
                    yr = int(float(row[2]))
                except ValueError:
                    continue
                if 2058 <= yr <= 2062:
                    for ci in old_cols:
                        if ci < len(row) and row[ci]:
                            try:
                                by_iso_60.setdefault(row[1], []).append((yr, float(row[ci])))
                                break
                            except ValueError:
                                continue
            if len(by_iso_60) > 150:
                hit = 0
                for iso, pts in by_iso_60.items():
                    if iso in db:
                        p60 = min(pts, key=lambda t: abs(t[0] - 2060))
                        db[iso]["metrics"]["un_old_age_dep_2060"] = round(p60[1], 2)
                        hit += 1
                print(f"OK OWID un_old_age_dep_2060 ({slug}): {hit} ISO3 (cols={[hdr[c] for c in old_cols[:2]]})")
                break
            else:
                print(f"INFO {slug}: only {len(by_iso_60)} 2060 rows, hdr={hdr[3:6]}")
        except Exception as e:
            print(f"MISS {slug}:", str(e)[:80])

    # 4. Official UN WPP 2060 Population (`population-with-un-projections`)
    try:
        hdr, rows = fetch_owid_csv("population-with-un-projections")
        proj_col = next((i for i, c in enumerate(hdr[3:], start=3) if "proj" in c.lower() or "medium" in c.lower()), 4 if len(hdr) > 4 else 3)
        by_iso_60 = {}
        for row in rows:
            if len(row) <= 3 or len(row[1]) != 3:
                continue
            try:
                yr = int(float(row[2]))
            except ValueError:
                continue
            if 2058 <= yr <= 2062:
                vs = row[proj_col] if proj_col < len(row) and row[proj_col] else row[3]
                if vs:
                    try:
                        by_iso_60.setdefault(row[1], []).append((yr, float(vs)))
                    except ValueError:
                        continue
        hit = 0
        for iso, pts in by_iso_60.items():
            if iso in db:
                p60 = min(pts, key=lambda t: abs(t[0] - 2060))
                db[iso]["metrics"]["un_pop_2060_m"] = round(p60[1] / 1_000_000.0, 3)
                hit += 1
        print(f"OK OWID un_pop_2060_m: {hit} ISO3 (cols={hdr[3:5]})")
    except Exception as e:
        print("MISS OWID un_pop_2060_m:", str(e)[:90])

    # 5. Official University of Notre Dame ND-GAIN Country Index
    try:
        html = curl_bytes("https://gain.nd.edu/our-work/country-index/download-data/", timeout=25).decode("utf-8", errors="ignore")
        m_zip = re.search(r'href=["\']([^"\']*ndgain[^"\']*\.zip)["\']', html, re.IGNORECASE)
        if not m_zip:
            m_zip = re.search(r'href=["\']([^"\']*\.zip)["\']', html, re.IGNORECASE)
        if m_zip:
            zurl = m_zip.group(1)
            if zurl.startswith("/"):
                zurl = "https://gain.nd.edu" + zurl
            print("Found ND-GAIN ZIP:", zurl)
            zf = zipfile.ZipFile(io.BytesIO(curl_bytes(zurl, timeout=45)))
            names = zf.namelist()
            vuln_f = next((n for n in names if n.lower().endswith("vulnerability/vulnerability.csv")), None)
            ready_f = next((n for n in names if n.lower().endswith("readiness/readiness.csv")), None)
            for fname, mkey in [(vuln_f, "nd_gain_vuln"), (ready_f, "nd_gain_ready")]:
                if not fname:
                    continue
                reader = csv.reader(io.StringIO(zf.read(fname).decode("utf-8", errors="ignore")))
                hdr = next(reader)
                cnt = 0
                for row in reader:
                    if not row or len(row) < 3:
                        continue
                    iso = row[0].strip()
                    if len(iso) != 3 or iso not in db:
                        continue
                    for cell in reversed(row[2:]):
                        cell = cell.strip()
                        if cell:
                            try:
                                db[iso]["metrics"][mkey] = round(float(cell), 4)
                                cnt += 1
                                break
                            except ValueError:
                                continue
                print(f"OK ND-GAIN {mkey}: {cnt} ISO3")
        else:
            print("MISS ND-GAIN: no zip link found on page")
    except Exception as e:
        print("MISS ND-GAIN:", str(e)[:100])

    DB_PATH.write_text(json.dumps(db, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== v4.0 COMPLETE EMPIRICAL SPOT-CHECK ===")
    for iso in ["FRA", "GBR", "DEU", "ITA", "ESP", "BEL", "NLD", "CHE", "DNK", "SWE", "KOR", "JPN", "SGP", "USA", "CHN", "IND", "BRA", "NGA", "KEN", "ARE", "QAT"]:
        m = db.get(iso, {}).get("metrics", {})
        print(
            f"  {iso}: inv={m.get('gross_cap_form_gdp','-')}% debt={m.get('debt_gdp','-')}% fisc={m.get('fiscal_balance_gdp','-')}% "
            f"kwh10y={m.get('kwh_cagr_10y','-')}% rd={m.get('rd_gdp','-')}% age60={m.get('un_median_age_2060','-')} "
            f"dep60={m.get('un_old_age_dep_2060','-')} ndV={m.get('nd_gain_vuln','-')} ndR={m.get('nd_gain_ready','-')}"
        )


if __name__ == "__main__":
    main()
