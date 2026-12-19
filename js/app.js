/**
 * PUNK WORLD // 2060 — Minimalist Tactical Cyberpunk 3D Atlas
 * MapLibre GL JS v5 (3D Globe + 3D Extruded City Buildings + Live SVG Leader Line)
 */

const SCENARIO_META = {
  baseline: {
    key: 'baseline',
    short: 'BASELINE',
    label: 'Baseline · Current Trajectory',
    url: './data/scenarios/baseline_2060.json',
    accent: '#22d3ee',
  },
  option_a: {
    key: 'option_a',
    short: 'OPTIMISTIC',
    label: 'Optimistic · Tech & Energy Abundance',
    url: './data/scenarios/option_a_agi_abundance_2060.json',
    accent: '#a78bfa',
  },
  option_b: {
    key: 'option_b',
    short: 'PESSIMISTIC',
    label: 'Pessimistic · Severe Climate Shock (+2.5°C)',
    url: './data/scenarios/option_b_climate_shock_2060.json',
    accent: '#dc4a2a',
  },
};

// Muted desaturated tactical globe fills (A1) -> bloom to full genre.color on hover/selection/filter
const MUTED_TACTICAL_FILL = {
  'Post-Cyberpunk': '#224752',
  'Used Future': '#52452b',
  'Classic Cyberpunk': '#5e243d',
  'Solarpunk': '#204a33',
  'Cyberprep': '#443761',
  'Salvagepunk': '#592c22',
  'Biopunk': '#3d4f20',
};

const state = {
  scenarios: {},
  scenarioMaps: {},
  activeScenario: 'baseline',
  forecast: null,
  styles: null,
  citiesMeta: null,
  worldCities: [],
  worldCityByName: new Map(),
  rawWorldGeo: null,
  rawMicroGeo: null,
  countryByIso: new Map(),
  baselineByIso: new Map(),
  genreById: new Map(),
  countryCenterByIso: new Map(),
  outlierCities: [],
  selectedCityIsOutlier: false,
  globalStats: null,
  map: null,
  isGlobe: true,
  isSpinning: false,
  spinFrame: null,
  selectedGenre: null,
  mapMode: 'dominant', // 'dominant' | 'heatmap'
  showFlippedOnly: false,
  flippedCount: 0,
  liveFinderOpen: false,
  liveCriteria: {
    vibes: [],
    safety: 2,
    climate: 2,
    green: 1,
    tech: 1,
    economy: 1,
    bio: 0,
    allWeather: true,
  },
  liveScoresByIso: new Map(),
  globalWeight: 'pop', // 'pop' | 'gdp' | 'count'
  activeDock: 'vibes', // 'vibes' | 'outliers' | 'split' | 'heatmap'
  dockCollapsed: false,
  activeCardTab: 'overview', // 'overview' | 'scenarios' | 'metrics'
  selectedIso: null,
  selectedCity: null,
  targetLngLat: null, // [lon, lat] for live SVG leader line
  hoveredIso: null,
};

function buildGraticuleGeoJSON() {
  const features = [];
  for (let lon = -180; lon < 180; lon += 20) {
    const coords = [];
    for (let lat = -80; lat <= 80; lat += 4) coords.push([lon, lat]);
    features.push({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: coords } });
  }
  for (let lat = -60; lat <= 60; lat += 20) {
    const coords = [];
    for (let lon = -180; lon <= 180; lon += 4) coords.push([lon, lat]);
    features.push({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: coords } });
  }
  return { type: 'FeatureCollection', features };
}

