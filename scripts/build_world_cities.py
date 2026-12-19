#!/usr/bin/env python3
"""Generate data/world-cities.json: 120+ major global cities & capitals across all 6 continents,
validated against data/scenarios/baseline_2060.json ISO-3 codes."""
import json
from pathlib import Path

ROOT = Path("/Users/hoboi/Documents/The Punk World of 2060")
BASE_PATH = ROOT / "data" / "scenarios" / "baseline_2060.json"
OUTLIER_CITIES_PATH = ROOT / "data" / "cities.json"
OUT_PATH = ROOT / "data" / "world-cities.json"

# Format: (city, iso3, lon, lat, metro_name, area_km2, pop_2026_m, pop_2060_m)
MAJOR_CITIES = [
    # --- NORTH AMERICA ---
    ("New York", "USA", -73.9857, 40.7484, "New York Tri-State Metro", 11640, 19.8, 21.4),
    ("San Francisco", "USA", -122.2711, 37.6500, "SF Bay Area & Silicon Valley", 9100, 7.8, 8.9),
    ("Los Angeles", "USA", -118.2437, 34.0522, "Greater Los Angeles", 6350, 13.2, 13.8),
    ("Chicago", "USA", -87.6298, 41.8781, "Chicagoland Metro", 6850, 9.5, 9.7),
    ("Houston", "USA", -95.3698, 29.7604, "Greater Houston", 4930, 7.5, 9.8),
    ("Dallas", "USA", -96.7970, 32.7767, "Dallas–Fort Worth Metroplex", 5280, 8.1, 10.6),
    ("Miami", "USA", -80.1918, 25.7617, "South Florida Metro", 3340, 6.3, 7.4),
    ("Washington, D.C.", "USA", -77.0369, 38.9072, "National Capital Region", 3420, 6.4, 7.5),
    ("Seattle", "USA", -122.3321, 47.6062, "Puget Sound Metro", 2620, 4.1, 5.2),
    ("Austin", "USA", -97.7431, 30.2672, "Greater Austin Tech Corridor", 1950, 2.5, 4.1),
    ("Boston", "USA", -71.0589, 42.3601, "Greater Boston", 4500, 4.9, 5.4),
    ("Toronto", "CAN", -79.3832, 43.6532, "Greater Toronto Area", 2300, 6.9, 9.4),
    ("Montreal", "CAN", -73.5673, 45.5017, "Greater Montreal", 1740, 4.4, 5.4),
    ("Vancouver", "CAN", -123.1207, 49.2827, "Metro Vancouver", 1160, 2.9, 3.9),
    ("Mexico City", "MEX", -99.1332, 19.4326, "Valley of Mexico Megalopolis", 5120, 22.5, 24.0),
    ("Monterrey", "MEX", -100.3161, 25.6866, "Monterrey Industrial Metro", 1580, 5.6, 7.1),
    ("Guadalajara", "MEX", -103.3496, 20.6597, "Guadalajara Metro Area", 1320, 5.5, 6.8),
    ("Havana", "CUB", -82.3666, 23.1136, "Greater Havana", 728, 2.1, 1.8),
    ("San José", "CRI", -84.0907, 9.9281, "Greater Metropolitan Area (GAM)", 940, 2.3, 2.7),
    ("Panama City", "PAN", -79.5199, 8.9824, "Panama Canal Metro Corridor", 890, 2.1, 3.0),
    ("Santo Domingo", "DOM", -69.9312, 18.4861, "Greater Santo Domingo", 1040, 3.6, 4.4),
    ("Kingston", "JAM", -76.7936, 17.9712, "Kingston Metropolitan Area", 480, 1.2, 1.3),
    ("Guatemala City", "GTM", -90.5069, 14.6349, "Guatemala City Metro", 1120, 3.2, 4.8),

    # --- SOUTH AMERICA ---
    ("São Paulo", "BRA", -46.6333, -23.5505, "Greater São Paulo", 5840, 22.8, 23.5),
    ("Rio de Janeiro", "BRA", -43.1729, -22.9068, "Greater Rio de Janeiro", 2950, 13.7, 13.9),
    ("Brasília", "BRA", -47.8825, -15.7942, "Federal District Metro", 1620, 4.9, 5.6),
    ("Buenos Aires", "ARG", -58.3816, -34.6037, "Greater Buenos Aires (AMBA)", 3830, 15.6, 17.0),
    ("Bogotá", "COL", -74.0721, 4.7110, "Bogotá Metropolitan Area", 1780, 11.6, 13.2),
    ("Medellín", "COL", -75.5636, 6.2442, "Aburrá Valley Metropolitan Area", 1152, 4.2, 5.1),
    ("Lima", "PER", -77.0428, -12.0464, "Lima–Callao Metro", 2820, 11.4, 13.8),
    ("Santiago", "CHL", -70.6693, -33.4489, "Greater Santiago", 1540, 7.0, 7.6),
    ("Caracas", "VEN", -66.9036, 10.4806, "Greater Caracas", 890, 3.0, 3.3),
    ("Quito", "ECU", -78.4678, -0.1807, "Quito Metropolitan District", 780, 2.9, 3.7),
    ("Montevideo", "URY", -56.1645, -34.9011, "Greater Montevideo", 620, 1.8, 1.8),
    ("La Paz", "BOL", -68.1193, -16.4897, "La Paz – El Alto Metro", 650, 2.0, 2.7),

    # --- EUROPE ---
    ("London", "GBR", -0.1276, 51.5072, "Greater London", 1740, 9.8, 11.0),
    ("Manchester", "GBR", -2.2426, 53.4808, "Greater Manchester", 1276, 2.9, 3.2),
    ("Paris", "FRA", 2.3522, 48.8566, "Grand Paris Metropolis", 2845, 11.3, 12.1),
    ("Berlin", "DEU", 13.4050, 52.5200, "Berlin–Brandenburg Metro", 1420, 4.6, 4.9),
    ("Munich", "DEU", 11.5820, 48.1351, "Munich Metropolitan Region", 2250, 3.0, 3.3),
    ("Frankfurt", "DEU", 8.6821, 50.1109, "Rhine-Main Financial Metro", 1850, 2.8, 3.1),
    ("Madrid", "ESP", -3.7038, 40.4168, "Greater Madrid", 1365, 6.8, 7.2),
    ("Barcelona", "ESP", 2.1734, 41.3851, "Barcelona Metropolitan Area", 1072, 5.7, 5.9),
    ("Rome", "ITA", 12.4964, 41.9028, "Greater Rome", 1285, 4.3, 4.1),
    ("Milan", "ITA", 9.1900, 45.4642, "Greater Milan Urban Region", 2980, 5.3, 5.2),
    ("Amsterdam", "NLD", 4.9041, 52.3676, "Randstad North / Amsterdam", 1450, 2.5, 2.8),
    ("Brussels", "BEL", 4.3517, 50.8503, "Brussels Capital Metro", 820, 2.1, 2.3),
    ("Zurich", "CHE", 8.5417, 47.3769, "Greater Zurich Area", 1180, 1.6, 1.9),
    ("Geneva", "CHE", 6.1432, 46.2044, "Grand Genève", 640, 0.9, 1.1),
    ("Vienna", "AUT", 16.3738, 48.2082, "Greater Vienna", 980, 2.3, 2.6),
    ("Stockholm", "SWE", 18.0686, 59.3293, "Greater Stockholm", 1120, 2.4, 2.9),
    ("Oslo", "NOR", 10.7522, 59.9139, "Greater Oslo", 780, 1.4, 1.7),
    ("Copenhagen", "DNK", 12.5683, 55.6761, "Øresund / Greater Copenhagen", 940, 1.9, 2.2),
    ("Helsinki", "FIN", 24.9384, 60.1699, "Greater Helsinki", 770, 1.5, 1.7),
    ("Reykjavik", "ISL", -21.9426, 64.1466, "Capital Region of Iceland", 290, 0.25, 0.32),
    ("Dublin", "IRL", -6.2603, 53.3498, "Greater Dublin Area", 920, 1.5, 1.9),
    ("Lisbon", "PRT", -9.1393, 38.7223, "Lisbon Metropolitan Area", 960, 3.0, 3.1),
    ("Athens", "GRC", 23.7275, 37.9838, "Attica / Greater Athens", 890, 3.2, 2.8),
    ("Warsaw", "POL", 21.0122, 52.2297, "Warsaw Metropolitan Area", 1240, 2.7, 2.8),
    ("Prague", "CZE", 14.4378, 50.0755, "Greater Prague", 760, 1.9, 2.1),
    ("Budapest", "HUN", 19.0402, 47.4979, "Greater Budapest", 940, 2.4, 2.2),
    ("Bucharest", "ROU", 26.1025, 44.4268, "Greater Bucharest", 780, 2.2, 2.0),
    ("Belgrade", "SRB", 20.4489, 44.7866, "Greater Belgrade", 680, 1.6, 1.5),
    ("Tallinn", "EST", 24.7536, 59.4370, "Tallinn Digital Metro", 340, 0.6, 0.65),
    ("Moscow", "RUS", 37.6173, 55.7558, "Moscow Metropolitan Area", 5890, 17.5, 16.5),
    ("Saint Petersburg", "RUS", 30.3351, 59.9343, "Greater Saint Petersburg", 1850, 6.2, 5.7),
    ("Kyiv", "UKR", 30.5234, 50.4501, "Kyiv Metropolitan Area", 1950, 3.5, 3.8),
    ("Istanbul", "TUR", 28.9784, 41.0082, "Istanbul Bosphorus Megacity", 3250, 16.2, 18.2),

    # --- ASIA & MIDDLE EAST ---
    ("Tokyo", "JPN", 139.6917, 35.6895, "Greater Tokyo Megalopolis", 8230, 37.0, 31.5),
    ("Osaka", "JPN", 135.5023, 34.6937, "Keihanshin Metro", 3020, 18.9, 15.4),
    ("Seoul", "KOR", 126.9780, 37.5665, "Seoul Capital Area (Sudogwon)", 3650, 26.0, 22.8),
    ("Beijing", "CHN", 116.4074, 39.9042, "Jing-Jin-Ji / Greater Beijing", 4280, 22.0, 21.5),
    ("Shanghai", "CHN", 121.4737, 31.2304, "Yangtze River Delta Core", 5120, 29.8, 29.0),
    ("Shenzhen", "CHN", 114.0579, 22.5431, "Shenzhen–Dongguan Tech Corridor", 3950, 18.2, 21.0),
    ("Guangzhou", "CHN", 113.2644, 23.1291, "Greater Bay Area Core", 4400, 25.0, 26.2),
    ("Chongqing", "CHN", 106.5516, 29.5630, "Chongqing Mountain Metropolis", 2950, 17.6, 18.0),
    ("Chengdu", "CHN", 104.0668, 30.5728, "Greater Chengdu", 2680, 16.5, 17.8),
    ("Hong Kong", "CHN", 114.1694, 22.3193, "Hong Kong SAR Metro", 1110, 7.5, 7.2),
    ("Taipei", "TWN", 121.5654, 25.0330, "Taipei–Keelung–Taoyuan Metro", 1420, 9.1, 8.2),
    ("Pyongyang", "PRK", 125.7625, 39.0392, "Pyongyang Core Municipality", 1150, 3.2, 3.0),
    ("Mumbai", "IND", 72.8777, 19.0760, "Mumbai Metropolitan Region (MMR)", 4355, 22.8, 33.0),
    ("Delhi", "IND", 77.2090, 28.6139, "Delhi National Capital Region", 4820, 34.0, 48.0),
    ("Bengaluru", "IND", 77.5946, 12.9716, "Bengaluru Metropolitan Region", 2340, 14.5, 24.5),
    ("Hyderabad", "IND", 78.4867, 17.3850, "Hyderabad Tech Corridor", 2180, 11.4, 18.5),
    ("Chennai", "IND", 80.2707, 13.0827, "Chennai Metropolitan Area", 1920, 12.3, 17.5),
    ("Kolkata", "IND", 88.3639, 22.5726, "Greater Kolkata", 2150, 15.8, 21.0),
    ("Dhaka", "BGD", 90.4125, 23.8103, "Greater Dhaka Megacity", 1540, 24.5, 39.0),
    ("Karachi", "PAK", 67.0011, 24.8607, "Greater Karachi", 2250, 18.2, 31.5),
    ("Lahore", "PAK", 74.3587, 31.5204, "Greater Lahore", 1770, 14.8, 25.0),
    ("Kathmandu", "NPL", 85.3240, 27.7172, "Kathmandu Valley", 665, 3.1, 4.6),
    ("Singapore", "SGP", 103.8198, 1.3521, "Singapore City-State", 735, 6.0, 6.4),
    ("Jakarta", "IDN", 106.8456, -6.2088, "Jabodetabek Metropolitan Area", 6437, 32.5, 42.0),
    ("Bangkok", "THA", 100.5018, 13.7563, "Bangkok Metropolitan Region (BMR)", 4850, 17.4, 19.2),
    ("Ho Chi Minh City", "VNM", 106.6297, 10.8231, "Greater Ho Chi Minh City", 2450, 10.2, 14.8),
    ("Hanoi", "VNM", 105.8342, 21.0278, "Hanoi Capital Region", 1820, 8.6, 12.2),
    ("Kuala Lumpur", "MYS", 101.6869, 3.1390, "Klang Valley / Greater KL", 2790, 8.9, 11.8),
    ("Manila", "PHL", 120.9842, 14.5995, "Greater Metro Manila", 2950, 24.8, 34.0),
    ("Dubai", "ARE", 55.2708, 25.2048, "Dubai–Sharjah–Ajman Corridor", 2450, 5.8, 9.2),
    ("Abu Dhabi", "ARE", 54.3773, 24.4539, "Greater Abu Dhabi", 1480, 2.2, 3.4),
    ("Riyadh", "SAU", 46.6753, 24.7136, "Greater Riyadh Metropolitan Corridor", 3115, 8.3, 15.8),
    ("Doha", "QAT", 51.5310, 25.2854, "Greater Doha & Lusail", 890, 2.7, 3.6),
    ("Tel Aviv", "ISR", 34.7818, 32.0853, "Gush Dan Tech Metro", 1120, 4.4, 6.2),
    ("Tehran", "IRN", 51.3890, 35.6892, "Greater Tehran", 1950, 14.5, 16.5),
    ("Baku", "AZE", 49.8671, 40.4093, "Baku–Absheron Metro", 1350, 2.9, 3.5),
    ("Astana", "KAZ", 71.4491, 51.1694, "Astana Capital District", 1050, 1.5, 2.8),
    ("Almaty", "KAZ", 76.8512, 43.2220, "Greater Almaty", 980, 2.5, 3.6),
    ("Tashkent", "UZB", 69.2401, 41.2995, "Greater Tashkent", 940, 3.3, 4.9),
    ("Malé", "MDV", 73.5093, 4.1755, "Malé – Hulhumalé Raised Atoll", 28, 0.28, 0.36),

    # --- AFRICA ---
    ("Lagos", "NGA", 3.3792, 6.5244, "Greater Lagos Megacity", 2850, 17.2, 36.5),
    ("Kinshasa", "COD", 15.3136, -4.3276, "Kinshasa Urban Agglomeration", 2150, 17.8, 38.0),
    ("Cairo", "EGY", 31.2357, 30.0444, "Greater Cairo Metropolis", 3120, 22.8, 34.0),
    ("New Administrative Capital", "EGY", 31.7300, 30.0131, "New Administrative Capital & East Cairo Corridor", 1180, 1.2, 8.5),
    ("Johannesburg", "ZAF", 28.0473, -26.2041, "Gauteng City Region", 3580, 11.8, 15.2),
    ("Cape Town", "ZAF", 18.4241, -33.9249, "Cape Town Metro", 1620, 5.1, 6.8),
    ("Nairobi", "KEN", 36.8219, -1.2921, "Nairobi Metropolitan Region", 1750, 5.8, 13.6),
    ("Addis Ababa", "ETH", 38.7578, 8.9806, "Addis Ababa – Sheger Metro", 1650, 6.1, 15.4),
    ("Luanda", "AGO", 13.2343, -8.8383, "Luanda Metropolitan Area", 1820, 9.8, 21.5),
    ("Abidjan", "CIV", -4.0083, 5.3600, "Autonomous District of Abidjan", 1420, 6.2, 13.8),
    ("Accra", "GHA", -0.1870, 5.6037, "Greater Accra Metropolitan Area", 1580, 5.9, 12.4),
    ("Casablanca", "MAR", -7.5898, 33.5731, "Greater Casablanca", 1250, 4.5, 5.9),
    ("Algiers", "DZA", 3.0588, 36.7538, "Greater Algiers", 960, 4.2, 5.8),
    ("Dakar", "SEN", -17.4467, 14.7167, "Dakar–Diamniadio Metro", 740, 4.1, 9.2),
    ("Dar es Salaam", "TZA", 39.2083, -6.7924, "Greater Dar es Salaam", 1590, 8.5, 22.0),
    ("Kigali", "RWA", 30.0619, -1.9441, "Kigali Innovation City", 730, 1.8, 4.5),
    ("Kampala", "UGA", 32.5825, 0.3476, "Greater Kampala Metro", 1120, 4.2, 11.4),
    ("Tunis", "TUN", 10.1815, 36.8065, "Greater Tunis", 720, 2.6, 3.1),

    # --- OCEANIA ---
    ("Sydney", "AUS", 151.2093, -33.8688, "Greater Sydney", 2180, 5.5, 7.1),
    ("Melbourne", "AUS", 144.9631, -37.8136, "Greater Melbourne", 2720, 5.4, 7.2),
    ("Brisbane", "AUS", 153.0251, -27.4698, "South East Queensland", 1850, 2.7, 3.9),
    ("Auckland", "NZL", 174.7633, -36.8485, "Greater Auckland", 1090, 1.8, 2.4),
    ("Suva", "FJI", 178.4419, -18.1416, "Greater Suva", 240, 0.35, 0.42),
]


