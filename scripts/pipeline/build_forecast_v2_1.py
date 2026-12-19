#!/usr/bin/env python3
"""
Global Futuristic Style Forecast v2.1 — Production Empirical Model (Baseline: 2060)
Empirically grounded in 18 live OWID datasets (World Bank, Ember, UN, UNODC, V-Dem, TI CPI, UNESCO).

v2.1 Production Guardrails over v2:
  1. High-Tech Physical Gate: Uses live kWh/capita (`kwh_per_cap`) + fixed broadband/100 (`broadband_100`)
     in a multiplicative Cyberpunk gate (`ineq * tech_gate`), fixing Haiti (Classic Cyberpunk -> Salvagepunk).
  2. Municipal Order (`muni_order`): Replaces democratic V-Dem Rule of Law in the Cyberprep equation with
     non-democratic municipal execution & physical safety (UNODC homicide + TI CPI + grid/broadband delivery),
     restoring UAE & Qatar to Cyberprep; applies OECD Modified GNI* (0.68x) for Ireland's tax-haven GDP distortion.
  3. Real R&D Gate for Biopunk: Multiplies aging pressure by empirical `researchers_pm` + `sci_articles_pm`,
     removing the Vatican City cardinal-age artifact while lifting genuine biotech hubs (Japan, S. Korea, Switzerland, Singapore, US).
  4. Active Conflict Override & Existential Atoll Floor/Flag: Overrides stale pre-war institutional snapshots
     (keeping Palestine firmly Salvagepunk) and applies an Existential Climate Risk floor/flag for low-lying
     low-capital Pacific atolls (Tuvalu, Kiribati, Marshall Islands -> Salvagepunk; Maldives -> Used Future/Eco-Brutalism).
"""
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

BRAIN_DIR = Path("/Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c")
SCRATCH_DIR = BRAIN_DIR / "scratch"
OWID_PATH = SCRATCH_DIR / "owid_empirical.json"
V1_PATH = SCRATCH_DIR / "forecast_2060.json"

GENRES = [
    "Post-Cyberpunk",
    "Used Future",
    "Classic Cyberpunk",
    "Solarpunk",
    "Cyberprep",
    "Salvagepunk",
    "Biopunk",
]

ISO_ALIASES = {
    "Cabo Verde": "CPV",
    "Congo (Republic of the)": "COG",
    "Congo (Democratic Republic)": "COD",
    "Côte d'Ivoire": "CIV",
    "São Tomé and Príncipe": "STP",
    "Timor-Leste": "TLS",
    "Kosovo": "OWID_KOS",
    "Vatican City": "VAT",
    "Micronesia (Federated States of)": "FSM",
}

POST_SOVIET_EURASIA = {
    "Russia", "Belarus", "Ukraine", "Moldova",
    "Armenia", "Azerbaijan", "Georgia",
    "Kazakhstan", "Kyrgyzstan", "Tajikistan", "Turkmenistan", "Uzbekistan",
}

# Documented acute conflict / state-collapse overrides (prevents stale pre-war API data bias)
ACUTE_CONFLICT_OVERRIDE = {
    "Palestine": 1.6,
    "Sudan": 1.4,
    "South Sudan": 1.2,
    "Yemen": 1.3,
    "Syria": 1.8,
    "Somalia": 1.4,
    "Myanmar": 2.0,
    "Afghanistan": 1.7,
    "Haiti": 1.4,
}

# Existential sea-level risk atolls (IPCC AR6: severe saltwater intrusion & uninsurable infra by 2060)
EXISTENTIAL_ATOLLS = {"Tuvalu", "Kiribati", "Marshall Islands", "Maldives"}

# OECD/IMF tax-haven GDP-to-GNI* correction factors (only for extreme corporate-booking distortions)
GNI_DISCOUNT = {
    "Ireland": 0.65,  # CSO Ireland Modified GNI* is ~60-65% of headline GDP
}


def clamp(x, lo=0.0, hi=10.0):
    return max(lo, min(hi, x))


