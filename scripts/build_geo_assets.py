#!/usr/bin/env python3
"""Build lean world-countries.geojson (197/197 ISO-matched), microstates.geojson, and cities.json."""
import json
import math
from pathlib import Path

ROOT = Path("/Users/hoboi/Documents/The Punk World of 2060")
DATA = ROOT / "data"

RAW_NE = DATA / "ne_50m_countries_raw.geojson"
FORECAST = DATA / "forecast.json"

# Clean ISO normalization from Natural Earth -> forecast.json iso3
ADM0_OVERRIDES = {
    "KOS": "OWID_KOS",
    "PSX": "PSE",
    "SOL": "SOM",  # Somaliland -> Somalia so globe has no uncolored gap
    "CYN": "CYP",  # N. Cyprus -> Cyprus
    "SDS": "SSD",
    "SAH": "MAR",  # Western Sahara -> Morocco (visual continuity)
}

# Comprehensive metro catalog (all 18 v2.1 outlier cities + v1/v2/future candidate cities)
# Area = Functional Urban Area / Metropolitan footprint (km^2, GHSL / UN / Demographia reference)
# shape: (aspect_x, aspect_y, angle_deg, coastal_cut_deg_or_None)
CITY_CATALOG = {
    "Luanda": {
        "iso3": "AGO", "lon": 13.2343, "lat": -8.8383,
        "metro_name": "Luanda Metropolitan Area", "area_km2": 1820,
        "pop_2026_m": 9.8, "pop_2060_m": 21.5,
        "shape": (0.85, 1.30, 18, "west"),
    },
    "Kinshasa": {
        "iso3": "COD", "lon": 15.3136, "lat": -4.3276,
        "metro_name": "Kinshasa Urban Agglomeration", "area_km2": 2150,
        "pop_2026_m": 17.8, "pop_2060_m": 38.0,
        "shape": (1.35, 0.80, -12, "north"),
    },
    "Abidjan": {
        "iso3": "CIV", "lon": -4.0083, "lat": 5.3600,
        "metro_name": "Autonomous District of Abidjan", "area_km2": 1420,
        "pop_2026_m": 6.2, "pop_2060_m": 13.8,
        "shape": (1.30, 0.80, 6, "south"),
    },
    "New Administrative Capital": {
        "iso3": "EGY", "lon": 31.7300, "lat": 30.0131,
        "metro_name": "New Administrative Capital & East Cairo Corridor", "area_km2": 1180,
        "pop_2026_m": 1.2, "pop_2060_m": 8.5,
        "shape": (1.45, 0.72, 10, None),
    },
    "Addis Ababa": {
        "iso3": "ETH", "lon": 38.7578, "lat": 8.9806,
        "metro_name": "Addis Ababa – Sheger Metro", "area_km2": 1650,
        "pop_2026_m": 6.1, "pop_2060_m": 15.4,
        "shape": (1.10, 0.95, 22, None),
    },
    "Accra": {
        "iso3": "GHA", "lon": -0.1870, "lat": 5.6037,
        "metro_name": "Greater Accra Metropolitan Area", "area_km2": 1580,
        "pop_2026_m": 5.9, "pop_2060_m": 12.4,
        "shape": (1.40, 0.75, 24, "south"),
    },
    "Nairobi": {
        "iso3": "KEN", "lon": 36.8219, "lat": -1.2921,
        "metro_name": "Nairobi Metropolitan Region", "area_km2": 1750,
        "pop_2026_m": 5.8, "pop_2060_m": 13.6,
        "shape": (1.15, 0.92, -18, None),
    },
    "Lagos": {
        "iso3": "NGA", "lon": 3.3792, "lat": 6.5244,
        "metro_name": "Greater Lagos Megacity", "area_km2": 2850,
        "pop_2026_m": 17.2, "pop_2060_m": 36.5,
        "shape": (1.45, 0.78, 8, "south"),
    },
    "Mumbai": {
        "iso3": "IND", "lon": 72.8777, "lat": 19.0760,
        "metro_name": "Mumbai Metropolitan Region (MMR)", "area_km2": 4355,
        "pop_2026_m": 22.8, "pop_2060_m": 33.0,
        "shape": (0.72, 1.48, 12, "west"),
    },
    "Bengaluru": {
        "iso3": "IND", "lon": 77.5946, "lat": 12.9716,
        "metro_name": "Bengaluru Metropolitan Region", "area_km2": 2340,
        "pop_2026_m": 14.5, "pop_2060_m": 24.5,
        "shape": (1.08, 0.96, 15, None),
    },
    "Jakarta": {
        "iso3": "IDN", "lon": 106.8456, "lat": -6.2088,
        "metro_name": "Jabodetabek Metropolitan Area", "area_km2": 6437,
        "pop_2026_m": 32.5, "pop_2060_m": 42.0,
        "shape": (1.35, 0.85, -8, "north"),
    },
    "Pyongyang": {
        "iso3": "PRK", "lon": 125.7625, "lat": 39.0392,
        "metro_name": "Pyongyang Core Municipality", "area_km2": 1150,
        "pop_2026_m": 3.2, "pop_2060_m": 3.0,
        "shape": (1.12, 0.92, 30, None),
    },
    "Riyadh": {
        "iso3": "SAU", "lon": 46.6753, "lat": 24.7136,
        "metro_name": "Greater Riyadh Metropolitan Corridor", "area_km2": 3115,
        "pop_2026_m": 8.3, "pop_2060_m": 15.8,
        "shape": (1.15, 0.95, -25, None),
    },
    "Bangkok": {
        "iso3": "THA", "lon": 100.5018, "lat": 13.7563,
        "metro_name": "Bangkok Metropolitan Region (BMR)", "area_km2": 4850,
        "pop_2026_m": 17.4, "pop_2060_m": 19.2,
        "shape": (1.10, 1.05, 10, "south"),
    },
    "Munich": {
        "iso3": "DEU", "lon": 11.5820, "lat": 48.1351,
        "metro_name": "Munich Metropolitan Region", "area_km2": 2250,
        "pop_2026_m": 3.0, "pop_2060_m": 3.3,
        "shape": (1.12, 0.94, 18, None),
    },
    "San Francisco": {
        "iso3": "USA", "lon": -122.2711, "lat": 37.6500,
        "metro_name": "SF Bay Area & Silicon Valley", "area_km2": 9100,
        "pop_2026_m": 7.8, "pop_2060_m": 8.9,
        "shape": (0.78, 1.42, -26, "west"),
    },
    "New York": {
        "iso3": "USA", "lon": -73.9857, "lat": 40.7484,
        "metro_name": "New York Tri-State Metro", "area_km2": 11640,
        "pop_2026_m": 19.8, "pop_2060_m": 21.4,
        "shape": (1.35, 0.88, 34, "southeast"),
    },
    "Medellín": {
        "iso3": "COL", "lon": -75.5636, "lat": 6.2442,
        "metro_name": "Aburrá Valley Metropolitan Area", "area_km2": 1152,
        "pop_2026_m": 4.2, "pop_2060_m": 5.1,
        "shape": (0.68, 1.55, 22, None),
    },
    # Extra candidate cities for seamless future dataset swaps (v1/v2/v2.2)
    "Shenzhen": {
        "iso3": "CHN", "lon": 114.0579, "lat": 22.5431,
        "metro_name": "Shenzhen–Dongguan Tech Corridor", "area_km2": 3950,
        "pop_2026_m": 18.2, "pop_2060_m": 21.0,
        "shape": (1.42, 0.76, -12, "south"),
    },
    "Moscow": {
        "iso3": "RUS", "lon": 37.6173, "lat": 55.7558,
        "metro_name": "Moscow Metropolitan Area", "area_km2": 5890,
        "pop_2026_m": 17.5, "pop_2060_m": 16.5,
        "shape": (1.05, 1.00, 10, None),
    },
    "Kyiv": {
        "iso3": "UKR", "lon": 30.5234, "lat": 50.4501,
        "metro_name": "Kyiv Metropolitan Area", "area_km2": 1950,
        "pop_2026_m": 3.5, "pop_2060_m": 3.8,
        "shape": (1.08, 0.96, -15, None),
    },
    "Baku": {
        "iso3": "AZE", "lon": 49.8671, "lat": 40.4093,
        "metro_name": "Baku–Absheron Metro", "area_km2": 1350,
        "pop_2026_m": 2.9, "pop_2060_m": 3.5,
        "shape": (1.35, 0.80, 12, "east"),
    },
    "Astana": {
        "iso3": "KAZ", "lon": 71.4491, "lat": 51.1694,
        "metro_name": "Astana Capital District", "area_km2": 1050,
        "pop_2026_m": 1.5, "pop_2060_m": 2.8,
        "shape": (1.12, 0.95, 5, None),
    },
    "Milan": {
        "iso3": "ITA", "lon": 9.1900, "lat": 45.4642,
        "metro_name": "Greater Milan Urban Region", "area_km2": 2980,
        "pop_2026_m": 5.3, "pop_2060_m": 5.2,
        "shape": (1.28, 0.85, 8, None),
    },
    "Mexico City": {
        "iso3": "MEX", "lon": -99.1332, "lat": 19.4326,
        "metro_name": "Valley of Mexico Megalopolis", "area_km2": 5120,
        "pop_2026_m": 22.5, "pop_2060_m": 24.0,
        "shape": (0.95, 1.15, -14, None),
    },
    "São Paulo": {
        "iso3": "BRA", "lon": -46.6333, "lat": -23.5505,
        "metro_name": "Greater São Paulo", "area_km2": 5840,
        "pop_2026_m": 22.8, "pop_2060_m": 23.5,
        "shape": (1.22, 0.88, -10, None),
    },
}


