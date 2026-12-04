#!/usr/bin/env python3
"""Flow numbers Q/(n D^3) of real window, box, portable and wall propeller fans.

All input numbers are transcribed from the sources named in each record (see notes.md for what was read
and how). Run:  python3 compute_windowfans.py   -> writes fans.json and stats.json next to this file.

read codes
  pdf      : I downloaded the PDF and read its text (and, for KDK, the drawing and one table as an image)
  html     : I downloaded the raw page and parsed the table myself
  fetch    : the page was opened with the page-fetch tool, which returns an extract written by a small model;
             numbers are as quoted by that tool, I did not see the raw page
  snippet  : seen only in a search-engine summary
  prior    : read by the earlier research agents (analysis/research_specs), not re-read here
"""
import json
import math
import os
import statistics

CFM = 0.3048 ** 3 / 60.0          # m3/s per CFM
D0 = 0.2108                        # m, this study's impeller
RPM0 = 1250.0
ND3_0 = RPM0 / 60.0 * D0 ** 3      # 0.19515 m3/s
CFM_TARGET = 435.0
FN_TARGET = CFM_TARGET * CFM / ND3_0

AK = "https://www.airkinglimited.com/wp-content/uploads/2020/09/"
AK_CAT = AK + "IndustrialCatalog1.pdf"
AK_METHOD = ("AMCA 230-99 (airflow CALCULATED from thrust with the withdrawn 1999 formula); stated on every "
             "table of the maker's catalogue and on its window-fan product page")
KDK = "https://www.kdk-mea.com/wp-content/uploads/2025/04/Wall-Mount-Type.pdf"
KDK_METHOD = ("AMCA Certified Ratings (Publications 211 and 311): chamber test, installation type A, free inlet "
              "and free outlet, at 0 in. static pressure; RPM stated at 0 in.; ")
CAP = "https://www.captiveaire.com/CatalogContent/Fans/exh_wp/performance/model%sratable.asp"
IL_HD = "https://images.homedepot-static.com/catalog/pdfImages/17/17333aad-ebb1-4797-97c9-fbb7c36a360c.pdf"
IL_LOWES = "https://pdf.lowes.com/productdocuments/5fd784e7-b9ef-41ca-bc56-a0c3d572f1fd/71540727.pdf"
IL_ZORO = ("https://zoro.com/static/cms/enhanced_pdf/"
           "TLM%20International%20Inc%20dba%20Dr%20Heater%20USA_ILG8SF12VxxST.pdf")
SP_HCM = "https://statics.solerpalau.com/media/import/documentation/EN_HCM-N.pdf"
SP_HV = "https://statics.solerpalau.com/media/import/documentation/EN_HV.pdf"
TGL = "https://www.techgearlab.com/topics/home/best-window-fan"

R = []


def add(product, group, url, read, d_mm, d_basis, rpm, cfm, method, watts=None, note="", solid=None,
        impellers=1, condition=""):
    """cfm is the published figure; impellers = number of impellers it is divided by."""
    R.append(dict(product=product, group=group, source_url=url, read=read, diameter_mm=d_mm,
                  diameter_basis=d_basis, rpm=rpm, cfm_published=cfm, impellers_sharing_cfm=impellers,
                  cfm_method=method, electrical_W=watts, condition=condition, note=note, solid=solid))


IN = 25.4
NOM = "nominal 'blade size' in the maker's table"

# ---------------------------------------------------------------- 1. window and box fans, maker's figures
add("Air King 9155, 16 in window fan (reversible, ABS blade, PSC motor)", "window_box_maker",
    AK + "9155Spec1.pdf", "pdf", 16 * IN, NOM, 1370, 2470, AK_METHOD, 90,
    "Spec sheet (updated 3-23): CFM 2470/1700/1360, RPM 1370/1140/855, W 90/65/52. The same maker's "
    "catalogue prints 2210/1840/1325 CFM for this model (flow number 0.68).", condition="high")
add("Air King 9155, 16 in window fan", "window_box_maker", AK + "9155Spec1.pdf", "pdf", 16 * IN, NOM,
    855, 1360, AK_METHOD, 52, condition="low")
add("Air King 9166, 20 in whole-house window fan (reversible, steel blade, PSC motor)", "window_box_maker",
    AK + "9166Spec1.pdf", "pdf", 20 * IN, NOM, 1600, 3560, AK_METHOD, 170,
    "Spec sheet (updated 1-24): CFM 3560/3120/2510, RPM 1600/1450/1100, W 170/145/115.", condition="high")
add("Air King 9166, 20 in whole-house window fan", "window_box_maker", AK + "9166Spec1.pdf", "pdf",
    20 * IN, NOM, 1100, 2510, AK_METHOD, 115, condition="low")
