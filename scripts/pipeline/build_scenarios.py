#!/usr/bin/env python3
"""
2060 Scenario Split Engine built on validated v2.1 Empirical Baseline (197 countries, 18 live datasets).

Produces completely SEPARATE deliverables for:
  - Option A: Fast AGI & Energy Abundance (2060)
      * option_a_agi_abundance_2060.md
      * scratch/option_a_agi_abundance_2060.json
      * scratch/option_a_agi_abundance_2060.csv
  - Option B: +2.5°C Climate Shock (2060)
      * option_b_climate_shock_2060.md
      * scratch/option_b_climate_shock_2060.json
      * scratch/option_b_climate_shock_2060.csv
"""
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

# Reuse exact v2.1 scoring physics & candidate cities
import sys
BRAIN_DIR = Path("/Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c")
SCRATCH_DIR = BRAIN_DIR / "scratch"
sys.path.insert(0, str(SCRATCH_DIR))
import build_forecast_v2_1 as v21

GENRES = v21.GENRES
V21_JSON = SCRATCH_DIR / "forecast_2060_v2_1.json"


def clamp(x, lo=0.0, hi=10.0):
    return max(lo, min(hi, x))


def transform_option_a(f, is_atoll=False, restricted=False):
    """Option A: Fast AGI, Humanoid Robotics & Cheap Clean Energy Abundance (2060).
    Asymmetric impact: huge Cyberprep/Solarpunk/Biopunk lift in high-order states;
    capital-vs-labor inequality divergence in low-redistribution states;
    acute-conflict / sanctioned hermit states receive muted global diffusion."""
    gdp = f["gdp"]
    muni = f["muni_order"]
    order = f["order"]
    ineq = f["ineq"]
    tech = f["tech"]
    green = f["green"]
    clim = f["clim"]
    infra = f["infra"]
    bio = f["bio_pull"]

    diff = 0.25 if restricted else 1.0

    # High-order & high-tech states capture largest material abundance gains
    gdp_a = clamp(gdp + diff * (0.35 + 0.14 * order + 0.06 * tech), 0.8, 10.0)
    # Ubiquitous AI agents + robotics accelerate automation everywhere (muted in sanctioned/war zones)
    tech_a = clamp(tech + diff * (0.95 + 0.10 * gdp), 1.0, 10.0)
    # Cheap solar/batteries/SMRs lift renewable abundance broadly
    green_a = clamp(green + diff * (1.35 + 0.06 * order), 1.2, 10.0)
    # Autonomous construction + cheap energy shrink legacy infrastructure drag where governance works
    infra_a = clamp(infra - diff * (0.35 + 0.14 * muni), 1.0, 9.2)
    # AI-assisted governance improves administrative delivery modestly, less in active conflict
    muni_a = clamp(muni + diff * (0.65 if muni >= 4.0 else 0.25), 0.8, 9.9)
    order_a = clamp(order + diff * (0.50 if order >= 4.0 else 0.20), 0.8, 9.9)
    # Asymmetric inequality: high-order redistribution cushions labor shock; weak safety nets bifurcate
    if order >= 7.5 and ineq <= 5.0:
        ineq_a = clamp(ineq - 0.45 * diff, 1.0, 9.8)
    elif ineq >= 5.8:
        ineq_a = clamp(ineq + 0.75 * diff, 1.0, 9.9)
    else:
        ineq_a = clamp(ineq + 0.20 * diff, 1.0, 9.8)
    # Cheap clean energy + desalination ease moderate climate stress (atolls still exposed to SLR)
    clim_a = clamp(clim - diff * (0.40 + 0.08 * order), 1.0, 9.8)
    if is_atoll:
        clim_a = max(clim_a, 8.8)
    # AGI-accelerated biotech/longevity dramatically amplifies Biopunk pull in aging R&D hubs
    bio_a = clamp(bio * (1.0 + 0.42 * diff) + diff * (0.45 if bio >= 3.5 else 0.10), 0.0, 10.0)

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
        "bio_pull": round(bio_a, 2),
    }


