# Outside benchmarks: how much air can a 211 mm fan move at 1250 rpm?

Research date 2026-12-02. Scope: rating methods for consumer fans, measured free-delivery data of comparable
axial fans, and what the affinity law (Q proportional to n D^3) says about the published 870 CFM.
Nothing here uses a model of this particular blade.

Tags: **[READ]** I opened the document and read the text, table or drawing. **[SNIPPET]** seen only in a
search-engine summary. **[DERIVED]** my arithmetic (`compute_benchmarks.py`, output in `benchmarks.json`).
**[JUDGMENT]** an engineering estimate I could not back with a document opened in this session.

Our fan, as given: D = 0.2108 m, hub 0.080 m, 1250 rpm (20.83 rev/s), n D^3 = 0.19515 m3/s, annulus area
0.02987 m2, tip-diameter disc 0.03490 m2, tip speed 13.80 m/s.
Published 870 CFM / 2 = 435 CFM = 0.2053 m3/s per impeller, which is Q/(n D^3) = 1.052, mean axial velocity
6.87 m/s through the annulus, phi = 0.498. [DERIVED]

## Headline

1. Seventeen catalogue fans of 190-300 mm give Q/(n D^3) between 0.45 and 0.79 at free delivery, with phi
   between 0.31 and 0.37 for the nine ebm-papst fans whose hub is dimensioned (three) or inferred from the
   motor size (six). None reaches 1.05.
2. Scaled to our size and speed that is **0.088 / 0.127 / 0.156 m3/s = 186 / 269 / 331 CFM per impeller**
   (low / best / high), for a fan mounted in a close-fitting nozzle without grilles. The study's "ring" case
   (plain ring, 8.9 mm tip gap) should sit 0-15 % below that. [JUDGMENT for the 0-15 %]
3. 435 CFM through each rotor plane at 1250 rpm is not plausible. Typical fans of this diameter would need
   about 1650-2200 rpm, or at 1250 rpm a 231-254 mm wheel.
4. 870 CFM is plausible as a *rating*. The 1999 AMCA 230 thrust formula overstates today's formula by 41 %,
   and the comfort-fan traverse method counts entrained room air. Either turns a true through-flow of about
   220-310 CFM per impeller into about 435 CFM. Which method the factory used is not published.

## A. How consumer-fan CFM numbers are produced

### A1. ANSI/AMCA 230 (air circulating fans): airflow is calculated from thrust

| Edition | Airflow formula (SI) | Status of my evidence |
|---|---|---|
| 230-99 | Q = sqrt(2 A F / rho) | Equation shown as an image in a 2017 trade article by a MacroAir R&D engineer; text of the standard not opened |
| 230-07 | none; thrust only | Same article: "For a few years, AMCA completely removed the cfm calculation and measuring only thrust"; standard not opened |
| 230-12 | Q = sqrt(A F / rho) | Equation image in the same article; standard not opened |
| 230-15 | Q = sqrt(A F / rho), density handling revised | ACHR interview: "The AMCA 230-15 contains the correct equation" [READ]; the density change is from a trade-press search summary [SNIPPET]; standard not opened |
| 230-23 | Q0 = sqrt(A Ft / rho_std); I-P: Q0 = 340.3 sqrt(A Ft / rho_std) | **[READ]** Eq. 8.9 / 8.10 of the standard itself |

So the task's grouping needs one correction: 2007 has no normative airflow formula. 2012, 2015 and 2023 share
one formula, and **the 1999 formula gives sqrt(2) = 1.414 times as much, i.e. overstates by 41 %** (equivalently
the corrected number is 29 % lower).