add("Air King 9723, 20 in box fan", "window_box_maker", "https://www.airkinglimited.com/?p=961", "pdf+fetch",
    20 * IN, NOM, 1220, 2163, AK_METHOD, 105,
    "CFM 2163/1900/1463 read in the catalogue PDF; RPM 1220/1075/855 and W 105/87/65 from the maker's "
    "product page through the page-fetch tool (the spec-sheet PDF itself returned a bot wall).",
    condition="high", solid=False)
add("Shop-Vac Shop-Air 9 in twin window fan, IF 300 CFM is the whole unit", "window_box_maker",
    "https://www.shopvac.com/collections/air-movers/products/shop-air-9-twin-window-fan", "fetch",
    9 * IN, "nominal size in the product name", 2000, 300, "not stated", None,
    "'high (300 CFM, 2000 RPM) and low (250 CFM, 1300 RPM)'. Not stated whether per fan or per unit.",
    impellers=2, condition="high", solid=False)
add("Shop-Vac Shop-Air 9 in twin window fan, IF 300 CFM is per fan", "window_box_maker",
    "https://www.shopvac.com/collections/air-movers/products/shop-air-9-twin-window-fan", "fetch",
    9 * IN, "nominal size in the product name", 2000, 300, "not stated", None,
    "Same listing, other reading. Low speed: 250 CFM at 1300 RPM gives 0.23 (unit) or 0.46 (per fan), so "
    "the two published points do not follow the fan laws.", impellers=1, condition="high", solid=False)
add("HomePointe FW23-8HS 9 in twin window fan (Midea), taken as the whole unit", "window_box_maker",
    "https://dkhardware.com/homepointe-fw23-8hs-digital-reversible-twin-window-fan-3-speed-9-in-product-6531841.html",
    "fetch", 9 * IN, "'Fan diameter (in.) 9' on the listing", 1250, 1762, "not stated", 65,
    "'Air Volume (CFM) 1762', 'RPM For High Speed 1250', 'High Speed 65 W'. Not a through-flow: the jet "
    "would carry about 51 W of kinetic power out of 65 W drawn.", impellers=2, condition="high", solid=False)
add("Utilitech WDF9-1 / HomePointe WDF9-1D 9 in twin window fan (the fan of this study), whole unit",
    "window_box_maker", "see ../research_specs/notes.md", "prior", 8.3 * IN,
    "Lowe's spec table 8.3 in (search summary)", 1250, 870, "not stated", 65,
    "870 CFM from the Lowe's text; 1250 RPM only from sibling listings.", impellers=2, condition="high",
    solid=False)
add("EZ-Chill 9 in twin window fan, taken as the whole unit", "window_box_maker",
    "https://www.desertcart.ni/products/739918889-ez-chill-9-inch-twin-window-fan-with-manual-reversible",
    "snippet", 9 * IN, "'Blade length 9 Inches' (search summary)", 2884, 272, "not stated", None,
    "Search summary only; the page answered HTTP 403.", impellers=2, condition="high", solid=False)
add("Princess Auto BP6-9 twin window fan (8.5 in blade, 6 blades), taken as the whole unit",
    "window_box_maker", "https://www.princessauto.com/en/product/PA0008912396", "snippet", 8.5 * IN,
    "'8-1/2 inch blade diameter' (search summary)", 1350, 1216, "not stated", None,
    "Search summary only; the page answered HTTP 404 to me.", impellers=2, condition="high", solid=False)

# ---------------------------------------------------------------- 2. independent measurement
add("Air King 9166F 20 in window fan, MEASURED by TechGearLab (test box + one anemometer)",
    "independent_measurement", TGL, "fetch", 20 * IN, NOM, 1600, 1728.6,
    "review site's own 'CFM test box': fan on high, gaps sealed, 'An anemometer positioned about 23 inches "
    "from the bottom of the box recorded airflow in ft/min'; box size and area not given", None,
    "RPM is the maker's figure, not measured by the reviewer. Maker's rating for the same fan: 3560 CFM, "
    "so measured / rated = 0.49.", condition="high", solid=False)
add("Amazon Basics WDF9-1S 9 in twin, MEASURED by TechGearLab, whole unit; RPM ASSUMED 1250",
    "independent_measurement", TGL, "fetch", 8.3 * IN, "taken from the Utilitech sibling (not published)",
    1250, 754.5, "same test box; RPM is NOT published for this model", 68,
    "Flow number is conditional on an unverified speed. The same review lists the identical 754.5 CFM for "
    "the Bionaire 8.5 in twin; also Holmes 8 in twin 592.1, Genesis A1 668.5, Holmes digital 477.5, "
    "Vornado Transom 248.3, Sharper Image 162.4 CFM. No RPM for any of them.", impellers=2,
    condition="high", solid=False)

