#!/usr/bin/env python3
"""
Global Futuristic Style Forecast v3.0 — Dynamic 2060 Trajectory Model
100% self-contained inside workspace (reads local data/exports/owid_empirical.json,
data/exports/structural_anchors_v2_1.json, and data/world-cities.json).

v3.0 Upgrades over v2.1:
  1. Dynamic 35-Year 2060 Trajectories:
     - Projects 2060 Median Age (`median_age_2060`) from 2023 age + fertility.
     - Dynamic 2060 Safety & Municipal Order (`muni_order_2060`): demographic aging dividend,
       institutional/grid formalization, and AI/sensor surveillance diffusion (with conflict &
       narco-capture friction guardrails).
     - Dynamic 2060 Inequality (`ineq_2060`): AI/capital skill-premium drift vs high-order
       redistribution compression.
  2. Biopunk Recalibration:
     - Drives `age_pressure` from projected `median_age_2060` x empirical R&D density
       (`researchers_pm` + `sci_articles_pm`) x GDP, lifting excessive `-2.05` suppression so
       aging R&D hubs (South Korea, Japan, Switzerland, Denmark, Singapore, Germany) accurately
       surface as Biopunk leaders/contenders.
  3. Expanded 60-Metro Global City Outlier Engine (`>=15pp` divergence):
     - Evaluates ~60 major metros across all 6 continents and auto-syncs accurate area-scaled
       geodesic footprints into `data/cities.json`.
"""
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OWID_PATH = ROOT / "data" / "exports" / "owid_empirical.json"
ANCHORS_PATH = ROOT / "data" / "exports" / "structural_anchors_v2_1.json"
WORLD_CITIES_PATH = ROOT / "data" / "world-cities.json"
CITIES_GEO_PATH = ROOT / "data" / "cities.json"

OUT_JSON = ROOT / "data" / "scenarios" / "baseline_2060.json"
OUT_CSV = ROOT / "data" / "exports" / "baseline_2060.csv"
OUT_MD = ROOT / "docs" / "baseline_v3_report.md"

GENRES = [
    "Post-Cyberpunk",
    "Used Future",
    "Classic Cyberpunk",
    "Solarpunk",
    "Cyberprep",
    "Salvagepunk",
    "Biopunk",
]

OUTLIER_THRESHOLD_PP = 15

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

EXISTENTIAL_ATOLLS = {"Tuvalu", "Kiribati", "Marshall Islands", "Maldives"}

GNI_DISCOUNT = {
    "Ireland": 0.56,
}


def clamp(x, lo=0.0, hi=10.0):
    return max(lo, min(hi, x))