Sources:
- ANSI/AMCA 230-23 with errata, free PDF. **[READ]**
  https://amca.org/assets/resources/public/Standards%20for%20Member%20Download/amca-230-23-with-errata.pdf
  - Sec. 5.2.1: "Airflow rate shall be calculated from the thrust, standard air density and fan outlet or
    discharge area using Eq. 8.9 SI or Eq. 8.10 I-P".
  - Sec. 4.1.2.1: discharge area = "Area of a circle having a diameter equal to the blade tip diameter".
    Sec. 8.4: unhoused fans use the discharge area; housed fans use "the lesser of the values for fan outlet
    area ... and discharge area".
  - Sec. 2: "The scope is limited to air circulating fans with an input power greater than or equal to 125 W".
  - Annex A: "In this standard, airflow is not measured directly. Rather it is calculated from the measured
    thrust." It adds that a true flow needs a velocity traverse one or two chord lengths downstream, because the
    jet "will entrain additional air from the surroundings".
- J. Hollist (MacroAir), "Fanning innovation in the HVLS industry", The Construction Specifier, 15 Sep 2017,
  page 4. **[READ]**, including both equation images.
  https://www.constructionspecifier.com/fanning-innovation-hvls-industry/4/
  "Unfortunately the '2' in the above equation should not be there - it was included based on an incorrect
  assumption of how air flows through the fan. Calculating the airflow rate with this equation generated
  inflated numbers." "In 2012, AMCA reintroduced it, this time using the correct formula in its 230-12 standard".
- ACHR News, 15 May 2017, interview with the same engineer. **[READ]**
  https://www.achrnews.com/articles/135006-regulations-a-real-drag-for-hvac-blowers
  "airflow values were about 41 percent higher than they actually are."
- Comment letter to the California Energy Commission on large-diameter ceiling fans, 17 Jul 2026. **[READ]**
  https://title24stakeholders.com/wp-content/uploads/2026/07/2028-T24_Comment-Letter-Ceiling-Fans-1.pdf
  "an error in AMCA 230-99, where the formula to calculate airflow based on the thrust of the fan overstated
  the value by 40 percent ... largely corrected in AMCA 230-12, and not fully corrected until AMCA 230-15".
  It also says "many manufacturers overstate their airflow" and that some still use the old versions.
- Search summaries of an ASHRAE Journal article ("Circulator Fan Performance Testing Standards") say the
  equation was removed in 230-07 and the corrected one added in 230-12. **[SNIPPET]** (page returned 403)

What the formulas mean physically [DERIVED, textbook momentum theory]:
- A top-hat jet of area A at ambient pressure carries momentum F = rho Q^2 / A, so Q = sqrt(A F / rho). The
  2012+ formula is exact only for a uniform jet that fills the whole tip-diameter disc, hub included, and does
  not contract. For any other velocity profile the same thrust carries less flow, so the rating is an upper bound.
- An ideal unducted rotor has a wake that contracts to A/2: Q through the disc = sqrt(A F / (2 rho)). For a bare
  rotor the 2012+ formula therefore overstates the through-flow by 1.41 and the 1999 formula by 2.0.
- A rotor in a wall or duct carries only about half the jet momentum on its blades; the rest is suction on the
  inlet side of the housing. The standard weighs the whole fan, so F is rotor plus housing force.

For the other agents: with A = 0.03490 m2 and rho = 1.20, a per-impeller total thrust T in newtons rates
**361 sqrt(T) CFM under 230-12/15/23 and 511 sqrt(T) CFM under 230-99**. 435 CFM per impeller needs 1.45 N
(2012+) or 0.72 N (1999). Use rotor thrust plus housing/wall force in the "ring" case. [DERIVED]

### A2. DOE and ENERGY STAR

- DOE test procedure for fans and blowers, final rule, 88 FR 27312, 1 May 2023. **[READ]**
  https://www.govinfo.gov/content/pkg/FR-2023-05-01/pdf/2023-08696.pdf
  Air circulating fans are tested to AMCA 230-23 and rated in CFM/W at maximum speed. "DOE is limiting the scope
  of the test procedures to air circulating fans with input power greater than or equal to 125 W". Stakeholders
  told DOE that IEC 60879 "would be the most appropriate industry test procedure" for the smaller household fans.
  A 65 W twin window fan is therefore outside both AMCA 230-23 and the DOE procedure: no US regulation fixes how
  its CFM is measured.