function fmtNum(val, decimals = 0) {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  return Number(val).toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function getVisualFor(genreId, modifier, iso3 = null) {
  const g = state.genreById.get(genreId);
  const countryMap = state.styles?.countryImages || {};
  if (iso3) {
    const cKey = `${iso3}|${genreId}`;
    if (countryMap[cKey]) {
      return { src: countryMap[cKey], isRegional: true, label: `${genreId} × ${modifier || iso3}` };
    }
  }
  const comboMap = state.styles?.comboImages || {};
  if (modifier) {
    const key = `${genreId}|${modifier}`;
    if (comboMap[key]) {
      return { src: comboMap[key], isRegional: true, label: `${genreId} × ${modifier}` };
    }
  }
  return { src: g?.image || '', isRegional: false, label: genreId };
}

// Render discrete vertical tick-bar meter (matching SurveilTrack ||||||||··)
function renderTickMeter(pct, color = '#ffffff', segments = 12) {
  const filled = Math.max(0, Math.min(segments, Math.round((pct / 100) * segments)));
  let html = `<span class="tick-meter" style="--tick-color:${color};">`;
  for (let i = 0; i < segments; i++) {
    html += `<i class="${i < filled ? 'on' : ''}"></i>`;
  }
  html += '</span>';
  return html;
}

function renderLargeTickWidget(pct, color, caption) {
  const segments = 26;
  const filled = Math.max(1, Math.min(segments, Math.round((pct / 100) * segments)));
  let ticks = '';
  for (let i = 0; i < segments; i++) {
    if (i === filled - 1) ticks += '<i class="on cursor"></i>';
    else ticks += `<i class="${i < filled ? 'on' : ''}"></i>`;
  }
  return `
    <div class="conf-bar-row">
      <div class="tick-meter-lg" style="--tick-color:${color};">${ticks}</div>
      <span class="conf-pct">${Math.round(pct)}%</span>
    </div>
    <div class="conf-caption">${escapeHtml(caption)}</div>
  `;
}

// Create crisp square tactical reticle sprite for MapLibre symbol markers
function createSquareReticleIcon(accentHex) {
  const size = 40;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');

  // Subtle dark outer halo
  ctx.fillStyle = 'rgba(10, 10, 12, 0.88)';
  ctx.fillRect(6, 6, 28, 28);

  // Crisp white outer square frame
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 2.5;
  ctx.strokeRect(8, 8, 24, 24);

  // Genre-colored inner core square
  ctx.fillStyle = accentHex;
  ctx.fillRect(14, 14, 12, 12);

  return ctx.getImageData(0, 0, size, size);
}

async function loadAllData() {
  const [baseline, optA, optB, styles, worldGeo, microGeo, citiesMeta, worldCities] = await Promise.all([
    fetch(SCENARIO_META.baseline.url).then((r) => r.json()),
    fetch(SCENARIO_META.option_a.url).then((r) => r.json()),
    fetch(SCENARIO_META.option_b.url).then((r) => r.json()),
    fetch('./data/styles.json').then((r) => r.json()),
    fetch('./data/world-countries.geojson').then((r) => r.json()),
    fetch('./data/microstates.geojson').then((r) => r.json()),
    fetch('./data/cities.json').then((r) => r.json()),
    fetch('./data/world-cities.json').then((r) => r.json()),
  ]);

  state.scenarios = { baseline, option_a: optA, option_b: optB };
  state.styles = styles;
  state.citiesMeta = citiesMeta;
  state.worldCities = worldCities;
  state.worldCityByName = new Map(worldCities.map((c) => [c.city.toLowerCase(), c]));
  state.rawWorldGeo = worldGeo;
  state.rawMicroGeo = microGeo;

  for (const g of styles.genres) state.genreById.set(g.id, g);
  for (const [key, sc] of Object.entries(state.scenarios)) {
    const m = new Map();
    for (const c of sc.countries) m.set(c.iso3, c);
    state.scenarioMaps[key] = m;
  }
  state.baselineByIso = state.scenarioMaps.baseline;

  for (const feat of worldGeo.features) {
    const iso = feat.properties.iso3;
    if (iso && !state.countryCenterByIso.has(iso)) {
      state.countryCenterByIso.set(iso, {
        center: [feat.properties.cx, feat.properties.cy],
        span: feat.properties.span || 10,
      });
    }
  }

  return buildGeoForScenario('baseline');
}

function buildGeoForScenario(scenarioKey) {
  state.activeScenario = scenarioKey;
  state.forecast = state.scenarios[scenarioKey];
  state.countryByIso = state.scenarioMaps[scenarioKey];
  const genres = state.styles.genres;
  let flippedCount = 0;

  const worldFeatures = state.rawWorldGeo.features.map((feat) => {
    const iso = feat.properties.iso3;
    const rec = state.countryByIso.get(iso);
    const baseRec = state.baselineByIso.get(iso);
    const props = { ...feat.properties };
    if (rec) {
      const g = state.genreById.get(rec.main_genre);
      const flipped = scenarioKey !== 'baseline' && baseRec && baseRec.main_genre !== rec.main_genre;
      props.hasData = true;
      props.country = rec.country;
      props.main_genre = rec.main_genre;
      props.main_pct = rec.main_pct;
      props.sub_genre = rec.closest_sub_genre;
      props.sub_pct = rec.closest_sub_pct;
      props.modifier = rec.regional_modifier || '';
      props.flipped = Boolean(flipped);
      props.base_genre = baseRec ? baseRec.main_genre : rec.main_genre;
      props.mutedColor = MUTED_TACTICAL_FILL[rec.main_genre] || '#2c2d33';
      props.fillColor = g ? g.fillColor : '#334155';
      props.color = g ? g.color : '#a1a1aa';
      for (const genreObj of genres) {
        props[`p_${genreObj.id}`] = rec.probabilities[genreObj.id] ?? 0;
      }
    } else {
      props.hasData = false;
      props.flipped = false;
      props.mutedColor = '#1c1d21';
      props.fillColor = '#1c1d21';
      props.color = '#3f3f46';
    }
    return { type: 'Feature', id: feat.id, properties: props, geometry: feat.geometry };
  });

  if (scenarioKey !== 'baseline') {
    for (const c of state.forecast.countries) {
      const b = state.baselineByIso.get(c.iso3);
      if (b && b.main_genre !== c.main_genre) flippedCount++;
    }
  }
  state.flippedCount = flippedCount;

  const microFeatures = state.rawMicroGeo.features.map((feat) => {
    const iso = feat.properties.iso3;
    const rec = state.countryByIso.get(iso);
    const baseRec = state.baselineByIso.get(iso);
    const props = { ...feat.properties };
    if (rec) {
      const g = state.genreById.get(rec.main_genre);
      props.country = rec.country;
      props.main_genre = rec.main_genre;
      props.main_pct = rec.main_pct;
      props.flipped = Boolean(scenarioKey !== 'baseline' && baseRec && baseRec.main_genre !== rec.main_genre);
      props.color = g ? g.color : '#a1a1aa';
      for (const genreObj of genres) {
        props[`p_${genreObj.id}`] = rec.probabilities[genreObj.id] ?? 0;
      }
    }
    return { type: 'Feature', properties: props, geometry: feat.geometry };
  });

  const cityPointFeatures = [];
  const cityPolyFeatures = [];
  const outliers = [];

  for (const c of state.forecast.countries) {
    const list = c.all_outlier_cities || (c.outlier_city ? [c.outlier_city] : []);
    for (const o of list) {
      const meta = state.citiesMeta[o.city];
      if (!meta) continue;
      const g = state.genreById.get(o.main_genre);
      const cityRecord = {
        ...o,
        country: c.country,
        iso3: c.iso3,
        continent: c.continent,
        subregion: c.subregion,
        regional_modifier: c.regional_modifier || '',
        country_main_genre: c.main_genre,
        country_main_pct: c.main_pct,
        country_probabilities: c.probabilities,
        ...meta,
        color: g ? g.color : '#f43f8e',
        fillColor: g ? g.fillColor : '#be185d',
      };
      outliers.push(cityRecord);

      const props = {
        city: o.city,
        metro_name: meta.metro_name,
        iso3: c.iso3,
        country: c.country,
        main_genre: o.main_genre,
        main_pct: o.main_pct,
        delta_pp: o.delta_pp,
        area_km2: meta.area_km2,
        pop_2060_m: meta.pop_2060_m,
        color: cityRecord.color,
        iconId: `reticle-${g ? g.slug : 'classic-cyberpunk'}`,
        label: `${o.city.toUpperCase()} // +${o.delta_pp}PP`,
      };

      cityPointFeatures.push({
        type: 'Feature',
        properties: props,
        geometry: { type: 'Point', coordinates: [meta.lon, meta.lat] },
      });
      cityPolyFeatures.push({
        type: 'Feature',
        properties: props,
        geometry: { type: 'Polygon', coordinates: [meta.polygon] },
      });
    }
  }

  outliers.sort((a, b) => b.delta_pp - a.delta_pp);
  state.outlierCities = outliers;
  state.globalStats = computeGlobalStats();

  // Build non-outlier Major World Cities GeoJSON (excludes cities already rendered as Outliers)
  const outlierNames = new Set(outliers.map((o) => o.city));
  const majorCityFeatures = [];
  for (const mc of state.worldCities) {
    if (outlierNames.has(mc.city)) continue;
    const hostRec = state.countryByIso.get(mc.iso3);
    if (!hostRec) continue;
    const g = state.genreById.get(hostRec.main_genre);
    majorCityFeatures.push({
      type: 'Feature',
      properties: {
        city: mc.city,
        metro_name: mc.metro_name,
        iso3: mc.iso3,
        country: hostRec.country,
        main_genre: hostRec.main_genre,
        main_pct: hostRec.main_pct,
        area_km2: mc.area_km2,
        pop_2060_m: mc.pop_2060_m,
        tier: mc.pop_2026_m >= 9.0 ? 1 : mc.pop_2026_m >= 4.0 ? 2 : 3,
        color: g ? g.color : '#a1a1aa',
        label: mc.city.toUpperCase(),
      },
      geometry: { type: 'Point', coordinates: [mc.lon, mc.lat] },
    });
  }

  return {
    worldGeo: { type: 'FeatureCollection', features: worldFeatures },
    microGeo: { type: 'FeatureCollection', features: microFeatures },
    cityPointsGeo: { type: 'FeatureCollection', features: cityPointFeatures },
    cityPolysGeo: { type: 'FeatureCollection', features: cityPolyFeatures },
    majorCitiesGeo: { type: 'FeatureCollection', features: majorCityFeatures },
  };
}

function computeGlobalStats() {
  const genres = state.styles.genres.map((g) => g.id);
  const countries = state.forecast.countries;
  const counts = Object.fromEntries(genres.map((g) => [g, 0]));
  const popSum = Object.fromEntries(genres.map((g) => [g, 0]));
  const gdpSum = Object.fromEntries(genres.map((g) => [g, 0]));

  let totalPop = 0;
  let totalGdp = 0;
  for (const c of countries) {
    counts[c.main_genre] = (counts[c.main_genre] || 0) + 1;
    const pop = c.pop_2060_millions || 1;
    const baseEmp = state.baselineByIso.get(c.iso3)?.empirical_snapshot || c.empirical_snapshot || {};
    const gdpWeight = pop * (baseEmp.gdp_ppp || 6000);
    totalPop += pop;
    totalGdp += gdpWeight;
    for (const g of genres) {
      const p = c.probabilities[g] || 0;
      popSum[g] += pop * p;
      gdpSum[g] += gdpWeight * p;
    }
  }
  return {
    count: Object.fromEntries(genres.map((g) => [g, (counts[g] / countries.length) * 100])),
    rawCount: counts,
    pop: Object.fromEntries(genres.map((g) => [g, popSum[g] / totalPop])),
    gdp: Object.fromEntries(genres.map((g) => [g, gdpSum[g] / totalGdp])),
  };
}

function hydrateHeaderAndBrief() {
  const { concept } = state.styles;
  document.getElementById('outlier-count-pill').textContent = String(state.outlierCities.length);

  document.getElementById('concept-modal-title').textContent = concept.whyPunkHeading;
  document.getElementById('concept-modal-body').innerHTML = `
    <div class="modal-callout">${escapeHtml(concept.whyPunkShort)}</div>
    ${concept.whyPunkBody.map((p) => `<p>${escapeHtml(p)}</p>`).join('')}
    <div>
      <div class="section-label">3 Worlds of 2060</div>
      <ul class="modal-list">
        <li><strong>Baseline (Current Trajectory):</strong> Projects today's trends forward 35 years—steady AI growth, demographic aging, gradual clean-energy buildout, and moderate warming.</li>
        <li><strong>Optimistic (Tech &amp; Energy Abundance):</strong> Breakthrough AI, humanoid robotics, cheap solar/nuclear power, and medical longevity lift Cyberprep, Solarpunk, and Biopunk—while unequal megacities polarize into Cyberpunk.</li>
        <li><strong>Pessimistic (Severe Climate Disruption, +2.5°C):</strong> Extreme heat waves, crop/water stress, and insurance collapse force massive concrete flood walls, pushing ~65% of humanity into Used Future and Salvagepunk.</li>
      </ul>
    </div>
    <div>
      <div class="section-label">How to Read</div>
      <ul class="modal-list">
        ${concept.howToRead.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}
      </ul>
    </div>
  `;
}

/* ================= BOTTOM DOCK RENDERING ================= */
function renderDock() {
  const trackPanel = document.getElementById('dock-panel-track');
  const splitPanel = document.getElementById('dock-panel-split');
  const track = document.getElementById('dock-track');

  document.querySelectorAll('.dock-tab').forEach((t) => {
    t.classList.toggle('active', t.dataset.dock === state.activeDock);
  });

  if (state.activeDock === 'split') {
    trackPanel.classList.add('hidden');
    splitPanel.classList.remove('hidden');
    renderGlobalSplitBar();
    return;
  }

  trackPanel.classList.remove('hidden');
  splitPanel.classList.add('hidden');
  track.innerHTML = '';

  if (state.activeDock === 'vibes' || state.activeDock === 'heatmap') {
    const isHeatTab = state.activeDock === 'heatmap';
    for (const g of state.styles.genres) {
      const nCountries = state.globalStats.rawCount[g.id] || 0;
      const popPct = state.globalStats.pop[g.id] || 0;
      const selected = state.selectedGenre === g.id;

      const btn = document.createElement('button');
      btn.className = `dock-card reticle-subtle ${selected ? 'selected' : ''}`;
      btn.style.setProperty('--card-accent', g.color);
      btn.innerHTML = `
        <div class="dock-card-left">
          <div class="dock-card-top">
            <span class="status-dot" style="background:${g.color};color:${g.color};"></span>
            <span style="color:#fff;font-weight:600;">${escapeHtml(g.name)}</span>
          </div>
          <div class="dock-card-sub">
            ${isHeatTab ? `HEATMAP · ${popPct.toFixed(1)}%` : `${nCountries} NAT · ${popPct.toFixed(1)}%`}
          </div>
        </div>
        <span class="dock-arrow" title="Inspect in 7 Worlds Gallery">↗</span>
      `;

      btn.addEventListener('click', (e) => {
        if (e.target.closest('.dock-arrow')) {
          openGallery(g.id);
          return;
        }
        if (isHeatTab) {
          state.mapMode = 'heatmap';
          selectGenre(g.id, true);
        } else {
          if (state.selectedGenre === g.id && state.mapMode === 'dominant') {
            clearGenreFilter();
          } else {
            state.mapMode = 'dominant';
            selectGenre(g.id, false);
          }
        }
      });

      track.appendChild(btn);
    }
  } else if (state.activeDock === 'outliers') {
    for (const o of state.outlierCities) {
      const selected = state.selectedCity === o.city;
      const btn = document.createElement('button');
      btn.className = `dock-card reticle-subtle ${selected ? 'selected' : ''}`;
      btn.style.setProperty('--card-accent', o.color);
      btn.innerHTML = `
        <div class="dock-card-left">
          <div class="dock-card-top">
            <span class="status-dot" style="background:${o.color};color:${o.color};"></span>
            <span style="color:#fff;font-weight:600;">${escapeHtml(o.city)}</span>
            <span style="color:${o.color};">+${o.delta_pp}PP</span>
          </div>
          <div class="dock-card-sub">${escapeHtml(o.country.toUpperCase())} · ${escapeHtml(o.main_genre.toUpperCase())}</div>
        </div>
        <span class="dock-arrow">↗</span>
      `;
      btn.addEventListener('click', () => {
        flyToOutlierCity(o, 12.2, 50);
        openCityInspector(o);
      });
      track.appendChild(btn);
    }
  }
}

function renderGlobalSplitBar() {
  const weights = state.globalStats[state.globalWeight];
  const bar = document.getElementById('global-stacked-bar');
  const legend = document.getElementById('global-legend-mini');
  bar.innerHTML = '';
  legend.innerHTML = '';

  const scMeta = SCENARIO_META[state.activeScenario];
  document.getElementById('global-bar-title').textContent = `2060 GLOBAL SPLIT // ${scMeta.short}`;

  const sorted = [...state.styles.genres].sort((a, b) => (weights[b.id] || 0) - (weights[a.id] || 0));
  for (const g of sorted) {
    const pct = weights[g.id] || 0;
    if (pct <= 0.1) continue;

    const seg = document.createElement('div');
    seg.className = 'stacked-seg';
    seg.style.width = `${pct}%`;
    seg.style.background = g.color;
    seg.title = `${g.name}: ${pct.toFixed(1)}%`;
    seg.addEventListener('click', () => selectGenre(g.id));
    bar.appendChild(seg);

    const item = document.createElement('span');
    item.className = 'legend-item';
    item.innerHTML = `<span class="legend-dot" style="background:${g.color};"></span>${escapeHtml(g.shortName.toUpperCase())} <strong style="color:#fff;">${pct.toFixed(1)}%</strong>`;
    item.addEventListener('click', () => selectGenre(g.id));
    legend.appendChild(item);
  }
}

/* ================= LIVE SCENARIO SWITCHING ================= */
function switchScenario(scenarioKey, skipHash = false) {
  if (!state.scenarios[scenarioKey] || state.activeScenario === scenarioKey) return;
  if (scenarioKey === 'baseline') state.showFlippedOnly = false;
  const geo = buildGeoForScenario(scenarioKey);

  document.querySelectorAll('.scen-btn').forEach((btn) => {
    const active = btn.dataset.scenario === scenarioKey;
    btn.classList.toggle('active', active);
    btn.setAttribute('aria-selected', String(active));
  });

  syncDiffButton();

  if (state.map) {
    state.map.getSource('countries')?.setData(geo.worldGeo);
    state.map.getSource('microstates')?.setData(geo.microGeo);
    state.map.getSource('cityPolys')?.setData(geo.cityPolysGeo);
    state.map.getSource('cityPoints')?.setData(geo.cityPointsGeo);
    state.map.getSource('majorCities')?.setData(geo.majorCitiesGeo);
  }

  hydrateHeaderAndBrief();
  renderDock();
  updateFilterBanner();
  applyMapColoring();
  rebuildSearchItems();

  const stack = document.getElementById('tactical-stack');
  if (!stack.classList.contains('hidden')) {
    if (state.selectedCity) {
      const updatedOutlier = state.outlierCities.find((c) => c.city === state.selectedCity);
      if (updatedOutlier) {
        openCityInspector(updatedOutlier);
      } else {
        const majorMeta = state.worldCityByName.get(state.selectedCity.toLowerCase());
        if (majorMeta) openMajorCityInspector(majorMeta);
        else if (state.selectedIso && state.countryByIso.has(state.selectedIso)) {
          openCountryInspector(state.countryByIso.get(state.selectedIso));
        }
      }
    } else if (state.selectedIso && state.countryByIso.has(state.selectedIso)) {
      openCountryInspector(state.countryByIso.get(state.selectedIso));
    }
  }
  if (state.liveFinderOpen) {
    recomputeLiveFinder();
  }
  if (!skipHash) syncUrlHash();
}

function syncDiffButton() {
  const btn = document.getElementById('diff-toggle-btn');
  const div = document.getElementById('diff-divider');
  const cnt = document.getElementById('diff-count');
  if (!btn) return;
  const show = state.activeScenario !== 'baseline';
  btn.classList.toggle('hidden', !show);
  div?.classList.toggle('hidden', !show);
  if (cnt) cnt.textContent = String(state.flippedCount);
  btn.classList.toggle('active', show && state.showFlippedOnly);
}

function toggleFlippedDiff(force = null) {
  if (state.activeScenario === 'baseline') return;
  state.showFlippedOnly = force !== null ? force : !state.showFlippedOnly;
  if (state.showFlippedOnly) {
    state.selectedGenre = null;
    state.mapMode = 'dominant';
  }
  syncDiffButton();
  updateFilterBanner();
  renderDock();
  applyMapColoring();
  syncUrlHash();
}

/* ================= MAPLIBRE 3D GLOBE + 3D BUILDINGS ================= */
function initMap(geo) {
  const style = {
    version: 8,
    projection: { type: 'globe' },
    glyphs: 'https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf',
    sky: {
      'sky-color': '#09090b',
      'sky-horizon-blend': 0.45,
      'horizon-color': '#26282e',
      'horizon-fog-blend': 0.65,
      'fog-color': '#111215',
      'fog-ground-blend': 0.35,
      'atmosphere-blend': ['interpolate', ['linear'], ['zoom'], 0, 1, 5, 1, 7, 0],
    },
    light: {
      anchor: 'viewport',
      color: '#ffffff',
      intensity: 0.42,
      position: [1.3, 210, 35],
    },
    sources: {
      graticule: { type: 'geojson', data: buildGraticuleGeoJSON() },
      countries: { type: 'geojson', data: geo.worldGeo, promoteId: 'iso3' },
      microstates: { type: 'geojson', data: geo.microGeo },
      cityPolys: { type: 'geojson', data: geo.cityPolysGeo },
      cityPoints: { type: 'geojson', data: geo.cityPointsGeo },
      majorCities: { type: 'geojson', data: geo.majorCitiesGeo },
      openfreemap: {
        type: 'vector',
        url: 'https://tiles.openfreemap.org/planet',
      },
    },
    layers: [
      {
        id: 'space-ocean',
        type: 'background',
        paint: { 'background-color': '#141518' },
      },
      {
        id: 'graticule-lines',
        type: 'line',
        source: 'graticule',
        paint: {
          'line-color': 'rgba(255, 255, 255, 0.055)',
          'line-width': 0.65,
        },
      },
      // Muted tactical country fills (A1) — fade gently at city zoom so dark 3D city map takes over
      {
        id: 'countries-fill',
        type: 'fill',
        source: 'countries',
        paint: {
          'fill-color': ['get', 'mutedColor'],
          'fill-opacity': [
            'interpolate', ['linear'], ['zoom'],
            1, 0.92,
            5, 0.82,
            8, 0.32,
            11, 0.1,
          ],
        },
      },
      // Hover vivid illumination overlay
      {
        id: 'country-hover-fill',
        type: 'fill',
        source: 'countries',
        filter: ['==', ['get', 'iso3'], ''],
        paint: {
          'fill-color': ['get', 'fillColor'],
          'fill-opacity': ['interpolate', ['linear'], ['zoom'], 1, 0.9, 6, 0.65, 9, 0.15],
        },
      },
      // Selected country vivid illumination overlay
      {
        id: 'country-selected-fill',
        type: 'fill',
        source: 'countries',
        filter: ['==', ['get', 'iso3'], ''],
        paint: {
          'fill-color': ['get', 'fillColor'],
          'fill-opacity': ['interpolate', ['linear'], ['zoom'], 1, 0.92, 6, 0.55, 9, 0.1],
        },
      },
      // Tactical monochrome water & crisp hairline street grid (OpenFreeMap)
      {
        id: 'ofm-water',
        type: 'fill',
        source: 'openfreemap',
        'source-layer': 'water',
        minzoom: 5,
        paint: {
          'fill-color': '#0b0c0e',
          'fill-opacity': ['interpolate', ['linear'], ['zoom'], 5, 0, 7, 0.95],
        },
      },
      {
        id: 'ofm-roads-minor',
        type: 'line',
        source: 'openfreemap',
        'source-layer': 'transportation',
        minzoom: 11,
        filter: ['in', ['get', 'class'], ['literal', ['minor', 'service', 'street']]],
        paint: {
          'line-color': 'rgba(255, 255, 255, 0.14)',
          'line-width': ['interpolate', ['linear'], ['zoom'], 11, 0.4, 14, 1.1],
        },
      },
      {
        id: 'ofm-roads',
        type: 'line',
        source: 'openfreemap',
        'source-layer': 'transportation',
        minzoom: 6,
        filter: ['in', ['get', 'class'], ['literal', ['motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'rail']]],
        paint: {
          'line-color': 'rgba(255, 255, 255, 0.34)',
          'line-width': ['interpolate', ['linear'], ['zoom'], 6, 0.45, 11, 1.5, 14, 2.4],
          'line-opacity': ['interpolate', ['linear'], ['zoom'], 6, 0, 8, 0.85],
        },
      },
      // Country borders (crisp hairline)
      {
        id: 'countries-outline',
        type: 'line',
        source: 'countries',
        paint: {
          'line-color': 'rgba(9, 9, 11, 0.88)',
          'line-width': ['interpolate', ['linear'], ['zoom'], 1, 0.6, 5, 1.0, 8, 0.7],
          'line-opacity': ['interpolate', ['linear'], ['zoom'], 5, 0.9, 7.5, 0.14],
        },
      },
      {
        id: 'country-hover-outline',
        type: 'line',
        source: 'countries',
        filter: ['==', ['get', 'iso3'], ''],
        paint: {
          'line-color': 'rgba(255, 255, 255, 0.85)',
          'line-width': 1.4,
          'line-opacity': ['interpolate', ['linear'], ['zoom'], 5, 0.9, 7.5, 0.12],
        },
      },
      {
        id: 'country-selected-outline',
        type: 'line',
        source: 'countries',
        filter: ['==', ['get', 'iso3'], ''],
        paint: {
          'line-color': '#ffffff',
          'line-width': 1.8,
          'line-opacity': ['interpolate', ['linear'], ['zoom'], 5, 0.95, 7.2, 0.1],
        },
      },
      // Flipped vs. Baseline crisp border highlight
      {
        id: 'country-flipped-outline',
        type: 'line',
        source: 'countries',
        filter: ['==', ['get', 'flipped'], true],
        layout: { visibility: 'none' },
        paint: {
          'line-color': 'rgba(255, 255, 255, 0.52)',
          'line-width': ['interpolate', ['linear'], ['zoom'], 1, 0.7, 5, 1.2],
          'line-opacity': ['interpolate', ['linear'], ['zoom'], 5, 0.85, 8, 0.15],
        },
      },
      // Microstate square-styled dots
      {
        id: 'microstates-dots',
        type: 'circle',
        source: 'microstates',
        maxzoom: 6.5,
        paint: {
          'circle-color': ['get', 'color'],
          'circle-radius': ['interpolate', ['linear'], ['zoom'], 1, 2.8, 4, 4.2, 6, 3.0],
          'circle-stroke-color': '#09090b',
          'circle-stroke-width': 1.2,
          'circle-opacity': 0.92,
        },
      },
      // Outlier Metro Footprint Polygons (Functional Urban Area km²)
      {
        id: 'city-metro-fill',
        type: 'fill',
        source: 'cityPolys',
        paint: {
          'fill-color': ['get', 'color'],
          'fill-opacity': ['interpolate', ['linear'], ['zoom'], 2.5, 0, 4.5, 0.22, 8, 0.24, 12, 0.12],
        },
      },
      {
        id: 'city-metro-outline',
        type: 'line',
        source: 'cityPolys',
        paint: {
          'line-color': ['get', 'color'],
          'line-width': ['interpolate', ['linear'], ['zoom'], 3.5, 1.0, 9, 1.8],
          'line-dasharray': [3, 2],
          'line-opacity': ['interpolate', ['linear'], ['zoom'], 2.8, 0, 4.8, 0.9],
        },
      },
      // 3D EXTRUDED DARK CHARCOAL CITY BUILDINGS (A3 — matching reference skyline!)
      {
        id: 'ofm-buildings-3d',
        type: 'fill-extrusion',
        source: 'openfreemap',
        'source-layer': 'building',
        minzoom: 11.2,
        paint: {
          'fill-extrusion-color': [
            'interpolate', ['linear'], ['coalesce', ['get', 'render_height'], 12],
            0, '#18191d',
            40, '#222429',
            120, '#2c2f36',
            260, '#3a3e47',
          ],
          'fill-extrusion-height': ['coalesce', ['get', 'render_height'], 12],
          'fill-extrusion-base': ['coalesce', ['get', 'render_min_height'], 0],
          'fill-extrusion-opacity': ['interpolate', ['linear'], ['zoom'], 11.2, 0, 12.0, 0.92],
          'fill-extrusion-vertical-gradient': true,
        },
      },
      // Subtle city/district labels
      {
        id: 'ofm-places',
        type: 'symbol',
        source: 'openfreemap',
        'source-layer': 'place',
        minzoom: 6,
        filter: ['in', ['get', 'class'], ['literal', ['city', 'town', 'suburb']]],
        layout: {
          'text-field': ['upcase', ['get', 'name']],
          'text-font': ['Noto Sans Regular'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 6, 9, 11, 11.5],
          'text-letter-spacing': 0.12,
        },
        paint: {
          'text-color': 'rgba(255, 255, 255, 0.55)',
          'text-halo-color': '#09090b',
          'text-halo-width': 1.5,
        },
      },
      // Non-Outlier Major World Cities (subtle monochrome tactical nodes, zero clutter)
      {
        id: 'major-cities-hit',
        type: 'circle',
        source: 'majorCities',
        paint: {
          'circle-radius': 11,
          'circle-opacity': 0,
        },
      },
      {
        id: 'major-cities-dots',
        type: 'circle',
        source: 'majorCities',
        paint: {
          'circle-color': '#e4e4e7',
          'circle-radius': [
            'interpolate', ['linear'], ['zoom'],
            1.5, ['case', ['==', ['get', 'tier'], 1], 2.1, 1.3],
            5, ['case', ['==', ['get', 'tier'], 1], 3.4, 2.5],
            10, 4.2,
          ],
          'circle-stroke-color': '#09090b',
          'circle-stroke-width': 1.1,
          'circle-opacity': [
            'interpolate', ['linear'], ['zoom'],
            1.2, ['case', ['==', ['get', 'tier'], 1], 0.72, 0.32],
            3.5, 0.82,
            10, 0.92,
          ],
        },
      },
      {
        id: 'major-cities-labels',
        type: 'symbol',
        source: 'majorCities',
        minzoom: 3.1,
        layout: {
          'text-field': ['get', 'label'],
          'text-font': ['Noto Sans Regular'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 3.1, 8.5, 8, 10.5],
          'text-letter-spacing': 0.08,
          'text-offset': [0, 0.95],
          'text-anchor': 'top',
          'text-optional': true,
        },
        paint: {
          'text-color': 'rgba(212, 212, 216, 0.76)',
          'text-halo-color': '#09090b',
          'text-halo-width': 1.6,
        },
      },
      // Forgiving invisible hit target behind every Outlier City square reticle
      {
        id: 'city-outlier-hit',
        type: 'circle',
        source: 'cityPoints',
        paint: {
          'circle-radius': 15,
          'circle-opacity': 0,
        },
      },
      // Tactical Square Reticle Markers for Outlier Cities (matching IUH-305-NYC □)
      {
        id: 'city-beacon-reticles',
        type: 'symbol',
        source: 'cityPoints',
        layout: {
          'icon-image': ['get', 'iconId'],
          'icon-size': ['interpolate', ['linear'], ['zoom'], 1, 0.42, 5, 0.58, 10, 0.65],
          'icon-allow-overlap': true,
          'text-field': ['step', ['zoom'], '', 2.4, ['get', 'label']],
          'text-font': ['Noto Sans Bold'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 2.4, 9, 8, 10.5],
          'text-letter-spacing': 0.08,
          'text-offset': [0, 1.35],
          'text-anchor': 'top',
          'text-optional': true,
        },
        paint: {
          'text-color': '#f4f4f5',
          'text-halo-color': '#09090b',
          'text-halo-width': 2,
        },
      },
    ],
  };

  const map = new maplibregl.Map({
    container: 'map',
    style,
    center: [16, 20],
    zoom: 1.9,
    minZoom: 1.1,
    maxZoom: 16.5,
    pitch: 0,
    antialias: true,
    attributionControl: false,
  });

  map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'bottom-right');
  map.on('error', (e) => {
    if (e?.error?.message?.includes('openfreemap')) return;
  });

  state.map = map;

  map.on('load', () => {
    // Register crisp square reticle sprites for all 7 genres
    for (const g of state.styles.genres) {
      map.addImage(`reticle-${g.slug}`, createSquareReticleIcon(g.color), { pixelRatio: 2 });
    }
    wireMapInteractions(map);
    updateZoomTelemetry();
    restoreFromUrlHash();
  });

  map.on('move', () => {
    updateZoomTelemetry();
    updateLeaderLine();
  });

  // Auto-level camera pitch like Google Earth when zooming back out toward orbit
  let pitchLevelTimer = null;
  const levelPitchForZoom = () => {
    const z = map.getZoom();
    const p = map.getPitch();
    const b = map.getBearing();
    const maxPitch = z <= 5.5 ? 0 : z >= 8.5 ? 60 : ((z - 5.5) / 3.0) * 60;
    const targetBearing = z <= 4.5 ? 0 : b;
    if (p > maxPitch + 0.5 || (z <= 4.5 && Math.abs(b) > 0.5)) {
      map.easeTo({
        pitch: Math.min(p, maxPitch),
        bearing: targetBearing,
        duration: 320,
        essential: true,
      });
    }
  };

  map.on('zoom', updateZoomTelemetry);
  map.on('zoomend', () => {
    clearTimeout(pitchLevelTimer);
    pitchLevelTimer = setTimeout(levelPitchForZoom, 40);
  });
  map.on('mousedown', stopSpin);
  map.on('touchstart', stopSpin);
  map.on('wheel', stopSpin);
}

function updateZoomTelemetry() {
  // Compact HUD: no persistent zoom pill clutter
}

/* ================= LIVE SVG LEADER LINE ================= */
function hideLeaderLine() {
  document.getElementById('leader-line')?.setAttribute('points', '');
  document.getElementById('leader-target-outer')?.setAttribute('x', '-100');
  document.getElementById('leader-target-inner')?.setAttribute('x', '-100');
}

function updateLeaderLine() {
  const stack = document.getElementById('tactical-stack');
  if (!state.map || !state.targetLngLat || stack.classList.contains('hidden')) {
    hideLeaderLine();
    return;
  }

  const [lon, lat] = state.targetLngLat;

  // Hide leader line if target is on the back hemisphere of the 3D globe
  if (state.isGlobe && state.map.getZoom() < 4.5) {
    const c = state.map.getCenter();
    const toRad = Math.PI / 180;
    const cosAngle =
      Math.sin(lat * toRad) * Math.sin(c.lat * toRad) +
      Math.cos(lat * toRad) * Math.cos(c.lat * toRad) * Math.cos((lon - c.lng) * toRad);
    if (cosAngle < 0.08) {
      hideLeaderLine();
      return;
    }
  }

  const pt = state.map.project([lon, lat]);
  const w = window.innerWidth;
  const h = window.innerHeight;
  if (pt.x < 10 || pt.x > w - 10 || pt.y < 10 || pt.y > h - 10) {
    hideLeaderLine();
    return;
  }

  const cardRect = document.getElementById('tactical-card').getBoundingClientRect();
  // Anchor from right edge of floating card (or left if target is left of card)
  const startX = pt.x >= cardRect.right ? cardRect.right : cardRect.left;
  const startY = Math.min(Math.max(cardRect.top + 110, cardRect.top + 30), cardRect.bottom - 30);

  // If point is hidden behind card itself, hide line
  if (pt.x >= cardRect.left - 8 && pt.x <= cardRect.right + 8 && pt.y >= cardRect.top - 8 && pt.y <= cardRect.bottom + 8) {
    hideLeaderLine();
    return;
  }

  const elbowX = startX + (pt.x >= cardRect.right ? 26 : -26);
  const points = `${startX.toFixed(1)},${startY.toFixed(1)} ${elbowX.toFixed(1)},${startY.toFixed(1)} ${pt.x.toFixed(1)},${pt.y.toFixed(1)}`;
  document.getElementById('leader-line').setAttribute('points', points);

  const outer = document.getElementById('leader-target-outer');
  const inner = document.getElementById('leader-target-inner');
  outer.setAttribute('x', (pt.x - 6).toFixed(1));
  outer.setAttribute('y', (pt.y - 6).toFixed(1));
  inner.setAttribute('x', (pt.x - 2).toFixed(1));
  inner.setAttribute('y', (pt.y - 2).toFixed(1));
}

function wireMapInteractions(map) {
  const tooltip = document.getElementById('map-tooltip');

  map.on('mousemove', (e) => {
    // Priority 1: Outlier City (forgiving hit circle + square reticle + metro polygon)
    const cityHits = map.queryRenderedFeatures(e.point, {
      layers: ['city-beacon-reticles', 'city-outlier-hit', 'city-metro-fill'],
    });
    if (cityHits.length > 0) {
      map.getCanvas().style.cursor = 'pointer';
      const props = cityHits[0].properties;
      clearHoverCountry();
      showTooltip(
        e.point,
        `
        <div class="tt-head">
          <span class="tt-title">${escapeHtml(props.city)}</span>
          <span style="color:${props.color};font-weight:600;">+${props.delta_pp}PP</span>
        </div>
        <div class="tt-genre-row" style="color:${props.color};">
          <span class="status-dot" style="background:${props.color};color:${props.color};"></span>
          ${escapeHtml(props.main_genre.toUpperCase())} (${props.main_pct}%)
        </div>
        <div class="tt-extra">${escapeHtml(props.country)} · ${fmtNum(props.area_km2)} KM²</div>
        `
      );
      return;
    }

    // Priority 2: Non-Outlier Major World City
    const majorHits = map.queryRenderedFeatures(e.point, {
      layers: ['major-cities-dots', 'major-cities-hit'],
    });
    if (majorHits.length > 0) {
      map.getCanvas().style.cursor = 'pointer';
      const props = majorHits[0].properties;
      clearHoverCountry();
      showTooltip(
        e.point,
        `
        <div class="tt-head">
          <span class="tt-title">${escapeHtml(props.city)}</span>
          <span class="tt-sub">${escapeHtml(props.country)}</span>
        </div>
        <div class="tt-genre-row" style="color:${props.color};">
          <span class="status-dot" style="background:${props.color};color:${props.color};"></span>
          ${escapeHtml(props.main_genre.toUpperCase())} (${props.main_pct}%)
        </div>
        <div class="tt-extra">${props.pop_2060_m}M · ${fmtNum(props.area_km2)} KM²</div>
        `
      );
      return;
    }

    const microHits = map.queryRenderedFeatures(e.point, { layers: ['microstates-dots'] });
    const countryHits = microHits.length
      ? microHits
      : map.queryRenderedFeatures(e.point, { layers: ['countries-fill'] });

    if (countryHits.length > 0) {
      const iso = countryHits[0].properties.iso3;
      const rec = state.countryByIso.get(iso);
      if (rec) {
        map.getCanvas().style.cursor = 'pointer';
        setHoverCountry(iso);
        const g = state.genreById.get(rec.main_genre);
        const heatLine =
          state.mapMode === 'heatmap' && state.selectedGenre
            ? `<div class="tt-extra" style="color:${state.genreById.get(state.selectedGenre).color};">${escapeHtml(state.selectedGenre.toUpperCase())}: ${rec.probabilities[state.selectedGenre]}%</div>`
            : '';
        const baseRec = state.baselineByIso.get(iso);
        const flipLine =
          state.activeScenario !== 'baseline' && baseRec && baseRec.main_genre !== rec.main_genre
            ? `<div class="tt-extra" style="color:#ffffff;">◈ FLIPPED: ${escapeHtml(baseRec.main_genre.toUpperCase())} → ${escapeHtml(rec.main_genre.toUpperCase())}</div>`
            : '';
        showTooltip(
          e.point,
          `
          <div class="tt-head">
            <span class="tt-title">${escapeHtml(rec.country)}</span>
            <span class="tt-sub">${escapeHtml(rec.iso3)}</span>
          </div>
          <div class="tt-genre-row" style="color:${g.color};">
            <span class="status-dot" style="background:${g.color};color:${g.color};"></span>
            ${escapeHtml(rec.main_genre.toUpperCase())} (${rec.main_pct}%)
          </div>
          <div class="tt-extra">#2 ${escapeHtml(rec.closest_sub_genre.toUpperCase())} (${rec.closest_sub_pct}%) · ${escapeHtml(rec.regional_modifier.toUpperCase())}</div>
          ${flipLine}
          ${heatLine}
          `
        );
        return;
      }
    }

    map.getCanvas().style.cursor = '';
    clearHoverCountry();
    tooltip.classList.add('hidden');
  });

  map.on('mouseleave', 'countries-fill', () => {
    tooltip.classList.add('hidden');
    clearHoverCountry();
  });

  map.on('click', (e) => {
    // Priority 1: Outlier City (always clickable specifically for its city data!)
    const cityHits = map.queryRenderedFeatures(e.point, {
      layers: ['city-beacon-reticles', 'city-outlier-hit', 'city-metro-fill'],
    });
    if (cityHits.length > 0) {
      const name = cityHits[0].properties.city;
      const cityObj = state.outlierCities.find((c) => c.city === name);
      if (cityObj) {
        openCityInspector(cityObj);
        if (map.getZoom() < 8.5) flyToOutlierCity(cityObj, 12.2, 50);
        return;
      }
    }

    // Priority 2: Major World City (Non-Outlier)
    const majorHits = map.queryRenderedFeatures(e.point, {
      layers: ['major-cities-dots', 'major-cities-hit'],
    });
    if (majorHits.length > 0) {
      const name = majorHits[0].properties.city;
      const majorMeta = state.worldCityByName.get(name.toLowerCase());
      if (majorMeta) {
        openMajorCityInspector(majorMeta);
        if (map.getZoom() < 8.5) flyToOutlierCity(majorMeta, 12.2, 50);
        return;
      }
    }

    const microHits = map.queryRenderedFeatures(e.point, { layers: ['microstates-dots'] });
    const countryHits = microHits.length
      ? microHits
      : map.queryRenderedFeatures(e.point, { layers: ['countries-fill'] });

    if (countryHits.length > 0) {
      const iso = countryHits[0].properties.iso3;
      const rec = state.countryByIso.get(iso);
      if (rec) openCountryInspector(rec);
    }
  });
}

function showTooltip(point, html) {
  const tooltip = document.getElementById('map-tooltip');
  tooltip.innerHTML = html;
  tooltip.classList.remove('hidden');

  let left = point.x + 16;
  let top = point.y - 12;
  if (left + 270 > window.innerWidth) left = point.x - 280;
  if (top + 130 > window.innerHeight) top = window.innerHeight - 140;
  if (top < 74) top = 74;

  tooltip.style.left = `${left}px`;
  tooltip.style.top = `${top}px`;
}

function setHoverCountry(iso) {
  if (state.hoveredIso === iso || !state.map) return;
  state.hoveredIso = iso;
  state.map.setFilter('country-hover-outline', ['==', ['get', 'iso3'], iso || '']);
  state.map.setFilter('country-hover-fill', ['==', ['get', 'iso3'], iso || '']);
}

function clearHoverCountry() {
  if (!state.hoveredIso || !state.map) return;
  state.hoveredIso = null;
  state.map.setFilter('country-hover-outline', ['==', ['get', 'iso3'], '']);
  state.map.setFilter('country-hover-fill', ['==', ['get', 'iso3'], '']);
}

function setSelectedCountryOutline(iso) {
  state.selectedIso = iso;
  if (state.map) {
    state.map.setFilter('country-selected-outline', ['==', ['get', 'iso3'], iso || '']);
    state.map.setFilter('country-selected-fill', ['==', ['get', 'iso3'], iso || '']);
  }
}

/* ================= FILTER & HEATMAP ================= */
function selectGenre(genreId, forceHeatmap = false) {
  state.showFlippedOnly = false;
  syncDiffButton();
  state.selectedGenre = genreId;
  if (forceHeatmap || ((state.globalStats.rawCount[genreId] || 0) === 0 && state.mapMode === 'dominant')) {
    state.mapMode = 'heatmap';
  }
  updateFilterBanner();
  renderDock();
  applyMapColoring();
  syncUrlHash();
}

function clearGenreFilter() {
  state.selectedGenre = null;
  state.mapMode = 'dominant';
  state.showFlippedOnly = false;
  if (state.liveFinderOpen) closeLiveFinder();
  syncDiffButton();
  updateFilterBanner();
  renderDock();
  applyMapColoring();
  syncUrlHash();
}

function updateFilterBanner() {
  const banner = document.getElementById('filter-banner');
  const txt = document.getElementById('filter-banner-text');
  if (state.liveFinderOpen || (state.showFlippedOnly && state.activeScenario !== 'baseline')) {
    banner.classList.add('hidden');
    return;
  }
  if (!state.selectedGenre) {
    banner.classList.add('hidden');
    return;
  }
  const g = state.genreById.get(state.selectedGenre);
  banner.classList.remove('hidden');
  banner.style.borderColor = g.color;
  txt.innerHTML = `<span style="color:${g.color};">●</span> ${state.mapMode === 'heatmap' ? 'HEATMAP' : 'FILTER'}: ${escapeHtml(g.name.toUpperCase())}`;
}

function applyMapColoring() {
  const map = state.map;
  if (!map || !map.getLayer('countries-fill')) return;

  if (map.getLayer('country-flipped-outline')) {
    map.setLayoutProperty('country-flipped-outline', 'visibility', state.showFlippedOnly ? 'visible' : 'none');
  }

  if (state.liveFinderOpen) {
    const expr = ['match', ['get', 'iso3']];
    for (const [iso, score] of state.liveScoresByIso.entries()) {
      expr.push(iso, score);
    }
    expr.push(0);

    map.setPaintProperty('countries-fill', 'fill-color', [
      'interpolate', ['linear'], expr,
      0, '#141519',
      45, '#1d2229',
      65, '#1b4a4e',
      80, '#168a6a',
      92, '#22d3ee',
    ]);
    map.setPaintProperty('countries-fill', 'fill-opacity', [
      'interpolate', ['linear'], ['zoom'],
      1, 0.94, 6, 0.8, 9, 0.3,
    ]);
    map.setPaintProperty('microstates-dots', 'circle-color', [
      'interpolate', ['linear'], expr,
      0, '#3f3f46',
      65, '#168a6a',
      85, '#22d3ee',
    ]);
    map.setPaintProperty('microstates-dots', 'circle-opacity', 0.95);
    return;
  }

  if (state.showFlippedOnly && state.activeScenario !== 'baseline') {
    map.setPaintProperty('countries-fill', 'fill-color', [
      'case',
      ['==', ['get', 'flipped'], true],
      ['get', 'color'],
      '#17181c',
    ]);
    map.setPaintProperty('countries-fill', 'fill-opacity', [
      'case',
      ['==', ['get', 'flipped'], true],
      0.92,
      0.65,
    ]);
    map.setPaintProperty('microstates-dots', 'circle-color', ['get', 'color']);
    map.setPaintProperty('microstates-dots', 'circle-opacity', [
      'case',
      ['==', ['get', 'flipped'], true],
      1,
      0.14,
    ]);
    return;
  }

  if (!state.selectedGenre) {
    map.setPaintProperty('countries-fill', 'fill-color', ['get', 'mutedColor']);
    map.setPaintProperty('countries-fill', 'fill-opacity', [
      'interpolate', ['linear'], ['zoom'],
      1, 0.92, 5, 0.82, 8, 0.32, 11, 0.1,
    ]);
    map.setPaintProperty('microstates-dots', 'circle-color', ['get', 'color']);
    map.setPaintProperty('microstates-dots', 'circle-opacity', 0.92);
    return;
  }

  const g = state.genreById.get(state.selectedGenre);

  if (state.mapMode === 'heatmap') {
    const prop = `p_${state.selectedGenre}`;
    const maxScale = state.selectedGenre === 'Biopunk' ? 20 : 65;
    map.setPaintProperty('countries-fill', 'fill-color', [
      'interpolate', ['linear'], ['coalesce', ['get', prop], 0],
      0, '#18191d',
      maxScale * 0.25, '#25272e',
      maxScale * 0.6, g.fillColor,
      maxScale, g.color,
    ]);
    map.setPaintProperty('countries-fill', 'fill-opacity', [
      'interpolate', ['linear'], ['zoom'],
      1, 0.94, 6, 0.8, 9, 0.3,
    ]);
    map.setPaintProperty('microstates-dots', 'circle-color', g.color);
    map.setPaintProperty('microstates-dots', 'circle-opacity', [
      'interpolate', ['linear'], ['coalesce', ['get', prop], 0],
      0, 0.15, maxScale, 1,
    ]);
  } else {
    // Spotlight: matching nations bloom to FULL vivid color, rest recede to dark carbon
    map.setPaintProperty('countries-fill', 'fill-color', [
      'case',
      ['==', ['get', 'main_genre'], state.selectedGenre],
      ['get', 'color'],
      '#1a1b1f',
    ]);
    map.setPaintProperty('countries-fill', 'fill-opacity', [
      'case',
      ['==', ['get', 'main_genre'], state.selectedGenre],
      0.92,
      0.6,
    ]);
    map.setPaintProperty('microstates-dots', 'circle-opacity', [
      'case',
      ['==', ['get', 'main_genre'], state.selectedGenre],
      1,
      0.15,
    ]);
  }
}

/* ================= FLOATING TACTICAL CALLOUT CARD ================= */
function openCountryInspector(rec) {
  state.selectedCity = null;
  setSelectedCountryOutline(rec.iso3);
  const centerInfo = state.countryCenterByIso.get(rec.iso3);
  state.targetLngLat = centerInfo ? centerInfo.center : null;

  document.getElementById('tactical-stack').classList.remove('hidden');

  const g = state.genreById.get(rec.main_genre);
  const visual = getVisualFor(rec.main_genre, rec.regional_modifier, rec.iso3);
  const probs = Object.entries(rec.probabilities).sort((a, b) => b[1] - a[1]);
  const emp = state.baselineByIso.get(rec.iso3)?.empirical_snapshot || rec.empirical_snapshot || {};
  const modDesc = state.styles.modifiers?.[rec.regional_modifier];

  document.getElementById('inspector-breadcrumb').innerHTML = `
    <span>${escapeHtml(rec.continent)}</span>
    <span>//</span>
    <span>${escapeHtml(rec.iso3)}</span>
  `;

  const renderTabContent = () => {
    if (state.activeCardTab === 'overview') {
      const flagsHtml = (rec.flags || []).length
        ? `<div class="flag-strip">${rec.flags.map((f) => `<span class="flag-tag">! ${escapeHtml(f)}</span>`).join('')}</div>`
        : '';

      const topProbsHtml = probs
        .filter(([, val]) => val >= 2)
        .slice(0, 5)
        .map(([gName, val]) => {
          const gObj = state.genreById.get(gName);
          return `
            <div class="tele-row">
              <span class="tele-k">${escapeHtml(gObj.shortName)}</span>
              <span class="tele-v">
                <span>${val}%</span>
                ${renderTickMeter(val, gObj.color, 12)}
              </span>
            </div>
          `;
        })
        .join('');

      const outlierBtn = (rec.all_outlier_cities || [])
        .map(
          (o) => `
          <button class="tactical-action-btn" data-city-jump="${escapeHtml(o.city)}" style="border-color:${state.genreById.get(o.main_genre).color}99;">
            <span>${escapeHtml(o.city)} (+${o.delta_pp}PP)</span>
            <span>3D ↗</span>
          </button>`
        )
        .join('');

      const baseRec = state.baselineByIso.get(rec.iso3);
      const flipBanner =
        state.activeScenario !== 'baseline' && baseRec && baseRec.main_genre !== rec.main_genre
          ? `<div class="flip-pill">◈ ${escapeHtml(state.genreById.get(baseRec.main_genre).shortName)} → ${escapeHtml(g.shortName)}</div>`
          : '';

      return `
        ${flipBanner}
        ${flagsHtml}
        <div class="tele-row">
          <span class="tele-k">Pop</span>
          <span class="tele-v">${fmtNum(rec.pop_2060_millions, 1)}M</span>
        </div>
        <div class="tele-row">
          <span class="tele-k">Style</span>
          <span class="tele-v">${escapeHtml(rec.regional_modifier || '—')}</span>
        </div>
        <div style="height:1px;background:var(--line-hair);margin:2px 0;"></div>
        ${topProbsHtml}
        ${outlierBtn}
      `;
    }

    if (state.activeCardTab === 'scenarios') {
      return `
        <div class="scen-compare-grid">
          ${(['baseline', 'option_a', 'option_b'])
            .map((sKey) => {
              const sRec = state.scenarioMaps[sKey].get(rec.iso3);
              const sG = state.genreById.get(sRec.main_genre);
              const isAct = state.activeScenario === sKey;
              return `
                <button class="scen-compare-card ${isAct ? 'active' : ''}" data-switch-scen="${sKey}" style="--c-color:${sG.color};">
                  <span class="scen-compare-k">${escapeHtml(SCENARIO_META[sKey].short)}</span>
                  <span class="scen-compare-g" style="color:${sG.color};">${escapeHtml(sG.shortName)}</span>
                  <span class="scen-compare-p">${sRec.main_pct}%</span>
                </button>
              `;
            })
            .join('')}
        </div>
        ${
          modDesc
            ? `<div class="mod-note"><strong>${escapeHtml(rec.regional_modifier)}</strong>${escapeHtml(modDesc)}</div>`
            : ''
        }
        <button id="fly-country-btn" class="tactical-action-btn">
          <span>CENTER ON ${escapeHtml(rec.iso3)}</span>
          <span>⌖</span>
        </button>
      `;
    }

    // METRICS tab (v4.0 first-principles empirical snapshot + UN 2060 / IMF / ND-GAIN)
    const baseFv = state.baselineByIso.get(rec.iso3)?.factors_v4 || state.baselineByIso.get(rec.iso3)?.factors_v3 || rec.factors_v4 || rec.factors_v2_1 || {};
    const ageDisplay =
      emp.median_age !== undefined && baseFv.median_age_2060 !== undefined
        ? `${fmtNum(emp.median_age, 1)} → ${fmtNum(baseFv.median_age_2060, 1)} yrs`
        : emp.median_age !== undefined
          ? `${fmtNum(emp.median_age, 1)} yrs`
          : '—';
    const kwhTrend =
      emp.kwh_cagr_10y !== undefined
        ? ` <small style="color:${emp.kwh_cagr_10y >= 0.5 ? '#4ade80' : emp.kwh_cagr_10y <= -0.5 ? '#fb7185' : 'var(--text-muted)'};">(${emp.kwh_cagr_10y >= 0 ? '+' : ''}${fmtNum(emp.kwh_cagr_10y, 1)}%/y)</small>`
        : '';
    const debtDisplay =
      emp.debt_gdp !== undefined
        ? `${fmtNum(emp.debt_gdp, 0)}%${emp.fiscal_balance_gdp !== undefined ? ` <small style="color:${emp.fiscal_balance_gdp >= 0 ? '#4ade80' : emp.fiscal_balance_gdp <= -4 ? '#fb7185' : 'var(--text-muted)'};">(${emp.fiscal_balance_gdp >= 0 ? '+' : ''}${fmtNum(emp.fiscal_balance_gdp, 1)}% bal)</small>` : ''}`
        : '—';
    const rdDisplay =
      emp.rd_gdp !== undefined
        ? `${fmtNum(emp.rd_gdp, 2)}% GDP`
        : emp.researchers_pm !== undefined
          ? `${fmtNum(emp.researchers_pm, 0)} /M`
          : '—';
    const ndDisplay =
      emp.nd_gain_vuln !== undefined && emp.nd_gain_ready !== undefined
        ? `V ${fmtNum(emp.nd_gain_vuln, 2)} · R ${fmtNum(emp.nd_gain_ready, 2)}`
        : '—';
    const ordDelta = baseFv.safety_delta_2060;
    const ordDeltaHtml =
      ordDelta !== undefined
        ? `<span style="color:${ordDelta >= 0.2 ? '#4ade80' : ordDelta <= -0.2 ? '#fb7185' : 'var(--text-primary)'};">${ordDelta >= 0 ? '+' : ''}${fmtNum(ordDelta, 2)}</span>`
        : '—';
    return `
      <div class="tele-row"><span class="tele-k">GDP / Capita</span><span class="tele-v">${emp.gdp_ppp ? '$' + fmtNum(emp.gdp_ppp, 0) : '—'}</span></div>
      <div class="tele-row"><span class="tele-k">Power / Cap</span><span class="tele-v">${emp.kwh_per_cap ? fmtNum(emp.kwh_per_cap, 0) + ' kWh' + kwhTrend : '—'}</span></div>
      <div class="tele-row"><span class="tele-k">Debt / Fiscal</span><span class="tele-v">${debtDisplay}</span></div>
      <div class="tele-row"><span class="tele-k">Renewables</span><span class="tele-v">${emp.renew_elec !== undefined ? fmtNum(emp.renew_elec, 1) + '%' : '—'} ${emp.renew_elec !== undefined ? renderTickMeter(emp.renew_elec, '#22c55e', 10) : ''}</span></div>
      <div class="tele-row"><span class="tele-k">Homicide</span><span class="tele-v">${emp.homicide !== undefined ? fmtNum(emp.homicide, 1) + ' /100k' : '—'}</span></div>
      <div class="tele-row"><span class="tele-k">35Y Order Δ</span><span class="tele-v">${ordDeltaHtml}</span></div>
      <div class="tele-row"><span class="tele-k">Gini Index</span><span class="tele-v">${emp.gini !== undefined ? fmtNum(emp.gini, 2) : '—'}</span></div>
      <div class="tele-row"><span class="tele-k">UN Age 23→60</span><span class="tele-v">${ageDisplay}</span></div>
      <div class="tele-row"><span class="tele-k">R&amp;D Intensity</span><span class="tele-v">${rdDisplay}</span></div>
      <div class="tele-row"><span class="tele-k">ND-GAIN 2026</span><span class="tele-v">${ndDisplay}</span></div>
    `;
  };

  const body = document.getElementById('inspector-body');
  body.innerHTML = `
    <div class="card-media-frame" data-open-vibe="${escapeHtml(g.id)}" data-open-mod="${escapeHtml(rec.regional_modifier || '')}">
      <img src="${escapeHtml(visual.src)}" alt="${escapeHtml(visual.label)} 2060 visual" />
      <span class="media-corner-tag">${visual.isRegional ? escapeHtml(rec.regional_modifier) : escapeHtml(g.shortName)}</span>
      <button class="media-details-btn" type="button">Details ↗</button>
    </div>

    <div class="card-id-row">
      <span class="status-badge" style="color:${g.color};">
        <span class="status-dot" style="background:${g.color};color:${g.color};"></span>
        ${escapeHtml(rec.main_genre)}
      </span>
      <span class="card-entity-name">${escapeHtml(rec.country)}</span>
    </div>

    <div class="card-subtabs">
      <button class="card-subtab ${state.activeCardTab === 'overview' ? 'active' : ''}" data-ctab="overview">Overview</button>
      <button class="card-subtab ${state.activeCardTab === 'scenarios' ? 'active' : ''}" data-ctab="scenarios">Scenarios</button>
      <button class="card-subtab ${state.activeCardTab === 'metrics' ? 'active' : ''}" data-ctab="metrics">Metrics</button>
    </div>

    <div id="card-scroll-body" class="card-scroll-body">${renderTabContent()}</div>
  `;

  // Secondary Segmented Confidence Widget
  document.getElementById('confidence-widget').innerHTML = renderLargeTickWidget(
    rec.main_pct,
    g.color,
    `${SCENARIO_META[state.activeScenario].short} // #2 ${state.genreById.get(rec.closest_sub_genre)?.shortName || rec.closest_sub_genre} ${rec.closest_sub_pct}%`
  );

  // Wire card interactions
  body.querySelector('[data-open-vibe]')?.addEventListener('click', (e) => {
    const el = e.currentTarget;
    openGallery(el.dataset.openVibe, el.dataset.openMod || null);
  });

  body.querySelectorAll('[data-ctab]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.activeCardTab = btn.dataset.ctab;
      openCountryInspector(rec);
    });
  });

  body.querySelectorAll('[data-switch-scen]').forEach((btn) => {
    btn.addEventListener('click', () => switchScenario(btn.dataset.switchScen));
  });

  body.querySelectorAll('[data-city-jump]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const cityObj = state.outlierCities.find((c) => c.city === btn.dataset.cityJump);
      if (cityObj) {
        flyToOutlierCity(cityObj, 12.2, 50);
        openCityInspector(cityObj);
      }
    });
  });

  document.getElementById('fly-country-btn')?.addEventListener('click', () => flyToCountry(rec.iso3));

  renderDock();
  syncUrlHash();
  requestAnimationFrame(updateLeaderLine);
}

