# Published facts: Utilitech WDF9-1 9-in twin window fan (Lowe's item 4872523)

Research date: 2026-12-02. Scope: what is published about the product and its siblings, with sources.
Every fact is tagged:

- **[READ]** I opened the page or document myself and read the text or looked at the drawing.
- **[SNIPPET]** I only saw it in a search-engine result summary. The page itself refused automated access.
- **[DERIVED]** My own arithmetic or measurement on a published drawing. Not a published number.

Lowe's product pages (both URLs), Home Depot, eBay, Walmart, Amazon, DoorDash and Uber Eats all answered
HTTP 403 / bot wall. web.archive.org is not reachable from this machine. So the Lowe's specification table
was never read directly; the Lowe's manual and a Postmates mirror of the Lowe's description were.

## Headline answers

| # | Question | Answer | Tag |
|---|---|---|---|
| 1 | Blade diameter | 8.3 in on the Lowe's spec table, next to "Fan Size (Inches) 9". Field name seen as "fan diameter" in two result summaries and "blade diameter" in one; exact label not confirmed. No metric value anywhere (no 210 mm, no 21 cm). Marketing text says "Twin 9-in blades". | SNIPPET (8.3), READ ("Twin 9-in blades") |
| 2 | Airflow | "3 speed options up to 870 CFM". One number, maximum, no per-speed values, no CFM/W. Stated for the product, never "per fan". | READ (Postmates mirror of Lowe's text), SNIPPET (Lowe's spec "CFM 870") |
| 3 | Reversible how | **Electrically.** Slide switches on the control panel reverse each motor: intake / exhaust / exchange. The unit is not turned around. | READ (Lowe's manual) |
| 4 | Speed and motor | No rpm published for WDF9-1. Sibling listings say 1250 rpm on high, 65 W on high. Lowe's: 65 W, 120 V. No amps. Medium and low rpm not published anywhere. | SNIPPET / READ, see below |
| 5 | Housing | 23.4 in W x 12.3 in H x 3.35 in D (5.43 in over the feet). Opening diameter is not published; the manual's drawing scales to about 250 mm (9.9 in) for the front grille opening. Spiral-rib front grille with a solid centre cap, rectangular-grid rear grille. | READ (dimensions), DERIVED (opening) |
| 6 | Test standard | None stated anywhere. No AMCA 230, no "free air", no DOE reference. | READ (manual), SNIPPET (listing) |
| 7 | Flow direction, blades | Both directions are used (switch). Front (control side) faces indoors. Motor appears to sit at the centre of the front grille, i.e. on the indoor side of the impeller. 6 blades (polypropylene). | READ + DERIVED, see below |

## 1. Blade diameter

- Lowe's spec table: 8.3 in, and separately "Fan Size (Inches) 9". **[SNIPPET]** from results for
  https://www.lowes.com/pd/Utilitech-9-in-3-Speed-Indoor-White-Window-Fan/5005485917 and
  https://www.lowes.com/pd/Utilitech-9-in-120-Volt-3-Speed-Indoor-White-Window-Fan/5005991287.
  The summaries worded it "fan diameter of 8.3 inches" twice and "blade diameter is 8.3 inches" once.
- 8.3 in = 210.8 mm. **[DERIVED]** No metric figure is published. The only metric size in the manual is the
  Spanish title "22.86 CM VENTILADOR PARA VENTANA GEMELO", which is just 9 in converted. **[READ]**
- Lowe's description text: "Twin 9-in blades". **[READ]** via the Postmates mirror (URL in section 2).
- The factory's own listings say only "9 inch". **[READ]**
  https://bailijiantech.en.made-in-china.com/product/CdAnXPoOELhf/China-Ultra-Quiet-9-Reversible-Twin-Window-Fan.html
- So "9 in" is the nominal product size and 8.3 in is the only published figure that looks like a real blade
  measurement. It agrees with the tip diameter used in this study (210.8 mm).

## 2. Airflow

- "Utilitech 9-in 3-speed white indoor window fan provides controlled reversible airflow." /
  "3 speed options up to 870 CFM to customize your airflow." **[READ]** Postmates mirror of the Lowe's listing:
  https://postmates.com/store/lowes-2250-greenway-drive/iVl2sEPiW02Tg7_qxXxTxQ/1f2181a2-ea9f-5e94-a017-4bdce39fb9ca/ec321c0a-ca76-5247-bf2f-4886538bdd6c/c7b49c32-5acb-5104-8732-64e56fe6d460?scats=1f2181a2-ea9f-5e94-a017-4bdce39fb9ca
- Lowe's spec table "CFM 870". **[SNIPPET]**
- Whole unit or per fan: not stated in words. The figure is given once for the product, and the same 870 CFM is
  attached to the factory's other twin units (next bullets), so I read it as the whole twin unit on high.
  Per impeller that is 435 CFM = 0.2053 m3/s. **[DERIVED]**
- No CFM per speed. No CFM/W. 870 / 65 = 13.4 CFM/W for the unit is my arithmetic. **[DERIVED]**
- Same number on siblings:
  - HomePointe WDF9-1D sold as "Foshan Bailijian Technology": "Maximum air volume: 870 CFM". **[SNIPPET]**
    https://business.walmart.com/ip/Foshan-Bailijian-Technology-234591-9-in-3-Speed-Digital-Reversible-Twin-Window-Fan-White/127823202
  - Hampton Bay WDF9-2: "CFM: 870". **[SNIPPET]** https://www.ex-tremes.com/product/hampton-bay-9-in-twin-window-fan/ (timed out)
- A conflicting number for the Hampton Bay WDF9-2 (same housing size): "CFM 363.8", "Input Wattage 80 W",
  65 dBA. **[SNIPPET]** https://www.prairiegrit.com/product/hampton-bay-wdf9-2-9-in-twin-window-fan/ and
  https://www.ebay.com/itm/406183924647 (both 403). Basis unknown. 363.8 is 42 % of 870.
- Independent measurement of the Amazon Basics WDF9-1S (ASIN B07YJCTXN5, same housing drawing as the Utilitech
  manual, 2-speed, not electrically reversible): **754.5 CFM** for the twin unit on high, 68 W on high and
  60.8 W on low, 51.2 dBA, thrust 0.67 N in the table but "1.27 newtons" in the text. **[READ]**
  https://www.techgearlab.com/topics/home/best-window-fan (updated 2025-03-12).
  Method as published: "constructing a CFM test box", "Fans were set to their highest speed, and we sealed gaps
  around the fan", "An anemometer positioned about 23 inches from the bottom of the box recorded airflow in
  ft/min." Box size, area used and number of readings are not given, so treat it as +-25 % at best.
  Per impeller: 377 CFM = 0.178 m3/s. **[DERIVED]**
- Consistency check on that measurement, my arithmetic **[DERIVED]**: the same review's thrust for the whole unit
  (0.67 N or 1.27 N, i.e. 0.33-0.64 N per fan) equals the momentum of the outlet jet, T = rho Q^2 / A for a
  uniform jet. With A between the blade annulus (0.030 m2) and the 250 mm grille opening less the centre cap
  (0.045 m2) this gives 190-330 CFM per fan, below the 377 CFM from the box test. A non-uniform jet lowers it
  further. The two published measurements of the sibling do not agree with each other better than about +-30 %.
- Reviewed.com lists "Low wind speed" as a con of the Hampton Bay WDF9-2, no numbers. **[READ]**
  https://www.reviewed.com/products/hampton-bay-wdf9-2
- Not to be confused with the older Utilitech 9-in fan, model FW23-8HS (Lowe's item 1000024603), listed at
  1200 CFM. **[SNIPPET]** That one is a Midea product (section 4), a different fan.

## 3. Reversing: electrical, by switch

Lowe's manual, title in PDF metadata "WDF9-1 (4872523) Instruction Manual_Update20250902 OK", **[READ]**
https://pdf.lowes.com/productdocuments/addcd81b-1f37-4c8a-8fd8-dafd4fd8ae0b/75507527.pdf
(an earlier revision dated 2024-09-16 with the same operating text:
https://pdf.lowes.com/productdocuments/47c41e63-86c7-4048-807b-94ddcbbdbbec/68695849.pdf). Verbatim:

> ITEM #4872523 MODEL #WDF9-1 — 9 IN TWIN WINDOW FAN

Package contents: "A Extension Panels 2, B Front Grille 1, C Mode Control Switches 2,
D Airflow Direction Switches 1, E Thermostat 1, F Feet 2, G Power Cord with Plug 1".

> NOTICE: The right and left fans can be set and operated independently. Plug it into a 120 V AC electrical outlet.

> Fan modes. The product features three fan modes: H=High airflow, M=Medium airflow, L=Low airflow.

> Airflow direction control. The product features the choice for direction of the airflow. The fans can be set
> to intake, exhaust or exchange air.
> a) To set the fan (s) to exhaust mode (air flowing from indoors to outdoors), move the direction switch (es) (D) to up position.
> b) To set the fan (s) to intake mode, move the direction switch (es) (D) to down position.
> c) To set the fan (s) to exchange mode, move one direction switch (D) to up position, and the other to down position.