- DOE ceiling fans, 10 CFR 430 Subpart B Appendix U (2023 edition). **[READ]**
  https://www.govinfo.gov/content/pkg/CFR-2023-title10-vol3/pdf/CFR-2023-title10-vol3-part430-subpartB-appU.pdf
  Small-diameter ceiling fans: air-velocity sensors 43 in below the blades along four axes, each sensor
  standing for a 4-in wide ring, CFM = sum of velocity times ring area. Large-diameter ceiling fans: AMCA 230-15
  thrust. This is the method inherited from ENERGY STAR's ceiling-fan programme.
- ENERGY STAR: I know of specifications for ceiling fans and for ventilating fans (airflow at a stated static
  pressure in a chamber), and of none for window, box or portable fans. **Not verified** against an ENERGY STAR
  page in this session.
- The same DOE rule quotes AMCA: the BESS Lab database (University of Illinois) is "the largest set of publicly
  available, third-party air circulating-fan performance data", thrust-based, with area taken from the impeller
  diameter. I did not retrieve BESS data; its fans are agricultural and mostly larger than 300 mm.

### A3. Comfort-fan "air delivery" (IEC 60879 family): a traverse three diameters downstream

IEC 60879 is paywalled and I did not open it. I opened the Indian standard for table fans, which uses the
same kind of test. I did not open the Chinese GB/T 13380 either, so whether the factory used this method is
unknown.

IS 555:1979, clause 10.3. **[READ]** https://law.resource.org/pub/in/bis/S05/is.555.1979.pdf
- Vane anemometer (70-100 mm) traversed along a horizontal line through the fan axis, in 40 mm steps from
  20 mm off axis, "until the true air velocity falls below 24 m per minute".
- Test plane distance: 600 mm for a 200 mm fan, 750 for 250, 900 for 300, 1200 for 400. That is three diameters.
- Air delivery = sum over annuli of mean velocity times annulus area. Guard in position.
- Table 3 minimum air delivery: 200 mm 14 m3/min (494 CFM), 250 mm 20 m3/min (706 CFM), 300 mm 30 m3/min
  (1059 CFM), 400 mm 65 m3/min (2295 CFM). Interpolated to 210.8 mm: 15.3 m3/min = 540 CFM. [DERIVED]

Three diameters downstream the jet has already drawn in room air, and the traverse runs out to 0.4 m/s, so
this number is larger than the flow through the rotor plane. For a clean round jet the excess at x/D = 3 is
about 30-60 %; a swirling fan jet entrains more. **[JUDGMENT]** from the free-jet literature (Ricou and
Spalding; Hill; Crow and Champagne), not re-read here. I use a factor of 1.3-2.0.

On this metric 435 CFM for an 8.3 in blade is unremarkable: it is below the minimum that IS 555 demands of a
200 mm table fan.

### A4. "Free air" claims

- Industrial catalogues: flow at zero static pressure in an ISO 5801 / AMCA 210 chamber, fan in its nozzle.
  The ebm-papst sheets say "Air performance measured as per ISO 5801 Installation category A". **[READ]**
  This is the same boundary condition as the study's "ring" case, with a better inlet.
- Consumer listings: usually no method is named. For the WDF9-1 none is (see `../research_specs/notes.md`).
  The realistic candidates are a thrust calculation (possibly with the 1999 formula), a comfort-fan traverse,
  or anemometer velocity times opening area.

## B. Reference fans

All figures are free delivery (zero static pressure). Flow number FN = Q / (n D^3), n in rev/s, D = tip
diameter in m. phi = Q / (annulus area x tip speed), only where the hub is known. The last columns scale each
fan to ours (0.2108 m, 1250 rpm) and give the speed at which that fan design would pass 435 CFM at our size.

