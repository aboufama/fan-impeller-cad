# What if: more pitch or more speed? (builder A)

**Asked.** The seller claims 435 CFM per impeller; builder A's XFOIL strip estimate (`../xfoil_a`) gives 181 to 241 CFM at 1250 rpm. Pitch and speed of the real fan were never measured: how far would each have to move? XFOIL was not run again; each section keeps its shape, chord and polar (lift and drag against angle). Run `python3 whatif.py` (2 to 4 minutes); all numbers are in `whatif.json`. With no offset at 1250 rpm it returns the build's stored numbers exactly (zero thrust at 307.1 CFM; balanced flow 240.6 / 210.5 / 181.3 CFM).

**Words.** *Balanced flow*: in every ring of the annulus the blade force equals what the air needs. *k_p*: thrust the air needs for a given flow (0.50 duct-like, 1.18 propeller in a hole, 2.0 free rotor). *Angle of attack*: pitch + offset - angle of the oncoming air.

| to reach 435 CFM per impeller | k_p 0.50 | k_p 1.18 | k_p 2.0 |
|---|---|---|---|
| **pitch offset D, every section** | **+23.9 deg**, 10.4 W shaft, 0.90 N (peak 442 CFM at 28.5 deg) | not reachable (peak 275 CFM at 16.5 deg) | not reachable (peak 205 CFM at 10 deg) |
| **pitch offset D, outer blade only** (0 at 75 mm to D at the tip) | not reachable (366 CFM at 40 deg, still rising 1 CFM per deg) | not reachable (peak 276 CFM at 26.5 deg) | not reachable (peak 219 CFM at 19.5 deg) |
| **speed, pitch as built** | **2260 rpm** | **2583 rpm** | **2999 rpm** |
| shaft power, blade thrust there | 12.2 W, 0.90 N | 25.2 W, 2.14 N | 45.5 W, 3.68 N |
| share of the motor's 32.5 W input | 37 % | 78 % | 140 % |

| offset D on every section (deg) | 0 | 4 | 8 | 12 | 16 | 20 | 24 | 28 | 32 | 36 | 40 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| zero-thrust flow, uniform inflow (CFM) | 307 | 363 | 425 | 492 | 567 | 652 | 750 | 866 | 1006 | 1180 | 1410 |
| balanced flow, k_p 0.50 (CFM) | 241 | 280 | 318 | 354 | 387 | 414 | 435 | 442 | 430 | 390 | 344 |
| balanced flow, k_p 1.18 (CFM) | 210 | 236 | 256 | 270 | 275 | 271 | 255 | 235 | 216 | 197 | 178 |
| balanced flow, k_p 2.0 (CFM) | 181 | 196 | 203 | 205 | 199 | 186 | 173 | 161 | 148 | 136 | 123 |

**Caveats** (offsets were tried up to 40 deg; nothing was tuned toward 435 CFM)

- **Pitch reaches 435 CFM only just** (peak 1.7 % above), and only in the duct-like case; beyond the peak the inner blade stalls. The one-at-a-time changes of the build's report move the peak between 338 and 454 CFM. Tip loss (-24 %), cascade factor (-8 %), gaps bridged only up to 1 degree (-8 %), drag x 1.5 (-6 %), Ncrit 9 (-5.5 %) and Re x 0.8 (-3 %) each miss the target.
- **At +23.9 deg** the thrust rests 59 % on converged XFOIL points, 36 % on straight lines across gaps of 0.5 to 2 degrees where XFOIL did not converge, 5 % on the flat-plate model that stands in where XFOIL has nothing. Angles of attack: 13 to 22 deg inboard of 55 mm, 6 to 18 deg at 55 to 70 mm, 3.5 to 16 deg at 70 to 85 mm, 3 to 8 deg outboard. 43 % of the strips (16 % of the thrust) are above 8 deg, past the lift peak, where XFOIL is least reliable.
- **+23.9 deg is large:** 60 deg pitch near the hub, 53 deg at mid-span, 29 deg near the tip. The deepest section would be 47 mm along the axis instead of 28 mm; photos or a ruler can check that.
- **Speed.** The polars have one fixed Reynolds number per section, so flow ~ rpm and power ~ rpm^3 exactly. Angles of attack stay as built: -1.5 to 3.8, -0.9 to 11.4 and -0.5 to 16.5 deg for the three k_p. Thrust on converged points 89 / 76 / 52 %, bridged gaps 10 / 22 / 46 %, flat plate 2 %. The Reynolds number would be 1.6 to 2.3 times higher; the build's Re x 0.8 polars suggest, as an indication only, 4 to 6 % less rpm (2147 / 2423 / 2866 rpm, 11.0 / 23.6 / 45.0 W). The motor's efficiency is unknown.
- The build's limits remain: isolated two-dimensional sections, no tip clearance, no housing.