# ---------------------------------------------------------------- 3. portable circulating fans
for name, d, rows, url, rd in [
    ("Air King 9525, 9 in pivot fan (PP blade, 1/100 HP PSC)", 9, [(2235, 435, 28, "high"), (1775, 365, 20, "low")],
     AK + "9525Spec1.pdf", "pdf"),
    ("Air King 9530, 9 in high-performance pivot fan (PP blade, 1/50 HP PSC)", 9,
     [(2100, 700, 58, "high"), (1500, 520, 45, "low")], AK + "9530Spec1.pdf", "pdf"),
    ("Air King 9212 / 9312, 12 in pivoting floor fan (steel blade, 1/25 HP)", 12,
     [(1545, 1360, 85, "high"), (900, 1010, 64, "low")], AK + "9212Spec1.pdf", "pdf"),
    ("Air King 9102, 12 in oscillating table fan (PP blade)", 12, [(1450, 930, 39, "high")],
     AK + "9102Spec1.pdf", "pdf"),
    ("Air King 9012, 12 in oscillating wall fan (PP blade)", 12, [(1470, 940, 51, "high")],
     AK + "9012Spec1.pdf", "pdf"),
    ("Air King 9214 / 9314, 14 in pivoting floor fan (1/20 HP)", 14, [(1498, 1650, 63, "high")], AK_CAT, "pdf"),
    ("Air King 9106, 16 in oscillating table fan", 16, [(1545, 1710, 77, "high")], AK + "9106Spec1.pdf", "pdf"),
    ("Air King 9126, 16 in oscillating pedestal fan", 16, [(1450, 1580, 70, "high")], AK + "9126Spec1.pdf", "pdf"),
    ("Air King 9119, 18 in oscillating pedestal fan", 18, [(1100, 1950, 95, "high")], AK + "9119Spec1.pdf", "pdf"),
    ("Air King 9018, 18 in oscillating wall fan", 18, [(1100, 1955, 85, "high")], AK + "9018Spec1.pdf", "pdf"),
    ("Air King 9218 / 9219 / 9318, 18 in pivoting fan (1/6 HP)", 18, [(1500, 3190, 180, "high")], AK_CAT, "pdf"),
    ("Air King 9220 / 9420 family, 20 in fan (1/6 HP)", 20, [(1500, 3670, 184, "high")], AK_CAT, "pdf"),
    ("Air King 9500, 20 in deluxe pivot fan (PP blade, 1/22 HP)", 20, [(1137, 2470, 129, "high")],
     AK + "9500Spec1.pdf", "pdf"),
    ("Air King 24 in industrial, 1/4 HP (9124 family)", 24, [(1060, 5130, 252, "high")], AK_CAT, "pdf"),
    ("Air King 24 in industrial, 1/3 HP (9171 family)", 24, [(1054, 5770, 332, "high")], AK_CAT, "pdf"),
    ("Air King 30 in industrial, 1/4 HP (9130 family)", 30, [(1040, 7400, 255, "high")], AK_CAT, "pdf"),
    ("Air King 30 in industrial, 1/3 HP (9170 family)", 30, [(1075, 8780, 308, "high")], AK_CAT, "pdf"),
]:
    for rpm, cfm, w, cond in rows:
        add(name, "portable_maker", url, rd, d * IN, NOM, rpm, cfm, AK_METHOD, w, condition=cond)

add("Vornado 533 compact air circulator (7.17 in blade)", "portable_maker",
    "https://www.dkhardware.com/vornado-cr1-0116-25-533l-compact-air-circulator-120-v-717-in-dia-blade-3-speed-2200-rpm-speed-283-cfm-air-product-6549871.html",
    "fetch", 7.17 * IN, "'Blade Diameter 7.17 in' on the listing", 2200, 283, "not stated", 62,
    "Distributor listing: 283 cfm, 2200 rpm, 62 W. A search summary of another listing gives 293 CFM at "
    "2225 RPM and 156 CFM at 1150 RPM (flow numbers 0.62 and 0.64).", condition="high", solid=False)
add("Vornado 683 pedestal circulator (8.98 in blade), OLDER distributor figures", "portable_maker",
    "https://www.globalindustrial.com/p/cr1-0226-06-mid-size-pedestal-air-circulator-120v-black", "snippet",
    8.98 * IN, "'Blade Diameter 8.98' on vornado.com (fetch)", 1570, 389, "not stated", None,
    "'RPM 1000/1570', 'CFM 241/304/389' in a search summary; the page answered HTTP 403.", condition="high",
    solid=False)