function openCityInspector(cityObj) {
  state.selectedCity = cityObj.city;
  setSelectedCountryOutline(cityObj.iso3);
  state.targetLngLat = [cityObj.lon, cityObj.lat];

  document.getElementById('tactical-stack').classList.remove('hidden');

  const g = state.genreById.get(cityObj.main_genre);
  const hostG = state.genreById.get(cityObj.country_main_genre);
  const cityVisual = getVisualFor(cityObj.main_genre, cityObj.regional_modifier, cityObj.iso3);
  const probs = Object.entries(cityObj.probabilities).sort((a, b) => b[1] - a[1]);

  document.getElementById('inspector-breadcrumb').innerHTML = `
    <button id="back-to-country-btn" class="breadcrumb-link">← ${escapeHtml(cityObj.country)}</button>
    <span>//</span><span>OUTLIER CITY</span>
  `;

  const body = document.getElementById('inspector-body');
  body.innerHTML = `
    <div class="card-media-frame" data-open-vibe="${escapeHtml(g.id)}" data-open-mod="${escapeHtml(cityObj.regional_modifier || '')}">
      <img src="${escapeHtml(cityVisual.src)}" alt="${escapeHtml(cityVisual.label)} 2060 visual" />
      <span class="media-corner-tag">+${cityObj.delta_pp}PP SHIFT</span>
      <button class="media-details-btn" type="button">Details ↗</button>
    </div>

    <div class="card-id-row">
      <span class="status-badge" style="color:${g.color};">
        <span class="status-dot" style="background:${g.color};color:${g.color};"></span>
        ${escapeHtml(cityObj.main_genre)}
      </span>
      <span class="card-entity-name">${escapeHtml(cityObj.city)}</span>
    </div>
    <div class="card-sub-meta">${escapeHtml(cityObj.metro_name)} · ${fmtNum(cityObj.area_km2)} KM²</div>

    <div class="card-scroll-body">
      <div class="tele-row">
        <span class="tele-k">Host Nation</span>
        <span class="tele-v" style="color:${hostG.color};">${escapeHtml(cityObj.country_main_genre)} (${cityObj.country_main_pct}%)</span>
      </div>
      <div class="tele-row">
        <span class="tele-k">Metro Pop</span>
        <span class="tele-v">${cityObj.pop_2026_m}M → ${cityObj.pop_2060_m}M</span>
      </div>
      <div style="height:1px;background:var(--line-hair);margin:2px 0;"></div>
      ${probs
        .filter(([, val]) => val >= 2)
        .slice(0, 5)
        .map(([gName, val]) => {
          const gObj = state.genreById.get(gName);
          const diff = val - (cityObj.country_probabilities[gName] ?? 0);
          const diffStr = diff > 0 ? `+${diff}` : `${diff}`;
          return `
            <div class="tele-row">
              <span class="tele-k">${escapeHtml(gObj.shortName)}</span>
              <span class="tele-v">
                <span>${val}% <small style="color:${diff >= 15 ? gObj.color : 'var(--text-muted)'};">(${diffStr})</small></span>
                ${renderTickMeter(val, gObj.color, 10)}
              </span>
            </div>
          `;
        })
        .join('')}
      <button id="fly-3d-skyline-btn" class="tactical-action-btn" style="margin-top:4px;">
        <span>3D SKYLINE</span>
        <span>↗</span>
      </button>
    </div>
  `;

  document.getElementById('confidence-widget').innerHTML = renderLargeTickWidget(
    cityObj.main_pct,
    g.color,
    `+${cityObj.delta_pp}PP VS. ${cityObj.iso3} (${cityObj.country_pct_for_city_genre}% → ${cityObj.main_pct}%)`
  );

  body.querySelector('[data-open-vibe]')?.addEventListener('click', (e) => {
    const el = e.currentTarget;
    openGallery(el.dataset.openVibe, el.dataset.openMod || null);
  });

  document.getElementById('back-to-country-btn')?.addEventListener('click', () => {
    const rec = state.countryByIso.get(cityObj.iso3);
    if (rec) {
      openCountryInspector(rec);
      flyToCountry(rec.iso3);
    }
  });

  document.getElementById('fly-3d-skyline-btn')?.addEventListener('click', () => {
    flyToOutlierCity(cityObj, 14.5, 58);
  });

  renderDock();
  syncUrlHash();
  requestAnimationFrame(updateLeaderLine);
}

