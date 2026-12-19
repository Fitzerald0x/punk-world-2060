#!/usr/bin/env python3
"""
2060 Scenario Split Engine v4.0 — Built on First-Principles 5-Axis v4.0 Baseline.
Produces Optimistic (Tech & Energy Abundance) and Pessimistic (Severe Climate Disruption +2.5°C).
"""
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "pipeline"))
import build_forecast_v4 as v4

GENRES = v4.GENRES
BASE_JSON = ROOT / "data" / "scenarios" / "baseline_2060.json"


def clamp(x, lo=0.0, hi=10.0):
    return max(lo, min(hi, x))


def transform_optimistic(f, is_atoll=False, restricted=False):
    """Optimistic (Tech & Energy Abundance): fast AI/robotics, cheap clean power, longevity R&D,
    autonomous construction easing fiscal/infrastructure drag."""
    diff = 0.25 if restricted else 1.0
    gdp = f["gdp"]
    muni = f["muni_order"]
    order = f["order"]
    ineq = f["ineq"]
    tech = f["tech"]
    green = f["green"]
    clim = f["clim"]
    infra = f["infra"]
    bio = f["bio_pull"]
    fsq = f.get("fiscal_squeeze", 0.35)

    gdp_a = clamp(gdp + diff * (0.35 + 0.14 * order + 0.06 * tech), 0.8, 10.0)
    tech_a = clamp(tech + diff * (0.95 + 0.10 * gdp), 1.0, 10.0)
    green_a = clamp(green + diff * (1.35 + 0.06 * order), 1.2, 10.0)
    # Autonomous construction + AI productivity growth ease legacy inertia & fiscal squeeze!
    infra_a = clamp(infra - diff * (0.55 + 0.16 * muni), 1.0, 9.2)
    fsq_a = clamp(fsq - diff * 0.40, 0.0, 1.4)
    muni_a = clamp(muni + diff * (0.55 if muni >= 4.0 else 0.25), 0.8, 9.9)
    order_a = clamp(order + diff * (0.45 if order >= 4.0 else 0.20), 0.8, 9.9)

    if order >= 7.5 and ineq <= 5.0:
        ineq_a = clamp(ineq - 0.45 * diff, 1.0, 9.8)
    elif ineq >= 5.8:
        ineq_a = clamp(ineq + 0.75 * diff, 1.0, 9.9)
    else:
        ineq_a = clamp(ineq + 0.20 * diff, 1.0, 9.8)

    clim_a = clamp(clim - diff * (0.45 + 0.08 * order), 1.0, 9.8)
    if is_atoll:
        clim_a = max(clim_a, 8.8)

    bio_a = clamp(bio * (1.0 + 0.34 * diff) + diff * (0.65 if bio >= 5.8 else 0.15), 0.0, 11.4)

    return {
        **f,
        "gdp": round(gdp_a, 2),
        "muni_order": round(muni_a, 2),
        "order": round(order_a, 2),
        "ineq": round(ineq_a, 2),
        "tech": round(tech_a, 2),
        "green": round(green_a, 2),
        "clim": round(clim_a, 2),
        "infra": round(infra_a, 2),
        "fiscal_squeeze": round(fsq_a, 2),
        "bio_pull": round(bio_a, 2),
    }