| # | Fan | D tip mm | hub mm | rpm | Q m3/h | Q m3/s | P el W | Q/(nD^3) | phi | ours by nD^3: m3/s (CFM) | ours by phi: m3/s (CFM) | rpm for 435 CFM |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ebm-papst A4D200-AA04-01 (A-range, 5 straight sheet-steel blades, 3~ 4-pole) | 195 | 92 | 1450 | 390 | 0.1083 | 22 | 0.605 | 0.315 | 0.118 (250) | 0.130 (275) | 2175 |
| 2 | ebm-papst A4S200-AA02-01 (same wheel, shaded-pole 4-pole) | 195 | 92 | 1380 | 375 | 0.1042 | 40 | 0.611 | 0.318 | 0.119 (253) | 0.131 (278) | 2153 |
| 3 | ebm-papst A2D200-AA02-01 (A-range 200, 2-pole) | 195 | 92 | 2800 | 830 | 0.2306 | 53 | 0.666 | 0.347 | 0.130 (276) | 0.143 (303) | 1974 |
| 4 | ebm-papst A4E250-AA04-01 (A series, 5 straight blades, 1~ 4-pole) | 250 | 95 | 1420 | 935 | 0.2597 | 28 | 0.702 | 0.333 | 0.137 (290) | 0.137 (291) | 1872 |
| 5 | ebm-papst A4D250-AA36-02 (S series, 5 sickle blades, 3~ 4-pole) | 250 | 92 | 1420 | 920 | 0.2556 | 27 | 0.691 | 0.324 | 0.135 (286) | 0.134 (283) | 1903 |
| 6 | ebm-papst *4E250 S series (A4E250-AH02-01 etc., 7 sickle blades, 1~ 4-pole) | 250 | 92 | 1400 | 1010 | 0.2806 | 42 | 0.770 | 0.361 | 0.150 (318) | 0.149 (315) | 1709 |
| 7 | ebm-papst A2E250-AL06-01 (S series, 7 sickle blades, 2-pole) | 250 | 92 | 2450 | 1820 | 0.5056 | 115 | 0.792 | 0.371 | 0.155 (328) | 0.153 (324) | 1660 |
| 8 | ebm-papst W2D250-GA04-09 (S series, 5 blades, full square nozzle + guard) | 250 | 92 | 2750 | 1840 | 0.5111 | 120 | 0.714 | 0.335 | 0.139 (295) | 0.138 (292) | 1843 |
| 9 | ebm-papst W2E200-HK38-01 (compact 225x225x80 venturi housing, 7 sickle blades, 2-pole) | 200 | 92 | 2630 | 885 | 0.2458 | 60 | 0.701 | 0.360 | 0.137 (290) | 0.149 (315) | 1876 |
| 10 | Soler & Palau HXM-200 (plate-mounted, aluminium sheet blades, inlet guard) | 200 | n/a | 1350 | 470 | 0.1306 | 19 | 0.725 | n/a | 0.142 (300) | n/a | 1813 |
| 11 | Soler & Palau HXM-250 | 250 | n/a | 1380 | 810 | 0.2250 | 30 | 0.626 | n/a | 0.122 (259) | n/a | 2100 |
| 12 | Soler & Palau HXM-300 | 300 | n/a | 1360 | 1180 | 0.3278 | 41 | 0.536 | n/a | 0.105 (221) | n/a | 2455 |
| 13 | Systemair AW 200E4 sileo (wall plate with nozzle, composite bionic blades, inlet guard) | 200 | n/a | 1425 | 448 | 0.1244 | 30 | 0.655 | n/a | 0.128 (271) | n/a | 2008 |
| 14 | Systemair AW 250E4 sileo | 250 | n/a | 1370 | 983 | 0.2731 | 50 | 0.765 | n/a | 0.149 (317) | n/a | 1718 |
| 15 | Systemair AR 200E4 sileo (short duct casing, sheet-steel blades) | 200 | n/a | 1300 | 421 | 0.1170 | 16 | 0.675 | n/a | 0.132 (279) | n/a | 1948 |
| 16 | Orion OA254AP-11-1 (254 mm round tube-axial, PBT impeller, capacitor motor) | 230 est. | n/a | 1650 | 929 | 0.2582 | 33 | 0.772 | n/a | 0.151 (319) | n/a | 1704 |
| 17 | Noctua NF-A20 PWM (200 mm PC case fan, low pitch, 0.96 W) | 190 est. | n/a | 800 | 147 | 0.0408 | 0.96 | 0.446 | n/a | 0.087 (185) | n/a | 2947 |