add("Vornado 683 pedestal circulator (8.98 in blade), CURRENT maker figure", "portable_maker",
    "https://vornado.com/products/683-medium-pedestal-air-circulator", "fetch+snippet", 8.98 * IN,
    "'Blade Diameter 8.98' on vornado.com (fetch)", 1570, 899, "not stated", 65,
    "vornado.com: 'Air Volume (CFM) 899/732/484', 'Watts 65/46/40', no RPM. RPM 1570 comes from the "
    "distributor summary above. Same fan, 2.3 times the older figure: a change of rating method, not of fan.",
    condition="high", solid=False)

# ---------------------------------------------------------------- 4. wall / window propeller exhaust fans
# KDK (Panasonic Ecology Systems), catalogue K-AMCA008A1, February 2023. D = dimension A of the catalogue,
# drawn as a diameter across the blade tips.
KDK_ROWS = [
    # model, D mm, housing, [(Hz, cfm, rpm, W_amca)]
    ("15AAQ1", 150, "automatic shutter", [(60, 157, 1533, 20.6), (50, 154, 1453, 20.1)]),
    ("20ASB", 200, "metal, backdraft damper", [(60, 330, 1358, 25.5), (50, 296, 1252, 22.4)]),
    ("25ASB", 250, "metal, backdraft damper", [(60, 522, 1277, 35.5), (50, 486, 1194, 35.1)]),
    ("30ASB", 300, "metal, backdraft damper", [(60, 637, 1088, 39.8), (50, 706, 1175, 38.1)]),
    ("20AUA", 223, "automatic shutter, 'silent stream' blade", [(60, 370, 1430, 23.5), (50, 339, 1303, 23.0)]),
    ("25AUA", 273, "automatic shutter, 'silent stream' blade", [(60, 542, 1387, 33.2), (50, 542, 1252, 31.0)]),
    ("30AUA", 317, "automatic shutter, 'silent stream' blade", [(60, 655, 938, 35.3), (50, 696, 964, 34.8)]),
    ("20AUH", 200, "automatic shutter", [(60, 355, 1410, 32.4)]),
    ("25AUH", 250, "automatic shutter", [(60, 514, 1200, 37.8)]),
    ("30AUH 11", 300, "automatic shutter", [(60, 572, 856, 37.0)]),
    ("20AUHT", 200, "automatic shutter", [(60, 356, 1343, 24.5), (50, 338, 1234, 23.5)]),
    ("25AUHT", 250, "automatic shutter", [(60, 515, 1113, 34.3), (50, 527, 1143, 35.2)]),
    ("30AUHT", 300, "automatic shutter", [(60, 586, 874, 40.4), (50, 624, 935, 41.5)]),
    ("20ALA", 223, "inlet louvre grille + shutter", [(60, 334, 1398, 23.5), (50, 301, 1278, 23.0)]),
    ("25ALA", 273, "inlet louvre grille + shutter", [(60, 471, 1224, 33.2), (50, 482, 1217, 32.1)]),
    ("30ALA", 317, "inlet louvre grille + shutter", [(60, 510, 867, 35.3), (50, 571, 896, 35.3)]),
    ("20ALH", 200, "inlet grille + damper", [(60, 328, 1385, 32.8)]),
    ("25ALH", 250, "inlet grille + damper", [(60, 420, 1097, 37.5)]),
    ("30ALF 11", 300, "inlet grille + damper", [(60, 447, 746, 37.1)]),
    ("20ALHT", 200, "inlet grille + damper", [(60, 327, 1277, 24.2), (50, 300, 1228, 23.5)]),
    ("25ALHT", 250, "inlet grille + damper", [(60, 465, 1116, 40.0), (50, 468, 1152, 35.2)]),
    ("30ALFT", 300, "inlet grille + damper", [(60, 503, 833, 42.0), (50, 571, 921, 44.3)]),
]
for model, d, housing, rows in KDK_ROWS:
    for hz, cfm, rpm, w in rows:
        add("KDK %s wall-mount ventilating fan (%s)" % (model, housing), "wall_amca", KDK, "pdf", d,
            "catalogue dimension A, drawn across the blade tips", rpm, cfm,
            KDK_METHOD + "rating includes the " + housing.split(",")[-1].strip(), w, condition="%d Hz" % hz)