function openMajorCityInspector(cityMeta) {
  const rec = state.countryByIso.get(cityMeta.iso3);
  if (!rec) return;

  // If this city is actually an outlier in the active scenario, route to full Outlier City card!
  const asOutlier = state.outlierCities.find((o) => o.city === cityMeta.city);
  if (asOutlier) {
    openCityInspector(asOutlier);
    return;
  }

  state.selectedCity = cityMeta.city;
  setSelectedCountryOutline(cityMeta.iso3);
  state.targetLngLat = [cityMeta.lon, cityMeta.lat];

  document.getElementById('tactical-stack').classList.remove('hidden');

  const g = state.genreById.get(rec.main_genre);
  const visual = getVisualFor(rec.main_genre, rec.regional_modifier, rec.iso3);
  const probs = Object.entries(rec.probabilities).sort((a, b) => b[1] - a[1]);

  document.getElementById('inspector-breadcrumb').innerHTML = `
    <button id="back-to-country-btn" class="breadcrumb-link">← ${escapeHtml(rec.country)}</button>
    <span>//</span><span>MAJOR CITY</span>
  `;

  const body = document.getElementById('inspector-body');
  body.innerHTML = `
    <div class="card-media-frame" data-open-vibe="${escapeHtml(g.id)}" data-open-mod="${escapeHtml(rec.regional_modifier || '')}">
      <img src="${escapeHtml(visual.src)}" alt="${escapeHtml(visual.label)} 2060 visual" />
      <span class="media-corner-tag">${visual.isRegional ? escapeHtml(rec.regional_modifier) : escapeHtml(g.shortName)}</span>
      <button class="media-details-btn" type="button">Details ↗</button>
    </div>

    <div class="card-id-row">
      <span class="status-badge" style="color:${g.color};">
        <span class="status-dot" style="background:${g.color};color:${g.color};"></span>
        ${escapeHtml(rec.main_genre)}
      </span>
      <span class="card-entity-name">${escapeHtml(cityMeta.city)}</span>
    </div>
    <div class="card-sub-meta">${escapeHtml(cityMeta.metro_name)} · ${fmtNum(cityMeta.area_km2)} KM²</div>

    <div class="card-scroll-body">
      <div class="flip-pill" style="border-color:rgba(255,255,255,0.2);color:#d4d4d8;">
        ◎ ALIGNED (&lt;15PP)
      </div>
      <div class="tele-row">
        <span class="tele-k">Pop</span>
        <span class="tele-v">${cityMeta.pop_2026_m}M → ${cityMeta.pop_2060_m}M</span>
      </div>
      <div class="tele-row">
        <span class="tele-k">Style</span>
        <span class="tele-v">${escapeHtml(rec.regional_modifier || '—')}</span>
      </div>
      <div style="height:1px;background:var(--line-hair);margin:2px 0;"></div>
      ${probs
        .filter(([, val]) => val >= 2)
        .slice(0, 5)
        .map(([gName, val]) => {
          const gObj = state.genreById.get(gName);
          return `
            <div class="tele-row">
              <span class="tele-k">${escapeHtml(gObj.shortName)}</span>
              <span class="tele-v">
                <span>${val}%</span>
                ${renderTickMeter(val, gObj.color, 11)}
              </span>
            </div>
          `;
        })
        .join('')}
      <button id="fly-3d-skyline-btn" class="tactical-action-btn" style="margin-top:4px;">
        <span>3D SKYLINE</span>
        <span>↗</span>
      </button>
    </div>
  `;

  document.getElementById('confidence-widget').innerHTML = renderLargeTickWidget(
    rec.main_pct,
    g.color,
    `ALIGNED // ${rec.iso3} ${g.shortName} ${rec.main_pct}%`
  );

  body.querySelector('[data-open-vibe]')?.addEventListener('click', (e) => {
    const el = e.currentTarget;
    openGallery(el.dataset.openVibe, el.dataset.openMod || null);
  });

  document.getElementById('back-to-country-btn')?.addEventListener('click', () => {
    openCountryInspector(rec);
    flyToCountry(rec.iso3);
  });

  document.getElementById('fly-3d-skyline-btn')?.addEventListener('click', () => {
    flyToOutlierCity(cityMeta, 14.5, 58);
  });

  renderDock();
  syncUrlHash();
  requestAnimationFrame(updateLeaderLine);
}