Sources and how each number was obtained:

| # | Source | Tag | Notes on dimensions and test condition |
|---|---|---|---|
| 1-3 | ebm-papst catalogue page "AC axial fans, A-Range, dia 200" https://www.farnell.com/datasheets/1442980.pdf | READ | Nominal data table. Drawing dimensions "dia 195 -2" (impeller) and "dia 92" (rotor). Wall ring bore 200, so the tip gap is 2.5-3.5 mm. 60 Hz rows give the same flow numbers within 1 %. |
| 4 | https://vent-park.ru/files/ebmpapst/a4e250-aa04-01/a4e250-aa04-01.pdf | READ | "Measured values" row 1: 230 V, 50 Hz, 1420 rpm, 28 W, 935 m3/h, 0 Pa. 60 Hz row: 1650 rpm, 1085 m3/h, FN 0.701. "ISO 5801 Installation category A". Drawing says dia 250; hub scaled from the drawing (blade ring about 98 mm, rotor 92), 95 used. |
| 5 | https://arbo.it/content/product_assets/35/c7/35c7afbf16b0704351b862e918c58b2c/schede_tecniche/A4D250AA3602.pdf | READ | Row 1: 1420 rpm, 27 W, 920 m3/h (540 cfm), 0 Pa. Hub assumed 92 from the 068 motor family. |
| 6 | ebm-papst catalogue pages "AC axial fans, S series, dia 250" https://www.farnell.com/datasheets/1922694.pdf | READ | Nominal data, type "*4E 250", motor M4E068-BF: 1010 m3/h at 1400 rpm, 42 W; 60 Hz 1200 m3/h at 1630 rpm (FN 0.785). Hub assumed 92. |
| 7 | https://www.farnell.com/datasheets/1992586.pdf | READ | Row 1: 2450 rpm, 115 W, 1820 m3/h, 0 Pa. Hub assumed 92. |
| 8 | https://www.farnell.com/datasheets/1992598.pdf | READ | Row 1: 2750 rpm, 120 W, 1840 m3/h, 0 Pa. With nozzle and guard grille. Hub assumed 92. |
| 9 | https://www.farnell.com/datasheets/2264024.pdf | READ | Row 1: 2630 rpm, 60 W, 885 m3/h, 0 Pa. 60 Hz: 3000 rpm, 1005 m3/h (FN 0.698). "Size 200 mm" is nominal. Hub assumed 92. |
| 10-12 | https://statics.solerpalau.com/media/import/documentation/EN_HXM.pdf | READ | Table "Speed / Diameter / Maximum air volume"; "Airflow data in accordance with ISO 5801", "Measurement category: A". Plate opening 205 / 255 / 305. Hub not given. |
| 13-14 | https://cdn.shopify.com/s/files/1/0355/3932/0965/files/Systemair_AW_200E4_sileo_Axial_fan.pdf and ..._AW_250E4_sileo_Axial_fan.pdf | READ | Systemair product cards: "Impeller speed", "Air flow max". Nozzle throat 200 (AW 200) and 260 (AW 250): the AW 250 wheel may be larger than 250, which would lower its FN by up to 6 %. Hub not given. |
| 15 | https://cdn.shopify.com/s/files/1/0355/3932/0965/files/Systemair_AR_200E4_sileo_Axial_fan.pdf | READ | "Impeller speed 1,300 rpm", "Air flow max 0.117 m3/s", 16 W. |
| 16 | https://www.farnell.com/datasheets/3162365.pdf | READ (flow, speed); diameter ESTIMATED | 460 / 547 CFM at 1400 / 1650 rpm (50 / 60 Hz), 31 / 33 W. Only the 254 mm frame and 246 mm bolt circle are dimensioned; impeller taken as 230 +-4 mm, which makes FN 0.73-0.81. Test standard not stated. |
| 17 | https://www.noctua.at/en/products/nf-a20-pwm/specifications | SNIPPET; diameter ESTIMATED | 800 rpm, 146.9 m3/h. The site answered HTTP 429. Impeller taken as 190 mm in a 200 mm frame; with 200 mm FN is 0.38. Kept only as a low-pitch anchor. |

