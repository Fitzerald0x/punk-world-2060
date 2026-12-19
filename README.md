# The Punk World of 2060

An interactive 3D tactical atlas forecasting which futuristic **"-punk"** civilization style all **197 nations** and **18 breakout megacities** are most likely to inhabit by **2060**, powered by 18 live empirical datasets (World Bank, Ember, UN, UNODC, V-Dem, TI CPI, UNESCO) across **3 branching scenarios**:

- **Baseline 2060 (v2.1 Empirical)**
- **Option A — Fast AGI & Energy Abundance** (`101/197` nations flip)
- **Option B — +2.5°C Climate Shock** (`67/197` nations flip)

## Key Features
- **3D Globe + 3D Extruded City Skylines:** Powered by MapLibre GL JS v5 (`projection: 'globe'`) + OpenFreeMap vector tiles (\$0/month, zero API keys). Zoom into outlier cities (New York, San Francisco, Lagos, Mumbai, Tokyo, Munich, Riyadh) for real 3D extruded dark skylines.
- **37 Bespoke 2060 Concept Artworks:** 7 core civilization styles + 30 regional `(Genre × Cultural Modifier)` tweaks covering **96.5% of 2060 world population**.
- **Where to Live in 2060:** Real-time relocation matcher scoring all 197 nations by safety, climate resilience, renewables, tech/grid, prosperity, biotech R&D, target vibe, and a **3-Scenario All-Weather Stress Test**—rendered live as a 3D globe match heatmap.
- **Flipped vs. Baseline Diff Mode & Shareable Deep Links:** Highlight exact scenario flips and copy direct URLs (`#s=option_a&c=JPN`, `#s=baseline&city=New+York`).

## Run Locally
```bash
python3 -m http.server 8765 --bind 127.0.0.1
# Open http://127.0.0.1:8765/
```

## Zero-Cost Public Deployment
Because this is a pure static site with zero build step and zero API keys, deploy directly to any static host:
- **Cloudflare Pages:** Drag-and-drop this folder in Cloudflare Pages (or `npx wrangler pages deploy . --project-name punk-world-2060`).
- **GitHub Pages:** Push to a GitHub repo and enable Pages on `main` / root (`/`).
- **Vercel / Netlify:** Connect the repo with build command empty and output directory `.`.

## Updating Data or Lore (Zero Code Changes)
- **Style lore, artwork paths & cultural modifiers:** Edit `data/styles.json`.
- **Scenario datasets:** Replace JSONs inside `data/scenarios/` (`baseline_2060.json`, `option_a_agi_abundance_2060.json`, `option_b_climate_shock_2060.json`).
- **Reproducible model & reports:** See `docs/` and `scripts/pipeline/`.