Lowe's description: "Independent reversible motor draws in fresh air, exhausts stale air or exchanges air with
outside." **[READ]** (Postmates mirror). Shipt mirror: "Independent motor control for air intake, exhaust or
exchange." **[READ]** https://www.shipt.com/shop/products/599791a4-f460-11f0-88d1-f36786c68e4a

The cover drawing shows two small slide switches between the two speed knobs, with curved arrows between them.
There is no damper or louvre. So each motor runs in both directions and **the blades work in both rotation
directions**. The manual never says which rotation direction goes with which mode.

Sibling Hampton Bay WDF9-2 manual says the same thing with a lever: "Set the individual fan motors on either In
( intake ), Out ( exhaust ) or Exch (exchange) using the control lever." **[READ]**
https://images.homedepot-static.com/catalog/pdfImages/22/223c02a1-3e45-4642-ba94-171735b507ff.pdf

The Amazon Basics WDF9-1S is the exception in the family: one O/H/L switch only, and TechGearLab notes
"Intake and physically rotate fan for Exhaust". **[READ]** Its impeller need not be the same part.

## 4. Speed and motor

| Item | Value | Source | Tag |
|---|---|---|---|
| WDF9-1 power | 65 W, 120 V | Lowe's spec table | SNIPPET |
| WDF9-1 rpm | not published | manual and listing text | READ (absent) |
| WDF9-1 amps | not published; plug fuse is "2.5 Amp, 125 volt" | Lowe's manual | READ |
| HomePointe 9-in digital reversible 3-speed (no model on page) | "High Speed: 65 Watts, RPM For High Speed: 1250, ETL Listed, 120V, 60Hz." | https://mattsonshardware.com/products/digital-reversible-twin-window-fan-3-speed-9-in | READ |
| HomePointe WDF9-1D (Foshan Bailijian), SKU 234591 | 870 CFM, 1250 rpm high, 65 W | Walmart Business URL above | SNIPPET |
| SKU 234591 = model WDF9-1D, UPC 52088089361 | "HP 9\"3SPD Twin Wind Fan" | https://alexsonpa.com/catalog/300515/window | READ |
| HomePointe WDF9-1S (2-speed) | 65 W high, 1250 rpm high | https://alpershardware.com/p/twin-window-fan-052088089378 | SNIPPET |
| WDF9-1S, other aggregators | 1,514 rpm and 1,725 rpm | bizrate / shopzilla | SNIPPET, contradictory, discard |
| Amazon Basics WDF9-1S | "Rated voltage: 120 V~, 60 Hz. Power consumption: 68 W. Net weight: approx. 5.63 lbs (2.56 kg). Dimensions (W x H x D): approx. 23.4 x 12.6 x 5.35\"" | https://m.media-amazon.com/images/I/81vGtZ95YqL.pdf | READ |
| Amazon Basics WDF9-1S measured | 68 W high, 60.8 W low | TechGearLab URL above | READ |
| Bailijian WDF9-1D factory page | "70 W", "6 Blades", "3 Speeds", "Independent Motor", motor "Copper" | made-in-china URL above | READ |
| Bailijian WDF-9D (remote version) | "65 W", "100-240V~ 50/60Hz", "6 PP blades" | https://bailijiantech.en.made-in-china.com/product/VCmQeFxjXpcD/China-Popular-9-Reversible-Twin-Window-Fan-with-Remote-Control.html | READ |
| Hampton Bay WDF9-2 | "65-Watt" in one Home Depot title, "Input Wattage 80 W" in another mirror | search results | SNIPPET |
| eBay listings for WDF9-1 | 63 W, 6 blades, "Blade Length 9 Inches" | search results | SNIPPET |