Not used: Systemair AW 300E4 sileo (0.5839 m3/s at 1330 rpm, 100 W, **[READ]**). Its nozzle bore is 326 mm, so
the wheel is larger than the nominal 300 and the diameter is not known. With 300 mm the flow number would be
0.98, with 315 mm 0.84. It shows that a steep bionic wheel with a 100 W motor can go well above 0.8.

Observations [DERIVED]:
- Sickle or bionic wheels in a proper nozzle ("good", 8 fans): FN 0.66-0.79, median 0.74.
- Plain sheet-metal wheels ("plain", 8 fans): FN 0.54-0.73, median 0.65.
- Low-pitch PC fan: about 0.45.
- phi for the nine fans with known hub: 0.315-0.371.
- 50 Hz and 60 Hz rows of the same fan agree within 2 %, so the affinity law holds well in this class.
- The closest relative of our fan is #1-2: 195 mm tip, 92 mm hub, 1380-1450 rpm, tip speed 14-15 m/s. It moves
  375-390 m3/h, i.e. 221-230 CFM at its own size and speed, on 22 W (three-phase) or 40 W (shaded pole).

Independent measurement of a consumer window fan (same product family, so not independent of the blade):
TechGearLab, https://www.techgearlab.com/topics/home/best-window-fan **[READ via page fetch]**. Amazon Basics
9 in twin: 754.5 CFM for the pair on high from a home-made box with one anemometer, and thrust 0.67 N in the
table but 1.27 N in the text. The Bionaire 8.5 in twin is listed with the identical 754.5 CFM, which suggests a
coarse method. From the thrust, a uniform annular jet gives 194 CFM (0.67 N) or 266 CFM (1.27 N) per impeller;
the AMCA 230-99 formula applied to 1.27 N gives 407 CFM per impeller, 814 CFM for the pair. [DERIVED]

## C. Affinity-law scaling to our fan

Q = FN x n D^3 with n D^3 = 0.19515 m3/s. [DERIVED]

| Class | FN | Q m3/s | CFM per impeller | Va m/s | phi | rpm needed for 435 CFM | D needed at 1250 rpm |
|---|---|---|---|---|---|---|---|
| Low-pitch, mediocre | 0.45 | 0.088 | 186 | 2.9 | 0.21 | 2920 | 280 mm |
| Plain sheet-metal, low end | 0.55 | 0.107 | 227 | 3.6 | 0.26 | 2390 | 262 mm |
| **Best estimate (median of plain wheels)** | **0.65** | **0.127** | **269** | 4.2 | 0.31 | 2020 | 247 mm |
| Plain high end / sickle low end | 0.70 | 0.137 | 289 | 4.6 | 0.33 | 1880 | 241 mm |
| Well-designed, high end | 0.80 | 0.156 | 331 | 5.2 | 0.38 | 1640 | 231 mm |
| Published 435 CFM | 1.05 | 0.205 | 435 | 6.9 | 0.50 | 1250 | 211 mm |

- Scaling by phi instead (same annulus flow coefficient, which credits our smaller hub ratio of 0.38) gives
  0.130-0.153 m3/s = 275-324 CFM from the nine ebm-papst fans. The two scalings agree for the 250 mm fans, whose
  hub ratio (0.37-0.38) matches ours.