def derive_v3_factors(country, anchor_rec, owid_metrics):
    bf = anchor_rec["base_factors"]
    m = owid_metrics or {}
    emp_hits = 0

    # 1. Empirical GDP PPP (with GNI* adjustment for tax-haven GDP distortion)
    if "gdp_ppp" in m and m["gdp_ppp"] > 0:
        adj_gdp = m["gdp_ppp"] * GNI_DISCOUNT.get(country, 1.0)
        gdp_now = clamp((math.log10(adj_gdp) - 2.85) * 4.4, 0.5, 9.8)
        emp_hits += 1
    else:
        gdp_now = bf["gdp"]

    # 2. Empirical Catch-Up Momentum (35-year convergence fundamentals)
    manuf_s = clamp((m["manuf_gdp"] / 25.0) * 10.0) if "manuf_gdp" in m else 4.0
    elec_s = clamp(m["elec_access"] / 10.0) if "elec_access" in m else gdp_now
    edu_s = clamp(m["secondary_edu"] / 9.5) if "secondary_edu" in m else (gdp_now * 0.9)
    cagr_s = clamp(5.0 + m["gdp_cagr_10y"] * 1.1) if "gdp_cagr_10y" in m else 5.0
    fert = m.get("fertility", 2.2)
    fert_s = clamp((6.0 - fert) * 2.5) if "fertility" in m else 5.0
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

    convergence_headroom = max(0.0, 8.6 - gdp_now) / 8.6
    gdp_delta = (catchup_score - 5.1) * 0.44 * convergence_headroom
    gdp_2060 = clamp(gdp_now + gdp_delta, 0.6, 10.0)

    # 3. Projected 2060 Median Age (UN WPP-calibrated 35-year demographic trajectory)
    med_age_now = m.get("median_age", 30.0)
    if "median_age" in m:
        emp_hits += 1
    age_delta = clamp(6.5 + (2.7 - fert) * 4.2, 4.8, 15.0)
    median_age_2060 = round(clamp(med_age_now + age_delta, 19.5, 59.5), 1)

    # 4. Physical High-Tech Infrastructure (`kwh_per_cap` + `broadband_100` + 35y diffusion)
    if "kwh_per_cap" in m and m["kwh_per_cap"] > 0:
        kwh_s = clamp((math.log10(m["kwh_per_cap"]) - 1.50) * 3.15, 0.3, 9.8)
        emp_hits += 1
    else:
        kwh_s = elec_s * 0.75

    if "broadband_100" in m:
        bb_s = clamp((m["broadband_100"] ** 0.55) * 1.25, 0.2, 9.8)
        emp_hits += 1
    else:
        bb_s = gdp_now * 0.75

    urban_s = clamp(m["urban_pct"] / 10.0) if "urban_pct" in m else bf["tech"]
    for k in ("urban_pct", "internet_pct"):
        if k in m:
            emp_hits += 1

    phys_tech_now = 0.42 * kwh_s + 0.38 * bb_s + 0.20 * elec_s
    # 35-year secular digital & electrification expansion scaled by catch-up & headroom
    tech_diffusion = clamp((catchup_score - 3.5) * 0.14, 0.0, 0.75) * (1.0 - phys_tech_now / 11.0)
    phys_tech = clamp(phys_tech_now + tech_diffusion, 0.4, 9.8)
    tech_2060 = clamp(
        0.52 * phys_tech + 0.20 * gdp_2060 + 0.14 * urban_s + 0.14 * edu_s,
        0.8,
        9.8,
    )

    # 5. Dynamic 2060 Safety & Municipal Order (`muni_order_2060`)
    muni_parts = []
    if "homicide" in m:
        h_score = clamp(9.5 - 3.3 * math.log10(max(0.15, m["homicide"]) + 0.35), 0.5, 9.9)
        muni_parts.append((h_score, 0.40))
        emp_hits += 1
    if "cpi_governance" in m:
        muni_parts.append((m["cpi_governance"] / 10.0, 0.32))
        emp_hits += 1
    muni_parts.append((0.55 * phys_tech_now + 0.45 * elec_s, 0.28))

    wsum = sum(w for _, w in muni_parts)
    muni_order_now = sum(v * w for v, w in muni_parts) / wsum

    # Three documented 35-year safety/order trajectories:
    # (a) Demographic aging dividend: shrinking 15-29 youth bulge lowers street violence
    aging_dividend = (
        clamp((median_age_2060 - 28.0) / 22.0, 0.0, 1.0)
        * max(0.0, 1.0 - muni_order_now / 10.2)
        * 0.85
    )
    # (b) Institutional & economic formalization momentum
    formalization_shift = clamp((catchup_score - 5.2) * 0.24, -0.45, 0.85)
    # (c) AI/sensor surveillance & cashless payment-rail diffusion in electrified states
    surveillance_shift = (
        clamp((phys_tech - 3.5) / 6.0, 0.0, 1.0)
        * max(0.0, 1.0 - muni_order_now / 10.0)
        * 0.55
    )
    raw_order_delta = aging_dividend + formalization_shift + surveillance_shift

    # Guardrail: narco-cartel / deep institutional capture dampens order gains by 45%
    hom_now = m.get("homicide", 3.0)
    cpi_now = m.get("cpi_governance", 45.0)
    if hom_now > 16.0 and cpi_now < 36.0 and raw_order_delta > 0:
        raw_order_delta *= 0.55

    muni_order = clamp(muni_order_now + raw_order_delta, 0.8, 9.8)

    if "rule_of_law" in m:
        vdem_s = m["rule_of_law"] * 10.0
        emp_hits += 1
        state_order = clamp(0.75 * muni_order + 0.25 * vdem_s, 0.8, 9.8)
    else:
        state_order = muni_order

    if country in ACUTE_CONFLICT_OVERRIDE:
        cap = ACUTE_CONFLICT_OVERRIDE[country]
        muni_order = min(muni_order, cap)
        state_order = min(state_order, cap)

    safety_delta_2060 = round(muni_order - muni_order_now, 2)

    # 6. Dynamic 2060 Inequality (`ineq_2060`)
    if "gini" in m:
        ineq_now = clamp((m["gini"] - 0.19) * 27.0, 1.2, 9.8)
        emp_hits += 1
        if "homicide" in m and m["homicide"] > 8.0:
            # Slightly softened in 2060 as street crime moderates with aging
            dualism = min(0.85, math.log10(m["homicide"] / 8.0) * 1.05)
            ineq_now = clamp(ineq_now + dualism, 1.2, 9.9)
    else:
        ineq_now = bf["ineq"]

    # AI/capital skill premium vs. high-order redistribution compression
    ineq_delta = 0.0
    if tech_2060 >= 5.5 and (muni_order < 7.6 or ineq_now >= 4.8):
        ineq_delta += 0.35 * clamp((tech_2060 - 5.0) / 4.5, 0.0, 1.0)
    if muni_order >= 8.2 and ineq_now <= 4.6:
        ineq_delta -= 0.25
    if catchup_score >= 6.4 and ineq_now >= 6.8 and safety_delta_2060 >= 0.4:
        ineq_delta -= 0.20

    ineq_2060 = clamp(ineq_now + ineq_delta, 1.2, 9.9)
    ineq_delta_2060 = round(ineq_2060 - ineq_now, 2)

    # 7. Renewable Physics & 35-Year Velocity
    if "renew_elec" in m:
        emp_hits += 1
        ren = m["renew_elec"]
        elec_factor = 0.25 + 0.75 * (elec_s / 10.0)
        eff_ren = (ren / 10.0) * elec_factor
        vel_bonus = clamp((m.get("renew_elec_delta", 0.0)) * 0.085, -0.5, 2.2)
        green_2060 = clamp(0.68 * eff_ren + 0.20 * bf["green"] + vel_bonus + 0.7, 1.0, 9.9)
    else:
        green_2060 = bf["green"]

    # 8. Climate / Fragility Exposure
    clim_2060 = clamp(0.80 * bf["clim"] + 0.20 * (10.0 - state_order), 1.0, 9.9)
    if country in EXISTENTIAL_ATOLLS:
        clim_2060 = max(clim_2060, 9.6)

    # 9. Legacy Infrastructure Inertia (incorporates projected 2060 aging)
    age_s_2060 = clamp((median_age_2060 - 20.0) / 3.8, 0.0, 10.0)
    infra_2060 = clamp(
        0.72 * bf["infra"] + 0.14 * age_s_2060 + 0.14 * (10.0 - cagr_s),
        1.5,
        9.5,
    )

    # 10. Biopunk Pull — Projected 2060 Aging Pressure x Frontier R&D Density x Capital/Order
    res_s = (
        clamp(((m["researchers_pm"] / 9500.0) ** 0.62) * 10.0, 0.2, 10.0)
        if ("researchers_pm" in m and m["researchers_pm"] > 0)
        else None
    )
    art_s = (
        clamp(((m["sci_articles_pm"] / 2600.0) ** 0.55) * 10.0, 0.2, 10.0)
        if ("sci_articles_pm" in m and m["sci_articles_pm"] > 0)
        else None
    )
    if res_s is not None:
        emp_hits += 1
    if art_s is not None:
        emp_hits += 1

    if res_s is not None and art_s is not None:
        rd_score = 0.68 * res_s + 0.32 * art_s
    elif res_s is not None:
        rd_score = res_s
    elif art_s is not None:
        rd_score = art_s * 0.85
    else:
        rd_score = 0.6 if country == "Vatican City" else clamp(gdp_now * 0.26, 0.4, 3.2)

    # Uses projected 2060 median age (S. Korea 59.3, Japan 59.5, Switzerland 54.2, Denmark 52.7, Singapore 49.0)
    age_pressure_2060 = clamp((median_age_2060 - 33.0) / 2.55, 0.0, 10.0)
    effective_bio_demand = 0.80 * age_pressure_2060 + 0.20 * rd_score
    # Frontier R&D x deep biotech capital x institutional capacity cleanly separates true biotech powerhouses
    bio_raw = (
        effective_bio_demand
        * (rd_score / 8.2)
        * ((gdp_2060 / 8.3) ** 1.45)
        * ((state_order / 8.3) ** 0.45)
    )
    bio_pull = clamp(bio_raw, 0.0, 10.0)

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
        "median_age_2060": median_age_2060,
        "safety_delta_2060": safety_delta_2060,
        "ineq_delta_2060": ineq_delta_2060,
        "emp_metrics_used": emp_hits,
    }