Caveat on 1250 rpm: essentially the same sentence, "High Speed 65 W, RPM For High Speed 1250, ETL Listed, 120V,
60Hz.", appears on the listing of the older HomePointe FW23-8HS, whose manufacturer is given as "MIDEA INTERNATIONAL
TRADING CO LTD" and whose airflow is given as "Air Volume (CFM) 1762". **[READ]**
https://dkhardware.com/homepointe-fw23-8hs-digital-reversible-twin-window-fan-3-speed-9-in-product-6531841.html
So the 1250 rpm text may have been carried over from the Midea fan when the distributor switched to Bailijian.
FW23-8HS is **not** a Bailijian model. 1250 rpm is plausible for a 4-pole motor at 60 Hz under fan load, but it
is not a verified figure for the WDF9-1. No source gives medium or low rpm.

All wattages are for the whole unit (two motors), so about 32 W electrical per motor on high. Motor type
(shaded-pole or capacitor) is not published.

## 5. Housing

From the Lowe's manual, Fig. 1 **[READ]**: 12.3 in high, 23.4 in wide, 3.35 in deep, 5.43 in deep over the feet,
each extension panel "Pulls out up to 5.5 in." Spanish page: 31.24 cm, 59.43 cm, 8.51 cm, 13.79 cm, 13.97 cm.
Window: "minimum openings of 24.4 in. in width and 13 in. in height", "width approx. 24.4-32 inches".
Free-standing: "minimum distance of 3.9 in. from the wall or other obstacles".
Lowe's description: "Dimensions: 23.4-in W x 3.35-in D x 12.3-in H", "Cord Length: 59-in". **[READ]**