- Low / best / high for one impeller in a good nozzle, no grilles: **0.088 / 0.127 / 0.156 m3/s =
  186 / 269 / 331 CFM**. For the pair: 372 / 538 / 662 CFM.
- Study case "ring": the references sit in nozzles with 1-2 % tip gap and a rounded inlet; our ring is a plain
  45 mm cylinder with a 4.2 % gap. Expect 0-15 % less, so best about 0.115 m3/s = 245 CFM. **[JUDGMENT]**
- Study case "open": every reference is housed, so the benchmarks say nothing direct about a bare rotor.
- The real product adds two grilles and a motor in the stream; expect a further 10-25 % loss. **[JUDGMENT]**
- I chose "plain" as the best-estimate class because a moulded consumer impeller is closer to a stamped
  sheet-metal wheel than to an optimised sickle wheel. The flow number rises with blade pitch, and the pitch of
  the reference wheels is not published, so this is a prior, not a prediction for this blade.

## D. Is 435 CFM per impeller plausible at 1250 rpm?

As a flow through the rotor plane: **no**.
- It needs FN = 1.05 and phi = 0.50. The best catalogue fans in this size, with sickle blades, tight nozzles and
  good motors, reach 0.79 and 0.37. The published figure is 1.3 times the best reference and 1.6 times the
  best-estimate class.
- Typical fans would need 1650-2200 rpm at this diameter (1640 rpm for the very best, 2020 rpm for the median
  plain wheel, 2900 rpm for a low-pitch wheel). At 1250 rpm they would need a 231-254 mm wheel.
- Energy check: 0.2053 m3/s through the annulus carries at least 5.8 W of jet kinetic power, 18 % of the 32.5 W
  each motor draws. The 4-pole reference fans deliver 3-21 % wire-to-jet, and the two 200 mm ones 3 % (shaded
  pole) and 6 %. So energy alone does not rule 435 CFM out, but it would take an ebm-papst-grade motor and wheel.
  This check is weak because flow goes with the cube root of power.

As a rating number: **yes, it is what the usual methods would print for a fan that really moves 220-310 CFM**.
- If 870 CFM came from the 1999 thrust formula, the thrust is 0.72 N per impeller. The current formula then
  gives 308 CFM, a uniform annular jet 285 CFM, and an ideal bare rotor 218 CFM per impeller.
- If it came from a three-diameter traverse, dividing by 1.3-2.0 gives 218-335 CFM per impeller.
- Both land inside the benchmark range of 186-331 CFM. That is consistency, not proof: the method behind 870 CFM
  is not published anywhere I or the specs agent could find.
- Ratio of published to benchmark: 870 / (2 x 269) = 1.6, range 1.3-2.3.

## What I could not determine

- The text of AMCA 230-99, -07, -12 and -15 (paywalled). The 1999 and 2012 formulas come from one trade article
  that reproduces them, backed by two further sources for the 40-41 % figure. Only 230-23 was read directly.
- Which method produced the 870 CFM, and whether it is per unit (assumed) or per fan.
- IEC 60879 and GB/T 13380 texts. IS 555:1979 stands in for the method.
- The entrainment factor of a real fan jet at three diameters. 1.3-2.0 is an estimate.
- Hub diameters of fans 10-17, and the true wheel diameters of fans 14, 16 and 17.
- The effect of the 8.9 mm tip gap and plain ring, and of the product's grilles. Both are judgment.
- No laboratory-grade independent measurement of a consumer window fan of this size was found. No AMCA-certified
  or BESS data in the 150-300 mm class was retrieved.
- ENERGY STAR's position on portable and window fans was not checked against an official page.

## Files

- `notes.md` - this file.
- `compute_benchmarks.py` - all arithmetic; prints the tables above. `benchmarks.json` - its output.
- `downloads/` - the PDFs and pages read, with text extracts and the drawing crops used for dimensions.
