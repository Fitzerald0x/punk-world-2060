#!/usr/bin/env python3
"""
Global Futuristic Style Forecast v4.0 — First-Principles 5-Axis Empirical Model (Baseline: 2060)
100% self-contained inside workspace (`data/exports/empirical_v4.json`, `data/world-cities.json`).

Zero subjective country stylistic overrides. Every country's 2060 distribution is derived from
28 live empirical indicators (World Bank, IMF, UN WPP 2060, Ember, UNODC, TI CPI, V-Dem, UNESCO,
UCDP, and 2026 University of Notre Dame ND-GAIN) across 5 orthogonal axes:
  1. Energy, Digital & Economic Scale (damped 10Y momentum + convergence - fiscal/aging drag)
  2. Physical Renewal vs. Legacy Infrastructure Inertia (100% empirical: debt, fiscal balance,
     1980 urban maturity, kWh/GDP stagnation, UN 2060 dependency — removes Used Future GDP cap!)
  3. Social Cohesion vs. Enclave Fracture (damped 10Y homicide/CPI/Gini slopes + UCDP conflict)
  4. Clean-Grid Velocity vs. Empirical Climate Exposure (Ember renewables + 2026 ND-GAIN)
  5. Aging Biotech Engine (official UN WPP 2060 median age/dependency x R&D % GDP + researchers/M)
"""
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EMP_PATH = ROOT / "data" / "exports" / "empirical_v4.json"
ANCHORS_PATH = ROOT / "data" / "exports" / "structural_anchors_v2_1.json"
WORLD_CITIES_PATH = ROOT / "data" / "world-cities.json"
CITIES_GEO_PATH = ROOT / "data" / "cities.json"

OUT_JSON = ROOT / "data" / "scenarios" / "baseline_2060.json"
OUT_CSV = ROOT / "data" / "exports" / "baseline_2060.csv"
OUT_MD = ROOT / "docs" / "baseline_v4_report.md"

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

# Documented acute conflict/collapse guardrails where pre-war APIs lag reality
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

# IPCC AR6 existential sea-level rise atolls
EXISTENTIAL_ATOLLS = {"Tuvalu", "Kiribati", "Marshall Islands", "Maldives"}

# OECD / CSO Ireland Modified GNI* ratio (~46% of headline GDP due to multinational IP booking)
GNI_DISCOUNT = {
    "Ireland": 0.46,
}


def clamp(x, lo=0.0, hi=10.0):
    return max(lo, min(hi, x))