function closeInspector() {
  document.getElementById('tactical-stack').classList.add('hidden');
  state.selectedCity = null;
  state.targetLngLat = null;
  setSelectedCountryOutline(null);
  hideLeaderLine();
  renderDock();
  syncUrlHash();
}

/* ================= SHAREABLE DEEP-LINK URL HASH ================= */
function syncUrlHash() {
  const params = new URLSearchParams();
  if (state.activeScenario !== 'baseline') params.set('s', state.activeScenario);
  if (state.showFlippedOnly && state.activeScenario !== 'baseline') params.set('diff', '1');
  if (state.selectedCity) {
    params.set('city', state.selectedCity);
  } else if (state.selectedIso) {
    params.set('c', state.selectedIso);
  }
  if (state.selectedGenre) {
    params.set('g', state.selectedGenre);
    if (state.mapMode === 'heatmap') params.set('m', 'heatmap');
  }
  const qs = params.toString();
  const nextHash = qs ? `#${qs}` : '';
  if (window.location.hash !== nextHash) {
    history.replaceState(null, '', nextHash || window.location.pathname);
  }
}

function restoreFromUrlHash() {
  const raw = window.location.hash.replace(/^#/, '');
  if (!raw) return;
  const params = new URLSearchParams(raw);

  const sc = params.get('s');
  if (sc && state.scenarios[sc] && sc !== state.activeScenario) {
    switchScenario(sc, true);
  }

  if (params.get('diff') === '1' && state.activeScenario !== 'baseline') {
    toggleFlippedDiff(true);
  } else {
    const g = params.get('g');
    if (g && state.genreById.has(g)) {
      state.mapMode = params.get('m') === 'heatmap' ? 'heatmap' : 'dominant';
      selectGenre(g, state.mapMode === 'heatmap');
    }
  }

  const cityParam = params.get('city');
  const isoParam = params.get('c');
  if (cityParam) {
    const cityObj = state.outlierCities.find((o) => o.city.toLowerCase() === cityParam.toLowerCase());
    if (cityObj) {
      openCityInspector(cityObj);
      flyToOutlierCity(cityObj, 12.6, 52);
    } else {
      const majorMeta = state.worldCityByName.get(cityParam.toLowerCase());
      if (majorMeta) {
        openMajorCityInspector(majorMeta);
        flyToOutlierCity(majorMeta, 12.6, 52);
      }
    }
  } else if (isoParam) {
    const rec = state.countryByIso.get(isoParam.toUpperCase());
    if (rec) {
      openCountryInspector(rec);
      flyToCountry(rec.iso3);
    }
  }
}

async function copyShareLink() {
  syncUrlHash();
  const btn = document.getElementById('share-card-btn');
  const url = window.location.href;
  try {
    await navigator.clipboard.writeText(url);
  } catch (_) {
    const ta = document.createElement('textarea');
    ta.value = url;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    ta.remove();
  }
  if (btn) {
    btn.textContent = 'COPIED ✓';
    btn.classList.add('copied');
    setTimeout(() => {
      btn.textContent = 'SHARE ↗';
      btn.classList.remove('copied');
    }, 1600);
  }
}

function flyToCountry(iso3) {
  stopSpin();
  const info = state.countryCenterByIso.get(iso3);
  if (!info || !state.map) return;
  const span = info.span || 10;
  let zoom = 4.2;
  if (span > 45) zoom = 2.6;
  else if (span > 20) zoom = 3.5;
  else if (span < 2) zoom = 7.2;
  else if (span < 6) zoom = 5.4;

  state.map.flyTo({
    center: info.center,
    zoom,
    pitch: 0,
    bearing: 0,
    duration: 1350,
    essential: true,
  });
}

function flyToOutlierCity(cityObj, zoom = 12.2, pitch = 50) {
  stopSpin();
  if (!state.map) return;
  state.map.flyTo({
    center: [cityObj.lon, cityObj.lat],
    zoom,
    pitch,
    bearing: -18,
    duration: 1650,
    essential: true,
  });
}

/* ================= GLOBE SPIN ================= */
function startSpin() {
  if (state.isSpinning || !state.map) return;
  state.isSpinning = true;
  document.getElementById('rail-spin').classList.add('active');
  const step = () => {
    if (!state.isSpinning || !state.map) return;
    if (state.map.getZoom() < 4.5) {
      const c = state.map.getCenter();
      state.map.jumpTo({ center: [c.lng + 0.08, c.lat] });
    }
    state.spinFrame = requestAnimationFrame(step);
  };
  state.spinFrame = requestAnimationFrame(step);
}

function stopSpin() {
  if (!state.isSpinning) return;
  state.isSpinning = false;
  document.getElementById('rail-spin').classList.remove('active');
  if (state.spinFrame) cancelAnimationFrame(state.spinFrame);
  state.spinFrame = null;
}

/* ================= SEARCH ================= */
let searchItems = [];

function rebuildSearchItems() {
  const outlierNames = new Set(state.outlierCities.map((o) => o.city));
  const majorItems = [];
  for (const mc of state.worldCities) {
    if (outlierNames.has(mc.city)) continue;
    const rec = state.countryByIso.get(mc.iso3);
    if (!rec) continue;
    const g = state.genreById.get(rec.main_genre);
    majorItems.push({
      type: 'major_city',
      name: mc.city,
      sub: `${rec.country} · CITY (${mc.pop_2060_m}M)`,
      genre: rec.main_genre,
      badge: `CITY · ${g.shortName.toUpperCase()}`,
      color: g.color,
      ref: mc,
      search: `${mc.city} ${mc.metro_name} ${rec.country}`.toLowerCase(),
    });
  }

  searchItems = [
    ...state.outlierCities.map((o) => ({
      type: 'city',
      name: o.city,
      sub: `${o.country} · OUTLIER +${o.delta_pp}PP`,
      genre: o.main_genre,
      badge: `OUTLIER +${o.delta_pp}PP`,
      color: o.color,
      ref: o,
      search: `${o.city} ${o.metro_name} ${o.country}`.toLowerCase(),
    })),
    ...majorItems,
    ...state.forecast.countries.map((c) => {
      const g = state.genreById.get(c.main_genre);
      return {
        type: 'country',
        name: c.country,
        sub: `${c.continent} · ${c.main_pct}%`,
        genre: c.main_genre,
        badge: g.shortName.toUpperCase(),
        color: g.color,
        ref: c,
        search: `${c.country} ${c.iso3} ${c.continent} ${c.main_genre}`.toLowerCase(),
      };
    }),
  ];
}

function initSearch() {
  rebuildSearchItems();
  const input = document.getElementById('global-search');
  const box = document.getElementById('search-results');

  input.addEventListener('input', () => {
    const q = input.value.trim().toLowerCase();
    if (!q) {
      box.classList.add('hidden');
      return;
    }
    const matches = searchItems
      .filter((it) => it.search.includes(q))
      .sort((a, b) => {
        const aPre = a.name.toLowerCase().startsWith(q) ? 0 : 1;
        const bPre = b.name.toLowerCase().startsWith(q) ? 0 : 1;
        if (aPre !== bPre) return aPre - bPre;
        const rank = { city: 0, major_city: 1, country: 2 };
        return rank[a.type] - rank[b.type];
      })
      .slice(0, 12);
    if (!matches.length) {
      box.innerHTML = `<div style="padding:9px;font-family:var(--font-mono);font-size:0.7rem;color:var(--text-muted);">NO TARGET MATCH</div>`;
      box.classList.remove('hidden');
      return;
    }

    box.innerHTML = '';
    for (const m of matches) {
      const btn = document.createElement('button');
      btn.className = 'search-item';
      btn.innerHTML = `
        <div class="search-item-left">
          <span class="status-dot" style="background:${m.color};color:${m.color};"></span>
          <div>
            <div class="search-item-name">${escapeHtml(m.name)}</div>
            <div class="search-item-sub">${escapeHtml(m.sub)}</div>
          </div>
        </div>
        <span class="search-item-tag" style="color:${m.color};">${escapeHtml(m.badge)}</span>
      `;
      btn.addEventListener('click', () => {
        box.classList.add('hidden');
        input.value = '';
        if (m.type === 'city') {
          flyToOutlierCity(m.ref, 12.2, 50);
          openCityInspector(m.ref);
        } else if (m.type === 'major_city') {
          flyToOutlierCity(m.ref, 12.2, 50);
          openMajorCityInspector(m.ref);
        } else {
          flyToCountry(m.ref.iso3);
          openCountryInspector(m.ref);
        }
      });
      box.appendChild(btn);
    }
    box.classList.remove('hidden');
  });

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.search-wrap')) box.classList.add('hidden');
  });
}