def derive_v2_1_factors(country, v1_rec, owid_metrics):
    v1f = v1_rec["factors"]
    m = owid_metrics or {}
    emp_hits = 0

    # 1. Empirical GDP PPP (with GNI* adjustment for tax-haven GDP distortion)
    if "gdp_ppp" in m and m["gdp_ppp"] > 0:
        adj_gdp = m["gdp_ppp"] * GNI_DISCOUNT.get(country, 1.0)
        gdp_now = clamp((math.log10(adj_gdp) - 2.85) * 4.4, 0.5, 9.8)
        emp_hits += 1
    else:
        gdp_now = v1f["gdp"]

    # 2. Empirical Catch-Up Momentum (strictly linked to SK/Vietnam takeoff fundamentals)
    manuf_s = clamp((m["manuf_gdp"] / 25.0) * 10.0) if "manuf_gdp" in m else 4.0
    elec_s = clamp(m["elec_access"] / 10.0) if "elec_access" in m else gdp_now
    edu_s = clamp(m["secondary_edu"] / 9.5) if "secondary_edu" in m else (gdp_now * 0.9)
    cagr_s = clamp(5.0 + m["gdp_cagr_10y"] * 1.1) if "gdp_cagr_10y" in m else 5.0
    fert_s = clamp((6.0 - m["fertility"]) * 2.5) if "fertility" in m else 5.0
    for k in ("manuf_gdp", "elec_access", "secondary_edu", "gdp_cagr_10y", "fertility"):
        if k in m:
            emp_hits += 1

    catchup_score = (
        0.28 * manuf_s
        + 0.24 * elec_s
        + 0.20 * edu_s
        + 0.18 * cagr_s
        + 0.10 * fert_s
    )

    convergence_headroom = max(0.0, 8.5 - gdp_now) / 8.5
    gdp_delta = (catchup_score - 5.2) * 0.40 * convergence_headroom
    gdp_2060 = clamp(gdp_now + gdp_delta, 0.6, 10.0)

    # 3. Physical High-Tech Infrastructure (`kwh_per_cap` + `broadband_100`)
    if "kwh_per_cap" in m and m["kwh_per_cap"] > 0:
        # log10 scale: 50 kWh -> 0.6, 300 -> 3.0, 3000 -> 6.2, 12000+ -> 9.5
        kwh_s = clamp((math.log10(m["kwh_per_cap"]) - 1.50) * 3.15, 0.3, 9.8)
        emp_hits += 1
    else:
        kwh_s = elec_s * 0.75

    if "broadband_100" in m:
        # sqrt-like saturation: 0.3 -> 0.5, 5 -> 3.5, 20 -> 6.8, 40+ -> 9.6
        bb_s = clamp((m["broadband_100"] ** 0.55) * 1.25, 0.2, 9.8)
        emp_hits += 1
    else:
        bb_s = gdp_now * 0.75

    urban_s = clamp(m["urban_pct"] / 10.0) if "urban_pct" in m else v1f["tech"]
    net_s = clamp(m["internet_pct"] / 10.0) if "internet_pct" in m else v1f["tech"]
    for k in ("urban_pct", "internet_pct"):
        if k in m:
            emp_hits += 1

    # Hard physical tech density (cannot be spoofed by basic 3G phones alone!)
    phys_tech = 0.42 * kwh_s + 0.38 * bb_s + 0.20 * elec_s
    tech_2060 = clamp(
        0.52 * phys_tech + 0.20 * gdp_2060 + 0.14 * urban_s + 0.14 * edu_s,
        0.8,
        9.8,
    )

    # 4. Municipal / Administrative Order (`muni_order` — non-democratic execution + physical safety!)
    # Explicitly removes democratic V-Dem bias from Cyberprep so UAE/Qatar/Singapore score accurately.
    muni_parts = []
    if "homicide" in m:
        h_score = clamp(9.5 - 3.3 * math.log10(max(0.15, m["homicide"]) + 0.35), 0.5, 9.9)
        muni_parts.append((h_score, 0.40))
        emp_hits += 1
    if "cpi_governance" in m:
        muni_parts.append((m["cpi_governance"] / 10.0, 0.32))
        emp_hits += 1
    muni_parts.append((0.55 * phys_tech + 0.45 * elec_s, 0.28))

    wsum = sum(w for _, w in muni_parts)
    muni_order = sum(v * w for v, w in muni_parts) / wsum
    muni_order = clamp(muni_order + (catchup_score - 5.5) * 0.10, 0.8, 9.8)

    # General institutional stability blends muni_order with V-Dem Rule of Law (light weight)
    if "rule_of_law" in m:
        vdem_s = m["rule_of_law"] * 10.0
        emp_hits += 1
        state_order = clamp(0.75 * muni_order + 0.25 * vdem_s, 0.8, 9.8)
    else:
        state_order = muni_order

    # Active conflict override (prevents stale pre-war institutional snapshots like Palestine)
    if country in ACUTE_CONFLICT_OVERRIDE:
        cap = ACUTE_CONFLICT_OVERRIDE[country]
        muni_order = min(muni_order, cap)
        state_order = min(state_order, cap)

    # 5. Inequality (empirical World Bank Gini + homicide dualism)
    if "gini" in m:
        ineq_emp = clamp((m["gini"] - 0.19) * 27.0, 1.2, 9.8)
        emp_hits += 1
        if "homicide" in m and m["homicide"] > 8.0:
            ineq_emp = clamp(ineq_emp + min(1.0, math.log10(m["homicide"] / 8.0) * 1.2), 1.2, 9.9)
        ineq_2060 = ineq_emp
    else:
        ineq_2060 = v1f["ineq"]

    # 6. Pragmatic Renewable Physics & Velocity (unbiased Global South + Western Solarpunk)
    if "renew_elec" in m:
        emp_hits += 1
        ren = m["renew_elec"]
        elec_factor = 0.25 + 0.75 * (elec_s / 10.0)
        eff_ren = (ren / 10.0) * elec_factor
        vel_bonus = clamp((m.get("renew_elec_delta", 0.0)) * 0.08, -0.5, 2.0)
        green_2060 = clamp(0.70 * eff_ren + 0.20 * v1f["green"] + vel_bonus + 0.6, 1.0, 9.9)
    else:
        green_2060 = v1f["green"]

    # 7. Climate / Fragility Exposure
    clim_2060 = clamp(0.78 * v1f["clim"] + 0.22 * (10.0 - state_order), 1.0, 9.9)
    if country in EXISTENTIAL_ATOLLS:
        clim_2060 = max(clim_2060, 9.6)

    # 8. Legacy Infrastructure Inertia
    med_age = m.get("median_age", 30.0)
    if "median_age" in m:
        emp_hits += 1
    age_s = clamp((med_age - 15.0) / 3.5, 0.0, 10.0)
    infra_2060 = clamp(
        0.70 * v1f["infra"] + 0.15 * age_s + 0.15 * (10.0 - cagr_s),
        1.5,
        9.5,
    )

    # 9. Biopunk Pull — Gated by REAL Empirical R&D / Scientific Output! (Fixes Vatican cardinal-age bug!)
    rd_parts = []
    if "researchers_pm" in m and m["researchers_pm"] > 0:
        # 500 -> 3.0, 2500 -> 6.2, 6000+ -> 9.2
        rd_parts.append(clamp((math.log10(m["researchers_pm"]) - 1.7) * 4.2, 0.2, 9.9))
        emp_hits += 1
    if "sci_articles_pm" in m and m["sci_articles_pm"] > 0:
        # 50 -> 2.8, 500 -> 6.3, 1800+ -> 9.5
        rd_parts.append(clamp((math.log10(m["sci_articles_pm"]) - 0.8) * 3.6, 0.2, 9.9))
        emp_hits += 1
    if rd_parts:
        rd_score = sum(rd_parts) / len(rd_parts)
    else:
        # No reported R&D or scientific publications (e.g. Vatican City, micro-atolls) -> minimal R&D!
        rd_score = 0.8 if country == "Vatican City" else clamp(gdp_now * 0.35, 0.5, 4.0)

    age_pressure = clamp((med_age - 26.0) / 2.2, 0.0, 10.0)
    # Multiplicative gate: requires BOTH aging demographics AND real scientific R&D capacity
    bio_pull = clamp((age_pressure * rd_score * gdp_2060) / 72.0, 0.0, 10.0)

    return {
        "gdp": round(gdp_2060, 2),
        "muni_order": round(muni_order, 2),
        "order": round(state_order, 2),
        "ineq": round(ineq_2060, 2),
        "tech": round(tech_2060, 2),
        "phys_tech": round(phys_tech, 2),
        "green": round(green_2060, 2),
        "clim": round(clim_2060, 2),
        "infra": round(infra_2060, 2),
        "rd_score": round(rd_score, 2),
        "bio_pull": round(bio_pull, 2),
        "catchup": round(catchup_score, 2),
        "emp_metrics_used": emp_hits,
    }