# KDK reversible series, same catalogue, NOT under the AMCA seal: "representative characteristic value at
# 220 V", "RPM data is for reference only".
KDK_REV = [
    ("20RGF", 200, [("exhaust", 50, 20, 1290, 580), ("intake", 50, 16, 1100, 405),
                    ("exhaust", 60, 25, 1440, 650), ("intake", 60, 17, 1170, 355)]),
    ("25RGF", 250, [("exhaust", 50, 29, 1120, 945), ("intake", 50, 20, 900, 640)]),
    ("30RGF", 300, [("exhaust", 50, 31, 990, 1165), ("intake", 50, 24, 905, 800)]),
    ("20RLF (louvre)", 200, [("exhaust", 50, 20, 1275, 546), ("intake", 50, 17, 1225, 385)]),
    ("25RLF (louvre)", 250, [("exhaust", 50, 29, 1060, 876), ("intake", 50, 20, 1020, 570)]),
    ("30RLE (louvre)", 300, [("exhaust", 50, 31, 876, 990), ("intake", 50, 24, 850, 730)]),
]
for model, d, rows in KDK_REV:
    for direction, hz, w, rpm, cmh in rows:
        add("KDK %s REVERSIBLE wall-mount fan, %s" % (model, direction), "wall_reversible", KDK, "pdf", d,
            "catalogue dimension A, drawn across the blade tips", rpm, cmh / 3600.0 / CFM,
            "maker's specification table, not under the AMCA seal: 'representative characteristic value at "
            "220V', 'RPM data is for reference only'", w, condition="%d Hz, %s" % (hz, direction))

# CaptiveAire wall propeller exhaust fans (URL path exh_wp), AMCA certified, maximum-rpm row
for model, cfm, bhp, tip in [("10", 841, 0.08, 4058), ("12", 1489, 0.25, 4869), ("16", 3555, 0.50, 6493),
                             ("18", 5233, 0.75, 7304)]:
    d_in = tip / (math.pi * 1550) * 12.0
    add("CaptiveAire wall propeller exhaust fan, size %s (belt drive)" % model, "wall_amca", CAP % model,
        "html", d_in * IN, "derived from the 'Tip Speed' column (%d ft/min at 1550 rpm)" % tip, 1550, cfm,
        "'Performance shown is certified for installation type A: Free inlet, Free outlet', includes the "
        "back guard; 'The AMCA Certified Ratings Seal applies to the maximum rpm only'; 0.000 in. column",
        None, "Shaft power at this point %.2f BHP (%.0f W). The page shows only the table; that it is a wall "
        "propeller fan is taken from the URL path." % (bhp, bhp * 745.7), condition="max rpm")

# iLiving shutter exhaust fans (owner's manuals)
IL = "'CFM Air Delivery @ Static Pressure 0.00\"' in the owner's manual; test standard not stated (UL 705 only)"
for model, d, hp, rpm, cfm, url in [
    ("ILG8SF7V", 7, "1/25", 1550, 242, IL_HD), ("ILG8SF10V", 10, "1/25", 1550, 600, IL_HD),
    ("ILG8SF12V", 12, "1/20", 1625, 772, IL_HD), ("ILG8SF16V", 16, "1/20", 1550, 1200, IL_HD),
    ("ILG8SF18V", 18, "1/15", 1075, 1736, IL_HD), ("ILG8SF20V", 20, "1/4", 1075, 3368, IL_HD),
    ("ILG8SF10S-CR", 10, "1/20", 1550, 652, IL_LOWES), ("ILG8SF12S-CR", 12, "1/8", 1625, 900, IL_LOWES),
    ("ILG8SF16S-CR", 16, "1/6", 1625, 2052, IL_LOWES),
]:
    add("iLiving %s %d in shutter exhaust fan (%s HP)" % (model, d, hp), "wall_catalogue", url, "pdf", d * IN,
        "'Prop. Dia.' column", rpm, cfm, IL, None, condition="0.00 in.")
add("iLiving ILG8SF10V-1 10 in shutter fan with speed controller", "wall_catalogue", IL_ZORO, "pdf", 10 * IN,
    "model size", 1650, 820, "manual 'Product Specifications'; static pressure and standard not stated", 65,
    "Same 10 in size as ILG8SF10V (600 CFM at 1550 RPM in the other manual).", condition="rated")
add("iLiving ILG8SF12V-1 12 in shutter fan with speed controller", "wall_catalogue", IL_ZORO, "pdf", 12 * IN,
    "model size", 1650, 960, "manual 'Product Specifications'; static pressure and standard not stated", 65,
    condition="rated")

# Soler & Palau wall or window extract fans
SPM = "catalogue 'Maximum airflow'; test standard not stated on this sheet"
for model, d, rpm, m3h, w in [("HCM-150 N", 150, 1900, 220, 25), ("HCM-180 N", 180, 1950, 450, 28),
                              ("HCM-225 N", 225, 1350, 600, 28)]:
    add("Soler & Palau %s wall or window extract fan (plastic, automatic shutter, guards)" % model,
        "wall_catalogue", SP_HCM, "pdf", d, "nominal size in the model name; impeller not dimensioned", rpm,
        m3h / 3600.0 / CFM, SPM, w, condition="50 Hz")