/* ================= WHERE TO LIVE IN 2060 FINDER ================= */
const LIVE_PRESETS = {
  all_weather: {
    vibes: [],
    safety: 2,
    climate: 2,
    green: 1,
    tech: 1,
    economy: 1,
    bio: 0,
    allWeather: true,
  },
  eco_haven: {
    vibes: ['Solarpunk', 'Cyberprep'],
    safety: 1,
    climate: 2,
    green: 2,
    tech: 1,
    economy: 1,
    bio: 0,
    allWeather: true,
  },
  tech_frontier: {
    vibes: ['Post-Cyberpunk', 'Cyberprep', 'Biopunk'],
    safety: 2,
    climate: 1,
    green: 0,
    tech: 2,
    economy: 2,
    bio: 2,
    allWeather: false,
  },
  emerging_value: {
    vibes: ['Solarpunk', 'Post-Cyberpunk', 'Used Future'],
    safety: 1,
    climate: 1,
    green: 1,
    tech: 1,
    economy: 0,
    bio: 0,
    allWeather: true,
  },
};

function scoreCountryForRelocation(rec) {
  const base = state.baselineByIso.get(rec.iso3) || rec;
  const f = rec.factors_scenario || rec.factors_v4 || rec.factors_v3 || rec.factors_v2_1 || base.factors_v4 || base.factors_v2_1 || {};
  const emp = base.empirical_snapshot || {};
  const cr = state.liveCriteria;

  const muni = f.muni_order ?? f.order ?? 5;
  const clim = f.clim ?? 5;
  const green = f.green ?? 4;
  const tech = f.tech ?? 5;
  const gdp = f.gdp ?? 5;
  const bio = f.bio_pull ?? 1;
  const ineq = f.ineq ?? 5;

  let weighted = 0;
  let totalW = 0;

  if (cr.vibes.length > 0) {
    const vibeProb = cr.vibes.reduce((acc, gName) => acc + (rec.probabilities[gName] || 0), 0);
    const vibeScore = Math.min(100, (vibeProb / 48) * 100);
    weighted += vibeScore * 3.0;
    totalW += 3.0;
  }

  const safetyW = cr.safety === 2 ? 3.2 : cr.safety === 1 ? 1.8 : 0.4;
  const safetyScore = Math.max(0, Math.min(100, ((muni - 1.5) / 8.2) * 100));
  weighted += safetyScore * safetyW;
  totalW += safetyW;

  const climW = cr.climate === 2 ? 3.2 : cr.climate === 1 ? 1.8 : 0.4;
  let climScore = Math.max(0, Math.min(100, ((9.2 - clim) / 7.8) * 100));
  if ((rec.flags || []).includes('Existential Climate Risk')) climScore *= 0.15;
  weighted += climScore * climW;
  totalW += climW;

  if (cr.green > 0) {
    const greenW = cr.green === 2 ? 2.6 : 1.3;
    const renewPct = emp.renew_elec !== undefined ? emp.renew_elec : green * 10;
    const greenScore = Math.min(100, 0.55 * renewPct + 0.45 * green * 10);
    weighted += greenScore * greenW;
    totalW += greenW;
  }

  if (cr.tech > 0) {
    const techW = cr.tech === 2 ? 2.6 : 1.3;
    const techScore = Math.max(0, Math.min(100, (tech / 9.5) * 100));
    weighted += techScore * techW;
    totalW += techW;
  }

  if (cr.economy === 2) {
    const econScore = Math.max(0, Math.min(100, (gdp / 9.6) * 100));
    weighted += econScore * 1.8;
    totalW += 1.8;
  } else if (cr.economy === 0) {
    const dist = Math.abs(gdp - 6.0);
    const valScore = Math.max(0, 100 - dist * 24);
    weighted += valScore * 2.2;
    totalW += 2.2;
  } else {
    const balScore = Math.max(0, Math.min(100, 0.65 * (gdp * 10) + 0.35 * ((10 - ineq) * 10)));
    weighted += balScore * 1.0;
    totalW += 1.0;
  }

  if (cr.bio > 0) {
    const bioW = cr.bio === 2 ? 2.6 : 1.2;
    const bioProb = rec.probabilities['Biopunk'] || 0;
    const bioScore = Math.min(100, 0.5 * (bio * 10) + 0.5 * Math.min(100, bioProb * 6.5));
    weighted += bioScore * bioW;
    totalW += bioW;
  }

  let score = totalW > 0 ? weighted / totalW : 50;

  if ((rec.flags || []).includes('Active Conflict Override')) {
    score *= 0.25;
  }

  if (cr.allWeather) {
    const optB = state.scenarioMaps.option_b?.get(rec.iso3);
    const optA = state.scenarioMaps.option_a?.get(rec.iso3);
    if (optB) {
      const badB = (optB.probabilities['Salvagepunk'] || 0) + 0.45 * (optB.probabilities['Classic Cyberpunk'] || 0);
      const resilience = Math.max(0.35, 1 - badB / 85);
      score *= 0.62 + 0.38 * resilience;
    }
    if (optA && (optA.probabilities['Cyberprep'] || 0) + (optA.probabilities['Solarpunk'] || 0) >= 40) {
      score = Math.min(99, score + 3);
    }
  }

  return Math.max(5, Math.min(99, Math.round(score)));
}

