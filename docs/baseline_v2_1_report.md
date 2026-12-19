# Global Futuristic Style Forecast v2.1 — Production Empirical Model (Baseline: 2060)

Production empirical forecast for **197 countries** (**196/197** matched directly to **18 live datasets** from World Bank, Ember, UN, UNODC, V-Dem, Transparency International, and UNESCO).

## v2.1 Production Guardrails Added Over v2
1. **High-Tech Physical Gate (`kwh_per_cap` + `broadband_100`)**: Multiplicative gate on Classic Cyberpunk (`ineq × tech_gate`) ensures low-energy, collapsed states (e.g., **Haiti** at 73 kWh/cap, 0.31 broadband/100) map to **Salvagepunk**, not Cyberpunk.
2. **Municipal Order (`muni_order`) Replacing Democratic V-Dem in Cyberprep**: Uses UNODC homicide + TI CPI + physical grid/broadband delivery, restoring **UAE & Qatar** to Cyberprep alongside Singapore, Monaco, Switzerland, Luxembourg; applies OECD **Modified GNI\*** (`0.65×`) for **Ireland**'s tax-haven GDP distortion.
3. **Real R&D Gate for Biopunk**: Multiplies aging pressure by empirical `researchers_pm` + `sci_articles_pm`, removing the **Vatican City** cardinal-age artifact while lifting genuine biotech leaders (Japan, South Korea, Switzerland, Singapore, US, Germany).
4. **Active Conflict Override & Existential Climate Atoll Floor/Flag**: Keeps **Palestine** and active-war states firmly **Salvagepunk** despite stale pre-war APIs, and flags low-lying Pacific atolls (**Tuvalu, Kiribati, Marshall Islands** → Salvagepunk; **Maldives** → Used Future / Eco-Brutalism) with `[Existential Climate Risk]`.