for model, d, rpm, ex, intake, w in [("HV-150", 150, 2350, 238, None, 30), ("HV-230", 230, 1140, 489, 296, 28),
                                     ("HV-300", 300, 1150, 1100, 700, 62)]:
    add("Soler & Palau %s wall or window fan (shutter, grilles), extraction" % model, "wall_catalogue", SP_HV,
        "pdf", d, "'3 diameters: 150, 230 and 300 mm'; impeller not dimensioned", rpm, ex / 3600.0 / CFM,
        "catalogue 'Airflow rate, Extraction, High speed'; test standard not stated on this sheet", w,
        condition="50 Hz, extract")
    if intake:
        add("Soler & Palau %s REVERSIBLE wall or window fan, intake (reversed)" % model, "wall_reversible",
            SP_HV, "pdf", d, "'3 diameters: 150, 230 and 300 mm'; impeller not dimensioned", rpm,
            intake / 3600.0 / CFM, "catalogue 'Airflow rate, Intake'; only one speed is listed for both "
            "directions; test standard not stated on this sheet", w, condition="50 Hz, intake")

add("Havells Ventilair DX 200 mm domestic exhaust fan (5 plastic blades)", "wall_catalogue",
    "https://havells.com/havells_studio/ventilair-dx-domestic-exhaust-fan-fhvvedxblk08.html", "fetch", 200,
    "'Sweep size 200 mm'", 1350, 520 / 3600.0 / CFM, "maker's page 'Air delivery'; standard not stated", 32,
    condition="rated", solid=False)

# ------------------------------------------------------------------------------------------- arithmetic
for r in R:
    D = r["diameter_mm"] / 1000.0
    n = r["rpm"] / 60.0
    q = r["cfm_published"] * CFM / r["impellers_sharing_cfm"]
    fn = q / (n * D ** 3)
    r["diameter_mm"] = round(r["diameter_mm"], 1)
    r["cfm_published"] = round(r["cfm_published"], 1)
    r["cfm_per_impeller"] = round(r["cfm_published"] / r["impellers_sharing_cfm"], 1)
    r["flow_m3s_per_impeller"] = round(q, 4)
    r["flow_number"] = round(fn, 3)
    amca99 = r["cfm_method"].startswith("AMCA 230-99")
    r["flow_number_if_1999_thrust_formula_is_corrected"] = round(fn / math.sqrt(2.0), 3) if amca99 else None
    r["scaled_cfm_per_impeller_at_210p8mm_1250rpm"] = round(fn * ND3_0 / CFM)
    r["scaled_cfm_per_pair"] = round(2 * fn * ND3_0 / CFM)
    r["rpm_needed_for_435_cfm_per_impeller"] = round(RPM0 * FN_TARGET / fn)
    # least kinetic power a jet of this flow can carry: uniform velocity over the whole tip-diameter disc
    area = math.pi * D ** 2 / 4.0
    pj = 0.5 * 1.2 * q ** 3 / area ** 2
    r["jet_kinetic_power_W_min"] = round(pj, 2)
    if r["electrical_W"]:
        r["jet_power_share_of_electrical_input"] = round(pj / (r["electrical_W"] / r["impellers_sharing_cfm"]), 3)
    else:
        r["jet_power_share_of_electrical_input"] = None
    r["use_in_statistics"] = r["condition"] != "low"
    if r["solid"] is None:
        r["solid"] = r["read"] in ("pdf", "html")
    r["all_three_numbers_read_directly_by_me"] = r.pop("solid")


def rng(rows):
    v = sorted(x["flow_number"] for x in rows)
    return dict(n=len(v), min=v[0], median=round(statistics.median(v), 3), max=v[-1]) if v else None


def sel(pred):
    return [x for x in R if x["use_in_statistics"] and pred(x)]


def share(rows):
    v = sorted(x["jet_power_share_of_electrical_input"] for x in rows
               if x["jet_power_share_of_electrical_input"] is not None)
    return dict(n=len(v), min=v[0], median=round(statistics.median(v), 3), max=v[-1]) if v else None


def scaled(fn):
    return dict(flow_number=round(fn, 3), cfm_per_impeller=round(fn * ND3_0 / CFM),
                cfm_per_pair=round(2 * fn * ND3_0 / CFM), rpm_for_435=round(RPM0 * FN_TARGET / fn))