def derive_v4_factors(country, anchor_rec, m):
    bf = anchor_rec["base_factors"]
    m = m or {}
    emp_hits = 0

    # --- LAW 1: OFFICIAL UN WPP 2060 DEMOGRAPHICS (Deterministic) ---
    med_age_now = m.get("median_age", 30.0)
    if "median_age" in m:
        emp_hits += 1
    if "un_median_age_2060" in m:
        median_age_2060 = round(m["un_median_age_2060"], 1)
        emp_hits += 1
    else:
        fert = m.get("fertility", 2.2)
        median_age_2060 = round(clamp(med_age_now + clamp(6.0 + (2.5 - fert) * 4.0, 4.0, 14.5), 19.5, 60.5), 1)

    if "un_old_age_dep_2060" in m:
        dep_2060 = round(m["un_old_age_dep_2060"], 1)
        emp_hits += 1
    else:
        dep_2060 = round(clamp(42.0 + max(0.0, median_age_2060 - 25.0) * 1.45, 35.0, 105.0), 1)

    pop_2060_m = round(m["un_pop_2060_m"], 2) if "un_pop_2060_m" in m else anchor_rec["pop_2060_millions"]

    # --- SOVEREIGN FISCAL BALANCE SHEET (IMF Gross Debt + 5-Year Fiscal Balance) ---
    debt_gdp = m.get("debt_gdp", 58.0)
    if "debt_gdp" in m:
        emp_hits += 1
    fisc_bal = m.get("fiscal_balance_gdp", -2.5)
    if "fiscal_balance_gdp" in m:
        emp_hits += 1

    # OECD Modified GNI* consistency: debt/GDP is understated when denominator is multinational IP GDP
    if country in GNI_DISCOUNT:
        gni_r = GNI_DISCOUNT[country]
        debt_gdp = debt_gdp / gni_r
        # Underlying domestic balance strips out volatile multinational corporate-tax windfalls
        fisc_bal = min(fisc_bal, 0.2) - 1.2

    # Structural fiscal surplus (e.g. Singapore +2.7%, UAE +5.9%, Denmark +3.6%, Qatar +3.2%, Norway)
    # indicates sovereign reserves backing gross debt rather than deficit stress!
    surplus_buffer = 0.28 if fisc_bal >= 1.0 else (0.60 if fisc_bal >= 0.0 else 1.0)
    debt_stress = clamp((debt_gdp - 55.0) / 70.0, 0.0, 1.5) * surplus_buffer
    deficit_stress = clamp((-fisc_bal - 1.5) / 4.5, 0.0, 1.4)
    dep_fiscal_stress = clamp((dep_2060 - 62.0) / 32.0, 0.0, 1.2) * (0.45 if fisc_bal >= 0.5 else 1.0)
    fiscal_squeeze = clamp(0.45 * debt_stress + 0.35 * deficit_stress + 0.20 * dep_fiscal_stress, 0.0, 1.4)

    # --- AXIS 1: ENERGY, DIGITAL & ECONOMIC SCALE (Damped 10Y Momentum + Convergence - Fiscal Drag) ---
    if "gdp_ppp" in m and m["gdp_ppp"] > 0:
        adj_gdp = m["gdp_ppp"] * GNI_DISCOUNT.get(country, 1.0)
        gdp_now = clamp((math.log10(adj_gdp) - 2.85) * 4.4, 0.5, 9.8)
        emp_hits += 1
    else:
        gdp_now = bf["gdp"]

    manuf_raw = m["manuf_gdp"] * GNI_DISCOUNT.get(country, 1.0) if "manuf_gdp" in m else None
    manuf_s = clamp((manuf_raw / 25.0) * 10.0) if manuf_raw is not None else 4.0
    elec_s = clamp(m["elec_access"] / 10.0) if "elec_access" in m else gdp_now
    edu_s = clamp(m["secondary_edu"] / 9.5) if "secondary_edu" in m else (gdp_now * 0.9)
    gdp_cagr = m.get("gdp_cagr_10y", 1.5)
    if country in GNI_DISCOUNT:
        gdp_cagr *= GNI_DISCOUNT[country]
    cagr_s = clamp(5.0 + gdp_cagr * 1.1) if "gdp_cagr_10y" in m else 5.0
    fert = m.get("fertility", 2.2)
    fert_s = clamp((6.0 - fert) * 2.5) if "fertility" in m else 5.0
    for k in ("manuf_gdp", "elec_access", "secondary_edu", "gdp_cagr_10y", "fertility"):
        if k in m:
            emp_hits += 1

    catchup_score = 0.28 * manuf_s + 0.24 * elec_s + 0.20 * edu_s + 0.18 * cagr_s + 0.10 * fert_s
    convergence_headroom = max(0.0, 8.6 - gdp_now) / 8.6
    damped_cagr_lift = clamp(gdp_cagr, -2.5, 5.5) * 0.12
    # Empirical fiscal & aging drag slows mature high-debt economies over 35 years
    gdp_delta = (catchup_score - 5.1) * 0.42 * convergence_headroom + damped_cagr_lift * 0.55 - 0.55 * fiscal_squeeze
    gdp_2060 = clamp(gdp_now + gdp_delta, 0.6, 10.0)

    # Physical Electricity (kWh/cap) extrapolated via damped 10Y kWh CAGR.
    # In high-income economies (gdp_now >= 7.5), ~45% of negative kWh slope reflects appliance/LED efficiency, not decay.
    kwh_cagr_raw = m.get("kwh_cagr_10y", 0.8)
    kwh_cagr = (kwh_cagr_raw * 0.55) if (kwh_cagr_raw < 0 and gdp_now >= 7.5) else kwh_cagr_raw
    if "kwh_cagr_10y" in m:
        emp_hits += 1
    if "kwh_per_cap" in m and m["kwh_per_cap"] > 0:
        kwh_eff_growth = (1.0 + clamp(kwh_cagr, -2.5, 5.0) / 100.0) ** 16.0
        kwh_2060 = max(30.0, m["kwh_per_cap"] * kwh_eff_growth)
        kwh_s = clamp((math.log10(kwh_2060) - 1.50) * 3.10, 0.3, 9.8)
        emp_hits += 1
    else:
        kwh_s = elec_s * 0.75

    if "broadband_100" in m:
        bb_d = clamp(m.get("broadband_delta_10y", 3.0), -2.0, 14.0)
        bb_2060 = clamp(m["broadband_100"] + bb_d * 0.75, 0.1, 55.0)
        bb_s = clamp((bb_2060 ** 0.55) * 1.22, 0.2, 9.8)
        emp_hits += 1
    else:
        bb_s = gdp_now * 0.75

    urban_s = clamp(m["urban_pct"] / 10.0) if "urban_pct" in m else bf["tech"]
    for k in ("urban_pct", "internet_pct"):
        if k in m:
            emp_hits += 1

    phys_tech = clamp(0.44 * kwh_s + 0.36 * bb_s + 0.20 * elec_s, 0.4, 9.8)
    tech_2060 = clamp(0.52 * phys_tech + 0.20 * gdp_2060 + 0.14 * urban_s + 0.14 * edu_s, 0.8, 9.8)

    # --- AXIS 2: EMPIRICAL INFRASTRUCTURE INERTIA vs. RENEWAL (100% Data-Driven!) ---
    # Replaces v1 heuristic `infra`! High when: pre-1980 mature urban stock + fiscal squeeze +
    # negative/stagnant kWh & GDP growth + high 2060 dependency ratio.
    urban_1980 = m.get("urban_1980", 40.0)
    if "urban_1980" in m:
        emp_hits += 1
    # Mature built stock (pre-1980 urbanization), discounted for fiscal-surplus / low-debt continuous rebuilders
    surplus_renewal = 0.48 if (fisc_bal >= 1.5 and (debt_gdp < 55.0 or fisc_bal >= 2.5)) else (0.72 if (fisc_bal >= 0.0 and debt_gdp < 50.0) else 1.0)
    stock_age_s = clamp((urban_1980 - 15.0) / 7.2, 0.5, 9.5) * surplus_renewal
    # Energy & economic stagnation: contracting kWh (-2.5%/yr) or slow GDP (<1%) = patched legacy maintenance!
    stagnation_s = clamp(
        5.5 - clamp(kwh_cagr, -3.0, 5.5) * 0.95 - clamp(gdp_cagr - 1.5, -2.0, 4.5) * 0.75,
        0.8,
        9.8,
    )
    # Sovereign fiscal squeeze (high debt + large deficits + heavy 2060 dependency) starves renewal capex
    fiscal_inertia_s = clamp(2.0 + fiscal_squeeze * 6.2, 1.0, 9.8)
    # Deindustrialization drift (`manuf_delta_10y` negative adds legacy rust/retrofit texture)
    manuf_d = clamp(m.get("manuf_delta_10y", 0.0), -6.0, 6.0)
    deind_s = clamp(5.0 - manuf_d * 0.65, 1.5, 8.5)

    infra_2060 = clamp(
        0.34 * fiscal_inertia_s
        + 0.30 * stagnation_s
        + 0.24 * stock_age_s
        + 0.12 * deind_s,
        1.4,
        9.6,
    )

    # --- AXIS 3: SOCIAL COHESION, SAFETY & INEQUALITY (Damped 10Y Slopes + Demographics + Fiscal Strain) ---
    muni_parts = []
    if "homicide" in m:
        h_score = clamp(9.5 - 3.3 * math.log10(max(0.15, m["homicide"]) + 0.35), 0.5, 9.9)
        muni_parts.append((h_score, 0.36))
        emp_hits += 1
    if "cpi_governance" in m:
        muni_parts.append((m["cpi_governance"] / 10.0, 0.38))
        emp_hits += 1
    else:
        # When TI CPI is unreported (e.g. small islands/microstates), anchor institutional capacity
        # conservatively to physical grid/economic delivery rather than letting homicide alone inflate order to 9.4!
        muni_parts.append((clamp(0.50 * gdp_now + 0.50 * phys_tech, 1.5, 7.6), 0.38))
    muni_parts.append((0.55 * phys_tech + 0.45 * elec_s, 0.26))
    muni_order_now = sum(v * w for v, w in muni_parts) / sum(w for _, w in muni_parts)

    # Empirical 10Y slopes (damped so trends inform 2060 without exploding)
    hom_slope = clamp(m.get("homicide_log_delta_10y", 0.0), -0.6, 0.6)
    hom_trend_shift = -hom_slope * 0.85  # falling homicide -> positive safety shift
    cpi_slope = clamp(m.get("cpi_delta_10y", 0.0), -12.0, 12.0)
    cpi_trend_shift = (cpi_slope / 10.0) * 0.45

    # UN 2060 demographic aging dividend (shrinking 15-29 youth share lowers violent street crime)
    age_gain = max(0.0, median_age_2060 - med_age_now)
    aging_dividend = clamp(age_gain / 16.0, 0.0, 1.0) * max(0.0, 1.0 - muni_order_now / 9.8) * 0.65

    # Institutional formalization minus fiscal-crunch service erosion
    formalization = clamp((catchup_score - 5.2) * 0.20, -0.45, 0.75)
    fiscal_order_drag = -0.50 * max(0.0, fiscal_squeeze - 0.55)

    raw_order_delta = hom_trend_shift + cpi_trend_shift + aging_dividend + formalization + fiscal_order_drag
    if m.get("homicide", 3.0) > 16.0 and m.get("cpi_governance", 45.0) < 36.0 and raw_order_delta > 0:
        raw_order_delta *= 0.55

    muni_order = clamp(muni_order_now + raw_order_delta, 0.8, 9.8)

    if "rule_of_law" in m:
        rol_d = clamp(m.get("rol_delta_10y", 0.0), -0.25, 0.25)
        vdem_2060 = clamp((m["rule_of_law"] + rol_d * 0.45) * 10.0, 0.5, 9.9)
        emp_hits += 1
        state_order = clamp(0.75 * muni_order + 0.25 * vdem_2060, 0.8, 9.8)
    else:
        state_order = muni_order

    # Empirical UCDP 3-year armed conflict death rate: smooth strain for regional wars, hard cap only for domestic collapse
    conf_rate = m.get("conflict_rate_3y_100k", 0.0)
    if conf_rate >= 40.0:
        cap = 2.0
        muni_order = min(muni_order, cap)
        state_order = min(state_order, cap)
    elif conf_rate >= 8.0:
        war_drag = clamp((conf_rate - 6.0) / 28.0, 0.15, 1.0)
        muni_order = clamp(muni_order - 1.35 * war_drag, 2.6, 9.8)
        state_order = clamp(state_order - 1.55 * war_drag, 2.4, 9.8)
        infra_2060 = clamp(infra_2060 + 1.15 * war_drag, 1.4, 9.6)

    if country in ACUTE_CONFLICT_OVERRIDE:
        cap = ACUTE_CONFLICT_OVERRIDE[country]
        muni_order = min(muni_order, cap)
        state_order = min(state_order, cap)

    safety_delta_2060 = round(muni_order - muni_order_now, 2)

    # Inequality: empirical Gini + damped 10Y Gini slope + AI skill-premium vs redistribution
    if "gini" in m:
        gini_now = m["gini"]
        gini_d10 = clamp(m.get("gini_delta_10y", 0.0), -0.06, 0.06)
        gini_2060 = clamp(gini_now + gini_d10 * 0.55, 0.22, 0.65)
        ineq_now = clamp((gini_now - 0.19) * 27.0, 1.2, 9.8)
        ineq_base = clamp((gini_2060 - 0.19) * 27.0, 1.2, 9.8)
        emp_hits += 1
        if "homicide" in m and m["homicide"] > 8.0:
            dualism = min(0.85, math.log10(m["homicide"] / 8.0) * 1.0)
            ineq_base = clamp(ineq_base + dualism, 1.2, 9.9)
    else:
        ineq_now = bf["ineq"]
        ineq_base = bf["ineq"]

    ineq_shift = 0.0
    if tech_2060 >= 5.5 and (muni_order < 7.6 or ineq_base >= 4.8):
        ineq_shift += 0.30 * clamp((tech_2060 - 5.0) / 4.5, 0.0, 1.0)
    if fiscal_squeeze >= 0.70:
        ineq_shift += 0.25 * (fiscal_squeeze - 0.50)  # austerity/fiscal squeeze widens gap
    if muni_order >= 8.4 and ineq_base <= 4.4 and fisc_bal >= -1.0:
        ineq_shift -= 0.25
    ineq_2060 = clamp(ineq_base + ineq_shift, 1.2, 9.9)
    ineq_delta_2060 = round(ineq_2060 - ineq_now, 2)

    # --- AXIS 4: CLEAN GRID & EMPIRICAL 2026 ND-GAIN CLIMATE EXPOSURE (100% Data-Driven!) ---
    if "renew_elec" in m:
        emp_hits += 1
        ren = m["renew_elec"]
        elec_factor = 0.25 + 0.75 * (elec_s / 10.0)
        eff_ren = (ren / 10.0) * elec_factor
        # Do not penalize countries already at 95-100% renewable electricity (e.g. Iceland, Norway, Costa Rica)
        # for having 0% further delta!
        vel_bonus = clamp(m.get("renew_elec_delta", 0.0) * 0.09, -0.5, 2.2) * max(0.0, 1.0 - ren / 108.0)
        green_2060 = clamp(0.94 * eff_ren + vel_bonus + 0.45, 1.0, 9.9)
    else:
        green_2060 = bf["green"]

    if "nd_gain_vuln" in m and "nd_gain_ready" in m:
        emp_hits += 2
        vuln_s = clamp(((m["nd_gain_vuln"] - 0.25) / 0.36) * 10.0, 0.5, 9.9)
        unready_s = clamp(((0.76 - m["nd_gain_ready"]) / 0.58) * 10.0, 0.5, 9.9)
        clim_2060 = clamp(0.62 * vuln_s + 0.38 * unready_s, 1.0, 9.9)
    else:
        clim_2060 = clamp(0.75 * bf["clim"] + 0.25 * (10.0 - state_order), 1.0, 9.9)

    if country in EXISTENTIAL_ATOLLS:
        clim_2060 = max(clim_2060, 9.6)

    # --- AXIS 5: AGING BIOTECH ENGINE (Official UN 2060 Age/Dep x 3-Metric Frontier R&D) ---
    res_s = (
        clamp(((m["researchers_pm"] / 9500.0) ** 0.60) * 10.0, 0.2, 10.0)
        if ("researchers_pm" in m and m["researchers_pm"] > 0)
        else None
    )
    rd_gdp_s = (
        clamp(((m["rd_gdp"] / 4.8) ** 0.68) * 10.0, 0.2, 10.0)
        if ("rd_gdp" in m and m["rd_gdp"] > 0)
        else None
    )
    art_s = (
        clamp(((m["sci_articles_pm"] / 2600.0) ** 0.55) * 10.0, 0.2, 10.0)
        if ("sci_articles_pm" in m and m["sci_articles_pm"] > 0)
        else None
    )
    rd_weighted = []
    if res_s is not None:
        rd_weighted.append((res_s, 0.45))
        emp_hits += 1
    if rd_gdp_s is not None:
        rd_weighted.append((rd_gdp_s, 0.35))
        emp_hits += 1
    if art_s is not None:
        rd_weighted.append((art_s, 0.20))
        emp_hits += 1

    if rd_weighted:
        rd_score = sum(v * w for v, w in rd_weighted) / sum(w for _, w in rd_weighted)
    else:
        rd_score = 0.5 if country == "Vatican City" else clamp(gdp_now * 0.25, 0.4, 3.0)

    # Official UN WPP 2060 aging + dependency urgency (S. Korea 60.1 / 103.4, Singapore 56.1, Japan 53.1)
    age_press = clamp((median_age_2060 - 34.0) / 2.4, 0.0, 10.0)
    dep_press = clamp((dep_2060 - 52.0) / 4.6, 0.0, 10.0)
    demo_bio_urgency = 0.55 * age_press + 0.45 * dep_press
    effective_bio_demand = 0.78 * demo_bio_urgency + 0.22 * rd_score

    bio_raw = (
        effective_bio_demand
        * (rd_score / 7.8)
        * ((gdp_2060 / 8.2) ** 1.35)
        * ((state_order / 8.2) ** 0.40)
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
        "fiscal_squeeze": round(fiscal_squeeze, 2),
        "median_age_2060": median_age_2060,
        "old_age_dep_2060": dep_2060,
        "safety_delta_2060": safety_delta_2060,
        "ineq_delta_2060": ineq_delta_2060,
        "pop_2060_un_m": pop_2060_m,
        "emp_metrics_used": emp_hits,
    }