function initLiveFinderUI() {
  const chips = document.getElementById('live-vibe-chips');
  chips.innerHTML = '';
  for (const g of state.styles.genres) {
    const btn = document.createElement('button');
    btn.className = 'vibe-pick-btn';
    btn.dataset.vibe = g.id;
    btn.style.setProperty('--v-color', g.color);
    btn.innerHTML = `<span class="status-dot" style="width:6px;height:6px;background:${g.color};color:${g.color};"></span>${escapeHtml(g.shortName)}`;
    btn.addEventListener('click', () => {
      const idx = state.liveCriteria.vibes.indexOf(g.id);
      if (idx >= 0) state.liveCriteria.vibes.splice(idx, 1);
      else state.liveCriteria.vibes.push(g.id);
      clearPresetActive();
      syncLiveFinderControls();
      recomputeLiveFinder();
    });
    chips.appendChild(btn);
  }

  document.querySelectorAll('#live-presets .preset-chip').forEach((btn) => {
    btn.addEventListener('click', () => {
      const p = LIVE_PRESETS[btn.dataset.preset];
      if (!p) return;
      state.liveCriteria = { ...p, vibes: [...p.vibes] };
      document.querySelectorAll('#live-presets .preset-chip').forEach((b) => b.classList.toggle('active', b === btn));
      syncLiveFinderControls();
      recomputeLiveFinder();
    });
  });

  document.querySelectorAll('.tri-group').forEach((grp) => {
    const key = grp.dataset.crit;
    grp.querySelectorAll('.tri-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.liveCriteria[key] = Number(btn.dataset.val);
        clearPresetActive();
        syncLiveFinderControls();
        recomputeLiveFinder();
      });
    });
  });

  document.getElementById('live-all-weather').addEventListener('change', (e) => {
    state.liveCriteria.allWeather = e.target.checked;
    clearPresetActive();
    recomputeLiveFinder();
  });

  document.getElementById('close-live-btn').addEventListener('click', closeLiveFinder);
  syncLiveFinderControls();
}

function clearPresetActive() {
  document.querySelectorAll('#live-presets .preset-chip').forEach((b) => b.classList.remove('active'));
}

function syncLiveFinderControls() {
  const cr = state.liveCriteria;
  document.querySelectorAll('.vibe-pick-btn').forEach((btn) => {
    btn.classList.toggle('active', cr.vibes.includes(btn.dataset.vibe));
  });
  document.querySelectorAll('.tri-group').forEach((grp) => {
    const val = cr[grp.dataset.crit];
    grp.querySelectorAll('.tri-btn').forEach((btn) => {
      btn.classList.toggle('active', Number(btn.dataset.val) === val);
    });
  });
  const chk = document.getElementById('live-all-weather');
  if (chk) chk.checked = Boolean(cr.allWeather);
}

function openLiveFinder() {
  closeAllModals();
  state.liveFinderOpen = true;
  state.selectedGenre = null;
  state.showFlippedOnly = false;
  syncDiffButton();
  document.getElementById('live-finder').classList.remove('hidden');
  document.getElementById('rail-live')?.classList.add('active');
  setNavActive('nav-live');
  recomputeLiveFinder();
}

function closeLiveFinder() {
  state.liveFinderOpen = false;
  document.getElementById('live-finder').classList.add('hidden');
  document.getElementById('rail-live')?.classList.remove('active');
  setNavActive('nav-atlas');
  updateFilterBanner();
  applyMapColoring();
}

function recomputeLiveFinder() {
  const ranked = [];
  state.liveScoresByIso.clear();

  for (const rec of state.forecast.countries) {
    const score = scoreCountryForRelocation(rec);
    state.liveScoresByIso.set(rec.iso3, score);
    ranked.push({ rec, score });
  }

  ranked.sort((a, b) => b.score - a.score || b.rec.main_pct - a.rec.main_pct);

  const list = document.getElementById('live-results-list');
  list.innerHTML = '';

  const top = ranked.slice(0, 12);
  top.forEach(({ rec, score }, idx) => {
    const g = state.genreById.get(rec.main_genre);
    const emp = state.baselineByIso.get(rec.iso3)?.empirical_snapshot || {};
    const hom = emp.homicide !== undefined ? `${fmtNum(emp.homicide, 1)} homic` : '';
    const ren = emp.renew_elec !== undefined ? `${fmtNum(emp.renew_elec, 0)}% clean` : '';
    const gdp = emp.gdp_ppp ? `$${Math.round(emp.gdp_ppp / 1000)}k` : '';
    const proof = [gdp, ren, hom].filter(Boolean).join(' · ');

    const btn = document.createElement('button');
    btn.className = 'live-result-item';
    btn.innerHTML = `
      <div class="live-res-top">
        <span><span class="live-res-rank">${String(idx + 1).padStart(2, '0')}</span><strong style="color:#fff;">${escapeHtml(rec.country)}</strong></span>
        <span class="live-res-score">
          ${renderTickMeter(score, score >= 82 ? '#22d3ee' : '#22c55e', 10)}
          <span>${score}%</span>
        </span>
      </div>
      <div class="live-res-meta">
        <span style="color:${g.color};">● ${escapeHtml(g.shortName)} (${rec.main_pct}%)</span>
        <span>${escapeHtml(proof)}</span>
      </div>
    `;
    btn.addEventListener('click', () => {
      flyToCountry(rec.iso3);
      openCountryInspector(rec);
      if (window.innerWidth <= 768) {
        document.getElementById('live-finder').classList.add('hidden');
      }
    });
    list.appendChild(btn);
  });

  updateFilterBanner();
  applyMapColoring();
}