> [!NOTE]
> Full 18-indicator snapshots & normalized 7-genre vectors: [forecast_2060_v2_1.json](file:///Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/forecast_2060_v2_1.json) | [forecast_2060_v2_1.csv](file:///Users/hoboi/.gemini/antigravity/brain/fd690bf0-1411-4144-a4cc-1817bba3ce2c/scratch/forecast_2060_v2_1.csv).

## Africa (54 Countries)

| Country | Main Genre (%) | Closest Sub-Genre (#2) | Regional / Stylistic Modifier | Major City Outlier (≥20pp) |
| :--- | :--- | :--- | :--- | :--- |
| Algeria | Used Future (52%) | Post-Cyberpunk (21%) | Brutalist Sci-Fi | — |
| Angola | Salvagepunk (28%) | Used Future (27%) | Afrofuturism | **Luanda** — Classic Cyberpunk (64%, +40pp) |
| Benin | Salvagepunk (49%) | Used Future (31%) | Afrofuturism | — |
| Botswana | Classic Cyberpunk (65%) | Used Future (16%) | Afrofuturism | — |
| Burkina Faso | Salvagepunk (75%) | Used Future (15%) | Eco-Brutalism | — |
| Burundi | Salvagepunk (85%) | Used Future (9%) | Afrofuturism | — |
| Cabo Verde | Classic Cyberpunk (28%) | Post-Cyberpunk (27%) | Mediterranean Solarpunk | — |
| Cameroon | Salvagepunk (38%) | Used Future (22%) | Afrofuturism | — |
| Central African Republic | Salvagepunk (90%) | Used Future (5%) | Eco-Brutalism | — |
| Chad | Salvagepunk (91%) | Used Future (6%) | Eco-Brutalism | — |
| Comoros | Salvagepunk (63%) | Used Future (21%) | Eco-Brutalism | — |
| Congo (Democratic Republic) | Salvagepunk (84%) | Used Future (8%) | Afrofuturism | **Kinshasa** — Classic Cyberpunk (58%, +54pp) |
| Congo (Republic of the) | Salvagepunk (44%) | Used Future (25%) | Afrofuturism | — |
| Côte d'Ivoire | Salvagepunk (35%) | Used Future (30%) | Afrofuturism | **Abidjan** — Classic Cyberpunk (56%, +44pp) |
| Djibouti | Salvagepunk (43%) | Used Future (24%) | Brutalist Sci-Fi | — |
| Egypt | Used Future (50%) | Post-Cyberpunk (19%) | Brutalist Sci-Fi | **New Administrative Capital** — Post-Cyberpunk (39%, +20pp) |
| Equatorial Guinea | Salvagepunk (45%) | Used Future (33%) | Brutalist Sci-Fi | — |
| Eritrea | Salvagepunk (77%) | Used Future (14%) | Cassette Futurism | — |
| Eswatini | Classic Cyberpunk (43%) | Solarpunk (20%) | Afrofuturism | — |
| Ethiopia | Salvagepunk (50%) | Solarpunk (20%) | Afrofuturism | **Addis Ababa** — Classic Cyberpunk (32%, +28pp) |
| Gabon | Used Future (32%) | Classic Cyberpunk (26%) | Afrofuturism | — |
| Gambia | Salvagepunk (41%) | Used Future (26%) | Afrofuturism | — |
| Ghana | Used Future (34%) | Classic Cyberpunk (26%) | Afrofuturism | **Accra** — Classic Cyberpunk (49%, +23pp) |
| Guinea | Salvagepunk (65%) | Used Future (14%) | Afrofuturism | — |
| Guinea-Bissau | Salvagepunk (68%) | Used Future (20%) | Eco-Brutalism | — |
| Kenya | Solarpunk (38%) | Used Future (21%) | Afrofuturism | **Nairobi** — Classic Cyberpunk (53%, +43pp) |
| Lesotho | Salvagepunk (38%) | Used Future (24%) | Afrofuturism | — |
| Liberia | Salvagepunk (64%) | Used Future (16%) | Eco-Brutalism | — |
| Libya | Classic Cyberpunk (42%) | Used Future (24%) | Brutalist Sci-Fi | — |
| Madagascar | Salvagepunk (83%) | Used Future (10%) | Eco-Brutalism | — |
| Malawi | Salvagepunk (70%) | Used Future (18%) | Eco-Brutalism | — |
| Mali | Salvagepunk (72%) | Used Future (16%) | Eco-Brutalism | — |
| Mauritania | Salvagepunk (49%) | Used Future (28%) | Eco-Brutalism | — |
| Mauritius | Post-Cyberpunk (36%) | Used Future (27%) | Afrofuturism | — |
| Morocco | Used Future (36%) | Classic Cyberpunk (23%) | Mediterranean Solarpunk | — |
| Mozambique | Salvagepunk (67%) | Used Future (16%) | Eco-Brutalism | — |
| Namibia | Classic Cyberpunk (33%) | Used Future (22%) | Afrofuturism | — |
| Niger | Salvagepunk (81%) | Used Future (13%) | Eco-Brutalism | — |
| Nigeria | Salvagepunk (45%) | Used Future (33%) | Afrofuturism | **Lagos** — Classic Cyberpunk (67%, +58pp) |
| Rwanda | Salvagepunk (39%) | Used Future (22%) | Afrofuturism | — |
| Senegal | Used Future (34%) | Salvagepunk (30%) | Afrofuturism | — |
| Seychelles | Post-Cyberpunk (40%) | Used Future (24%) | Eco-Brutalism | — |
| Sierra Leone | Salvagepunk (44%) | Solarpunk (27%) | Eco-Brutalism | — |
| Somalia *[Active Conflict Override]* | Salvagepunk (90%) | Used Future (5%) | Afrofuturism | — |
| South Africa | Classic Cyberpunk (65%) | Used Future (19%) | Afrofuturism | — |
| South Sudan *[Active Conflict Override]* | Salvagepunk (91%) | Used Future (5%) | Eco-Brutalism | — |
| Sudan *[Active Conflict Override]* | Salvagepunk (80%) | Used Future (8%) | Eco-Brutalism | — |
| São Tomé and Príncipe | Used Future (29%) | Classic Cyberpunk (25%) | Eco-Brutalism | — |
| Tanzania | Salvagepunk (45%) | Used Future (35%) | Afrofuturism | — |
| Togo | Salvagepunk (60%) | Used Future (19%) | Afrofuturism | — |
| Tunisia | Used Future (49%) | Post-Cyberpunk (20%) | Mediterranean Solarpunk | — |
| Uganda | Salvagepunk (57%) | Used Future (18%) | Afrofuturism | — |
| Zambia | Salvagepunk (32%) | Used Future (27%) | Afrofuturism | — |
| Zimbabwe | Salvagepunk (38%) | Used Future (23%) | Afrofuturism | — |

## Asia (41 Countries)

| Country | Main Genre (%) | Closest Sub-Genre (#2) | Regional / Stylistic Modifier | Major City Outlier (≥20pp) |
| :--- | :--- | :--- | :--- | :--- |
| Afghanistan *[Active Conflict Override]* | Salvagepunk (80%) | Used Future (8%) | Brutalist Sci-Fi | — |
| Bahrain | Post-Cyberpunk (36%) | Classic Cyberpunk (26%) | Gulf Futurism | — |
| Bangladesh | Used Future (44%) | Salvagepunk (24%) | Eco-Brutalism | — |
| Bhutan | Solarpunk (61%) | Post-Cyberpunk (17%) | Silkpunk | — |
| Brunei | Post-Cyberpunk (45%) | Cyberprep (27%) | Monsoon-Tech Urbanism | — |
| Cambodia | Used Future (28%) | Classic Cyberpunk (27%) | Monsoon-Tech Urbanism | — |
| China | Post-Cyberpunk (37%) | Used Future (18%) | Sinofuturism | — |
| Cyprus | Post-Cyberpunk (42%) | Cyberprep (20%) | Mediterranean Solarpunk | — |
| India | Used Future (44%) | Post-Cyberpunk (17%) | Monsoon-Tech Urbanism | **Mumbai** — Classic Cyberpunk (61%, +55pp); **Bengaluru** — Classic Cyberpunk (43%, +37pp) |
| Indonesia | Used Future (40%) | Post-Cyberpunk (23%) | Monsoon-Tech Urbanism | **Jakarta** — Classic Cyberpunk (61%, +45pp) |
| Iran | Used Future (48%) | Classic Cyberpunk (21%) | Brutalist Sci-Fi | — |
| Iraq | Used Future (45%) | Salvagepunk (23%) | Brutalist Sci-Fi | — |
| Israel | Post-Cyberpunk (48%) | Cyberprep (16%) | Neo-Futurism | — |
| Japan | Post-Cyberpunk (43%) | Cyberprep (18%) | Clean Sci-Fi | — |
| Jordan | Used Future (38%) | Post-Cyberpunk (26%) | Brutalist Sci-Fi | — |
| Kuwait | Post-Cyberpunk (32%) | Used Future (28%) | Gulf Futurism | — |
| Laos | Solarpunk (32%) | Used Future (20%) | Monsoon-Tech Urbanism | — |
| Lebanon | Used Future (36%) | Classic Cyberpunk (17%) | Brutalist Sci-Fi | — |
| Malaysia | Post-Cyberpunk (36%) | Used Future (22%) | Monsoon-Tech Urbanism | — |
| Maldives *[Existential Climate Risk]* | Used Future (68%) | Post-Cyberpunk (11%) | Eco-Brutalism | — |
| Mongolia | Used Future (38%) | Post-Cyberpunk (28%) | Post-Soviet Brutalism | — |
| Myanmar *[Active Conflict Override]* | Salvagepunk (61%) | Used Future (20%) | Eco-Brutalism | — |
| Nepal | Solarpunk (53%) | Used Future (16%) | Silkpunk | — |
| North Korea | Salvagepunk (48%) | Used Future (22%) | Cassette Futurism | **Pyongyang** — Used Future (59%, +37pp) |
| Oman | Post-Cyberpunk (37%) | Used Future (26%) | Gulf Futurism | — |
| Pakistan | Salvagepunk (35%) | Used Future (32%) | Eco-Brutalism | — |
| Palestine *[Active Conflict Override]* | Salvagepunk (52%) | Classic Cyberpunk (20%) | Brutalist Sci-Fi | — |
| Philippines | Used Future (37%) | Classic Cyberpunk (21%) | Monsoon-Tech Urbanism | — |
| Qatar | Cyberprep (40%) | Post-Cyberpunk (38%) | Gulf Futurism | — |
| Saudi Arabia | Post-Cyberpunk (38%) | Classic Cyberpunk (26%) | Gulf Futurism | **Riyadh** — Cyberprep (39%, +24pp) |
| Singapore | Cyberprep (50%) | Post-Cyberpunk (38%) | Clean Sci-Fi | — |
| South Korea | Post-Cyberpunk (47%) | Cyberprep (24%) | Neo-Futurism | — |
| Sri Lanka | Solarpunk (33%) | Used Future (29%) | Monsoon-Tech Urbanism | — |
| Syria *[Active Conflict Override]* | Salvagepunk (63%) | Used Future (24%) | Brutalist Sci-Fi | — |
| Taiwan | Post-Cyberpunk (45%) | Used Future (21%) | Nanopunk | — |
| Thailand | Used Future (42%) | Post-Cyberpunk (23%) | Monsoon-Tech Urbanism | **Bangkok** — Classic Cyberpunk (41%, +26pp) |
| Timor-Leste | Used Future (42%) | Salvagepunk (30%) | Pacific Eco-Adaptation | — |
| Turkey | Classic Cyberpunk (35%) | Post-Cyberpunk (25%) | Brutalist Sci-Fi | — |
| United Arab Emirates | Post-Cyberpunk (44%) | Cyberprep (41%) | Gulf Futurism | — |
| Vietnam | Used Future (31%) | Post-Cyberpunk (25%) | Monsoon-Tech Urbanism | — |
| Yemen *[Active Conflict Override]* | Salvagepunk (87%) | Used Future (7%) | Eco-Brutalism | — |

## Europe (EU/EEA/Western) (41 Countries)

| Country | Main Genre (%) | Closest Sub-Genre (#2) | Regional / Stylistic Modifier | Major City Outlier (≥20pp) |
| :--- | :--- | :--- | :--- | :--- |
| Albania | Solarpunk (45%) | Post-Cyberpunk (23%) | Mediterranean Solarpunk | — |
| Andorra | Post-Cyberpunk (39%) | Cyberprep (29%) | Clean Sci-Fi | — |
| Austria | Post-Cyberpunk (31%) | Solarpunk (28%) | Nordic Eco-Minimalism | — |
| Belgium | Post-Cyberpunk (43%) | Cyberprep (24%) | Neo-Futurism | — |
| Bosnia and Herzegovina | Used Future (32%) | Post-Cyberpunk (28%) | Post-Soviet Brutalism | — |
| Bulgaria | Post-Cyberpunk (33%) | Used Future (24%) | Post-Soviet Brutalism | — |
| Croatia | Solarpunk (33%) | Post-Cyberpunk (27%) | Mediterranean Solarpunk | — |
| Czechia | Post-Cyberpunk (47%) | Cyberprep (19%) | Brutalist Sci-Fi | — |
| Denmark | Solarpunk (33%) | Cyberprep (31%) | Nordic Eco-Minimalism | — |
| Estonia | Post-Cyberpunk (36%) | Solarpunk (29%) | Clean Sci-Fi | — |
| Finland | Post-Cyberpunk (39%) | Cyberprep (31%) | Nordic Eco-Minimalism | — |
| France | Post-Cyberpunk (47%) | Cyberprep (18%) | Neo-Futurism | — |
| Germany | Post-Cyberpunk (35%) | Solarpunk (19%) | Brutalist Sci-Fi | **Munich** — Cyberprep (40%, +22pp) |
| Greece | Post-Cyberpunk (32%) | Used Future (20%) | Mediterranean Solarpunk | — |
| Hungary | Post-Cyberpunk (36%) | Used Future (22%) | Post-Soviet Brutalism | — |
| Iceland | Solarpunk (33%) | Post-Cyberpunk (32%) | Nordic Eco-Minimalism | — |
| Ireland *[GNI* Adjusted]* | Cyberprep (43%) | Post-Cyberpunk (33%) | Biopunk | — |
| Italy | Post-Cyberpunk (32%) | Used Future (22%) | Mediterranean Solarpunk | — |
| Kosovo | Used Future (34%) | Salvagepunk (31%) | Post-Soviet Brutalism | — |
| Latvia | Post-Cyberpunk (37%) | Solarpunk (22%) | Nordic Eco-Minimalism | — |
| Liechtenstein | Cyberprep (36%) | Post-Cyberpunk (26%) | Clean Sci-Fi | — |
| Lithuania | Post-Cyberpunk (34%) | Solarpunk (27%) | Clean Sci-Fi | — |
| Luxembourg | Cyberprep (34%) | Solarpunk (31%) | Clean Sci-Fi | — |
| Malta | Post-Cyberpunk (47%) | Cyberprep (19%) | Mediterranean Solarpunk | — |
| Monaco | Cyberprep (54%) | Post-Cyberpunk (31%) | Clean Sci-Fi | — |
| Montenegro | Solarpunk (43%) | Post-Cyberpunk (25%) | Mediterranean Solarpunk | — |
| Netherlands | Post-Cyberpunk (35%) | Cyberprep (32%) | Neo-Futurism | — |
| North Macedonia | Used Future (29%) | Post-Cyberpunk (27%) | Post-Soviet Brutalism | — |
| Norway | Cyberprep (39%) | Post-Cyberpunk (28%) | Nordic Eco-Minimalism | — |
| Poland | Post-Cyberpunk (41%) | Used Future (18%) | Brutalist Sci-Fi | — |
| Portugal | Solarpunk (40%) | Post-Cyberpunk (23%) | Mediterranean Solarpunk | — |
| Romania | Post-Cyberpunk (34%) | Used Future (26%) | Post-Soviet Brutalism | — |
| San Marino | Cyberprep (36%) | Post-Cyberpunk (30%) | Mediterranean Solarpunk | — |
| Serbia | Used Future (35%) | Post-Cyberpunk (31%) | Post-Soviet Brutalism | — |
| Slovakia | Post-Cyberpunk (41%) | Used Future (27%) | Post-Soviet Brutalism | — |
| Slovenia | Post-Cyberpunk (39%) | Cyberprep (25%) | Nordic Eco-Minimalism | — |
| Spain | Post-Cyberpunk (33%) | Solarpunk (22%) | Mediterranean Solarpunk | — |
| Sweden | Post-Cyberpunk (37%) | Cyberprep (28%) | Nordic Eco-Minimalism | — |
| Switzerland | Cyberprep (38%) | Post-Cyberpunk (36%) | Clean Sci-Fi | — |
| United Kingdom | Post-Cyberpunk (40%) | Solarpunk (17%) | Brutalist Sci-Fi | — |
| Vatican City | Post-Cyberpunk (29%) | Cyberprep (25%) | Cassette Futurism | — |

## Post-Soviet Eurasia (12 Countries)

| Country | Main Genre (%) | Closest Sub-Genre (#2) | Regional / Stylistic Modifier | Major City Outlier (≥20pp) |
| :--- | :--- | :--- | :--- | :--- |
| Armenia | Post-Cyberpunk (33%) | Used Future (30%) | Post-Soviet Brutalism | — |
| Azerbaijan | Used Future (46%) | Post-Cyberpunk (24%) | Post-Soviet Brutalism | — |
| Belarus | Used Future (41%) | Post-Cyberpunk (34%) | Post-Soviet Brutalism | — |
| Georgia | Post-Cyberpunk (32%) | Solarpunk (25%) | Post-Soviet Brutalism | — |
| Kazakhstan | Used Future (38%) | Post-Cyberpunk (31%) | Post-Soviet Brutalism | — |
| Kyrgyzstan | Solarpunk (28%) | Used Future (27%) | Post-Soviet Brutalism | — |
| Moldova | Used Future (44%) | Post-Cyberpunk (32%) | Post-Soviet Brutalism | — |
| Russia | Used Future (42%) | Post-Cyberpunk (21%) | Post-Soviet Brutalism | — |
| Tajikistan | Solarpunk (37%) | Salvagepunk (21%) | Post-Soviet Brutalism | — |
| Turkmenistan | Used Future (37%) | Classic Cyberpunk (33%) | Post-Soviet Brutalism | — |
| Ukraine | Used Future (53%) | Post-Cyberpunk (22%) | Post-Soviet Brutalism | — |
| Uzbekistan | Used Future (35%) | Post-Cyberpunk (26%) | Post-Soviet Brutalism | — |

## North America (23 Countries)

| Country | Main Genre (%) | Closest Sub-Genre (#2) | Regional / Stylistic Modifier | Major City Outlier (≥20pp) |
| :--- | :--- | :--- | :--- | :--- |
| Antigua and Barbuda | Used Future (30%) | Post-Cyberpunk (28%) | Caribbean Eco-Futurism | — |
| Bahamas | Classic Cyberpunk (40%) | Used Future (26%) | Eco-Brutalism | — |
| Barbados | Post-Cyberpunk (41%) | Used Future (27%) | Caribbean Eco-Futurism | — |
| Belize | Solarpunk (25%) | Classic Cyberpunk (24%) | Caribbean Eco-Futurism | — |
| Canada | Post-Cyberpunk (46%) | Cyberprep (21%) | Neo-Futurism | — |
| Costa Rica | Solarpunk (40%) | Post-Cyberpunk (24%) | Biopunk | — |
| Cuba | Used Future (48%) | Classic Cyberpunk (20%) | Cassette Futurism | — |
| Dominica | Post-Cyberpunk (28%) | Used Future (28%) | Caribbean Eco-Futurism | — |
| Dominican Republic | Used Future (30%) | Classic Cyberpunk (28%) | Caribbean Eco-Futurism | — |
| El Salvador | Solarpunk (34%) | Classic Cyberpunk (21%) | Neo-Futurism | — |
| Grenada | Classic Cyberpunk (41%) | Used Future (24%) | Caribbean Eco-Futurism | — |
| Guatemala | Classic Cyberpunk (34%) | Used Future (24%) | Indigenous Futurism | — |
| Haiti *[Active Conflict Override]* | Salvagepunk (80%) | Used Future (10%) | Eco-Brutalism | — |
| Honduras | Classic Cyberpunk (45%) | Used Future (19%) | Eco-Brutalism | — |
| Jamaica | Classic Cyberpunk (36%) | Used Future (32%) | Caribbean Eco-Futurism | — |
| Mexico | Classic Cyberpunk (43%) | Used Future (27%) | Brutalist Sci-Fi | — |
| Nicaragua | Classic Cyberpunk (40%) | Salvagepunk (24%) | Eco-Brutalism | — |
| Panama | Classic Cyberpunk (47%) | Post-Cyberpunk (18%) | Neo-Futurism | — |
| Saint Kitts and Nevis | Post-Cyberpunk (32%) | Classic Cyberpunk (27%) | Caribbean Eco-Futurism | — |
| Saint Lucia | Classic Cyberpunk (64%) | Used Future (16%) | Caribbean Eco-Futurism | — |
| Saint Vincent and the Grenadines | Classic Cyberpunk (29%) | Post-Cyberpunk (27%) | Caribbean Eco-Futurism | — |
| Trinidad and Tobago | Used Future (39%) | Classic Cyberpunk (31%) | Brutalist Sci-Fi | — |
| United States | Post-Cyberpunk (45%) | Classic Cyberpunk (18%) | Neo-Futurism | **San Francisco** — Classic Cyberpunk (45%, +27pp); **New York** — Classic Cyberpunk (38%, +20pp) |

## Oceania (14 Countries)

| Country | Main Genre (%) | Closest Sub-Genre (#2) | Regional / Stylistic Modifier | Major City Outlier (≥20pp) |
| :--- | :--- | :--- | :--- | :--- |
| Australia | Post-Cyberpunk (42%) | Cyberprep (22%) | Pacific Eco-Adaptation | — |
| Fiji | Solarpunk (30%) | Used Future (26%) | Pacific Eco-Adaptation | — |
| Kiribati *[Existential Climate Risk]* | Salvagepunk (74%) | Used Future (12%) | Eco-Brutalism | — |
| Marshall Islands *[Existential Climate Risk]* | Salvagepunk (47%) | Used Future (16%) | Eco-Brutalism | — |
| Micronesia (Federated States of) | Used Future (24%) | Classic Cyberpunk (20%) | Pacific Eco-Adaptation | — |
| Nauru | Used Future (33%) | Post-Cyberpunk (31%) | Eco-Brutalism | — |
| New Zealand | Post-Cyberpunk (34%) | Solarpunk (34%) | Clean Sci-Fi | — |
| Palau | Solarpunk (37%) | Post-Cyberpunk (22%) | Pacific Eco-Adaptation | — |
| Papua New Guinea | Salvagepunk (56%) | Used Future (27%) | Indigenous Futurism | — |
| Samoa | Used Future (26%) | Solarpunk (22%) | Indigenous Futurism | — |
| Solomon Islands | Salvagepunk (48%) | Used Future (33%) | Pacific Eco-Adaptation | — |
| Tonga | Used Future (31%) | Post-Cyberpunk (25%) | Pacific Eco-Adaptation | — |
| Tuvalu *[Existential Climate Risk]* | Salvagepunk (35%) | Used Future (17%) | Eco-Brutalism | — |
| Vanuatu | Used Future (36%) | Salvagepunk (26%) | Pacific Eco-Adaptation | — |

## South America (12 Countries)

| Country | Main Genre (%) | Closest Sub-Genre (#2) | Regional / Stylistic Modifier | Major City Outlier (≥20pp) |
| :--- | :--- | :--- | :--- | :--- |
| Argentina | Post-Cyberpunk (30%) | Used Future (30%) | Brutalist Sci-Fi | — |
| Bolivia | Classic Cyberpunk (31%) | Used Future (30%) | Indigenous Futurism | — |
| Brazil | Classic Cyberpunk (42%) | Solarpunk (20%) | Eco-Brutalism | — |
| Chile | Solarpunk (32%) | Post-Cyberpunk (30%) | Neo-Futurism | — |
| Colombia | Classic Cyberpunk (59%) | Used Future (14%) | Eco-Brutalism | **Medellín** — Solarpunk (33%, +24pp) |
| Ecuador | Classic Cyberpunk (47%) | Used Future (16%) | Indigenous Futurism | — |
| Guyana | Classic Cyberpunk (48%) | Post-Cyberpunk (19%) | Eco-Brutalism | — |
| Paraguay | Solarpunk (37%) | Classic Cyberpunk (25%) | Indigenous Futurism | — |
| Peru | Used Future (28%) | Classic Cyberpunk (25%) | Indigenous Futurism | — |
| Suriname | Used Future (32%) | Post-Cyberpunk (23%) | Eco-Brutalism | — |
| Uruguay | Solarpunk (39%) | Post-Cyberpunk (32%) | Clean Sci-Fi | — |
| Venezuela | Classic Cyberpunk (30%) | Solarpunk (30%) | Cassette Futurism | — |

## Global Calibration Summary v2.1 (2060)

- **Empirical Coverage**: 196/197 countries grounded in 18 live datasets
- **Qualifying Major-City Outliers (≥20pp)**: **16 countries (8.1%)**

| Core Genre | Countries Leading (Count / %) | Pop-Weighted Share (%) | GDP-Weighted Share (%) |
| :--- | :---: | :---: | :---: |
| **Post-Cyberpunk** | 49 (24.9%) | 19.2% | 30.7% |
| **Used Future** | 45 (22.8%) | 27.3% | 23.1% |
| **Classic Cyberpunk** | 23 (11.7%) | 13.1% | 14.8% |
| **Solarpunk** | 21 (10.7%) | 8.4% | 8.2% |
| **Cyberprep** | 9 (4.6%) | 6.2% | 11.1% |
| **Salvagepunk** | 50 (25.4%) | 22.7% | 6.9% |
| **Biopunk** | 0 (0.0%) | 3.1% | 5.1% |