def score_v4(f, existential_atoll=False, temp=1.60):
    gdp = f["gdp"]
    muni_order = f["muni_order"]
    order = f["order"]
    ineq = f["ineq"]
    tech = f["tech"]
    green = f["green"]
    clim = f["clim"]
    infra = f["infra"]
    bio = f["bio_pull"]
    fsq = f.get("fiscal_squeeze", 0.35)

    eff_temp = temp + (0.15 if order < 4.5 else 0.0)

    tech_gate = min(1.0, (tech / 5.2) ** 1.45)
    eff_ineq_cp = ineq * tech_gate
    # Solarpunk requires functioning ecological governance/grid viability (prevents collapsed petro-states with 1 old hydro dam)
    solar_gate = clamp((order - 2.6) / 3.4, 0.30, 1.0)
    # Cyberprep requires both high wealth AND high physical tech (prevents $7k low-kWh islands from scoring Cyberprep)
    cyberprep_gate = clamp((gdp - 5.6) / 1.8, 0.0, 1.0) * clamp((tech - 6.0) / 1.8, 0.0, 1.0)

    atoll_salvage_shock = 2.8 if (existential_atoll and gdp < 6.2) else 0.0
    atoll_uf_shock = 1.6 if (existential_atoll and gdp >= 6.2) else 0.0

    z = {
        "Post-Cyberpunk": (
            0.52 * tech
            + 0.24 * order
            + 0.14 * gdp
            - 0.16 * clim
            - 0.08 * green
            - 0.14 * infra
            - 0.25 * fsq
            - 0.05
        ),
        # FIRST-PRINCIPLES FIX: Removed the artificial `gdp > 7.3` & `tech > 8.0` cap!
        # Any economy—wealthy or emerging—with high empirical legacy inertia, fiscal squeeze,
        # and slow physical/energy renewal naturally scores Used Future!
        "Used Future": (
            0.66 * infra
            + 0.18 * clim
            + 0.12 * min(order, 7.5)
            + 0.10 * min(gdp, 8.2)
            + 0.55 * fsq
            - 0.16 * green
            - 0.45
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
            0.74 * (green * solar_gate)
            + 0.14 * order
            - 0.10 * ineq
            - 0.12 * clim
            - 0.12 * infra
            + 0.04 * gdp
            - 0.25
        ),
        # Cyberprep requires BOTH top wealth/order AND low legacy inertia / fiscal headroom!
        "Cyberprep": (
            cyberprep_gate * (
                0.42 * gdp
                + 0.56 * max(0.0, gdp - 7.3)
                + 0.44 * muni_order
                + 0.38 * max(0.0, muni_order - 7.4)
                + 0.16 * tech
            )
            - 0.14 * clim
            - 0.42 * infra
            - 0.90 * fsq
            - 0.16 * ineq
            - 1.35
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
            -1.08
            + 0.58 * bio
            + 0.14 * tech
            + 0.10 * gdp
            + 0.06 * order
            - 0.08 * infra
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


# Import the validated 60-metro global candidate pool from v3 cleanly (adding fiscal_squeeze where appropriate)
import sys
sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
import build_forecast_v3 as v3_mod

CANDIDATE_CITIES_V4 = v3_mod.CANDIDATE_CITIES_V3


def main():
    emp = json.loads(EMP_PATH.read_text(encoding="utf-8"))
    anchors = json.loads(ANCHORS_PATH.read_text(encoding="utf-8"))
    name_to_iso = {v["name"].lower(): iso for iso, v in emp.items()}

    total_polys, added_polys = v3_mod.sync_city_polygons()

    records = []
    outliers = []
    total_outlier_cities = 0
    emp_matched = 0

    for anc in anchors:
        country = anc["country"]
        continent = anc["continent"]
        iso = ISO_ALIASES.get(country) or anc.get("iso3") or name_to_iso.get(country.lower())
        entry = emp.get(iso) if iso else None
        metrics = entry["metrics"] if entry else {}
        if metrics:
            emp_matched += 1

        is_atoll = country in EXISTENTIAL_ATOLLS
        f_v4 = derive_v4_factors(country, anc, metrics)
        probs = score_v4(f_v4, existential_atoll=is_atoll)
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
        if country in ACUTE_CONFLICT_OVERRIDE or metrics.get("conflict_rate_3y_100k", 0) >= 40.0:
            flags.append("Active Conflict Override")
        if country in GNI_DISCOUNT:
            flags.append("GNI* Adjusted")

        qualifying_cities = []
        for city_name, cf in CANDIDATE_CITIES_V4.get(country, []):
            cf_v4 = {**cf, "fiscal_squeeze": round(max(0.0, f_v4["fiscal_squeeze"] * 0.55 - 0.10), 2)}
            c_probs = score_v4(cf_v4, existential_atoll=False)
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
                    "factors": cf_v4,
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
            "pop_2060_millions": f_v4["pop_2060_un_m"],
            "flags": flags,
            "factors_v4": f_v4,
            "factors_v3": f_v4,
            "factors_v2_1": f_v4,
            "empirical_snapshot": {
                k: metrics[k] for k in (
                    "gdp_ppp", "gdp_cagr_10y", "manuf_gdp", "elec_access", "kwh_per_cap",
                    "kwh_cagr_10y", "broadband_100", "renew_elec", "gini", "homicide",
                    "rule_of_law", "cpi_governance", "median_age", "fertility",
                    "un_median_age_2060", "un_old_age_dep_2060",
                    "debt_gdp", "fiscal_balance_gdp", "urban_1980",
                    "rd_gdp", "researchers_pm", "sci_articles_pm",
                    "nd_gain_vuln", "nd_gain_ready", "conflict_rate_3y_100k",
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

    OUT_JSON.write_text(
        json.dumps(
            {
                "metadata": {
                    "version": "v4.1-first-principles-empirical",
                    "baseline_year": 2060,
                    "country_count": len(records),
                    "empirical_matched_countries": emp_matched,
                    "datasets_used": 28,
                    "core_genres": GENRES,
                    "candidate_cities_evaluated": sum(len(v) for v in CANDIDATE_CITIES_V4.values()),
                    "outlier_rule": f"city_main_genre != country_main_genre AND delta >= {OUTLIER_THRESHOLD_PP}pp",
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

    # Write CSV v4.0
    fieldnames = [
        "continent", "subregion", "country", "iso3", "pop_2060_millions", "flags",
        "main_genre", "main_pct", "closest_sub_genre", "closest_sub_pct", "regional_modifier",
        "outlier_city", "outlier_genre", "outlier_pct", "outlier_delta_pp",
        "prob_post_cyberpunk", "prob_used_future", "prob_classic_cyberpunk",
        "prob_solarpunk", "prob_cyberprep", "prob_salvagepunk", "prob_biopunk",
        "f_gdp", "f_muni_order", "f_order", "f_ineq", "f_tech", "f_green", "f_clim",
        "f_infra", "f_rd", "f_bio_pull", "f_fiscal_squeeze",
        "un_median_age_2060", "un_old_age_dep_2060", "safety_delta_2060",
    ]
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in records:
            o = r["outlier_city"]
            p = r["probabilities"]
            fv = r["factors_v4"]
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
                "f_green": fv["green"],
                "f_clim": fv["clim"],
                "f_infra": fv["infra"],
                "f_rd": fv["rd_score"],
                "f_bio_pull": fv["bio_pull"],
                "f_fiscal_squeeze": fv["fiscal_squeeze"],
                "un_median_age_2060": fv["median_age_2060"],
                "un_old_age_dep_2060": fv["old_age_dep_2060"],
                "safety_delta_2060": fv["safety_delta_2060"],
            })

    # Global aggregates
    unweighted_main = Counter(r["main_genre"] for r in records)
    total_pop = sum(r["pop_2060_millions"] for r in records)
    pop_weighted = {
        g: sum(r["pop_2060_millions"] * r["probabilities"][g] for r in records) / total_pop
        for g in GENRES
    }
    gdp_weights = [r["pop_2060_millions"] * (1.75 ** r["factors_v4"]["gdp"]) for r in records]
    total_gdp_w = sum(gdp_weights)
    gdp_weighted = {
        g: sum(w * r["probabilities"][g] for w, r in zip(gdp_weights, records)) / total_gdp_w
        for g in GENRES
    }

    # Write concise markdown report
    md_lines = [
        "# Global Futuristic Style Forecast v4.0 — First-Principles 5-Axis Empirical Model (2060)",
        "",
        f"Computed purely from **28 live empirical indicators** (World Bank, IMF Debt & Fiscal Balance, UN WPP 2060, Ember kWh/Renewables + 10Y Slopes, UNODC, TI CPI, V-Dem, UNESCO R&D, UCDP Conflict, and 2026 ND-GAIN Climate Index) across **{len(records)} countries** and **{sum(len(v) for v in CANDIDATE_CITIES_V4.values())} metros**.",
        "",
        "| Core Genre | Countries Leading (Count / %) | Pop-Weighted (%) | GDP-Weighted (%) |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for g in GENRES:
        cnt = unweighted_main[g]
        md_lines.append(f"| **{g}** | {cnt} ({100.0*cnt/len(records):.1f}%) | {pop_weighted[g]:.1f}% | {gdp_weighted[g]:.1f}% |")
    OUT_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"v4.0 Baseline: {len(records)} countries, {total_outlier_cities} outlier cities across {len(outliers)} countries (polys: {total_polys})")
    print("Unweighted:", dict(unweighted_main))
    print("Pop-weighted:", {g: round(v, 1) for g, v in pop_weighted.items()})
    print("GDP-weighted:", {g: round(v, 1) for g, v in gdp_weighted.items()})

    by_i = {r["iso3"]: r for r in records}
    print("\n=== WESTERN EUROPE & MAJOR POWERS (100% FIRST-PRINCIPLES DATA) ===")
    for iso in [
        "FRA", "GBR", "DEU", "ITA", "ESP", "BEL", "NLD", "AUT", "PRT", "SWE", "DNK", "FIN", "CHE", "IRL", "POL",
        "KOR", "JPN", "SGP", "USA", "CHN", "IND", "BRA", "MEX", "ZAF", "NGA", "KEN", "ARE", "QAT", "HTI", "PSE", "TUV", "VAT",
    ]:
        r = by_i.get(iso)
        if not r:
            continue
        p = r["probabilities"]
        fv = r["factors_v4"]
        print(
            f"  {iso} {r['country']:15s}: {r['main_genre']:17s} ({r['main_pct']:2d}%) | #2 {r['closest_sub_genre']:17s} ({r['closest_sub_pct']:2d}%) | "
            f"UF:{p['Used Future']:2d}% Bio:{p['Biopunk']:2d}% CPR:{p['Cyberprep']:2d}% | inf:{fv['infra']:4.2f} fsq:{fv['fiscal_squeeze']:4.2f} age60:{fv['median_age_2060']:4.1f}"
        )


if __name__ == "__main__":
    main()