S = dict(
    constants=dict(D_m=D0, rpm=RPM0, nD3_m3s=round(ND3_0, 5), nD3_cfm=round(ND3_0 / CFM, 1),
                   flow_number_for_435_cfm=round(FN_TARGET, 3)),
    counts=dict(records=len(R), read_directly=sum(1 for x in R if x["all_three_numbers_read_directly_by_me"]),
                distinct_products_read_directly=len({x["product"] for x in R
                                                    if x["all_three_numbers_read_directly_by_me"]})),
    air_king_window_box_high=rng(sel(lambda x: x["product"].startswith("Air King 9") and
                                     x["group"] == "window_box_maker" and x["condition"] == "high")),
    air_king_portable_high=rng(sel(lambda x: x["group"] == "portable_maker" and "Air King" in x["product"]
                                   and x["condition"] == "high")),
    air_king_all_high=rng(sel(lambda x: "Air King" in x["product"] and x["group"] != "independent_measurement"
                              and x["condition"] == "high")),
    kdk_amca_20cm=rng(sel(lambda x: x["group"] == "wall_amca" and "KDK 20" in x["product"]
                          and x["diameter_mm"] == 200)),
    kdk_amca_25cm=rng(sel(lambda x: x["group"] == "wall_amca" and "KDK 25" in x["product"]
                          and x["diameter_mm"] == 250)),
    kdk_amca_30cm=rng(sel(lambda x: x["group"] == "wall_amca" and "KDK 30" in x["product"]
                          and x["diameter_mm"] == 300)),
    kdk_amca_silent_stream_223_317=rng(sel(lambda x: x["group"] == "wall_amca" and "KDK" in x["product"]
                                           and x["diameter_mm"] in (223, 273, 317))),
    kdk_amca_all=rng(sel(lambda x: x["group"] == "wall_amca" and "KDK" in x["product"])),
    captiveaire_amca=rng(sel(lambda x: "CaptiveAire" in x["product"])),
    iliving=rng(sel(lambda x: "iLiving" in x["product"])),
    iliving_7_to_12in=rng(sel(lambda x: "iLiving" in x["product"] and x["diameter_mm"] <= 305)),
    sp_extract=rng(sel(lambda x: "Soler" in x["product"] and x["group"] == "wall_catalogue")),
    reversible_exhaust=rng(sel(lambda x: x["group"] == "wall_reversible" and "exhaust" in x["condition"])),
    reversible_intake=rng(sel(lambda x: x["group"] == "wall_reversible" and "intake" in x["condition"])),
    wall_fans_190_to_260mm_read_directly=rng(sel(lambda x: x["group"] in ("wall_amca", "wall_catalogue")
                                                 and 190 <= x["diameter_mm"] <= 260
                                                 and x["all_three_numbers_read_directly_by_me"])),
    all_read_directly=rng(sel(lambda x: x["all_three_numbers_read_directly_by_me"])),
    at_or_above_1p05=[dict(product=x["product"], condition=x["condition"], flow_number=x["flow_number"],
                           read=x["read"], cfm_method=x["cfm_method"][:60],
                           jet_power_share_of_electrical_input=x["jet_power_share_of_electrical_input"])
                      for x in R if x["flow_number"] >= FN_TARGET - 0.001],
    jet_power_share_chamber_rated_kdk=share(sel(lambda x: x["group"] == "wall_amca" and "KDK" in x["product"])),
    jet_power_share_kdk_20cm=share(sel(lambda x: x["group"] == "wall_amca" and "KDK 20" in x["product"]
                                       and x["diameter_mm"] == 200)),
    jet_power_share_sp_havells=share(sel(lambda x: x["group"] == "wall_catalogue" and
                                         ("Soler" in x["product"] or "Havells" in x["product"]))),
    jet_power_share_air_king_as_rated=share(sel(lambda x: "Air King" in x["product"] and
                                                x["group"] != "independent_measurement")),
    between_0p90_and_1p05=[dict(product=x["product"], condition=x["condition"], flow_number=x["flow_number"],
                                read=x["read"]) for x in R if 0.90 <= x["flow_number"] < FN_TARGET],
    scaling_examples={k: scaled(v) for k, v in [
        ("this study, CFD", 0.42), ("this study, blade theory", 0.48), ("published 435 CFM", FN_TARGET)]},
)



def cls(rows, corrected=False):
    key = "flow_number_if_1999_thrust_formula_is_corrected" if corrected else "flow_number"
    v = sorted(x[key] for x in rows)
    if not v:
        return None
    lo, med, hi = v[0], statistics.median(v), v[-1]
    return dict(n=len(v), flow_number=[round(lo, 3), round(med, 3), round(hi, 3)],
                cfm_per_impeller=[round(f * ND3_0 / CFM) for f in (lo, med, hi)],
                cfm_per_pair=[round(2 * f * ND3_0 / CFM) for f in (lo, med, hi)],
                rpm_for_435=[round(RPM0 * FN_TARGET / f) for f in (lo, med, hi)])