def score_v3(f, existential_atoll=False, temp=1.65):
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

    tech_gate = min(1.0, (tech / 5.2) ** 1.45)
    eff_ineq_cp = ineq * tech_gate

    atoll_salvage_shock = 2.8 if (existential_atoll and gdp < 6.2) else 0.0
    atoll_uf_shock = 1.6 if (existential_atoll and gdp >= 6.2) else 0.0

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
        # v3 Biopunk recalibration: gated by 2060 age x frontier R&D x capital
        "Biopunk": (
            -1.08
            + 0.58 * bio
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


# Expanded 60-Metro Global City Candidate Pool (every city exists in data/world-cities.json!)
CANDIDATE_CITIES_V3 = {
    # --- AFRICA ---
    "Angola": [("Luanda", {"gdp": 5.6, "muni_order": 3.7, "order": 3.7, "ineq": 9.2, "tech": 7.0, "green": 3.8, "clim": 6.8, "infra": 5.8, "bio_pull": 0.6})],
    "Congo (Democratic Republic)": [("Kinshasa", {"gdp": 3.8, "muni_order": 2.6, "order": 2.6, "ineq": 9.0, "tech": 6.2, "green": 3.6, "clim": 7.6, "infra": 5.4, "bio_pull": 0.3})],
    "Côte d'Ivoire": [("Abidjan", {"gdp": 5.8, "muni_order": 5.1, "order": 5.1, "ineq": 8.2, "tech": 7.4, "green": 4.5, "clim": 6.8, "infra": 5.6, "bio_pull": 0.6})],
    "Egypt": [
        ("New Administrative Capital", {"gdp": 8.6, "muni_order": 8.4, "order": 7.8, "ineq": 6.0, "tech": 9.1, "green": 5.6, "clim": 6.2, "infra": 1.6, "bio_pull": 2.2}),
        ("Cairo", {"gdp": 5.8, "muni_order": 5.4, "order": 5.2, "ineq": 7.2, "tech": 7.4, "green": 3.6, "clim": 7.4, "infra": 7.6, "bio_pull": 1.6}),
    ],
    "Ethiopia": [("Addis Ababa", {"gdp": 5.6, "muni_order": 6.2, "order": 6.0, "ineq": 6.0, "tech": 7.6, "green": 9.0, "clim": 5.4, "infra": 4.2, "bio_pull": 0.7})],
    "Ghana": [("Accra", {"gdp": 6.0, "muni_order": 5.2, "order": 5.2, "ineq": 8.6, "tech": 7.8, "green": 5.0, "clim": 6.6, "infra": 5.6, "bio_pull": 0.8})],
    "Kenya": [("Nairobi", {"gdp": 6.0, "muni_order": 5.4, "order": 5.4, "ineq": 8.4, "tech": 8.0, "green": 7.4, "clim": 6.0, "infra": 5.2, "bio_pull": 1.2})],
    "Morocco": [("Casablanca", {"gdp": 6.8, "muni_order": 6.7, "order": 6.5, "ineq": 6.4, "tech": 8.2, "green": 6.2, "clim": 6.0, "infra": 5.2, "bio_pull": 2.2})],
    "Nigeria": [("Lagos", {"gdp": 5.4, "muni_order": 3.7, "order": 3.7, "ineq": 9.2, "tech": 7.8, "green": 3.5, "clim": 7.8, "infra": 5.6, "bio_pull": 0.7})],
    "Rwanda": [("Kigali", {"gdp": 5.6, "muni_order": 7.8, "order": 7.4, "ineq": 5.4, "tech": 7.6, "green": 8.6, "clim": 5.0, "infra": 3.4, "bio_pull": 1.4})],
    "South Africa": [
        ("Johannesburg", {"gdp": 6.0, "muni_order": 3.3, "order": 3.5, "ineq": 9.7, "tech": 7.8, "green": 3.6, "clim": 5.8, "infra": 6.4, "bio_pull": 1.8}),
        ("Cape Town", {"gdp": 6.8, "muni_order": 5.0, "order": 5.0, "ineq": 8.8, "tech": 8.2, "green": 7.8, "clim": 6.4, "infra": 5.0, "bio_pull": 2.6}),
    ],

    # --- ASIA & MIDDLE EAST ---
    "Azerbaijan": [("Baku", {"gdp": 8.1, "muni_order": 7.6, "order": 6.8, "ineq": 5.4, "tech": 8.9, "green": 4.4, "clim": 4.8, "infra": 3.8, "bio_pull": 2.6})],
    "Bangladesh": [("Dhaka", {"gdp": 5.6, "muni_order": 4.6, "order": 4.6, "ineq": 8.4, "tech": 7.8, "green": 3.2, "clim": 8.8, "infra": 6.8, "bio_pull": 1.2})],
    "China": [
        ("Shenzhen", {"gdp": 9.4, "muni_order": 9.2, "order": 8.6, "ineq": 4.8, "tech": 9.9, "green": 7.2, "clim": 4.5, "infra": 1.8, "bio_pull": 7.2}),
        ("Shanghai", {"gdp": 9.1, "muni_order": 9.0, "order": 8.4, "ineq": 5.2, "tech": 9.7, "green": 6.4, "clim": 5.4, "infra": 3.4, "bio_pull": 9.4}),
        ("Hong Kong", {"gdp": 9.0, "muni_order": 7.4, "order": 7.0, "ineq": 9.2, "tech": 9.7, "green": 4.4, "clim": 6.0, "infra": 5.0, "bio_pull": 7.0}),
    ],
    "India": [
        ("Bengaluru", {"gdp": 7.2, "muni_order": 6.4, "order": 6.4, "ineq": 6.8, "tech": 9.3, "green": 6.2, "clim": 6.0, "infra": 4.4, "bio_pull": 4.2}),
        ("Mumbai", {"gdp": 7.0, "muni_order": 5.4, "order": 5.4, "ineq": 8.7, "tech": 8.6, "green": 4.2, "clim": 7.8, "infra": 6.0, "bio_pull": 3.0}),
        ("Delhi", {"gdp": 6.8, "muni_order": 5.2, "order": 5.2, "ineq": 8.4, "tech": 8.4, "green": 3.6, "clim": 8.4, "infra": 6.6, "bio_pull": 2.6}),
    ],
    "Indonesia": [("Jakarta", {"gdp": 6.8, "muni_order": 5.6, "order": 5.6, "ineq": 8.6, "tech": 8.6, "green": 3.8, "clim": 8.5, "infra": 5.8, "bio_pull": 2.4})],
    "Israel": [("Tel Aviv", {"gdp": 9.0, "muni_order": 8.2, "order": 8.0, "ineq": 6.0, "tech": 9.7, "green": 5.8, "clim": 5.6, "infra": 3.8, "bio_pull": 8.8})],
    "Japan": [("Tokyo", {"gdp": 9.0, "muni_order": 9.7, "order": 9.7, "ineq": 3.8, "tech": 9.7, "green": 5.4, "clim": 4.6, "infra": 3.8, "bio_pull": 9.8})],
    "Kazakhstan": [("Astana", {"gdp": 8.0, "muni_order": 7.4, "order": 6.8, "ineq": 5.0, "tech": 8.8, "green": 4.8, "clim": 4.6, "infra": 3.2, "bio_pull": 2.8})],
    "Malaysia": [("Kuala Lumpur", {"gdp": 8.0, "muni_order": 7.8, "order": 7.4, "ineq": 5.8, "tech": 8.9, "green": 5.6, "clim": 6.0, "infra": 3.6, "bio_pull": 3.6})],
    "North Korea": [("Pyongyang", {"gdp": 3.8, "muni_order": 5.4, "order": 5.2, "ineq": 5.6, "tech": 5.2, "green": 3.0, "clim": 5.4, "infra": 8.6, "bio_pull": 0.6})],
    "Pakistan": [("Karachi", {"gdp": 5.2, "muni_order": 3.8, "order": 3.8, "ineq": 8.4, "tech": 7.4, "green": 3.2, "clim": 8.2, "infra": 6.8, "bio_pull": 0.9})],
    "Philippines": [("Manila", {"gdp": 6.2, "muni_order": 5.2, "order": 5.2, "ineq": 8.6, "tech": 8.4, "green": 4.2, "clim": 8.4, "infra": 6.0, "bio_pull": 1.8})],
    "Saudi Arabia": [("Riyadh", {"gdp": 9.4, "muni_order": 9.0, "order": 8.2, "ineq": 5.4, "tech": 9.4, "green": 5.2, "clim": 6.0, "infra": 1.6, "bio_pull": 4.0})],
    "South Korea": [("Seoul", {"gdp": 9.0, "muni_order": 9.4, "order": 9.3, "ineq": 4.2, "tech": 9.8, "green": 4.8, "clim": 4.0, "infra": 3.6, "bio_pull": 9.9})],
    "Thailand": [("Bangkok", {"gdp": 7.4, "muni_order": 6.4, "order": 6.4, "ineq": 6.8, "tech": 8.8, "green": 4.8, "clim": 7.8, "infra": 5.2, "bio_pull": 5.2})],
    "Turkey": [("Istanbul", {"gdp": 7.8, "muni_order": 5.6, "order": 5.6, "ineq": 8.6, "tech": 9.0, "green": 5.0, "clim": 5.6, "infra": 5.4, "bio_pull": 3.8})],
    "United Arab Emirates": [("Dubai", {"gdp": 9.8, "muni_order": 9.6, "order": 8.8, "ineq": 5.8, "tech": 9.7, "green": 5.4, "clim": 6.4, "infra": 1.4, "bio_pull": 5.4})],
    "Vietnam": [("Ho Chi Minh City", {"gdp": 7.5, "muni_order": 6.8, "order": 6.6, "ineq": 6.4, "tech": 8.9, "green": 5.4, "clim": 7.4, "infra": 4.8, "bio_pull": 3.8})],

    # --- EUROPE ---
    "France": [("Paris", {"gdp": 9.0, "muni_order": 8.2, "order": 8.2, "ineq": 5.2, "tech": 9.2, "green": 8.0, "clim": 3.6, "infra": 5.2, "bio_pull": 8.2})],
    "Germany": [
        ("Munich", {"gdp": 9.4, "muni_order": 9.4, "order": 9.3, "ineq": 3.4, "tech": 9.2, "green": 7.4, "clim": 2.6, "infra": 3.8, "bio_pull": 9.2}),
        ("Berlin", {"gdp": 8.4, "muni_order": 7.8, "order": 8.0, "ineq": 5.4, "tech": 9.0, "green": 7.8, "clim": 2.8, "infra": 5.0, "bio_pull": 8.0}),
    ],
    "Italy": [("Milan", {"gdp": 8.6, "muni_order": 8.0, "order": 8.0, "ineq": 4.8, "tech": 9.0, "green": 6.6, "clim": 4.2, "infra": 5.0, "bio_pull": 8.4})],
    "Netherlands": [("Amsterdam", {"gdp": 9.2, "muni_order": 9.0, "order": 9.0, "ineq": 3.8, "tech": 9.3, "green": 8.6, "clim": 4.4, "infra": 4.0, "bio_pull": 8.4})],
    "Poland": [("Warsaw", {"gdp": 8.5, "muni_order": 8.6, "order": 8.4, "ineq": 4.2, "tech": 9.2, "green": 5.8, "clim": 3.0, "infra": 4.2, "bio_pull": 6.8})],
    "Russia": [("Moscow", {"gdp": 8.2, "muni_order": 7.4, "order": 6.6, "ineq": 6.2, "tech": 9.3, "green": 3.8, "clim": 3.8, "infra": 4.8, "bio_pull": 4.4})],
    "Spain": [("Barcelona", {"gdp": 8.5, "muni_order": 8.2, "order": 8.4, "ineq": 4.4, "tech": 8.8, "green": 9.5, "clim": 4.4, "infra": 4.0, "bio_pull": 6.2})],
    "Sweden": [("Stockholm", {"gdp": 9.3, "muni_order": 8.8, "order": 9.0, "ineq": 3.8, "tech": 9.4, "green": 9.2, "clim": 2.0, "infra": 3.4, "bio_pull": 9.4})],
    "Switzerland": [("Zurich", {"gdp": 9.8, "muni_order": 9.8, "order": 9.8, "ineq": 3.0, "tech": 9.4, "green": 8.6, "clim": 2.0, "infra": 3.0, "bio_pull": 9.6})],
    "Ukraine": [("Kyiv", {"gdp": 7.1, "muni_order": 7.0, "order": 7.0, "ineq": 4.8, "tech": 9.1, "green": 5.8, "clim": 4.0, "infra": 4.8, "bio_pull": 4.2})],
    "United Kingdom": [("London", {"gdp": 9.0, "muni_order": 6.4, "order": 6.6, "ineq": 9.0, "tech": 9.6, "green": 6.0, "clim": 3.8, "infra": 5.8, "bio_pull": 7.4})],

    # --- NORTH AMERICA ---
    "Canada": [
        ("Vancouver", {"gdp": 8.8, "muni_order": 8.6, "order": 8.8, "ineq": 4.6, "tech": 8.8, "green": 9.8, "clim": 3.0, "infra": 3.4, "bio_pull": 6.4}),
        ("Toronto", {"gdp": 8.8, "muni_order": 8.4, "order": 8.6, "ineq": 5.6, "tech": 9.2, "green": 8.0, "clim": 2.8, "infra": 4.6, "bio_pull": 7.4}),
    ],
    "Mexico": [
        ("Mexico City", {"gdp": 7.2, "muni_order": 4.8, "order": 4.8, "ineq": 8.8, "tech": 8.6, "green": 4.6, "clim": 6.6, "infra": 5.8, "bio_pull": 3.6}),
        ("Monterrey", {"gdp": 7.8, "muni_order": 6.2, "order": 6.0, "ineq": 7.0, "tech": 8.8, "green": 5.2, "clim": 6.2, "infra": 4.4, "bio_pull": 3.4}),
    ],
    "Panama": [("Panama City", {"gdp": 8.2, "muni_order": 7.0, "order": 6.8, "ineq": 7.8, "tech": 8.6, "green": 7.0, "clim": 6.2, "infra": 3.6, "bio_pull": 2.6})],
    "United States": [
        ("San Francisco", {"gdp": 9.6, "muni_order": 5.2, "order": 5.4, "ineq": 9.0, "tech": 9.9, "green": 6.8, "clim": 4.0, "infra": 5.6, "bio_pull": 9.4}),
        ("Boston", {"gdp": 9.5, "muni_order": 8.2, "order": 8.2, "ineq": 5.8, "tech": 9.5, "green": 6.4, "clim": 3.8, "infra": 4.8, "bio_pull": 10.0}),
        ("Miami", {"gdp": 8.4, "muni_order": 6.0, "order": 6.0, "ineq": 8.6, "tech": 8.8, "green": 4.4, "clim": 8.4, "infra": 6.6, "bio_pull": 5.4}),
        ("New York", {"gdp": 9.4, "muni_order": 6.8, "order": 6.8, "ineq": 8.4, "tech": 9.5, "green": 5.8, "clim": 4.8, "infra": 6.8, "bio_pull": 8.4}),
        ("Austin", {"gdp": 9.2, "muni_order": 7.8, "order": 7.8, "ineq": 6.0, "tech": 9.6, "green": 6.8, "clim": 5.4, "infra": 2.8, "bio_pull": 7.2}),
    ],

    # --- OCEANIA ---
    "Australia": [
        ("Sydney", {"gdp": 9.0, "muni_order": 9.0, "order": 9.0, "ineq": 4.6, "tech": 9.3, "green": 7.2, "clim": 4.6, "infra": 4.4, "bio_pull": 8.0}),
        ("Melbourne", {"gdp": 8.8, "muni_order": 8.9, "order": 8.9, "ineq": 4.4, "tech": 9.1, "green": 8.6, "clim": 4.2, "infra": 4.2, "bio_pull": 8.2}),
    ],

    # --- SOUTH AMERICA ---
    "Argentina": [("Buenos Aires", {"gdp": 7.2, "muni_order": 6.4, "order": 6.4, "ineq": 6.2, "tech": 8.8, "green": 5.6, "clim": 4.2, "infra": 5.6, "bio_pull": 4.8})],
    "Brazil": [
        ("São Paulo", {"gdp": 7.2, "muni_order": 5.0, "order": 5.0, "ineq": 9.0, "tech": 8.8, "green": 6.6, "clim": 5.2, "infra": 5.4, "bio_pull": 4.6}),
        ("Rio de Janeiro", {"gdp": 6.6, "muni_order": 4.2, "order": 4.2, "ineq": 9.2, "tech": 8.2, "green": 6.8, "clim": 6.4, "infra": 6.0, "bio_pull": 3.8}),
    ],
    "Chile": [("Santiago", {"gdp": 8.0, "muni_order": 7.4, "order": 7.4, "ineq": 6.2, "tech": 8.8, "green": 8.4, "clim": 5.2, "infra": 4.4, "bio_pull": 5.2})],
    "Colombia": [("Medellín", {"gdp": 6.8, "muni_order": 6.6, "order": 6.6, "ineq": 6.0, "tech": 8.0, "green": 9.0, "clim": 4.6, "infra": 4.4, "bio_pull": 3.8})],
    "Peru": [("Lima", {"gdp": 6.4, "muni_order": 5.0, "order": 5.0, "ineq": 8.2, "tech": 8.2, "green": 5.4, "clim": 6.6, "infra": 6.0, "bio_pull": 2.4})],
}


def generate_metro_polygon(city_name, lon, lat, area_km2, n_pts=28):
    """Deterministic organic geodesic polygon scaled to real Functional Urban Area (area_km2)."""
    radius_km = math.sqrt(max(area_km2, 120.0) / math.pi)
    deg_lat = radius_km / 111.32
    cos_lat = max(0.18, math.cos(math.radians(lat)))
    deg_lon = radius_km / (111.32 * cos_lat)

    seed = int(hashlib.md5(city_name.encode("utf-8")).hexdigest()[:8], 16)
    p1 = (seed % 360) * math.pi / 180.0
    p2 = ((seed >> 8) % 360) * math.pi / 180.0
    p3 = ((seed >> 16) % 360) * math.pi / 180.0

    ring = []
    for i in range(n_pts):
        theta = 2.0 * math.pi * i / n_pts
        wobble = (
            1.0
            + 0.14 * math.sin(2 * theta + p1)
            + 0.09 * math.cos(3 * theta + p2)
            + 0.05 * math.sin(5 * theta + p3)
        )
        plon = round(lon + deg_lon * wobble * math.cos(theta), 4)
        plat = round(lat + deg_lat * wobble * math.sin(theta), 4)
        ring.append([plon, plat])
    ring.append(ring[0])
    return ring


def sync_city_polygons():
    """Ensure every candidate metro has an accurate area-scaled polygon in data/cities.json."""
    existing = json.loads(CITIES_GEO_PATH.read_text(encoding="utf-8"))
    world_cities = json.loads(WORLD_CITIES_PATH.read_text(encoding="utf-8"))
    wc_by_name = {c["city"]: c for c in world_cities}

    added = 0
    for country, clist in CANDIDATE_CITIES_V3.items():
        for city_name, _ in clist:
            if city_name in existing:
                continue
            wc = wc_by_name.get(city_name)
            if not wc:
                raise KeyError(f"Candidate city '{city_name}' ({country}) missing from data/world-cities.json")
            existing[city_name] = {
                "city": wc["city"],
                "iso3": wc["iso3"],
                "lon": wc["lon"],
                "lat": wc["lat"],
                "metro_name": wc["metro_name"],
                "area_km2": wc["area_km2"],
                "pop_2026_m": wc["pop_2026_m"],
                "pop_2060_m": wc["pop_2060_m"],
                "size_method": wc.get("size_method", "Functional Urban Area (GHSL / UN Metro)"),
                "polygon": generate_metro_polygon(wc["city"], wc["lon"], wc["lat"], wc["area_km2"]),
            }
            added += 1

    CITIES_GEO_PATH.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(existing), added


def main():
    owid = json.loads(OWID_PATH.read_text(encoding="utf-8"))
    anchors = json.loads(ANCHORS_PATH.read_text(encoding="utf-8"))
    name_to_iso = {v["name"].lower(): iso for iso, v in owid.items()}

    total_polys, added_polys = sync_city_polygons()

    records = []
    outliers = []
    total_outlier_cities = 0
    emp_matched = 0

    for anc in anchors:
        country = anc["country"]
        continent = anc["continent"]
        iso = ISO_ALIASES.get(country) or anc.get("iso3") or name_to_iso.get(country.lower())
        owid_entry = owid.get(iso) if iso else None
        metrics = owid_entry["metrics"] if owid_entry else {}
        if metrics:
            emp_matched += 1

        is_atoll = country in EXISTENTIAL_ATOLLS
        f_v3 = derive_v3_factors(country, anc, metrics)
        probs = score_v3(f_v3, existential_atoll=is_atoll)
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
        for city_name, cf in CANDIDATE_CITIES_V3.get(country, []):
            c_probs = score_v3(cf, existential_atoll=False)
            c_ranked = sorted(c_probs.items(), key=lambda kv: (-kv[1], GENRES.index(kv[0])))
            c_main, c_pct = c_ranked[0]
            delta_pp = c_pct - probs[c_main]
            if c_main != main_genre and delta_pp >= OUTLIER_THRESHOLD_PP:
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
        if qualifying_cities:
            outliers.append((continent, subregion, country, main_genre, main_pct, qualifying_cities))
            total_outlier_cities += len(qualifying_cities)

        records.append({
            "continent": continent,
            "subregion": subregion,
            "country": country,
            "iso3": iso or "",
            "pop_2060_millions": anc["pop_2060_millions"],
            "flags": flags,
            "factors_v3": f_v3,
            "factors_v2_1": f_v3,  # Backward-compatible alias
            "empirical_snapshot": {
                k: metrics[k] for k in (
                    "gdp_ppp", "gdp_cagr_10y", "manuf_gdp", "elec_access", "kwh_per_cap",
                    "broadband_100", "renew_elec", "gini", "homicide", "rule_of_law",
                    "cpi_governance", "median_age", "fertility", "researchers_pm", "sci_articles_pm"
                ) if k in metrics
            },
            "main_genre": main_genre,
            "main_pct": main_pct,
            "closest_sub_genre": sub_genre,
            "closest_sub_pct": sub_pct,
            "regional_modifier": anc["regional_modifier"],
            "probabilities": probs,
            "outlier_city": primary_outlier,
            "all_outlier_cities": qualifying_cities,
        })

    # Write JSON v3.0
    OUT_JSON.write_text(
        json.dumps(
            {
                "metadata": {
                    "version": "v3.0-dynamic-2060",
                    "baseline_year": 2060,
                    "country_count": len(records),
                    "empirical_matched_countries": emp_matched,
                    "datasets_used": 18,
                    "core_genres": GENRES,
                    "candidate_cities_evaluated": sum(len(v) for v in CANDIDATE_CITIES_V3.values()),
                    "outlier_rule": f"city_main_genre != country_main_genre AND (city_prob[city_main_genre] - country_prob[city_main_genre]) >= {OUTLIER_THRESHOLD_PP}pp",
                    "outlier_country_count": len(outliers),
                    "outlier_city_count": total_outlier_cities,
                },
                "countries": records,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Write CSV v3.0
    fieldnames = [
        "continent", "subregion", "country", "iso3", "pop_2060_millions", "flags",
        "main_genre", "main_pct", "closest_sub_genre", "closest_sub_pct", "regional_modifier",
        "outlier_city", "outlier_genre", "outlier_pct", "outlier_delta_pp",
        "prob_post_cyberpunk", "prob_used_future", "prob_classic_cyberpunk",
        "prob_solarpunk", "prob_cyberprep", "prob_salvagepunk", "prob_biopunk",
        "f_gdp", "f_muni_order", "f_order", "f_ineq", "f_tech", "f_phys_tech",
        "f_green", "f_clim", "f_infra", "f_rd", "f_bio_pull", "f_catchup",
        "median_age_2060", "safety_delta_2060", "ineq_delta_2060",
    ]
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in records:
            o = r["outlier_city"]
            p = r["probabilities"]
            fv = r["factors_v3"]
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
                "median_age_2060": fv["median_age_2060"],
                "safety_delta_2060": fv["safety_delta_2060"],
                "ineq_delta_2060": fv["ineq_delta_2060"],
            })

    # Aggregates & Markdown report
    by_sub = defaultdict(list)
    for r in records:
        by_sub[r["subregion"]].append(r)

    unweighted_main = Counter(r["main_genre"] for r in records)
    total_pop = sum(r["pop_2060_millions"] for r in records)
    pop_weighted = {
        g: sum(r["pop_2060_millions"] * r["probabilities"][g] for r in records) / total_pop
        for g in GENRES
    }
    gdp_weights = [r["pop_2060_millions"] * (1.75 ** r["factors_v3"]["gdp"]) for r in records]
    total_gdp_w = sum(gdp_weights)
    gdp_weighted = {
        g: sum(w * r["probabilities"][g] for w, r in zip(gdp_weights, records)) / total_gdp_w
        for g in GENRES
    }

    md_lines = [
        "# Global Futuristic Style Forecast v3.0 — Dynamic 2060 Trajectory Model",
        "",
        f"Empirically grounded 2060 forecast across **{len(records)} countries** (**{emp_matched}/197** matched to 18 live datasets) and **{sum(len(v) for v in CANDIDATE_CITIES_V3.values())} evaluated global metros**.",
        "",
        "## v3.0 Upgrades Over v2.1",
        "1. **Dynamic 35-Year Trajectories:** Projects 2060 median age from fertility, models 35-year safety/order evolution (demographic aging dividend + formalization + sensor/cashless diffusion with conflict/cartel caps), and models AI/capital vs. welfare inequality shifts.",
        "2. **Recalibrated Biopunk Physics:** Uses projected 2060 median age × empirical R&D density (`researchers_pm`, `sci_articles_pm`), lifting aging R&D hubs (South Korea, Japan, Switzerland, Denmark, Singapore, Germany).",
        f"3. **Expanded Global City Outliers (≥{OUTLIER_THRESHOLD_PP}pp):** Evaluates {sum(len(v) for v in CANDIDATE_CITIES_V3.values())} metros across 6 continents → **{total_outlier_cities} qualifying outlier cities across {len(outliers)} nations**.",
        "",
        "## Global Calibration Summary v3.0 (Baseline 2060)",
        "",
        "| Core Genre | Countries Leading (Count / %) | Pop-Weighted Share (%) | GDP-Weighted Share (%) |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for g in GENRES:
        cnt = unweighted_main[g]
        md_lines.append(
            f"| **{g}** | {cnt} ({100.0*cnt/len(records):.1f}%) | {pop_weighted[g]:.1f}% | {gdp_weighted[g]:.1f}% |"
        )
    md_lines.append("")

    for sr in [
        "Africa", "Asia", "Europe (EU/EEA/Western)", "Post-Soviet Eurasia",
        "North America", "Oceania", "South America",
    ]:
        rows = sorted(by_sub[sr], key=lambda x: x["country"])
        md_lines.append(f"## {sr} ({len(rows)} Countries)")
        md_lines.append("")
        md_lines.append(f"| Country | Main Genre (%) | #2 Sub-Genre | Age 2060 | Order Δ | Modifier | City Outlier (≥{OUTLIER_THRESHOLD_PP}pp) |")
        md_lines.append("| :--- | :--- | :--- | :---: | :---: | :--- | :--- |")
        for r in rows:
            qs = r["all_outlier_cities"]
            outlier_str = (
                "; ".join(f"**{o['city']}** — {o['main_genre']} ({o['main_pct']}%, +{o['delta_pp']}pp)" for o in qs)
                if qs else "—"
            )
            fv = r["factors_v3"]
            md_lines.append(
                f"| {r['country']} | {r['main_genre']} ({r['main_pct']}%) | {r['closest_sub_genre']} ({r['closest_sub_pct']}%) | {fv['median_age_2060']} | {fv['safety_delta_2060']:+.2f} | {r['regional_modifier']} | {outlier_str} |"
            )
        md_lines.append("")

    OUT_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"v3.0 Baseline generated: {len(records)} countries, {total_outlier_cities} outlier cities across {len(outliers)} countries (cities.json: {total_polys} total, +{added_polys} new).")
    print("Unweighted counts:", dict(unweighted_main))
    print("Pop-weighted:", {g: round(v, 1) for g, v in pop_weighted.items()})
    print("GDP-weighted:", {g: round(v, 1) for g, v in gdp_weighted.items()})

    by_n = {r["country"]: r for r in records}
    print("\n=== KEY COUNTRY CALIBRATION (v3.0 BASELINE) ===")
    for nm in [
        "South Korea", "Japan", "Switzerland", "Denmark", "Singapore", "Germany", "Sweden", "Israel",
        "United States", "China", "India", "Brazil", "Mexico", "South Africa", "Nigeria", "Kenya",
        "Rwanda", "Ireland", "United Arab Emirates", "Qatar", "Haiti", "Palestine", "Tuvalu", "Vatican City",
    ]:
        r = by_n[nm]
        p = r["probabilities"]
        fv = r["factors_v3"]
        print(
            f"  {nm:20s}: {r['main_genre']:17s} ({r['main_pct']:2d}%) | #2 {r['closest_sub_genre']:17s} ({r['closest_sub_pct']:2d}%) | "
            f"Bio:{p['Biopunk']:2d}% Age60:{fv['median_age_2060']:4.1f} OrdΔ:{fv['safety_delta_2060']:+.2f}"
        )

    print("\n=== TOP 10 BIOPUNK (v3.0 BASELINE) ===")
    for r in sorted(records, key=lambda x: -x["probabilities"]["Biopunk"])[:10]:
        fv = r["factors_v3"]
        print(
            f"  {r['country']:18s}: Biopunk={r['probabilities']['Biopunk']:2d}% "
            f"(main={r['main_genre']} {r['main_pct']}%, age60={fv['median_age_2060']}, rd={fv['rd_score']}, bio={fv['bio_pull']})"
        )

    print(f"\n=== QUALIFYING OUTLIER CITIES ({total_outlier_cities}) ===")
    for cont, sr, ctry, mg, mp, qs in outliers:
        for o in qs:
            print(f"  [{cont:13s}] {ctry:18s} ({mg:17s} {mp:2d}%) -> {o['city']:26s}: {o['main_genre']:17s} ({o['main_pct']:2d}%, +{o['delta_pp']}pp)")


if __name__ == "__main__":
    main()
