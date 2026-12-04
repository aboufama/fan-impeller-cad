# Real window, box, portable and wall fans: flow number Q / (n D^3)

Research date 2026-12-04. Question: what flow numbers do real fans of the window-fan kind reach, and does any
reach the 1.05 that "870 CFM per twin unit at 1250 RPM" needs for a 210.8 mm impeller?
This file does not repeat `../research_benchmarks/` (16 industrial catalogue fans, 0.54-0.79, and the rating
standards) or `../research_specs/` (the Utilitech listing). Nothing here uses a model of this study's blade.

Flow number FN = Q / (n D^3), Q in m3/s per impeller, n in rev/s, D = blade diameter in m.
This study: n D^3 = 0.19515 m3/s = 413.5 CFM; CFD 0.42, blade theory 0.48; 435 CFM per impeller needs 1.052.

How I saw each number:

- **[PDF]** I downloaded the PDF and read its text; for KDK also the drawing and two tables as images.
- **[HTML]** I downloaded the raw page and parsed the table myself.
- **[FETCH]** opened with the page-fetch tool, which hands back an extract written by a small model. The numbers
  are quoted by that tool; I did not see the raw page. Treat as one step weaker than PDF/HTML.
- **[SNIPPET]** seen only in a search-engine summary. **[PRIOR]** read by the earlier agents, not re-read.
- **[DERIVED]** my arithmetic, all in `compute_windowfans.py` (output `fans.json`, `stats.json`).

112 records, 99 of them (78 distinct products) with diameter, speed and airflow all read from a PDF or raw page.
Only two of those 78 are window fans (Air King 9155 and 9166); the rest are portable fans by the same maker and
wall or window propeller exhaust fans. For 8-9 in twin window fans no primary document with all three numbers
could be opened.

## Headline

1. **The number depends on how the CFM was obtained more than on the fan.** Three kinds of figure exist:
   - *Chamber-tested* (AMCA-certified, free inlet and outlet, 0 in. static pressure): small wall or window
     propeller fans reach **0.52 to 1.00**. The eight ratings of KDK 200 mm fans, the closest in size and speed
     to ours (1228-1410 RPM, 22-33 W), are **0.84 to 0.97**.
   - *Thrust-calculated* (Air King, a maker of window and box fans, states AMCA 230-99): **0.38 to 0.88**, and
     0.27 to 0.62 once the known factor-of-root-two error of that 1999 formula is removed.
   - *Method not stated* (twin window fan listings): anything from **0.11 to 1.67**.
2. **No chamber-tested fan reaches 1.05.** The best are 1.00 (CaptiveAire 18 in, 3/4 HP, belt drive) and 0.97
   (KDK 20AUHT, 200 mm, 1234 RPM, 23.5 W). Three listings exceed 1.05 on paper, all with no method stated; two
   of them would put 42 % and 79 % of the motor's electrical input into the jet, which no small fan does.
3. **The earlier benchmark range (0.54-0.79) was too narrow at the top.** A certified 200 mm fan at 1234 RPM
   moves 338 CFM; scaled to our size and speed that is 401 CFM per impeller, 8 % short of 435. So 870 CFM for
   the pair is high but not absurd for a steep-bladed design; it is 2.2-2.5 times what this study computes.
4. **This study's 0.42-0.48 is inside the range of real consumer fans** (Air King 9 in pivot fan 0.46 as
   rated, 0.33 corrected; Air King 20 in window fan 0.48 as rated, 0.34 corrected, 0.23 in an independent box
   test) **and about half of what the best 200 mm wall fans do.** Outside data therefore neither confirms nor
   refutes the simulation: the flow number follows blade pitch, and the pitch of the real impellers is unknown.
5. **Published speed of 9 in twin window fans is not settled**: 1250, 1350, 2000 and 2884 RPM appear for
   different products, and the 1250 for the WDF9 family comes from a sentence shared with an older Midea fan.

## A. How window-fan CFM figures are obtained (new evidence)