def main():
    base = json.loads(BASE_PATH.read_text(encoding="utf-8"))
    by_iso = {c["iso3"]: c for c in base["countries"]}

    seen = set()
    out = []
    for city, iso3, lon, lat, metro_name, area_km2, p26, p60 in MAJOR_CITIES:
        assert iso3 in by_iso, f"Invalid ISO3: {iso3} for {city}"
        assert city not in seen, f"Duplicate city: {city}"
        seen.add(city)
        out.append({
            "city": city,
            "iso3": iso3,
            "country": by_iso[iso3]["country"],
            "continent": by_iso[iso3]["continent"],
            "lon": lon,
            "lat": lat,
            "metro_name": metro_name,
            "area_km2": area_km2,
            "pop_2026_m": p26,
            "pop_2060_m": p60,
            "size_method": "Functional Urban Area (GHSL / UN Metro)",
        })

    # Verify all outlier cities from cities.json exist in world-cities.json
    outlier_catalog = json.loads(OUTLIER_CITIES_PATH.read_text(encoding="utf-8"))
    missing = [k for k in outlier_catalog if k not in seen]
    assert not missing, f"Missing outlier catalog cities: {missing}"

    OUT_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Generated {OUT_PATH.name}: {len(out)} major global cities across {len({c['iso3'] for c in out})} nations (all outlier cities verified).")


if __name__ == "__main__":
    main()