def compute_ring_bbox_and_centroid(geom):
    """Find largest polygon ring (for main landmass framing) + overall bbox span."""
    polys = []
    if geom["type"] == "Polygon":
        polys = [geom["coordinates"][0]]
    elif geom["type"] == "MultiPolygon":
        polys = [p[0] for p in geom["coordinates"]]

    best_ring = None
    best_area = -1.0
    all_lons, all_lats = [], []
    for ring in polys:
        if not ring:
            continue
        lons = [pt[0] for pt in ring]
        lats = [pt[1] for pt in ring]
        all_lons.extend(lons)
        all_lats.extend(lats)
        # Shoelace approx area
        area = abs(
            sum(
                ring[i][0] * ring[(i + 1) % len(ring)][1]
                - ring[(i + 1) % len(ring)][0] * ring[i][1]
                for i in range(len(ring))
            )
        ) * 0.5
        if area > best_area:
            best_area = area
            best_ring = ring

    if not best_ring:
        return [0.0, 0.0], 0.0

    # Centroid of largest landmass (avoids ocean midpoint for France/USA/Kiribati)
    lons = [pt[0] for pt in best_ring]
    lats = [pt[1] for pt in best_ring]
    cx = sum(lons) / len(lons)
    cy = sum(lats) / len(lats)
    span = max(max(lons) - min(lons), max(lats) - min(lats))
    return [round(cx, 3), round(cy, 3)], round(span, 3)