def transform_option_b(f, is_atoll=False, restricted=False):
    """Option B: +2.5°C Climate Shock (2060).
    Wet-bulb extremes, insurance collapse, food/water shocks, climate migration, and massive concrete
    seawall/grid hardening diverting capex away from sleek expansion."""
    gdp = f["gdp"]
    muni = f["muni_order"]
    order = f["order"]
    ineq = f["ineq"]
    tech = f["tech"]
    green = f["green"]
    clim = f["clim"]
    infra = f["infra"]
    bio = f["bio_pull"]

    # Asymmetric physical climate shock: already-exposed latitudes hit hardest; northern states milder
    if clim >= 6.0:
        clim_b = clamp(clim + 2.1, 1.0, 10.0)
        gdp_hit = 1.35
        ord_hit = 1.25
    elif clim >= 4.0:
        clim_b = clamp(clim + 1.5, 1.0, 9.9)
        gdp_hit = 0.85
        ord_hit = 0.75
    else:
        clim_b = clamp(clim + 0.8, 1.0, 9.5)
        gdp_hit = 0.40
        ord_hit = 0.35

    if is_atoll:
        clim_b = 10.0
        gdp_hit += 0.6

    # Economic drag mitigated slightly by high baseline adaptive capacity
    adapt = order / 10.0
    gdp_b = clamp(gdp - gdp_hit * (1.25 - 0.55 * adapt), 0.5, 9.8)
    # Governance & municipal order strain from migration, water/grid crises, disaster costs
    muni_b = clamp(muni - ord_hit * (1.20 - 0.50 * adapt), 0.6, 9.6)
    order_b = clamp(order - ord_hit * (1.20 - 0.50 * adapt), 0.6, 9.6)
    # Massive concrete seawalls, fortified grids, and disaster repairs spike legacy/brutalist infra drag
    infra_b = clamp(infra + 1.15 + 0.12 * clim, 2.0, 9.9)
    # Regressive climate adaptation widens rich-vs-poor split (private AC/water/insurance vs exposed poor)
    ineq_b = clamp(ineq + 0.55 + 0.08 * clim, 1.2, 9.9)
    # Tech capex slows moderately in hard-hit developing zones
    tech_b = clamp(tech - 0.35 * (1.0 - adapt) - (0.35 if clim >= 6.5 else 0.10), 0.6, 9.6)
    # Emergency renewable/adaptation buildout slightly offsets fossil failure in stable states, stalls in fragile ones
    green_b = clamp(green + (0.20 if order >= 6.5 else -0.55), 0.8, 9.8)
    # Capex shifts from elective longevity/biotech toward survival engineering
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
        "bio_pull": round(bio_b, 2),
    }