Opening diameter and grille: nothing is published in numbers. Measured on the vector cover drawing of the
manual, scaled by the 23.4 in body width. The 12.3 in height, taken from the top of the control hump to the
bottom edge of the body, then agrees within 0.3 %, so the drawing looks true to scale. **[DERIVED]**, script
`measure_drawing.py`, crops in `downloads/manual_lowes/`:

| Feature | Drawing value |
|---|---|
| Front grille round opening, inner edge | 249-253 mm (9.8-10.0 in) |
| Bezel around each opening, outer | about 274 mm |
| Centre distance between the two fans | about 275 mm |
| Solid blank disc at the centre of the front grille | about 72 mm diameter |
| Three-armed cap around that disc | about 105-115 mm across |
| Intermediate concentric grille ring | about 180 mm diameter |

Line width in the drawing is about 2 mm, and it is an illustration, so allow +-5 mm.
The 250 mm is the grille opening, not necessarily the bore of any ring around the impeller. No source shows
the inside of the housing. If the bore equals the grille opening, the tip gap is about 20 mm, not 8.9 mm.

Grille style **[READ]** (drawings): front grille has many thin spiral ribs running from the centre cap to the
rim, plus one concentric ring; the centre cap is solid and covers roughly the hub area. Rear grille is a
rectangular grid and is domed outward (side view). Manual: "wipe away the dust at the back grille of the fan".
Both grilles and the solid cap restrict flow. No open-area figure is published.
The 2025 manual revision adds: "The fan shall not be modified by users, such as by adding supplemental filters
to fans."