def make_organic_metro_polygon(lon, lat, area_km2, shape, seed_str):
    """Build a WGS-84 organic polygon whose geodesic area matches real metro area_km2."""
    ax, ay, angle_deg, coastal = shape
    base_r_km = math.sqrt(area_km2 / math.pi)
    rad = math.radians(angle_deg)
    cos_a, sin_a = math.cos(rad), math.sin(rad)

    # Deterministic harmonic wobble so every city has an authentic urban footprint silhouette
    seed = sum(ord(ch) * (i + 1) for i, ch in enumerate(seed_str))
    p1 = (seed % 360) * math.pi / 180.0
    p2 = ((seed * 7) % 360) * math.pi / 180.0
    p3 = ((seed * 13) % 360) * math.pi / 180.0

    n_pts = 48
    pts_km = []
    for i in range(n_pts):
        theta = (2.0 * math.pi * i) / n_pts
        wobble = (
            1.0
            + 0.13 * math.sin(2 * theta + p1)
            + 0.09 * math.cos(3 * theta + p2)
            + 0.05 * math.sin(5 * theta + p3)
        )
        lx = base_r_km * ax * wobble * math.cos(theta)
        ly = base_r_km * ay * wobble * math.sin(theta)
        # Rotate
        rx = lx * cos_a - ly * sin_a
        ry = lx * sin_a + ly * cos_a

        # Slight coastal flattening so coastal megacities hug land rather than jutting deep into sea
        if coastal == "west" and rx < -0.28 * base_r_km:
            rx = -0.28 * base_r_km + (rx + 0.28 * base_r_km) * 0.25
        elif coastal == "east" and rx > 0.28 * base_r_km:
            rx = 0.28 * base_r_km + (rx - 0.28 * base_r_km) * 0.25
        elif coastal == "south" and ry < -0.28 * base_r_km:
            ry = -0.28 * base_r_km + (ry + 0.28 * base_r_km) * 0.25
        elif coastal == "north" and ry > 0.28 * base_r_km:
            ry = 0.28 * base_r_km + (ry - 0.28 * base_r_km) * 0.25
        elif coastal == "southeast" and (rx - ry) > 0.45 * base_r_km:
            d = (rx - ry) - 0.45 * base_r_km
            rx -= d * 0.35
            ry += d * 0.35

        pts_km.append((rx, ry))

    # Normalize polygon area to exact target area_km2
    curr_area = abs(
        sum(
            pts_km[i][0] * pts_km[(i + 1) % n_pts][1]
            - pts_km[(i + 1) % n_pts][0] * pts_km[i][1]
            for i in range(n_pts)
        )
    ) * 0.5
    scale = math.sqrt(area_km2 / max(curr_area, 1.0))

    km_per_deg_lat = 110.574
    km_per_deg_lon = max(111.320 * math.cos(math.radians(lat)), 10.0)

    ring = []
    for rx, ry in pts_km:
        plon = round(lon + (rx * scale) / km_per_deg_lon, 4)
        plat = round(lat + (ry * scale) / km_per_deg_lat, 4)
        ring.append([plon, plat])
    ring.append(ring[0])
    return ring