def transform_pessimistic(f, is_atoll=False, restricted=False):
    """Pessimistic (Severe Climate Disruption +2.5°C): wet-bulb extremes, insurance collapse,
    disaster debt surge, concrete adaptation drag."""
    gdp = f["gdp"]
    muni = f["muni_order"]
    order = f["order"]
    ineq = f["ineq"]
    tech = f["tech"]
    green = f["green"]
    clim = f["clim"]
    infra = f["infra"]
    bio = f["bio_pull"]
    fsq = f.get("fiscal_squeeze", 0.35)

    if clim >= 6.0:
        clim_b = clamp(clim + 2.1, 1.0, 10.0)
        gdp_hit, ord_hit = 1.35, 1.30
    elif clim >= 4.0:
        clim_b = clamp(clim + 1.5, 1.0, 9.9)
        gdp_hit, ord_hit = 0.85, 0.80
    else:
        clim_b = clamp(clim + 0.8, 1.0, 9.5)
        gdp_hit, ord_hit = 0.40, 0.35

    if is_atoll:
        clim_b = 10.0
        gdp_hit += 0.6

    adapt = order / 10.0
    gdp_b = clamp(gdp - gdp_hit * (1.25 - 0.55 * adapt), 0.5, 9.8)
    muni_b = clamp(muni - ord_hit * (1.20 - 0.50 * adapt), 0.6, 9.6)
    order_b = clamp(order - ord_hit * (1.20 - 0.50 * adapt), 0.6, 9.6)
    # Physical adaptation & disaster-debt drag scale continuously with actual ND-GAIN climate exposure:
    # low-exposure alpine/northern sanctuaries absorb modest adaptation costs while exposed belts build massive walls.
    infra_b = clamp(infra + 0.22 + 0.21 * clim, 2.0, 9.9)
    fsq_b = clamp(fsq + 0.04 + 0.085 * clim, 0.0, 1.6)
    ineq_b = clamp(ineq + 0.55 + 0.08 * clim, 1.2, 9.9)
    tech_b = clamp(tech - 0.35 * (1.0 - adapt) - (0.35 if clim >= 6.5 else 0.10), 0.6, 9.6)
    green_b = clamp(green + (0.20 if order >= 6.5 else -0.55), 0.8, 9.8)
    bio_b = clamp(bio * 0.78, 0.0, 10.0)

    return {
        **f,
        "gdp": round(gdp_b, 2),
        "muni_order": round(muni_b, 2),
        "order": round(order_b, 2),
        "ineq": round(ineq_b, 2),
        "tech": round(tech_b, 2),
        "green": round(green_b, 2),
        "clim": round(clim_b, 2),
        "infra": round(infra_b, 2),
        "fiscal_squeeze": round(fsq_b, 2),
        "bio_pull": round(bio_b, 2),
    }