## 6. Test standard

None. The manual has no performance data at all. The listing gives "up to 870 CFM" with no method. No listing
of any sibling mentions AMCA, DOE, "free air" or a test condition. The noise entry on Lowe's ("quiet, 50
decibels or below") is likewise unqualified. **[SNIPPET]**

## 7. Flow direction relative to the motor, and blade count

- Blades: 6 per impeller. Factory page "6 Blades", "6 PP blades" **[READ]**; eBay item specifics 6 **[SNIPPET]**;
  the manual's cover drawing shows six petals behind the grille **[READ]**.
- Which face is indoors: the control side. WDF9-2 manual: "set the fan in the window with front (A) of fan facing
  the INSIDE." **[READ]** The Utilitech has its knobs and switches on the "Front Grille" side as well.
- Motor position: not stated in any text. Two pieces of visual evidence put it at the centre of the FRONT
  grille, i.e. indoors of the impeller: (a) the Utilitech drawing has a solid 72 mm disc with a three-armed
  mount at the centre of the front grille, while the rear grille is an uninterrupted grid; (b) the WDF9-2 cover
  photo shows a vented square motor cover at the centre of each front grille with the blades behind it.
  **[DERIVED]**, medium confidence. Not confirmed by a teardown.
- In the CAD frame the motor shaft enters from -Z. If the motor is on the indoor side, then -Z is indoors and
  +Z (closed hub face) is outdoors. Exhaust mode then moves air toward +Z and intake mode toward -Z.
  **[DERIVED]** from the point above.
- Rotation direction in each mode: not published.

## Who makes it

Not stated in the Lowe's manual ("Printed in China"; trademark owner "LF, LLC"). Evidence for Foshan Bailijian
Technology Co., Ltd. (trademarks "Baili, Homeritz"): the WDF9-x model family is listed under that company name
(WDF9-1D on its own made-in-china page **[READ]**, WDF9-1S and WDF9-1D on Walmart / Google Shopping
**[SNIPPET]**); the Amazon Basics WDF9-1S manual uses the same housing drawing as the Utilitech manual
**[READ]**; the Hampton Bay WDF9-2 manual has the same 23.4 x 12.3 in body **[READ]**.

## Could not determine

- The exact Lowe's field label for the 8.3 in value, and anything else in the Lowe's spec table beyond what
  search summaries showed (pages return 403).
- CFM at medium and low, rpm at any speed for the WDF9-1 itself, amps, motor type.
- Whether 870 CFM is a measurement at all, and under what conditions.
- The basis of the 363.8 CFM figure for the WDF9-2.
- Inner bore of the housing around the impeller, tip clearance, grille open area.
- Rotation direction for intake and for exhaust.
- Whether the WDF9-1 impeller is the same part as in the WDF9-1S / WDF9-1D / WDF9-2.

## Files

- `downloads/manual_lowes/75507527.pdf` Lowe's manual (2025-09-02), text in `manual_raw.txt`, drawing crops `crop_*.png`
- `downloads/lowes_68695849/68695849.pdf` Lowe's manual, earlier revision (2024-09-16)
- `downloads/amazon_wdf9_1s/81vGtZ95YqL.pdf` Amazon Basics WDF9-1S manual
- `downloads/hd_wdf9_2/hd_manual.pdf` Hampton Bay / Home Depot WDF9-2 manual, `cover_crop-01.png` product photo
- `measure_drawing.py` pixel measurements on the cover drawing (`python3 measure_drawing.py downloads/manual_lowes/crop_cover-1.png`)