def round_coords(coords, decimals=3):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], decimals), round(coords[1], decimals)]
    return [round_coords(c, decimals) for c in coords]


def main():
    fc = json.loads(FORECAST.read_text(encoding="utf-8"))
    fc_by_iso = {c["iso3"]: c for c in fc["countries"]}
    ne = json.loads(RAW_NE.read_text(encoding="utf-8"))

    clean_features = []
    microstate_features = []
    matched_isos = set()
    centroids = {}

    for feat in ne["features"]:
        p = feat["properties"]
        adm0 = p.get("ADM0_A3") or ""
        iso = ADM0_OVERRIDES.get(adm0)
        if not iso:
            eh = p.get("ISO_A3_EH")
            a3 = p.get("ISO_A3")
            if eh and eh != "-99":
                iso = eh
            elif a3 and a3 != "-99":
                iso = a3
            else:
                iso = adm0

        geom = feat["geometry"]
        if not geom:
            continue

        # Round coordinates to 3 decimals (~110m precision) to cut file size ~45%
        lean_geom = {
            "type": geom["type"],
            "coordinates": round_coords(geom["coordinates"], 3),
        }

        centroid, span = compute_ring_bbox_and_centroid(lean_geom)
        # Special France centroid (metropolitan France, not French Guiana)
        if iso == "FRA":
            centroid = [2.35, 46.60]
        elif iso == "USA":
            centroid = [-98.58, 39.83]
        elif iso == "RUS":
            centroid = [94.0, 62.0]
        elif iso == "NOR":
            centroid = [10.0, 61.5]
        elif iso == "NZL":
            centroid = [172.5, -41.5]
        elif iso == "FJI":
            centroid = [178.0, -17.8]
        elif iso == "KIR":
            centroid = [173.0, 1.4]

        in_forecast = iso in fc_by_iso
        if in_forecast:
            matched_isos.add(iso)
            centroids[iso] = {"center": centroid, "span": span}

        clean_features.append({
            "type": "Feature",
            "id": iso,
            "properties": {
                "iso3": iso,
                "name": fc_by_iso[iso]["country"] if in_forecast else p.get("NAME", ""),
                "cx": centroid[0],
                "cy": centroid[1],
                "span": span,
            },
            "geometry": lean_geom,
        })

        # Create easy-to-click microstate marker for tiny states (span < 1.8 deg)
        if in_forecast and span < 1.8 and iso not in {m["properties"]["iso3"] for m in microstate_features}:
            microstate_features.append({
                "type": "Feature",
                "properties": {
                    "iso3": iso,
                    "name": fc_by_iso[iso]["country"],
                    "span": span,
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": centroid,
                },
            })

    world_out = {"type": "FeatureCollection", "features": clean_features}
    (DATA / "world-countries.geojson").write_text(json.dumps(world_out, separators=(",", ":")), encoding="utf-8")

    micro_out = {"type": "FeatureCollection", "features": microstate_features}
    (DATA / "microstates.geojson").write_text(json.dumps(micro_out, separators=(",", ":")), encoding="utf-8")

    # Build cities.json with real metro area metadata + geodesic polygons
    cities_out = {}
    for city_name, info in CITY_CATALOG.items():
        ring = make_organic_metro_polygon(
            info["lon"], info["lat"], info["area_km2"], info["shape"], city_name
        )
        cities_out[city_name] = {
            "city": city_name,
            "iso3": info["iso3"],
            "lon": info["lon"],
            "lat": info["lat"],
            "metro_name": info["metro_name"],
            "area_km2": info["area_km2"],
            "pop_2026_m": info["pop_2026_m"],
            "pop_2060_m": info["pop_2060_m"],
            "size_method": "Functional Urban Area (GHSL / UN Metro)",
            "polygon": ring,
        }
    (DATA / "cities.json").write_text(json.dumps(cities_out, indent=2), encoding="utf-8")

    # Remove raw 3MB file to keep workspace clean
    RAW_NE.unlink(missing_ok=True)

    missing = set(fc_by_iso.keys()) - matched_isos
    print(f"world-countries.geojson: {len(clean_features)} features ({(DATA / 'world-countries.geojson').stat().st_size / 1024:.1f} KB)")
    print(f"Forecast coverage: {len(matched_isos)}/{len(fc_by_iso)} countries matched. Missing: {missing}")
    print(f"microstates.geojson: {len(microstate_features)} microstates")
    print(f"cities.json: {len(cities_out)} metro city footprints")


if __name__ == "__main__":
    main()