- **Air King, a maker of window and box fans whose box fan is also sold on lasko.com, rates by AMCA 230-99.** Its catalogue prints under every performance
  table, including the window fans 9166 and 9155 and the box fan 9723: "Tested in accordance with AMCA standard
  230-99." **[PDF]** https://www.airkinglimited.com/wp-content/uploads/2020/09/IndustrialCatalog1.pdf
  The window-fan product page says "All fans are tested in accordance with AMCA standard 230-99." **[FETCH]**
  https://airkinglimited.com/?p=990 . The 9723 page on lasko.com gives 2,163 CFM and no method **[FETCH]**.
  AMCA 230-99 calculates airflow from thrust as Q = sqrt(2 A F / rho); the "2" was removed in 2012 (see
  `../research_benchmarks/notes.md`, where the standard's history was read). So these CFM figures are 41 % above
  what today's formula gives for the same thrust, and neither is a measured through-flow.
- **Check that this reading is right [DERIVED].** The least kinetic power a jet of flow Q can carry is
  0.5 rho Q^3 / A^2 (uniform over the tip disc). As a share of the motor's electrical input this is 3-12 % for
  the 38 chamber-tested KDK ratings (median 7 %) and 2-7 % for S&P and Havells. For the 20 Air King high-speed
  ratings it is 11-67 % (median 30 %), which small fan motors cannot do. Dividing the Air King flows by 1.414
  divides the share by 2.83: median 10.5 %, in line with the chamber-tested fans.
- **One independent test of a fan with a known rating.** TechGearLab measured the Air King 9166F at
  1728.6 CFM on high in a home-made box with one anemometer. Air King rates it at 3560 CFM. Measured / rated =
  0.49. **[FETCH]** https://www.techgearlab.com/topics/home/best-window-fan . Method as quoted: "constructing a
  CFM test box", "Fans were set to their highest speed, and we sealed gaps around the fan", "An anemometer
  positioned about 23 inches from the bottom of the box recorded airflow in ft/min." Box size and area are not
  given, and the same page lists the identical 754.5 CFM for two different twin fans, so this is a coarse test.
- **Same fan, two published figures.** Vornado 683 (8.98 in blade): vornado.com now lists "Air Volume (CFM)
  899/732/484" **[FETCH]**; a distributor lists 241/304/389 CFM at 1000/1570 RPM **[SNIPPET]**. A factor of 2.3
  with no change of fan. Vornado states no method.
- **Spread among 9 in twin window fans, method never stated**: 81 (Black+Decker), 272 (Comfort Zone CZ319WT2,
  EZ-Chill), 283 (Perfect Aire 2PAFW9), 300 (Shop-Air), 355 and 431 (Comfort Zone), 450 (shinic), 706
  (Genesis), 870 (WDF9 family), 900 and 1435 (VisionAir 2- and 3-speed), 1200 (Best Comfort), 1216 (Princess
  Auto), 1762 (HomePointe FW23-8HS). All **[SNIPPET]** except Shop-Air and FW23-8HS **[FETCH]** and the WDF9
  **[PRIOR]**. A factor of 20 for the same product type on 40-70 W cannot be a difference between fans.
- I found no document from Lasko, Holmes, Bionaire, Genesis, Comfort Zone, Midea or Bailijian that names the
  method behind a twin window fan's CFM.

## B. Window and box fans

| Fan | D | RPM | CFM published | Method | FN | corrected for 1999 formula | read |
|---|---|---|---|---|---|---|---|
| Air King 9155, 16 in window fan, reversible, 90 W | 16 in nominal | 1370 | 2470 (catalogue: 2210) | AMCA 230-99 thrust | 0.76 (0.68) | 0.54 (0.48) | PDF |
| same, low speed | | 855 | 1360 | | 0.67 | 0.47 | PDF |
| Air King 9166, 20 in whole-house window fan, reversible, 170 W | 20 in nominal | 1600 | 3560 | AMCA 230-99 thrust | 0.48 | 0.34 | PDF |
| same, low speed | | 1100 | 2510 | | 0.49 | 0.35 | PDF |
| Air King 9166F, measured by TechGearLab | 20 in | 1600 (maker) | 1728.6 | box + anemometer | 0.23 | | FETCH |
| Air King 9723, 20 in box fan, 105 W | 20 in nominal | 1220 | 2163 | AMCA 230-99 thrust | 0.38 | 0.27 | CFM: PDF; RPM: FETCH |
| Shop-Vac Shop-Air 9 in twin, high | 9 in nominal | 2000 | 300 | not stated | 0.18 if unit, 0.36 if per fan | | FETCH |
| same, low | | 1300 | 250 | | 0.23 / 0.46 | | FETCH |
| HomePointe FW23-8HS 9 in twin (Midea), 65 W | 9 in | 1250 | 1762 | not stated | 1.67 (unit) | | FETCH |
| Utilitech WDF9-1 / HomePointe WDF9-1D, 65 W | 8.3 in | 1250 (sibling) | 870 | not stated | 1.05 (unit) | | PRIOR |
| Princess Auto BP6-9 twin, 6 blades | 8.5 in | 1350 | 1216 | not stated | 1.27 (unit) | | SNIPPET |
| EZ-Chill 9 in twin | 9 in | 2884 | 272 | not stated | 0.11 (unit) | | SNIPPET |
| Amazon Basics WDF9-1S, measured by TechGearLab | 8.3 in (sibling) | not published | 754.5 | box + anemometer | 0.91 only IF 1250 RPM | | FETCH |

Sources: Air King spec sheets `.../2020/09/9155Spec1.pdf` (updated 3-23) and `.../9166Spec1.pdf` (updated 1-24),
catalogue as above, box-fan page https://www.airkinglimited.com/?p=961 ; Shop-Air
https://www.shopvac.com/collections/air-movers/products/shop-air-9-twin-window-fan ("high (300 CFM, 2000 RPM)
and low (250 CFM, 1300 RPM)", not said whether per fan); FW23-8HS
https://dkhardware.com/homepointe-fw23-8hs-digital-reversible-twin-window-fan-3-speed-9-in-product-6531841.html
("Air Volume (CFM) 1762", "RPM For High Speed 1250", "Fan diameter (in.) 9", "by MIDEA INTERNATIONAL TRADING CO
LTD"); Princess Auto https://www.princessauto.com/en/product/PA0008912396 (HTTP 404 to me); EZ-Chill
https://www.desertcart.ni/products/739918889-ez-chill-9-inch-twin-window-fan-with-manual-reversible (HTTP 403).

Notes:
- Air King's medium and low rows follow the fan laws only roughly (9155: 0.76 / 0.63 / 0.67; 9166: 0.48 /
  0.47 / 0.49). The two Shop-Air points do not follow them at all (flow falls 17 % for a 35 % drop in speed).
- "Blade size" is nominal. A real blade 5 % smaller than nominal raises the flow number by 16 %.
- FW23-8HS: 881 CFM per impeller through a 9 in disc carries at least 25.6 W, 79 % of the 32.5 W each motor
  draws. That figure is not a through-flow. The WDF9's 435 CFM carries at least 4.3 W, 13 % of 32.5 W, a little
  above the best chamber-tested 200 mm fan here (12 %). **[DERIVED]**

### Published speed of 8-9 in twin window fans

| Product | RPM on high | Source | read |
|---|---|---|---|
| HomePointe WDF9-1D / WDF9-1S (Bailijian), siblings of the Utilitech | 1250 | store listings, see `../research_specs/notes.md` | PRIOR |
| HomePointe FW23-8HS (Midea), same sentence as above | 1250 | DK Hardware | FETCH |
| Princess Auto BP6-9, 8.5 in, 6 blades | 1350 | search summary | SNIPPET |
| Shop-Vac Shop-Air 9 in | 2000 high, 1300 low | shopvac.com | FETCH |
| EZ-Chill 9 in | 2884 | search summary | SNIPPET |
| WDF9-1S on two aggregators | 1514, 1725 | `../research_specs` | PRIOR, contradictory |

No RPM was found for any Lasko, Holmes, Bionaire, Genesis, Comfort Zone, Vornado Transom or Amazon Basics twin
fan. For comparison, single 9 in portable fans by Air King run at 2100 and 2235 RPM on high **[PDF]**.

## C. Portable fans (pivot, table, pedestal, floor)

Air King, all "AMCA 230-99", all **[PDF]** (spec sheets `9525Spec1`, `9530Spec1`, `9212Spec1`, `9102Spec1`,
`9012Spec1`, `9106Spec1`, `9126Spec1`, `9119Spec1`, `9018Spec1`, `9500Spec1`, and the catalogue tables):

| Fan | D nominal | RPM high | CFM high | W | FN as rated | corrected |
|---|---|---|---|---|---|---|
| 9525 pivot fan, PP blade | 9 in | 2235 | 435 | 28 | 0.46 | 0.33 |
| 9530 high-performance pivot fan | 9 in | 2100 | 700 | 58 | 0.79 | 0.56 |
| 9212 / 9312 floor fan, steel blade | 12 in | 1545 | 1360 | 85 | 0.88 | 0.62 |
| 9102 table fan | 12 in | 1450 | 930 | 39 | 0.64 | 0.45 |
| 9012 wall fan | 12 in | 1470 | 940 | 51 | 0.64 | 0.45 |
| 9214 / 9314 | 14 in | 1498 | 1650 | 63 | 0.69 | 0.49 |
| 9106 table / 9126 pedestal | 16 in | 1545 / 1450 | 1710 / 1580 | 77 / 70 | 0.47 / 0.46 | 0.33 |
| 9119 pedestal / 9018 wall | 18 in | 1100 | 1950 / 1955 | 95 / 85 | 0.53 | 0.37 |
| 9218 family, 1/6 HP | 18 in | 1500 | 3190 | 180 | 0.63 | 0.45 |
| 9220 family, 1/6 HP | 20 in | 1500 | 3670 | 184 | 0.53 | 0.37 |
| 9500 deluxe pivot, PP blade | 20 in | 1137 | 2470 | 129 | 0.47 | 0.33 |
| 24 in industrial, 1/4 and 1/3 HP | 24 in | 1060 / 1054 | 5130 / 5770 | 252 / 332 | 0.61 / 0.68 | 0.43 / 0.48 |
| 30 in industrial, 1/4 and 1/3 HP | 30 in | 1040 / 1075 | 7400 / 8780 | 255 / 308 | 0.46 / 0.52 | 0.32 / 0.37 |

17 high-speed ratings: 0.46-0.88, median 0.53; corrected 0.32-0.62, median 0.37. One low-speed row breaks the
pattern: 9212 at 900 RPM is listed at 1010 CFM, which is 1.12 (0.79 corrected) against 0.88 on high, so one of
its two numbers is wrong. The catalogue also prints 1500 RPM for the 24 in 9224 against 1060 in the industrial
table for the same 5130 CFM; I used 1060. Note the coincidence: the 9525 is a 9 in fan rated 435 CFM, the same
figure as one WDF9 impeller, but at 2235 RPM.

Vornado (no method stated): 533, 7.17 in blade, 283 cfm at 2200 rpm, 62 W, FN 0.60 **[FETCH]**
https://www.dkhardware.com/vornado-cr1-0116-25-533l-compact-air-circulator-120-v-717-in-dia-blade-3-speed-2200-rpm-speed-283-cfm-air-product-6549871.html
(another listing: 293 at 2225 and 156 at 1150, FN 0.62 and 0.64 **[SNIPPET]**). 683, 8.98 in blade: 389 CFM at
1570 RPM, FN 0.59 **[SNIPPET]**; with the maker's current 899 CFM, 1.37 **[FETCH + SNIPPET]**.

## D. Wall and window propeller exhaust fans

### D1. KDK wall-mount ventilating fans, AMCA-certified [PDF]

Catalogue K-AMCA008A1, February 2023 (Panasonic Ecology Systems):
https://www.kdk-mea.com/wp-content/uploads/2025/04/Wall-Mount-Type.pdf
"...licensed to bear the AMCA Seal. The ratings shown are based on tests and procedures performed in accordance
with AMCA Publication 211 and AMCA Publication 311"; "Performance certified is for installation type A: Free
inlet, Free outlet. Performance ratings include the effects of a backdraft damper [or shutter, or inlet grill
and damper]. The speed (RPM) and Watts rating shown are at the static pressure of 0 inch of H2O."
Diameter: catalogue dimension A, drawn as a diameter across the blade tips (I looked at the drawings; crops in
`downloads/kdk_panasonic/`). Single-speed condenser (capacitor) motors, five broad plastic or metal blades.

| Model | A mm | Hz | RPM | CFM at 0 in. | W | FN | scaled to ours, CFM per impeller |
|---|---|---|---|---|---|---|---|
| 20ASB (metal, damper) | 200 | 50 / 60 | 1252 / 1358 | 296 / 330 | 22.4 / 25.5 | 0.84 / 0.86 | 346 / 356 |
| 20AUH (shutter) | 200 | 60 | 1410 | 355 | 32.4 | 0.89 | 369 |
| **20AUHT (shutter)** | 200 | 50 / 60 | **1234** / 1343 | **338** / 356 | 23.5 / 24.5 | **0.97** / 0.94 | **401** / 388 |
| 20ALH (inlet grille + damper) | 200 | 60 | 1385 | 328 | 32.8 | 0.84 | 347 |
| 20ALHT (inlet grille + damper) | 200 | 50 / 60 | 1228 / 1277 | 300 / 327 | 23.5 / 24.2 | 0.87 / 0.91 | 358 / 375 |
| 15AAQ1 | 150 | 50 / 60 | 1453 / 1533 | 154 / 157 | 20.1 / 20.6 | 0.89 / 0.86 | 368 / 355 |
| 25ASB, 25AUH, 25AUHT, 25ALH, 25ALHT (8 ratings) | 250 | | 1097-1277 | 420-527 | 34-40 | 0.69-0.84 | 287-347 |
| 30ASB, 30AUH 11, 30AUHT, 30ALF 11, 30ALFT (8 ratings) | 300 | | 746-1175 | 447-706 | 37-44 | 0.61-0.70 | 254-291 |
| 20/25/30 AUA and ALA, "silent stream" wheel (12 ratings) | 223 / 273 / 317 | | 867-1430 | 301-696 | 23-35 | 0.52-0.66 | 216-275 |

The 20AUHT table was checked on the page image: 240 V, 50 Hz, CFM 338 / 294 / 253 / 171 at 0 / 0.02 / 0.04 /
0.06 in., 1,234 RPM, 23.5 W. This is the closest real fan to ours that I found: 200 mm against 210.8 mm, 1234
against 1250 RPM, 23.5 W against 32.5 W per motor, tested in a chamber with its shutter.
The inlet louvre grille costs about 11 % (20ALA 301 against 20AUA 339 CFM, same wheel, 50 Hz).
The flow number falls with size in this family because motor power hardly grows (23 W at 200 mm, 40 W at 300).

Reversible series in the same catalogue, **not** under the AMCA seal ("representative characteristic value at
220V", "RPM data is for reference only") **[PDF]**:

| Model | A mm | Exhaust: RPM, m3/h, W | FN | Intake: RPM, m3/h, W | FN | intake / exhaust flow |
|---|---|---|---|---|---|---|
| 20RGF, 50 Hz | 200 | 1290, 580, 20 | 0.94 | 1100, 405, 16 | 0.77 | 0.70 |
| 20RGF, 60 Hz | 200 | 1440, 650, 25 | 0.94 | 1170, 355, 17 | 0.63 | 0.55 |
| 25RGF, 50 Hz | 250 | 1120, 945, 29 | 0.90 | 900, 640, 20 | 0.76 | 0.68 |
| 30RGF, 50 Hz | 300 | 990, 1165, 31 | 0.73 | 905, 800, 24 | 0.55 | 0.69 |
| 20RLF (louvre), 50 Hz | 200 | 1275, 546, 20 | 0.89 | 1225, 385, 17 | 0.66 | 0.71 |
| 25RLF, 50 Hz | 250 | 1060, 876, 29 | 0.88 | 1020, 570, 20 | 0.60 | 0.65 |
| 30RLE, 50 Hz | 300 | 876, 990, 31 | 0.70 | 850, 730, 24 | 0.53 | 0.74 |

### D2. CaptiveAire wall propeller exhaust fans, AMCA-certified, belt drive [HTML]

https://www.captiveaire.com/CatalogContent/Fans/exh_wp/performance/model10ratable.asp (also model12, 16, 18).
"Performance shown is certified for installation type A: Free inlet, Free outlet." "Performance ratings include
the effect of backguard in the airstream." "The AMCA Certified Ratings Seal applies to the maximum rpm only."
The pages show only the tables; that these are wall propeller fans is taken from the URL path. Diameter is
derived from the tip-speed column and comes out at 10.0, 12.0, 16.0 and 18.0 in.

| Size | RPM | CFM at 0.000 in. | BHP | FN | scaled to ours |
|---|---|---|---|---|---|
| 10 in | 1550 (at 1250: 678) | 841 | 0.08 | 0.94 | 388 |
| 12 in | 1550 | 1489 | 0.25 | 0.96 | 397 |
| 16 in | 1550 | 3555 | 0.50 | 0.97 | 400 |
| 18 in | 1550 | 5233 | 0.75 | 1.00 | 414 |

These are steep commercial propellers with far more shaft power than a window fan: the 10 in one absorbs 0.08
hp (60 W) at 1550 RPM, which scales to about 12 W of shaft power at our size and speed **[DERIVED]**.

### D3. Catalogue ratings without certification [PDF unless noted]

| Fan | D | RPM | Airflow | W | FN | scaled to ours |
|---|---|---|---|---|---|---|
| Soler & Palau HCM-150 N / 180 N / 225 N, wall or window, plastic, shutter, guards | 150 / 180 / 225 mm nominal | 1900 / 1950 / 1350 | 220 / 450 / 600 m3/h | 25 / 28 / 28 | 0.57 / 0.66 / 0.65 | 236 / 273 / 269 |
| Soler & Palau HV-150 / 230 / 300, wall or window, shutter, extract | 150 / 230 / 300 mm nominal | 2350 / 1140 / 1150 | 238 / 489 / 1100 m3/h | 30 / 28 / 62 | 0.50 / 0.59 / 0.59 | 207 / 243 / 244 |
| same HV-230 / HV-300 reversed (intake) | | 1140 / 1150 | 296 / 700 m3/h | | 0.36 / 0.38 | 147 / 155 |
| iLiving ILG8SF7V / 10V / 12V shutter exhaust fans | 7 / 10 / 12 in | 1550 / 1550 / 1625 | 242 / 600 / 772 CFM at 0.00 in. | | 0.79 / 0.67 / 0.48 | 325 / 277 / 196 |
| iLiving ILG8SF10S-CR / 12S-CR | 10 / 12 in | 1550 / 1625 | 652 / 900 CFM | | 0.73 / 0.55 | 301 / 229 |
| iLiving ILG8SF10V-1 / 12V-1 with speed controller | 10 / 12 in | 1650 | 820 / 960 CFM | 65 | 0.86 / 0.58 | 355 / 241 |
| Havells Ventilair DX, 5 plastic blades [FETCH] | 200 mm sweep | 1350 | 520 m3/h | 32 | 0.80 | 332 |

Sources: https://statics.solerpalau.com/media/import/documentation/EN_HCM-N.pdf and `.../EN_HV.pdf`;
iLiving manuals https://images.homedepot-static.com/catalog/pdfImages/17/17333aad-ebb1-4797-97c9-fbb7c36a360c.pdf ,
https://pdf.lowes.com/productdocuments/5fd784e7-b9ef-41ca-bc56-a0c3d572f1fd/71540727.pdf and the Zoro copy of the
ILG8SF12V-ST manual; Havells https://havells.com/havells_studio/ventilair-dx-domestic-exhaust-fan-fhvvedxblk08.html .
None of these sheets names a test standard. S&P diameters are the nominal size in the model name. iLiving lists
the same 10 in model at 600 CFM / 1550 RPM in one manual and 820 CFM / 1650 RPM in another. Larger iLiving
sizes (16-20 in) are 0.33-0.68 and are in `fans.json`.

## E. Answers

**(a) What flow numbers do real window and box fans reach?** [DERIVED from the tables]

| Class | n | FN low / median / high |
|---|---|---|
| Window and box fans, maker's thrust rating (Air King 9155, 9166, 9723) | 3 | 0.38 / 0.48 / 0.76 |
| same, 1999 formula corrected | 3 | 0.27 / 0.34 / 0.54 |
| same 20 in window fan in an independent box test | 1 | 0.23 |
| 9 in portable fans, maker's thrust rating (Air King 9525, 9530) | 2 | 0.46 / 0.79 (corrected 0.33 / 0.56) |
| All Air King portable fans 9-30 in, thrust rating | 17 | 0.46 / 0.53 / 0.88 (corrected 0.32 / 0.37 / 0.62) |
| Wall or window propeller fans 190-260 mm, chamber or catalogue, read directly | 26 | 0.59 / 0.77 / 0.97 |
| of which KDK 200 mm, AMCA-certified | 8 | 0.84 / 0.88 / 0.97 |
| CaptiveAire 10-18 in belt drive, AMCA-certified | 4 | 0.94 / 0.96 / 1.00 |
| Reversible wall fans, reversed direction | 9 | 0.36 / 0.60 / 0.77 |
| Twin window fan listings, no method | 5 | 0.11 to 1.67 |

**(b) Does any real fan of this type reach 1.05?** Not in any test whose method is known. Chamber-tested fans
top out at 0.97 (200 mm) and 1.00 (18 in belt drive). Air King's thrust ratings top out at 0.88 on high speed.
On paper, with no method: HomePointe FW23-8HS 1.67, Vornado 683 1.37 (current figure, speed from a search
summary), Princess Auto BP6-9 1.27 (search summary only), and the WDF9 family itself at 1.05.

**(c) Scaled to D = 210.8 mm and 1250 RPM (FN x 413.5 CFM), and (d) speed for 435 CFM per impeller:**

| If our impeller performed like... | FN | CFM per impeller | CFM per pair | RPM for 435 |
|---|---|---|---|---|
| This study, CFD / theory | 0.42 / 0.48 | 175 / 200 | 350 / 400 | 3110 / 2720 |
| Air King 9166F as box-tested by TechGearLab | 0.23 | 96 | 193 | 5640 |
| Air King 9723 box fan, as rated / corrected | 0.38 / 0.27 | 158 / 112 | 317 / 224 | 3430 / 4850 |
| Air King 9166 window fan, as rated / corrected | 0.48 / 0.34 | 199 / 141 | 398 / 281 | 2730 / 3870 |
| Air King 9155 window fan, as rated / corrected | 0.76 / 0.54 | 315 / 222 | 629 / 445 | 1730 / 2440 |
| Air King 9525 9 in pivot fan, as rated / corrected | 0.46 / 0.33 | 191 / 135 | 381 / 270 | 2850 / 4030 |
| Air King 9530 9 in pivot fan, as rated / corrected | 0.79 / 0.56 | 327 / 231 | 653 / 462 | 1660 / 2350 |
| Vornado 533 and 683 (older figures) | 0.59-0.60 | 244-249 | 489-499 | 2180-2220 |
| S&P HV-230 window fan, extract / reversed | 0.59 / 0.36 | 243 / 147 | 486 / 294 | 2240 / 3700 |
| S&P HCM-225 N window fan | 0.65 | 269 | 538 | 2020 |
| iLiving 10 in shutter fan (600 CFM row) | 0.67 | 277 | 553 | 1970 |
| Havells 200 mm | 0.80 | 332 | 663 | 1640 |
| KDK 200 mm certified, low / median / high | 0.84 / 0.88 / 0.97 | 346 / 363 / 401 | 692 / 726 / 802 | 1570 / 1500 / 1360 |
| KDK 20RGF reversible, exhaust / intake | 0.94 / 0.77 | 387 / 317 | 775 / 634 | 1400 / 1710 |
| KDK 250 mm certified, low / median / high | 0.69 / 0.75 / 0.84 | 287 / 309 / 347 | 574 / 619 / 694 | 1900 / 1760 / 1570 |
| CaptiveAire 10 in certified | 0.94 | 388 | 776 | 1400 |
| Published 870 CFM | 1.05 | 435 | 870 | 1250 |

The scaling assumes a geometrically similar fan in a similar housing. The KDK and CaptiveAire figures include a
shutter or guard but sit in a formed orifice; none has two grilles and a motor in the stream like a window fan.

## F. What this does and does not say about the simulation

- It does not show the simulation is wrong. 0.42-0.48 is where Air King's own consumer fans sit.
- It does remove the argument that 435 CFM per impeller is out of reach for any fan of this size and speed. A
  certified 200 mm fan gets within 8 % of it on 23.5 W. Whether the WDF9 impeller is that kind of wheel is a
  question about its pitch and housing, which no source answers.
- Two cross-checks the study can make with its own numbers (not done here): (1) the study's no-load bound for
  this blade is 430 CFM in the better direction (`../airflow_summary.json`), i.e. 1.04. A fan cannot deliver its
  no-load flow at free delivery, so if that bound is right the published 435 CFM is unreachable for this blade
  at 1250 RPM however good the housing. (2) The CFD shaft power is 2.8 W against 32.5 W electrical per motor.
  A KDK-like wheel puts 7-12 % of its electrical input into the jet alone. If the real motor delivers much more
  than 2.8 W of shaft power, either the real blade is steeper than the CAD model or the real speed is higher
  than 1250 RPM. Both are measurable on the product (blade angle gauge, optical tachometer).

## G. What I could not read or find

- Lowe's, Home Depot, Ace, Walmart, Global Industrial, desertcart: HTTP 403. Princess Auto: 404. Shop-Vac and
  vornado.com: 403 to a plain download, readable only through the page-fetch tool.
- The BESS Lab database (University of Illinois): connection reset, then HTTP 500 on the search form. No BESS
  data retrieved.
- KDK's single-model AMCA sheet on kdk.jp and Panasonic's FV-20AU1 / FV-25AU1 sheets (bot wall / 403); the KDK
  regional catalogue above carries the same certified tables.
- Any RPM for Lasko, Holmes, Bionaire, Genesis or Comfort Zone twin window fans. Lasko's 2138 page: 404.
- Any laboratory-grade independent test of a twin window fan. TechGearLab is the only independent source, and
  it measured no speeds.
- The real blade diameter behind Air King's and S&P's nominal sizes, and the hub diameters of all fans here.
- Whether CaptiveAire's table pages belong to a wall propeller fan other than by their URL path.
- Two documents fetched and discarded as irrelevant: LBNL reports on bathroom-fan flow hoods; a UC Davis box-fan
  filter case study that reports flow only with filters fitted.

## Files

- `notes.md` - this file. `fans.json` - one record per fan and condition (112). `result.json` - answers.
- `compute_windowfans.py` - every input number and all arithmetic; writes `fans.json` and `stats.json`.
- `downloads/` - the PDFs and pages read, text extracts, and image crops of the KDK drawings and tables.