/* ================= 7 WORLDS VISUAL GALLERY MODAL ================= */
function openGallery(initialGenreId = 'Post-Cyberpunk', initialModifier = null) {
  const modal = document.getElementById('gallery-modal');
  const strip = document.getElementById('gallery-strip');
  const stage = document.getElementById('gallery-stage');
  modal.classList.remove('hidden');
  setNavActive('nav-gallery');

  const getVariantsForGenre = (genreId) => {
    const comboMap = state.styles?.comboImages || {};
    const list = [];
    for (const [k, src] of Object.entries(comboMap)) {
      const [gKey, modName] = k.split('|');
      if (gKey === genreId) list.push({ modifier: modName, src });
    }
    return list;
  };

  const renderActive = (genreId, activeModifier = null) => {
    const g = state.genreById.get(genreId) || state.styles.genres[0];
    const variants = getVariantsForGenre(g.id);
    const matchedVar = activeModifier ? variants.find((v) => v.modifier === activeModifier) : null;
    const tweakKey = matchedVar ? `${g.id}|${matchedVar.modifier}` : null;
    const tweak = tweakKey ? state.styles.tweakLore?.[tweakKey] || null : null;
    const displaySrc = matchedVar ? matchedVar.src : g.image;
    const modDesc = matchedVar ? state.styles.modifiers?.[matchedVar.modifier] : null;
    const displayCaption = matchedVar
      ? `${g.name} × ${matchedVar.modifier}: ${modDesc || g.caption}`
      : (g.caption || g.summary);

    const displaySummary = tweak?.summary || g.summary;
    const displayDay = tweak?.dayIn2060 || g.dayIn2060;
    const displayKeywords = tweak?.keywords?.length ? tweak.keywords : g.keywords;
    const displayCues = tweak?.visualCues?.length ? tweak.visualCues : g.visualCues;
    const displayDrivers = tweak?.drivers2060 || g.drivers2060 || g.vibe.energyAndTech;
    const displayTradeoffs = tweak?.tradeoffs || g.tradeoffs;
    const displayExemplars = tweak?.exemplars2060?.length ? tweak.exemplars2060 : g.exemplars2060;

    const nCountries = state.globalStats?.rawCount?.[g.id] ?? 0;
    const popPct = state.globalStats?.pop?.[g.id] ?? 0;
    const scShort = SCENARIO_META[state.activeScenario].short;
    const matchingTweakNations = matchedVar
      ? state.forecast.countries
          .filter((c) => c.main_genre === g.id && c.regional_modifier === matchedVar.modifier)
          .sort((a, b) => b.main_pct - a.main_pct)
      : [];
    const eyebrowText = matchedVar
      ? `${scShort} // ${matchingTweakNations.length} MATCHING ${matchingTweakNations.length === 1 ? 'NATION' : 'NATIONS'} · REGIONAL TWEAK`
      : `${scShort} // ${nCountries} ${nCountries === 1 ? 'NATION' : 'NATIONS'} · ${popPct.toFixed(1)}% POP`;

    strip.innerHTML = '';
    for (const item of state.styles.genres) {
      const btn = document.createElement('button');
      btn.className = `gallery-pill ${item.id === g.id ? 'active' : ''}`;
      btn.style.setProperty('--g-color', item.color);
      btn.innerHTML = `<span class="status-dot" style="background:${item.color};color:${item.color};"></span>${escapeHtml(item.name)}`;
      btn.addEventListener('click', () => renderActive(item.id, null));
      strip.appendChild(btn);
    }

    const variantHtml = variants.length
      ? `
        <div>
          <div class="section-label">Regional Tweaks (${variants.length})</div>
          <div class="variant-strip">
            <button class="variant-chip ${!matchedVar ? 'active' : ''}" data-var-mod="">Core ${escapeHtml(g.shortName)}</button>
            ${variants
              .map(
                (v) =>
                  `<button class="variant-chip ${matchedVar?.modifier === v.modifier ? 'active' : ''}" data-var-mod="${escapeHtml(v.modifier)}">${escapeHtml(v.modifier)}</button>`
              )
              .join('')}
          </div>
        </div>
      `
      : '';

    stage.innerHTML = `
      <div class="gallery-art-col">
        <div class="gallery-main-frame">
          <img src="${escapeHtml(displaySrc)}" alt="${escapeHtml(g.name)} 2060 architectural visualization" />
        </div>
        ${variantHtml}
        <p class="gallery-caption">${escapeHtml(displayCaption)}</p>
        ${displayDay ? `<div class="day-quote" style="--g-color:${g.color};">${escapeHtml(displayDay)}</div>` : ''}
        <button id="gallery-explore-globe" class="tactical-action-btn" style="border-color:${g.color};">
          <span>${matchedVar && matchingTweakNations.length ? `SHOW ${escapeHtml(matchingTweakNations[0].country.toUpperCase())} ON GLOBE` : 'SHOW ON GLOBE'}</span>
          <span>→</span>
        </button>
      </div>

      <div class="gallery-lore-col">
        <div>
          <span class="eyebrow" style="color:${g.color};">${escapeHtml(eyebrowText)}</span>
          <h3 class="gallery-genre-title" style="color:${g.color};margin-top:3px;">${escapeHtml(g.name)}${matchedVar ? ` <span style="font-size:0.95rem;color:#a1a1aa;font-weight:500;">× ${escapeHtml(matchedVar.modifier)}</span>` : ''}</h3>
          <p class="vibe-field" style="margin-top:6px;">${escapeHtml(displaySummary)}</p>
        </div>

        <div class="chip-row">
          ${displayKeywords.map((k) => `<span class="chip">${escapeHtml(k)}</span>`).join('')}
        </div>

        ${
          displayCues?.length
            ? `<div>
                <div class="section-label">Visual Cues</div>
                <ul class="gallery-cue-list">${displayCues.map((c) => `<li>${escapeHtml(c)}</li>`).join('')}</ul>
              </div>`
            : ''
        }

        <div>
          <div class="section-label">Drivers</div>
          <p class="vibe-field">${escapeHtml(displayDrivers)}</p>
        </div>

        ${
          displayTradeoffs
            ? `<div class="tradeoff-grid">
                <div class="tradeoff-box">
                  <div class="tradeoff-label" style="color:#4ade80;">Upside</div>
                  ${escapeHtml(displayTradeoffs.upside)}
                </div>
                <div class="tradeoff-box">
                  <div class="tradeoff-label" style="color:#fb7185;">Shadow</div>
                  ${escapeHtml(displayTradeoffs.shadow)}
                </div>
              </div>`
            : ''
        }

        <div class="vibe-field"><strong>2060:</strong> ${escapeHtml(displayExemplars.join(', '))}</div>
        ${g.mediaRefs?.length ? `<div class="vibe-field"><strong>Refs:</strong> ${escapeHtml(g.mediaRefs.join(' · '))}</div>` : ''}
      </div>
    `;

    stage.querySelectorAll('[data-var-mod]').forEach((btn) => {
      btn.addEventListener('click', () => renderActive(g.id, btn.dataset.varMod || null));
    });

    document.getElementById('gallery-explore-globe')?.addEventListener('click', () => {
      closeAllModals();
      state.activeDock = 'vibes';
      selectGenre(g.id);
      if (matchedVar && matchingTweakNations.length) {
        const flagship = matchingTweakNations[0];
        flyToCountry(flagship.iso3);
        openCountryInspector(flagship);
      }
    });
  };

  renderActive(initialGenreId, initialModifier);
}

function setNavActive(id) {
  document.querySelectorAll('.hud-nav-btn').forEach((b) => b.classList.toggle('active', b.id === id));
}

function closeAllModals() {
  document.getElementById('gallery-modal').classList.add('hidden');
  document.getElementById('concept-modal').classList.add('hidden');
  setNavActive('nav-atlas');
}

function openDockTab(tabKey) {
  state.activeDock = tabKey;
  if (state.dockCollapsed) toggleDockCollapse(false);
  renderDock();
}

function toggleDockCollapse(forceState = null) {
  state.dockCollapsed = forceState !== null ? forceState : !state.dockCollapsed;
  document.getElementById('bottom-dock').classList.toggle('collapsed', state.dockCollapsed);
  document.getElementById('hud-root').classList.toggle('dock-collapsed', state.dockCollapsed);
  document.getElementById('dock-collapse-btn').textContent = state.dockCollapsed ? '▴ DOCK' : '▾ HIDE';
}

/* ================= WIRE ALL CONTROLS ================= */
function wireControls() {
  // Scenario Strip + Diff vs. Baseline Toggle
  document.querySelectorAll('.scen-btn').forEach((btn) => {
    btn.addEventListener('click', () => switchScenario(btn.dataset.scenario));
  });
  document.getElementById('diff-toggle-btn')?.addEventListener('click', () => toggleFlippedDiff());
  document.getElementById('share-card-btn')?.addEventListener('click', copyShareLink);
  window.addEventListener('hashchange', restoreFromUrlHash);

  // Top Nav (BRIEF | WORLD ATLAS | 7 WORLDS)
  document.getElementById('nav-brief').addEventListener('click', () => {
    document.getElementById('gallery-modal').classList.add('hidden');
    document.getElementById('concept-modal').classList.remove('hidden');
    setNavActive('nav-brief');
  });
  document.getElementById('nav-atlas').addEventListener('click', () => {
    closeAllModals();
    if (state.liveFinderOpen) closeLiveFinder();
  });
  document.getElementById('nav-live').addEventListener('click', () => {
    if (state.liveFinderOpen) closeLiveFinder();
    else openLiveFinder();
  });
  document.getElementById('nav-gallery').addEventListener('click', () => {
    document.getElementById('concept-modal').classList.add('hidden');
    if (state.liveFinderOpen) closeLiveFinder();
    openGallery(state.selectedGenre || 'Post-Cyberpunk');
  });

  // Single brand logo resets orbit
  document.getElementById('brand-reset-btn')?.addEventListener('click', () => {
    stopSpin();
    closeAllModals();
    state.map?.flyTo({ center: [16, 20], zoom: 1.9, pitch: 0, bearing: 0, duration: 1200 });
  });
  document.getElementById('rail-projection')?.addEventListener('click', (e) => {
    if (!state.map) return;
    state.isGlobe = !state.isGlobe;
    state.map.setProjection({ type: state.isGlobe ? 'globe' : 'mercator' });
    e.currentTarget.textContent = state.isGlobe ? '3D' : '2D';
    e.currentTarget.classList.toggle('active', state.isGlobe);
    requestAnimationFrame(updateLeaderLine);
  });
  document.getElementById('rail-spin')?.addEventListener('click', () => {
    if (state.isSpinning) stopSpin();
    else startSpin();
  });

  // Bottom Dock Tabs + Scroll + Collapse
  document.querySelectorAll('.dock-tab').forEach((btn) => {
    btn.addEventListener('click', () => openDockTab(btn.dataset.dock));
  });
  document.getElementById('dock-collapse-btn').addEventListener('click', () => toggleDockCollapse());
  document.getElementById('dock-prev').addEventListener('click', () => {
    document.getElementById('dock-track').scrollBy({ left: -320, behavior: 'smooth' });
  });
  document.getElementById('dock-next').addEventListener('click', () => {
    document.getElementById('dock-track').scrollBy({ left: 320, behavior: 'smooth' });
  });

  // Global Split weight buttons
  document.querySelectorAll('.w-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.w-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      state.globalWeight = btn.dataset.weight;
      renderGlobalSplitBar();
    });
  });

  // Filter reset & card close
  document.getElementById('clear-filter-btn').addEventListener('click', clearGenreFilter);
  document.getElementById('close-inspector-btn').addEventListener('click', closeInspector);

  // Modal closes
  document.getElementById('close-gallery-btn').addEventListener('click', closeAllModals);
  document.getElementById('close-modal-btn').addEventListener('click', closeAllModals);
  document.getElementById('gallery-modal').addEventListener('click', (e) => {
    if (e.target.id === 'gallery-modal') closeAllModals();
  });
  document.getElementById('concept-modal').addEventListener('click', (e) => {
    if (e.target.id === 'concept-modal') closeAllModals();
  });

  // Keyboard shortcuts: '/' focuses search, 'Esc' closes modals/card
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && document.activeElement.tagName !== 'INPUT') {
      e.preventDefault();
      document.getElementById('global-search').focus();
    } else if (e.key === 'Escape') {
      const gOpen = !document.getElementById('gallery-modal').classList.contains('hidden');
      const bOpen = !document.getElementById('concept-modal').classList.contains('hidden');
      if (gOpen || bOpen) closeAllModals();
      else closeInspector();
    }
  });
}

async function boot() {
  try {
    const geo = await loadAllData();
    hydrateHeaderAndBrief();
    renderDock();
    initSearch();
    initLiveFinderUI();
    wireControls();
    initMap(geo);
  } catch (err) {
    console.error('Failed to initialize PunkWorld 2060:', err);
  }
}

boot();