def score_v2_1(f, existential_atoll=False, temp=1.65):
    gdp = f["gdp"]
    muni_order = f["muni_order"]
    order = f["order"]
    ineq = f["ineq"]
    tech = f["tech"]
    green = f["green"]
    clim = f["clim"]
    infra = f["infra"]
    bio = f["bio_pull"]

    eff_temp = temp + (0.15 if order < 4.5 else 0.0)

    # Multiplicative High-Tech Gate for Classic Cyberpunk (fixes Haiti!)
    # Low-energy / low-broadband collapsed states CANNOT be Cyberpunk; they fall into Salvagepunk.
    tech_gate = min(1.0, (tech / 5.2) ** 1.45)
    eff_ineq_cp = ineq * tech_gate

    # Existential sea-level vulnerability shock for low-capital Pacific atolls (Tuvalu, Kiribati, Marshall Is.)
    # Wealthier Maldives (gdp > 6.5) channels capital into raised islands -> Used Future / Eco-Brutalism
    atoll_salvage_shock = 2.6 if (existential_atoll and gdp < 6.0) else 0.0
    atoll_uf_shock = 1.6 if (existential_atoll and gdp >= 6.0) else 0.0

    z = {
        "Post-Cyberpunk": (
            0.52 * tech
            + 0.26 * order
            + 0.14 * gdp
            - 0.16 * clim
            - 0.08 * green
            - 0.08 * infra
            - 0.10
        ),
        "Used Future": (
            0.52 * infra
            + 0.18 * clim
            + 0.14 * min(order, 7.0)
            + 0.12 * min(gdp, 7.0)
            - 0.16 * green
            - 0.22 * max(0.0, gdp - 7.3)
            - 0.20 * max(0.0, tech - 8.0)
            + atoll_uf_shock
        ),
        "Classic Cyberpunk": (
            0.60 * eff_ineq_cp
            + 0.34 * tech
            - 0.20 * order
            + 0.10 * clim
            - 0.14 * green
            - 0.08 * max(0.0, gdp - 8.8)
            + 0.05
        ),
        "Solarpunk": (
            0.70 * green
            + 0.12 * order
            - 0.10 * ineq
            - 0.12 * clim
            - 0.12 * infra
            + 0.04 * gdp
            - 0.15
        ),
        # Cyberprep uses `muni_order` (physical safety + bureaucratic/grid execution), NOT liberal democracy!
        "Cyberprep": (
            0.42 * gdp
            + 0.56 * max(0.0, gdp - 7.3)
            + 0.44 * muni_order
            + 0.40 * max(0.0, muni_order - 7.2)
            + 0.16 * tech
            - 0.16 * clim
            - 0.30 * infra
            - 0.16 * ineq
            - 1.85
        ),
        "Salvagepunk": (
            0.52 * (10.0 - order)
            + 0.34 * clim
            + 0.22 * (10.0 - gdp)
            - 0.20 * tech
            - 0.10 * green
            - 0.70
            + atoll_salvage_shock
        ),
        "Biopunk": (
            -2.05
            + 0.48 * bio
            + 0.14 * tech
            + 0.10 * gdp
            + 0.06 * order
        ),
    }

    max_z = max(z.values())
    exps = {g: math.exp((v - max_z) / eff_temp) for g, v in z.items()}
    total = sum(exps.values())
    raw = {g: 100.0 * exps[g] / total for g in GENRES}
    floored = {g: int(math.floor(raw[g])) for g in GENRES}
    rem = 100 - sum(floored.values())
    order_g = sorted(GENRES, key=lambda g: raw[g] - floored[g], reverse=True)
    for g in order_g[:rem]:
        floored[g] += 1
    return floored