def score_scenario_v4(f, scenario, existential_atoll=False):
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

    eff_temp = 1.60 + (0.15 if order < 4.5 else 0.0)
    tech_gate = min(1.0, (tech / 5.2) ** 1.45)
    eff_ineq_cp = ineq * tech_gate
    solar_gate = clamp((order - 2.6) / 3.4, 0.30, 1.0)
    cyberprep_gate = clamp((gdp - 5.6) / 1.8, 0.0, 1.0) * clamp((tech - 6.0) / 1.8, 0.0, 1.0)

    if scenario == "option_a":
        atoll_salvage = 1.6 if (existential_atoll and gdp < 6.2) else 0.0
        atoll_uf = 1.0 if (existential_atoll and gdp >= 6.2) else 0.0
        bio_boost = 1.65
        climate_hardening = 0.0
        sanctuary_cpr = 0.0
    else:
        atoll_salvage = 4.2 if (existential_atoll and gdp < 6.2) else (1.5 if existential_atoll else 0.0)
        atoll_uf = 2.4 if (existential_atoll and gdp >= 6.2) else 0.0
        bio_boost = -0.35
        climate_hardening = 0.45
        # Fortress sanctuary effect: low-exposure, high-order wealthy enclaves attract capital flight under +2.5C
        sanctuary_cpr = 0.45 if (clim < 3.8 and muni_order >= 8.0 and gdp >= 8.2 and fsq < 0.55) else 0.0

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
        "Used Future": (
            0.66 * infra
            + 0.18 * clim
            + 0.12 * min(order, 7.5)
            + 0.10 * min(gdp, 8.2)
            + 0.55 * fsq
            - 0.16 * green
            - 0.45
            + atoll_uf
            + climate_hardening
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
            + sanctuary_cpr
        ),
        "Salvagepunk": (
            0.52 * (10.0 - order)
            + 0.34 * clim
            + 0.22 * (10.0 - gdp)
            - 0.20 * tech
            - 0.10 * green
            - 0.70
            + atoll_salvage
        ),
        "Biopunk": (
            -1.08
            + bio_boost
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


def run_scenario(base_rows, scenario_key, title, subtitle, assumptions, file_prefix, transform_fn):
    records = []
    outliers = []
    total_outlier_cities = 0

    for br in base_rows:
        country = br["country"]
        is_atoll = country in v4.EXISTENTIAL_ATOLLS
        is_restricted = (country == "North Korea") or ("Active Conflict Override" in br["flags"])
        f_scen = transform_fn(br["factors_v4"], is_atoll=is_atoll, restricted=is_restricted)
        probs = score_scenario_v4(f_scen, scenario_key, existential_atoll=is_atoll)
        ranked = sorted(probs.items(), key=lambda kv: (-kv[1], GENRES.index(kv[0])))
        main_genre, main_pct = ranked[0]
        sub_genre, sub_pct = ranked[1]

        flags = list(br["flags"])
        if scenario_key == "option_b" and is_atoll:
            flags = [
                "Severe Existential / Evacuation Risk" if fl == "Existential Climate Risk" else fl
                for fl in flags
            ]

        qualifying_cities = []
        for city_name, cf in v4.CANDIDATE_CITIES_V4.get(country, []):
            cf_base = {**cf, "fiscal_squeeze": round(max(0.0, br["factors_v4"]["fiscal_squeeze"] * 0.55 - 0.10), 2)}
            cf_scen = transform_fn(cf_base, is_atoll=False, restricted=is_restricted)
            c_probs = score_scenario_v4(cf_scen, scenario_key, existential_atoll=False)
            c_ranked = sorted(c_probs.items(), key=lambda kv: (-kv[1], GENRES.index(kv[0])))
            c_main, c_pct = c_ranked[0]
            delta_pp = c_pct - probs[c_main]
            if c_main != main_genre and delta_pp >= v4.OUTLIER_THRESHOLD_PP:
                qualifying_cities.append({
                    "city": city_name,
                    "main_genre": c_main,
                    "main_pct": c_pct,
                    "country_pct_for_city_genre": probs[c_main],
                    "delta_pp": delta_pp,
                    "probabilities": c_probs,
                })
        qualifying_cities.sort(key=lambda x: -x["delta_pp"])
        primary_outlier = qualifying_cities[0] if qualifying_cities else None
        if qualifying_cities:
            outliers.append((br["subregion"], country, main_genre, main_pct, qualifying_cities))
            total_outlier_cities += len(qualifying_cities)

        records.append({
            "continent": br["continent"],
            "subregion": br["subregion"],
            "country": country,
            "iso3": br["iso3"],
            "pop_2060_millions": br["pop_2060_millions"],
            "flags": flags,
            "baseline_v4_main": br["main_genre"],
            "baseline_v4_pct": br["main_pct"],
            "main_genre": main_genre,
            "main_pct": main_pct,
            "closest_sub_genre": sub_genre,
            "closest_sub_pct": sub_pct,
            "regional_modifier": br["regional_modifier"],
            "probabilities": probs,
            "factors_scenario": f_scen,
            "outlier_city": primary_outlier,
            "all_outlier_cities": qualifying_cities,
        })

    json_path = ROOT / "data" / "scenarios" / f"{file_prefix}.json"
    json_path.write_text(
        json.dumps(
            {
                "metadata": {
                    "scenario": scenario_key,
                    "title": title,
                    "baseline_year": 2060,
                    "base_model": "v4.0-first-principles-empirical",
                    "country_count": len(records),
                    "core_genres": GENRES,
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

    csv_path = ROOT / "data" / "exports" / f"{file_prefix}.csv"
    fieldnames = [
        "continent", "subregion", "country", "iso3", "pop_2060_millions", "flags",
        "baseline_v4_main", "baseline_v4_pct",
        "main_genre", "main_pct", "closest_sub_genre", "closest_sub_pct", "regional_modifier",
        "outlier_city", "outlier_genre", "outlier_pct", "outlier_delta_pp",
        "prob_post_cyberpunk", "prob_used_future", "prob_classic_cyberpunk",
        "prob_solarpunk", "prob_cyberprep", "prob_salvagepunk", "prob_biopunk",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in records:
            o = r["outlier_city"]
            p = r["probabilities"]
            w.writerow({
                "continent": r["continent"],
                "subregion": r["subregion"],
                "country": r["country"],
                "iso3": r["iso3"],
                "pop_2060_millions": r["pop_2060_millions"],
                "flags": "; ".join(r["flags"]),
                "baseline_v4_main": r["baseline_v4_main"],
                "baseline_v4_pct": r["baseline_v4_pct"],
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
            })

    unweighted = Counter(r["main_genre"] for r in records)
    total_pop = sum(r["pop_2060_millions"] for r in records)
    pop_w = {g: sum(r["pop_2060_millions"] * r["probabilities"][g] for r in records) / total_pop for g in GENRES}
    flips = [r for r in records if r["main_genre"] != r["baseline_v4_main"]]

    md_path = ROOT / "docs" / f"{file_prefix}.md"
    md_lines = [
        f"# {title} (v4.0)",
        "",
        subtitle,
        "",
        "## Scenario Assumptions (Applied to v4.0 First-Principles Empirical Baseline)",
        *[f"- {a}" for a in assumptions],
        "",
        f"- **Primary Genre Flips vs. Baseline:** **{len(flips)}/197 ({100.0*len(flips)/197:.1f}%)**",
        f"- **Outlier Cities (≥{v4.OUTLIER_THRESHOLD_PP}pp):** **{total_outlier_cities} cities across {len(outliers)} nations**",
        "",
        "| Core Genre | Leading Nations | Pop-Weighted (%) |",
        "| :--- | :---: | :---: |",
    ]
    for g in GENRES:
        md_lines.append(f"| **{g}** | {unweighted[g]} | {pop_w[g]:.1f}% |")
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {"records": records, "unweighted": unweighted, "pop_w": pop_w, "flips": flips, "out": total_outlier_cities}


def main():
    base_rows = json.loads(BASE_JSON.read_text(encoding="utf-8"))["countries"]

    res_a = run_scenario(
        base_rows,
        "option_a",
        "Optimistic 2060: Tech & Energy Abundance",
        "Breakthrough AI, robotics, cheap clean energy, and longevity biotech applied to the v4.0 empirical baseline.",
        [
            "AI/robotics productivity eases fiscal & infrastructure drag in well-governed states.",
            "Cheap clean energy accelerates Solarpunk and Cyberprep transitions.",
            "AI-accelerated longevity lifts Biopunk sharply across aging frontier-R&D nations.",
            "Unequal weak-safety-net economies bifurcate further into Classic Cyberpunk.",
        ],
        "option_a_agi_abundance_2060",
        transform_optimistic,
    )

    res_b = run_scenario(
        base_rows,
        "option_b",
        "Pessimistic 2060: Severe Climate Disruption (+2.5°C)",
        "Severe +2.5°C warming by 2060 driving heat/water shocks, disaster debt, and concrete seawall lock-in.",
        [
            "Asymmetric latitude shock amplifies ND-GAIN vulnerability across equatorial and arid belts.",
            "Disaster recovery & seawalls compound fiscal squeeze and concrete Used Future inertia.",
            "Regressive climate adaptation widens enclave divides and stresses fragile states into Salvagepunk.",
        ],
        "option_b_climate_shock_2060",
        transform_pessimistic,
    )

    for label, res in [("OPTIMISTIC", res_a), ("PESSIMISTIC", res_b)]:
        print(f"\n=== {label} ===")
        print(f"Flips: {len(res['flips'])}/197, Outliers: {res['out']}")
        print("Unweighted:", dict(res["unweighted"]))
        print("Pop-weighted:", {g: round(v, 1) for g, v in res["pop_w"].items()})


if __name__ == "__main__":
    main()