def score_scenario(f, scenario, existential_atoll=False):
    """Run v2.1 scoring physics with scenario-specific structural regime shifts."""
    probs = v21.score_v2_1(f, existential_atoll=existential_atoll)
    # Apply clean scenario-specific structural priors (AGI biotech acceleration / +2.5C extreme survival pressure)
    # Recompute via raw logits cleanly so normalization stays exact:
    gdp = f["gdp"]
    muni_order = f["muni_order"]
    order = f["order"]
    ineq = f["ineq"]
    tech = f["tech"]
    green = f["green"]
    clim = f["clim"]
    infra = f["infra"]
    bio = f["bio_pull"]

    eff_temp = 1.65 + (0.15 if order < 4.5 else 0.0)
    tech_gate = min(1.0, (tech / 5.2) ** 1.45)
    eff_ineq_cp = ineq * tech_gate

    if scenario == "option_a":
        atoll_salvage = 1.6 if (existential_atoll and gdp < 6.2) else 0.0
        atoll_uf = 1.0 if (existential_atoll and gdp >= 6.2) else 0.0
        bio_boost = 0.65  # AGI-driven biotech/longevity breakthrough multiplier
        climate_hardening = 0.0
    else:  # option_b (+2.5C shock)
        atoll_salvage = 4.2 if (existential_atoll and gdp < 6.2) else (1.5 if existential_atoll else 0.0)
        atoll_uf = 2.4 if (existential_atoll and gdp >= 6.2) else 0.0
        bio_boost = -0.25
        climate_hardening = 0.45  # Concrete adaptation/hardening baseline lift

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
            + atoll_salvage
        ),
        "Biopunk": (
            -2.05
            + bio_boost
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


def run_scenario(base_rows, scenario_key, title, subtitle, assumptions, file_prefix, transform_fn):
    records = []
    outliers = []

    for br in base_rows:
        country = br["country"]
        is_atoll = country in v21.EXISTENTIAL_ATOLLS
        is_restricted = (country == "North Korea") or (country in v21.ACUTE_CONFLICT_OVERRIDE)
        f_scen = transform_fn(br["factors_v2_1"], is_atoll=is_atoll, restricted=is_restricted)
        probs = score_scenario(f_scen, scenario_key, existential_atoll=is_atoll)
        ranked = sorted(probs.items(), key=lambda kv: (-kv[1], GENRES.index(kv[0])))
        main_genre, main_pct = ranked[0]
        sub_genre, sub_pct = ranked[1]

        flags = list(br["flags"])
        if scenario_key == "option_b" and is_atoll:
            flags = [
                "Severe Existential / Evacuation Risk" if fl == "Existential Climate Risk" else fl
                for fl in flags
            ]

        # Transform candidate major cities under the exact same scenario physics
        qualifying_cities = []
        for city_name, cf in v21.CANDIDATE_CITIES_V2_1.get(country, []):
            cf_scen = transform_fn(cf, is_atoll=False, restricted=is_restricted)
            c_probs = score_scenario(cf_scen, scenario_key, existential_atoll=False)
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
                    "probabilities": c_probs,
                })
        qualifying_cities.sort(key=lambda x: -x["delta_pp"])
        primary_outlier = qualifying_cities[0] if qualifying_cities else None
        if primary_outlier:
            outliers.append((br["subregion"], country, main_genre, main_pct, qualifying_cities))

        records.append({
            "continent": br["continent"],
            "subregion": br["subregion"],
            "country": country,
            "iso3": br["iso3"],
            "pop_2060_millions": br["pop_2060_millions"],
            "flags": flags,
            "baseline_v2_1_main": br["main_genre"],
            "baseline_v2_1_pct": br["main_pct"],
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

    # Write JSON
    json_path = SCRATCH_DIR / f"{file_prefix}.json"
    json_path.write_text(
        json.dumps(
            {
                "metadata": {
                    "scenario": scenario_key,
                    "title": title,
                    "baseline_year": 2060,
                    "base_model": "v2.1-production-empirical",
                    "country_count": len(records),
                    "core_genres": GENRES,
                    "outlier_country_count": len(outliers),
                },
                "countries": records,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Write CSV
    csv_path = SCRATCH_DIR / f"{file_prefix}.csv"
    fieldnames = [
        "continent", "subregion", "country", "iso3", "pop_2060_millions", "flags",
        "baseline_v2_1_main", "baseline_v2_1_pct",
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
                "baseline_v2_1_main": r["baseline_v2_1_main"],
                "baseline_v2_1_pct": r["baseline_v2_1_pct"],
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

    # Compute Aggregates
    by_sub = defaultdict(list)
    for r in records:
        by_sub[r["subregion"]].append(r)

    unweighted_main = Counter(r["main_genre"] for r in records)
    total_pop = sum(r["pop_2060_millions"] for r in records)
    pop_weighted = {
        g: sum(r["pop_2060_millions"] * r["probabilities"][g] for r in records) / total_pop
        for g in GENRES
    }
    gdp_weights = [r["pop_2060_millions"] * (1.75 ** r["factors_scenario"]["gdp"]) for r in records]
    total_gdp_w = sum(gdp_weights)
    gdp_weighted = {
        g: sum(w * r["probabilities"][g] for w, r in zip(gdp_weights, records)) / total_gdp_w
        for g in GENRES
    }
    flips = [r for r in records if r["main_genre"] != r["baseline_v2_1_main"]]

    # Write Markdown Report
    md_lines = [
        f"# {title}",
        "",
        subtitle,
        "",
        "## Scenario Assumptions (Applied to v2.1 Empirical Baseline)",
        *[f"- {a}" for a in assumptions],
        "",
        f"> [!NOTE]",
        f"> Structured exports: [{file_prefix}.json](file://{json_path}) | [{file_prefix}.csv](file://{csv_path}). Compare against baseline [global_futuristic_style_forecast_v2_1.md](file://{BRAIN_DIR / 'global_futuristic_style_forecast_v2_1.md'}).",
        "",
        "## Global Summary (2060)",
        "",
        f"- **Primary Genre Flips vs. v2.1 Baseline:** **{len(flips)}/197 countries ({100.0*len(flips)/197:.1f}%)**",
        f"- **Qualifying Major-City Outliers (≥20pp):** **{len(outliers)} countries**",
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
        md_lines.append("| Country | Main Genre (%) | Closest Sub-Genre (#2) | Shift vs. v2.1 Baseline | Regional Modifier | Major City Outlier (≥20pp) |")
        md_lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
        for r in rows:
            qs = r["all_outlier_cities"]
            outlier_str = (
                "; ".join(f"**{o['city']}** — {o['main_genre']} ({o['main_pct']}%, +{o['delta_pp']}pp)" for o in qs)
                if qs else "—"
            )
            flag_str = f" *[{', '.join(r['flags'])}]*" if r["flags"] else ""
            shift_str = (
                f"**{r['baseline_v2_1_main']} → {r['main_genre']}**"
                if r["main_genre"] != r["baseline_v2_1_main"]
                else f"Same ({r['main_pct'] - r['baseline_v2_1_pct']:+d}pp)"
            )
            md_lines.append(
                f"| {r['country']}{flag_str} | {r['main_genre']} ({r['main_pct']}%) | {r['closest_sub_genre']} ({r['closest_sub_pct']}%) | {shift_str} | {r['regional_modifier']} | {outlier_str} |"
            )
        md_lines.append("")

    md_path = BRAIN_DIR / f"{file_prefix}.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "records": records,
        "outliers": outliers,
        "unweighted": unweighted_main,
        "pop_weighted": pop_weighted,
        "gdp_weighted": gdp_weighted,
        "flips": flips,
    }


def main():
    base_rows = json.loads(V21_JSON.read_text(encoding="utf-8"))["countries"]

    res_a = run_scenario(
        base_rows,
        scenario_key="option_a",
        title="Option A: Fast AGI & Energy Abundance Forecast (2060)",
        subtitle="Conditional 2060 scenario assuming rapid AGI, humanoid robotics, cheap solar/storage/SMR energy, and AI-accelerated biotech—applied across all **197 countries** from the v2.1 empirical baseline.",
        assumptions=[
            "**Material & Tech Abundance:** Steep gains in automation (`tech`), clean energy (`green`), and GDP—strongest where municipal order and grids already exist.",
            "**Autonomous Construction:** Lower legacy infrastructure drag (`infra`) in high-order nations, unlocking clean-slate Cyberprep & Solarpunk rebuilds.",
            "**Asymmetric Labor Shock:** High-order redistributive states cushion inequality (`ineq` down); unequal weak-safety-net economies bifurcate further (`ineq` up).",
            "**Biotech Breakthroughs:** AGI-driven longevity, synthetic biology, and BCIs lift **Biopunk** sharply in aging R&D hubs.",
        ],
        file_prefix="option_a_agi_abundance_2060",
        transform_fn=transform_option_a,
    )

    res_b = run_scenario(
        base_rows,
        scenario_key="option_b",
        title="Option B: +2.5°C Climate Shock Forecast (2060)",
        subtitle="Conditional 2060 scenario assuming severe **+2.5°C** warming by 2060—driving wet-bulb extremes, insurance collapse, food/water stress, migration, and heavy concrete adaptation across all **197 countries**.",
        assumptions=[
            "**Asymmetric Latitude Shock:** Equatorial, Sahel, South Asian, Gulf, and Pacific atoll states suffer acute physical shocks (`clim +2.1`); northern latitudes experience milder direct stress (`clim +0.8`) with migration/supply-chain spillover.",
            "**Concrete Adaptation Drag:** Massive capital diverted into seawalls, fortified grids, desalination, and repairs increases legacy/brutalist infrastructure lock-in (`infra` up).",
            "**Regressive Inequality & Order Strain:** Climate adaptation favors wealthy enclaves (private AC, water, insurance), widening inequality and straining weak states toward **Salvagepunk** and **Classic Cyberpunk**.",
            "**Existential Atolls:** Low-lying Pacific atolls (**Tuvalu, Kiribati, Marshall Islands**) shift to severe evacuation/Salvagepunk risk; **Maldives** hardens into fortified Eco-Brutalist Used Future.",
        ],
        file_prefix="option_b_climate_shock_2060",
        transform_fn=transform_option_b,
    )

    # Print crisp 3-way summary for verification
    for label, res in [("OPTION A (Fast AGI Abundance)", res_a), ("OPTION B (+2.5C Climate Shock)", res_b)]:
        print(f"\n=== {label} ===")
        print(f"Flips vs v2.1 baseline: {len(res['flips'])}/197 ({100.0*len(res['flips'])/197:.1f}%), Outliers: {len(res['outliers'])} countries")
        print("Unweighted counts:", dict(res["unweighted"]))
        print("Pop-weighted:", {g: round(v, 1) for g, v in res["pop_weighted"].items()})
        print("GDP-weighted:", {g: round(v, 1) for g, v in res["gdp_weighted"].items()})
        print("Top 8 Outliers:")
        for sr, ctry, mg, mp, qs in res["outliers"][:12]:
            for o in qs:
                print(f"  [{sr}] {ctry} ({mg} {mp}%) -> {o['city']}: {o['main_genre']} ({o['main_pct']}%, +{o['delta_pp']}pp)")


if __name__ == "__main__":
    main()