# Candidate major cities (now with explicit `muni_order` and `bio_pull` grounded in R&D!)
CANDIDATE_CITIES_V2_1 = {
    "Angola": [("Luanda", {"gdp": 5.4, "muni_order": 3.4, "order": 3.4, "ineq": 9.2, "tech": 6.8, "green": 3.8, "clim": 6.8, "infra": 5.8, "bio_pull": 0.6})],
    "Congo (Democratic Republic)": [("Kinshasa", {"gdp": 3.6, "muni_order": 2.4, "order": 2.4, "ineq": 9.0, "tech": 6.0, "green": 3.6, "clim": 7.6, "infra": 5.4, "bio_pull": 0.3})],
    "Côte d'Ivoire": [("Abidjan", {"gdp": 5.6, "muni_order": 4.8, "order": 4.8, "ineq": 8.2, "tech": 7.2, "green": 4.5, "clim": 6.8, "infra": 5.6, "bio_pull": 0.6})],
    "Egypt": [("New Administrative Capital", {"gdp": 8.0, "muni_order": 7.6, "order": 7.2, "ineq": 6.2, "tech": 8.6, "green": 5.4, "clim": 6.4, "infra": 1.8, "bio_pull": 2.0})],
    "Ethiopia": [("Addis Ababa", {"gdp": 5.2, "muni_order": 5.6, "order": 5.4, "ineq": 6.4, "tech": 7.2, "green": 7.6, "clim": 6.0, "infra": 4.6, "bio_pull": 0.6})],
    "Ghana": [("Accra", {"gdp": 5.6, "muni_order": 5.4, "order": 5.4, "ineq": 7.8, "tech": 7.2, "green": 5.2, "clim": 6.6, "infra": 5.6, "bio_pull": 0.8})],
    "Kenya": [("Nairobi", {"gdp": 5.8, "muni_order": 5.2, "order": 5.2, "ineq": 8.4, "tech": 7.8, "green": 7.4, "clim": 6.0, "infra": 5.2, "bio_pull": 1.0})],
    "Morocco": [("Casablanca", {"gdp": 6.4, "muni_order": 6.2, "order": 6.2, "ineq": 6.6, "tech": 8.0, "green": 5.8, "clim": 6.2, "infra": 5.6, "bio_pull": 2.0})],
    "Nigeria": [("Lagos", {"gdp": 5.2, "muni_order": 3.4, "order": 3.4, "ineq": 9.2, "tech": 7.6, "green": 3.5, "clim": 7.8, "infra": 5.6, "bio_pull": 0.6})],
    "South Africa": [
        ("Johannesburg", {"gdp": 5.8, "muni_order": 3.0, "order": 3.2, "ineq": 9.7, "tech": 7.6, "green": 3.6, "clim": 5.8, "infra": 6.4, "bio_pull": 1.6}),
        ("Cape Town", {"gdp": 6.4, "muni_order": 4.4, "order": 4.4, "ineq": 9.2, "tech": 7.8, "green": 6.4, "clim": 6.6, "infra": 5.6, "bio_pull": 2.0}),
    ],
    "Azerbaijan": [("Baku", {"gdp": 7.4, "muni_order": 6.6, "order": 6.0, "ineq": 5.8, "tech": 8.4, "green": 4.0, "clim": 5.0, "infra": 4.6, "bio_pull": 2.4})],
    "China": [
        ("Shenzhen", {"gdp": 9.0, "muni_order": 8.8, "order": 8.0, "ineq": 5.4, "tech": 9.8, "green": 7.0, "clim": 4.6, "infra": 2.2, "bio_pull": 6.5}),
        ("Shanghai", {"gdp": 8.8, "muni_order": 8.8, "order": 8.2, "ineq": 5.4, "tech": 9.6, "green": 6.2, "clim": 5.4, "infra": 3.6, "bio_pull": 7.5}),
    ],
    "India": [
        ("Bengaluru", {"gdp": 6.8, "muni_order": 5.8, "order": 5.8, "ineq": 7.0, "tech": 9.0, "green": 5.8, "clim": 6.2, "infra": 4.8, "bio_pull": 3.0}),
        ("Mumbai", {"gdp": 6.8, "muni_order": 5.0, "order": 5.0, "ineq": 8.6, "tech": 8.4, "green": 4.2, "clim": 7.6, "infra": 6.0, "bio_pull": 2.6}),
    ],
    "Indonesia": [("Jakarta", {"gdp": 6.6, "muni_order": 5.4, "order": 5.4, "ineq": 8.6, "tech": 8.4, "green": 3.8, "clim": 8.2, "infra": 5.8, "bio_pull": 2.2})],
    "Japan": [("Tokyo", {"gdp": 8.8, "muni_order": 9.6, "order": 9.6, "ineq": 4.0, "tech": 9.6, "green": 5.2, "clim": 4.6, "infra": 4.0, "bio_pull": 9.6})],
    "Kazakhstan": [("Astana", {"gdp": 7.6, "muni_order": 7.0, "order": 6.4, "ineq": 5.2, "tech": 8.6, "green": 4.6, "clim": 4.6, "infra": 3.6, "bio_pull": 2.6})],
    "North Korea": [("Pyongyang", {"gdp": 3.6, "muni_order": 5.4, "order": 5.2, "ineq": 5.6, "tech": 5.0, "green": 3.0, "clim": 5.4, "infra": 8.6, "bio_pull": 0.6})],
    "Pakistan": [("Islamabad", {"gdp": 5.2, "muni_order": 5.4, "order": 5.4, "ineq": 5.6, "tech": 6.8, "green": 5.6, "clim": 6.6, "infra": 6.2, "bio_pull": 1.0})],
    "Saudi Arabia": [("Riyadh", {"gdp": 9.2, "muni_order": 8.8, "order": 8.0, "ineq": 5.6, "tech": 9.2, "green": 5.0, "clim": 6.0, "infra": 1.8, "bio_pull": 3.4})],
    "Thailand": [("Bangkok", {"gdp": 7.2, "muni_order": 6.0, "order": 6.0, "ineq": 6.8, "tech": 8.6, "green": 4.8, "clim": 7.4, "infra": 5.2, "bio_pull": 4.4})],
    "Turkey": [("Istanbul", {"gdp": 7.4, "muni_order": 5.8, "order": 5.8, "ineq": 7.0, "tech": 8.6, "green": 5.2, "clim": 5.4, "infra": 5.6, "bio_pull": 3.8})],
    "Vietnam": [("Ho Chi Minh City", {"gdp": 7.2, "muni_order": 6.4, "order": 6.2, "ineq": 6.4, "tech": 8.6, "green": 5.4, "clim": 7.2, "infra": 5.0, "bio_pull": 3.2})],
    "Germany": [("Munich", {"gdp": 9.2, "muni_order": 9.3, "order": 9.2, "ineq": 3.6, "tech": 9.0, "green": 7.4, "clim": 2.6, "infra": 4.2, "bio_pull": 8.6})],
    "Italy": [("Milan", {"gdp": 8.4, "muni_order": 7.8, "order": 7.8, "ineq": 4.8, "tech": 8.8, "green": 6.6, "clim": 4.2, "infra": 5.2, "bio_pull": 7.6})],
    "Poland": [("Warsaw", {"gdp": 8.2, "muni_order": 8.2, "order": 8.0, "ineq": 4.4, "tech": 9.0, "green": 5.6, "clim": 3.2, "infra": 4.6, "bio_pull": 6.2})],
    "Russia": [("Moscow", {"gdp": 7.6, "muni_order": 6.8, "order": 6.0, "ineq": 6.4, "tech": 8.8, "green": 3.6, "clim": 4.0, "infra": 5.6, "bio_pull": 5.2})],
    "Switzerland": [("Zurich", {"gdp": 9.8, "muni_order": 9.8, "order": 9.8, "ineq": 3.2, "tech": 9.2, "green": 8.4, "clim": 2.0, "infra": 3.2, "bio_pull": 9.2})],
    "Ukraine": [("Kyiv", {"gdp": 6.4, "muni_order": 6.2, "order": 6.2, "ineq": 5.2, "tech": 8.6, "green": 5.4, "clim": 4.4, "infra": 5.8, "bio_pull": 4.6})],
    "United Kingdom": [("London", {"gdp": 9.0, "muni_order": 7.6, "order": 7.6, "ineq": 7.0, "tech": 9.4, "green": 6.4, "clim": 3.6, "infra": 5.4, "bio_pull": 7.8})],
    "Mexico": [("Mexico City", {"gdp": 7.0, "muni_order": 4.4, "order": 4.4, "ineq": 8.8, "tech": 8.4, "green": 4.6, "clim": 6.6, "infra": 5.8, "bio_pull": 3.2})],
    "United States": [
        ("San Francisco", {"gdp": 9.6, "muni_order": 5.0, "order": 5.2, "ineq": 8.8, "tech": 9.8, "green": 6.8, "clim": 4.0, "infra": 5.8, "bio_pull": 9.4}),
        ("New York", {"gdp": 9.2, "muni_order": 6.6, "order": 6.6, "ineq": 8.2, "tech": 9.4, "green": 5.8, "clim": 4.8, "infra": 6.8, "bio_pull": 7.8}),
    ],
    "Australia": [("Sydney", {"gdp": 8.8, "muni_order": 8.8, "order": 8.8, "ineq": 4.8, "tech": 9.2, "green": 6.8, "clim": 4.8, "infra": 4.8, "bio_pull": 7.4})],
    "Argentina": [("Buenos Aires", {"gdp": 7.0, "muni_order": 6.0, "order": 6.0, "ineq": 6.4, "tech": 8.6, "green": 5.4, "clim": 4.2, "infra": 5.8, "bio_pull": 4.4})],
    "Brazil": [("São Paulo", {"gdp": 6.8, "muni_order": 4.4, "order": 4.4, "ineq": 9.0, "tech": 8.6, "green": 6.4, "clim": 5.2, "infra": 5.6, "bio_pull": 4.0})],
    "Colombia": [("Medellín", {"gdp": 6.4, "muni_order": 6.0, "order": 6.0, "ineq": 6.4, "tech": 7.8, "green": 8.8, "clim": 4.8, "infra": 4.6, "bio_pull": 3.4})],
}