AKW = sel(lambda x: x["product"].startswith("Air King 9") and x["group"] == "window_box_maker")
AKP = sel(lambda x: x["group"] == "portable_maker" and "Air King" in x["product"])
S["classes_low_median_high"] = {
    "A1 Air King window and box fans, as rated (AMCA 230-99)": cls(AKW),
    "A2 same, 1999 thrust formula corrected (divide by 1.414)": cls(AKW, True),
    "A3 Air King 9166F as measured by TechGearLab (box + anemometer)": cls(sel(
        lambda x: x["group"] == "independent_measurement" and "9166F" in x["product"])),
    "B1 Air King portable fans 9-30 in, as rated (AMCA 230-99)": cls(AKP),
    "B2 same, 1999 thrust formula corrected": cls(AKP, True),
    "B3 Air King 9 in pivot fans 9525 and 9530, as rated": cls(sel(
        lambda x: "Air King 95" in x["product"] and "9 in" in x["product"])),
    "B4 Air King 9 in pivot fans, corrected": cls(sel(
        lambda x: "Air King 95" in x["product"] and "9 in" in x["product"]), True),
    "C1 KDK 200 mm, AMCA-certified chamber rating": cls(sel(
        lambda x: x["group"] == "wall_amca" and "KDK" in x["product"] and x["diameter_mm"] == 200)),
    "C2 KDK 250 mm, AMCA-certified": cls(sel(
        lambda x: x["group"] == "wall_amca" and "KDK" in x["product"] and x["diameter_mm"] == 250)),
    "C3 KDK 300 mm, AMCA-certified": cls(sel(
        lambda x: x["group"] == "wall_amca" and "KDK" in x["product"] and x["diameter_mm"] == 300)),
    "C4 KDK 223-317 mm 'silent stream' wheels, AMCA-certified": cls(sel(
        lambda x: x["group"] == "wall_amca" and "KDK" in x["product"] and x["diameter_mm"] in (223, 273, 317))),
    "C5 CaptiveAire 10-18 in belt-drive wall propeller fans, AMCA-certified": cls(sel(
        lambda x: "CaptiveAire" in x["product"])),
    "D1 iLiving shutter fans 7-12 in, catalogue": cls(sel(
        lambda x: "iLiving" in x["product"] and x["diameter_mm"] <= 305)),
    "D2 Soler & Palau wall/window fans 150-300 mm, extract, catalogue": cls(sel(
        lambda x: "Soler" in x["product"] and x["group"] == "wall_catalogue")),
    "D3 Havells 200 mm, catalogue": cls(sel(lambda x: "Havells" in x["product"])),
    "E1 reversible wall fans, exhaust direction (KDK)": cls(sel(
        lambda x: x["group"] == "wall_reversible" and "exhaust" in x["condition"])),
    "E2 reversible wall fans, intake direction (KDK, S&P)": cls(sel(
        lambda x: x["group"] == "wall_reversible" and "intake" in x["condition"])),
    "F wall and window propeller fans 190-260 mm, all read directly": cls(sel(
        lambda x: x["group"] in ("wall_amca", "wall_catalogue") and 190 <= x["diameter_mm"] <= 260
        and x["all_three_numbers_read_directly_by_me"])),
}

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "fans.json"), "w") as f:
    json.dump(dict(note="Flow number = Q / (n D^3), Q in m3/s per impeller, n in rev/s, D in m. Scaled columns "
                        "multiply the flow number by n D^3 of this study's impeller (0.19515 m3/s = 413.5 CFM). "
                        "See notes.md for the meaning of 'read' and for the rating methods.",
                   constants=S["constants"], fans=R), f, indent=1)
with open(os.path.join(here, "stats.json"), "w") as f:
    json.dump(S, f, indent=1)

if __name__ == "__main__":
    print(json.dumps(S, indent=1))
    print()
    for r in R:
        print("%-5s %5.3f %5s %4d rpm %6.1f cfm/imp %4.0f mm  ->%4d cfm %5d rpm  jet/el=%s | %s [%s] %s" % (
            r["group"][:5], r["flow_number"],
            ("%.3f" % r["flow_number_if_1999_thrust_formula_is_corrected"])
            if r["flow_number_if_1999_thrust_formula_is_corrected"] else "  -  ",
            r["rpm"], r["cfm_per_impeller"], r["diameter_mm"], r["scaled_cfm_per_impeller_at_210p8mm_1250rpm"],
            r["rpm_needed_for_435_cfm_per_impeller"], r["jet_power_share_of_electrical_input"],
            r["product"][:62], r["read"], r["condition"]))