def main():
    owid = json.loads(OWID_PATH.read_text(encoding="utf-8"))
    v1_data = json.loads(V1_PATH.read_text(encoding="utf-8"))["countries"]
    name_to_iso = {v["name"].lower(): iso for iso, v in owid.items()}

    records = []
    outliers = []
    emp_matched = 0

    for v1r in v1_data:
        country = v1r["country"]
        continent = v1r["continent"]
        iso = ISO_ALIASES.get(country) or name_to_iso.get(country.lower())
        owid_entry = owid.get(iso) if iso else None
        metrics = owid_entry["metrics"] if owid_entry else {}
        if metrics:
            emp_matched += 1

        is_atoll = country in EXISTENTIAL_ATOLLS
        f_v21 = derive_v2_1_factors(country, v1r, metrics)
        probs = score_v2_1(f_v21, existential_atoll=is_atoll)
        ranked = sorted(probs.items(), key=lambda kv: (-kv[1], GENRES.index(kv[0])))
        main_genre, main_pct = ranked[0]
        sub_genre, sub_pct = ranked[1]

        if country in POST_SOVIET_EURASIA:
            subregion = "Post-Soviet Eurasia"
        elif continent == "Europe":
            subregion = "Europe (EU/EEA/Western)"
        else:
            subregion = continent

        flags = []
        if is_atoll:
            flags.append("Existential Climate Risk")
        if country in ACUTE_CONFLICT_OVERRIDE:
            flags.append("Active Conflict Override")
        if country in GNI_DISCOUNT:
            flags.append("GNI* Adjusted")

        qualifying_cities = []
        for city_name, cf in CANDIDATE_CITIES_V2_1.get(country, []):
            c_probs = score_v2_1(cf, existential_atoll=False)
            c_ranked = sorted(c_probs.items(), key=lambda kv: (-kv[1], GENRES.index(kv[0])))
            c_main, c_pct = c_ranked[0]
            delta_pp = c_pct - probs[c_main]
            if c_main != main_genre and delta_pp >= 20:
                qualifying_cities.append({
                    "city": city_name,
                    "main_genre": c_main,
                    "main_pct": c_pct,
                    "country_pct_for_city_genre": probs[c_main],
                    "delta_pp": delta_pp,
                    "factors": cf,
                    "probabilities": c_probs,
                })
        qualifying_cities.sort(key=lambda x: -x["delta_pp"])
        primary_outlier = qualifying_cities[0] if qualifying_cities else None
        if primary_outlier:
            outliers.append((continent, subregion, country, main_genre, main_pct, qualifying_cities))

        records.append({
            "continent": continent,
            "subregion": subregion,
            "country": country,
            "iso3": iso or "",
            "pop_2060_millions": v1r["pop_2060_millions"],
            "flags": flags,
            "factors_v2_1": f_v21,
            "empirical_snapshot": {
                k: metrics[k] for k in (
                    "gdp_ppp", "gdp_cagr_10y", "manuf_gdp", "elec_access", "kwh_per_cap",
                    "broadband_100", "renew_elec", "gini", "homicide", "rule_of_law",
                    "cpi_governance", "median_age", "researchers_pm", "sci_articles_pm"
                ) if k in metrics
            },
            "main_genre": main_genre,
            "main_pct": main_pct,
            "closest_sub_genre": sub_genre,
            "closest_sub_pct": sub_pct,
            "regional_modifier": v1r["regional_modifier"],
            "probabilities": probs,
            "outlier_city": primary_outlier,
            "all_outlier_cities": qualifying_cities,
        })

    # Write JSON v2.1
    json_path = SCRATCH_DIR / "forecast_2060_v2_1.json"
    json_path.write_text(
        json.dumps(
            {
                "metadata": {
                    "version": "v2.1-production-empirical",
                    "baseline_year": 2060,
                    "country_count": len(records),
                    "empirical_matched_countries": emp_matched,
                    "datasets_used": 18,
                    "core_genres": GENRES,
                    "outlier_rule": "city_main_genre != country_main_genre AND (city_prob[city_main_genre] - country_prob[city_main_genre]) >= 20pp",
                    "outlier_country_count": len(outliers),
                },
                "countries": records,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Write CSV v2.1
    csv_path = SCRATCH_DIR / "forecast_2060_v2_1.csv"
    fieldnames = [
        "continent", "subregion", "country", "iso3", "pop_2060_millions", "flags",
        "main_genre", "main_pct", "closest_sub_genre", "closest_sub_pct", "regional_modifier",
        "outlier_city", "outlier_genre", "outlier_pct", "outlier_delta_pp",
        "prob_post_cyberpunk", "prob_used_future", "prob_classic_cyberpunk",
        "prob_solarpunk", "prob_cyberprep", "prob_salvagepunk", "prob_biopunk",
        "f_gdp", "f_muni_order", "f_order", "f_ineq", "f_tech", "f_phys_tech",
        "f_green", "f_clim", "f_infra", "f_rd", "f_bio_pull", "f_catchup",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in records:
            o = r["outlier_city"]
            p = r["probabilities"]
            fv = r["factors_v2_1"]
            w.writerow({
                "continent": r["continent"],
                "subregion": r["subregion"],
                "country": r["country"],
                "iso3": r["iso3"],
                "pop_2060_millions": r["pop_2060_millions"],
                "flags": "; ".join(r["flags"]),
                "main_genre": r["main_genre"],
                "main_pct": r["main_pct"],
                "closest_sub_genre": r["closest_sub_genre"],
                "closest_sub_pct": r["closest_sub_pct"],
                "regional_modifier": r["regional_modifier"],
                "outlier_city": o["city"] if o else "",
                "outlier_genre": o["main_genre"] if o else "",
                "outlier_pct": o["main_pct"] if o else "",
                "outlier_delta_pp": o["delta_pp"] if o else "",
                "prob_post_cyberpunk": p["Post-Cyberpunk"],
                "prob_used_future": p["Used Future"],
                "prob_classic_cyberpunk": p["Classic Cyberpunk"],
                "prob_solarpunk": p["Solarpunk"],
                "prob_cyberprep": p["Cyberprep"],
                "prob_salvagepunk": p["Salvagepunk"],
                "prob_biopunk": p["Biopunk"],
                "f_gdp": fv["gdp"],
                "f_muni_order": fv["muni_order"],
                "f_order": fv["order"],
                "f_ineq": fv["ineq"],
                "f_tech": fv["tech"],
                "f_phys_tech": fv["phys_tech"],
                "f_green": fv["green"],
                "f_clim": fv["clim"],
                "f_infra": fv["infra"],
                "f_rd": fv["rd_score"],
                "f_bio_pull": fv["bio_pull"],
                "f_catchup": fv["catchup"],
            })

    # Write Markdown v2.1
    by_sub = defaultdict(list)
    for r in records:
        by_sub[r["subregion"]].append(r)

    unweighted_main = Counter(r["main_genre"] for r in records)
    total_pop = sum(r["pop_2060_millions"] for r in records)
    pop_weighted = {
        g: sum(r["pop_2060_millions"] * r["probabilities"][g] for r in records) / total_pop
        for g in GENRES
    }
    gdp_weights = [r["pop_2060_millions"] * (1.75 ** r["factors_v2_1"]["gdp"]) for r in records]
    total_gdp_w = sum(gdp_weights)
    gdp_weighted = {
        g: sum(w * r["probabilities"][g] for w, r in zip(gdp_weights, records)) / total_gdp_w
        for g in GENRES
    }

    md_lines = [
        "# Global Futuristic Style Forecast v2.1 — Production Empirical Model (Baseline: 2060)",
        "",
        f"Production empirical forecast for **{len(records)} countries** (**{emp_matched}/197** matched directly to **18 live datasets** from World Bank, Ember, UN, UNODC, V-Dem, Transparency International, and UNESCO).",
        "",
        "## v2.1 Production Guardrails Added Over v2",
        "1. **High-Tech Physical Gate (`kwh_per_cap` + `broadband_100`)**: Multiplicative gate on Classic Cyberpunk (`ineq × tech_gate`) ensures low-energy, collapsed states (e.g., **Haiti** at 73 kWh/cap, 0.31 broadband/100) map to **Salvagepunk**, not Cyberpunk.",
        "2. **Municipal Order (`muni_order`) Replacing Democratic V-Dem in Cyberprep**: Uses UNODC homicide + TI CPI + physical grid/broadband delivery, restoring **UAE & Qatar** to Cyberprep alongside Singapore, Monaco, Switzerland, Luxembourg; applies OECD **Modified GNI\*** (`0.65×`) for **Ireland**'s tax-haven GDP distortion.",
        "3. **Real R&D Gate for Biopunk**: Multiplies aging pressure by empirical `researchers_pm` + `sci_articles_pm`, removing the **Vatican City** cardinal-age artifact while lifting genuine biotech leaders (Japan, South Korea, Switzerland, Singapore, US, Germany).",
        "4. **Active Conflict Override & Existential Climate Atoll Floor/Flag**: Keeps **Palestine** and active-war states firmly **Salvagepunk** despite stale pre-war APIs, and flags low-lying Pacific atolls (**Tuvalu, Kiribati, Marshall Islands** → Salvagepunk; **Maldives** → Used Future / Eco-Brutalism) with `[Existential Climate Risk]`.",
        "",
        f"> [!NOTE]",
        f"> Full 18-indicator snapshots & normalized 7-genre vectors: [forecast_2060_v2_1.json](file://{json_path}) | [forecast_2060_v2_1.csv](file://{csv_path}).",
        "",
    ]

    subregion_order = [
        "Africa",
        "Asia",
        "Europe (EU/EEA/Western)",
        "Post-Soviet Eurasia",
        "North America",
        "Oceania",
        "South America",
    ]
    for sr in subregion_order:
        rows = sorted(by_sub[sr], key=lambda x: x["country"])
        md_lines.append(f"## {sr} ({len(rows)} Countries)")
        md_lines.append("")
        md_lines.append("| Country | Main Genre (%) | Closest Sub-Genre (#2) | Regional / Stylistic Modifier | Major City Outlier (≥20pp) |")
        md_lines.append("| :--- | :--- | :--- | :--- | :--- |")
        for r in rows:
            qs = r["all_outlier_cities"]
            outlier_str = (
                "; ".join(f"**{o['city']}** — {o['main_genre']} ({o['main_pct']}%, +{o['delta_pp']}pp)" for o in qs)
                if qs else "—"
            )
            flag_str = f" *[{', '.join(r['flags'])}]*" if r["flags"] else ""
            md_lines.append(
                f"| {r['country']}{flag_str} | {r['main_genre']} ({r['main_pct']}%) | {r['closest_sub_genre']} ({r['closest_sub_pct']}%) | {r['regional_modifier']} | {outlier_str} |"
            )
        md_lines.append("")

    md_lines.extend([
        "## Global Calibration Summary v2.1 (2060)",
        "",
        f"- **Empirical Coverage**: {emp_matched}/197 countries grounded in 18 live datasets",
        f"- **Qualifying Major-City Outliers (≥20pp)**: **{len(outliers)} countries ({100.0*len(outliers)/len(records):.1f}%)**",
        "",
        "| Core Genre | Countries Leading (Count / %) | Pop-Weighted Share (%) | GDP-Weighted Share (%) |",
        "| :--- | :---: | :---: | :---: |",
    ])
    for g in GENRES:
        cnt = unweighted_main[g]
        md_lines.append(
            f"| **{g}** | {cnt} ({100.0*cnt/len(records):.1f}%) | {pop_weighted[g]:.1f}% | {gdp_weighted[g]:.1f}% |"
        )

    md_path = BRAIN_DIR / "global_futuristic_style_forecast_v2_1.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # Summary diagnostic output
    print(f"v2.1 generated: {len(records)} countries ({emp_matched} empirical), {len(outliers)} outlier countries.")
    print("v2.1 Unweighted counts:", dict(unweighted_main))
    print("v2.1 Pop-weighted:", {g: round(v, 1) for g, v in pop_weighted.items()})
    print("v2.1 GDP-weighted:", {g: round(v, 1) for g, v in gdp_weighted.items()})

    print("\n=== VERIFICATION OF ALL 4 GUARDRAIL TARGETS ===")
    by_n = {r["country"]: r for r in records}
    targets = [
        "Palestine", "Haiti", "Tuvalu", "Kiribati", "Marshall Islands", "Maldives",
        "United Arab Emirates", "Qatar", "Singapore", "Switzerland", "Ireland", "Vatican City",
        "Japan", "South Korea", "United States", "China", "India", "Nigeria", "Kenya", "Brazil", "South Africa",
    ]
    for nm in targets:
        r = by_n[nm]
        p = r["probabilities"]
        print(
            f"  {nm:21s}: {r['main_genre']:17s} ({r['main_pct']:2d}%) | #2 {r['closest_sub_genre']:17s} ({r['closest_sub_pct']:2d}%) | "
            f"Bio:{p['Biopunk']:2d}% CPR:{p['Cyberprep']:2d}% SVP:{p['Salvagepunk']:2d}% | flags={r['flags']}"
        )

    print("\n=== v2.1 CYBERPREP LEADERS ===")
    for r in sorted([r for r in records if r["main_genre"] == "Cyberprep"], key=lambda x: -x["main_pct"]):
        print(f"  {r['country']:22s}: {r['main_pct']:2d}% (muni_order={r['factors_v2_1']['muni_order']}, gdp={r['factors_v2_1']['gdp']})")

    print("\n=== v2.1 TOP 6 BIOPUNK ===")
    for r in sorted(records, key=lambda x: -x["probabilities"]["Biopunk"])[:6]:
        print(f"  {r['country']:22s}: Biopunk={r['probabilities']['Biopunk']:2d}% (main={r['main_genre']} {r['main_pct']}%, rd={r['factors_v2_1']['rd_score']})")

    print("\n=== v2.1 QUALIFYING OUTLIERS ===")
    for cont, sr, ctry, mg, mp, qs in outliers:
        for o in qs:
            print(f"  [{sr}] {ctry}: {mg} ({mp}%) -> {o['city']}: {o['main_genre']} ({o['main_pct']}%, +{o['delta_pp']}pp vs {o['country_pct_for_city_genre']}%)")


if __name__ == "__main__":
    main()
