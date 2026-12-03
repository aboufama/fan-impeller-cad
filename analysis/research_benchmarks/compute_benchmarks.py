#!/usr/bin/env python3
"""Flow-number arithmetic for the reference fans (analysis/research_benchmarks).

Pure arithmetic on numbers copied from data sheets (see notes.md for the URLs).
Run:  python3 compute_benchmarks.py   -> prints tables, writes benchmarks.json
"""
import json
import math
import os

CFM = 2118.88          # 1 m3/s in CFM
RHO = 1.20

# --- our fan ---------------------------------------------------------------
D0, DH0, RPM0 = 0.2108, 0.080, 1250.0
N0 = RPM0 / 60.0
ND3_0 = N0 * D0 ** 3
A_ANN0 = math.pi / 4 * (D0 ** 2 - DH0 ** 2)
A_DISC0 = math.pi / 4 * D0 ** 2
A_OPEN0 = math.pi / 4 * 0.2286 ** 2
U0 = math.pi * D0 * N0

# --- reference fans --------------------------------------------------------
# D, hub in m; q in m3/s; p_el in W (electrical input at that point, None if unknown)
# d_note / hub_note say where the dimension came from.
F = []


def add(name, cls, D, hub, rpm, q, p_el, basis, url, read, d_note, hub_note=""):
    F.append(dict(name=name, cls=cls, D=D, hub=hub, rpm=rpm, q=q, p_el=p_el, basis=basis,
                  url=url, read=read, d_note=d_note, hub_note=hub_note))


EBM200 = "https://www.farnell.com/datasheets/1442980.pdf"
add("ebm-papst A4D200-AA04-01 (A-range, 5 straight sheet-steel blades, 3~ 4-pole)", "plain",
    0.195, 0.092, 1450, 390 / 3600, 22,
    "catalogue nominal data, free air, 50 Hz; curves per ISO 5801 in ebm-papst nozzle",
    EBM200, True, "drawing: impeller dia 195 (-2)", "drawing: rotor dia 92")
add("ebm-papst A4S200-AA02-01 (same wheel, shaded-pole 4-pole)", "plain",
    0.195, 0.092, 1380, 375 / 3600, 40,
    "catalogue nominal data, free air, 50 Hz", EBM200, True,
    "drawing: impeller dia 195 (-2)", "drawing: rotor dia 92")
add("ebm-papst A2D200-AA02-01 (A-range 200, 2-pole)", "plain",
    0.195, 0.092, 2800, 830 / 3600, 53,
    "catalogue nominal data, free air, 50 Hz", EBM200, True,
    "drawing: impeller dia 195 (-2)", "drawing: rotor dia 92")
add("ebm-papst A4E250-AA04-01 (A series, 5 straight blades, 1~ 4-pole)", "plain",
    0.250, 0.095, 1420, 935 / 3600, 28,
    "data-sheet measured point 1 (pfs = 0), ISO 5801 installation category A, 50 Hz",
    "https://vent-park.ru/files/ebmpapst/a4e250-aa04-01/a4e250-aa04-01.pdf", True,
    "drawing: dia 250", "motor M4E068 rotor dia 92; blade ring scales to ~98 on the drawing; 95 used")
add("ebm-papst A4D250-AA36-02 (S series, 5 sickle blades, 3~ 4-pole)", "good",
    0.250, 0.092, 1420, 920 / 3600, 27,
    "data-sheet measured point 1 (pfs = 0), ISO 5801 installation category A, 50 Hz",
    "https://arbo.it/content/product_assets/35/c7/35c7afbf16b0704351b862e918c58b2c/schede_tecniche/A4D250AA3602.pdf",
    True, "size 250 mm", "motor M4D068, rotor dia 92 assumed from the 068 motor family")
add("ebm-papst *4E250 S series (A4E250-AH02-01 etc., 7 sickle blades, 1~ 4-pole)", "good",
    0.250, 0.092, 1400, 1010 / 3600, 42,
    "catalogue nominal data, free air, 50 Hz (60 Hz: 1200 m3/h at 1630 rpm)",
    "https://www.farnell.com/datasheets/1922694.pdf", True,
    "catalogue: dia 250", "motor M4E068, rotor dia 92 assumed from the 068 motor family")
add("ebm-papst A2E250-AL06-01 (S series, 7 sickle blades, 2-pole)", "good",
    0.250, 0.092, 2450, 1820 / 3600, 115,
    "data-sheet measured point 1 (pfs = 0), ISO 5801 installation category A, 50 Hz",
    "https://www.farnell.com/datasheets/1992586.pdf", True,
    "size 250 mm", "motor M2E068, rotor dia 92 assumed from the 068 motor family")
add("ebm-papst W2D250-GA04-09 (S series, 5 blades, full square nozzle + guard)", "good",
    0.250, 0.092, 2750, 1840 / 3600, 120,
    "data-sheet measured point 1 (pfs = 0), ISO 5801 installation category A, 50 Hz",
    "https://www.farnell.com/datasheets/1992598.pdf", True,
    "size 250 mm", "motor M2D068, rotor dia 92 assumed from the 068 motor family")
add("ebm-papst W2E200-HK38-01 (compact 225x225x80 venturi housing, 7 sickle blades, 2-pole)", "good",
    0.200, 0.092, 2630, 885 / 3600, 60,
    "data-sheet measured point 1 (pfs = 0), ISO 5801 installation category A, 50 Hz",
    "https://www.farnell.com/datasheets/2264024.pdf", True,
    "size 200 mm (nominal)", "motor M2E068, rotor dia 92 assumed from the 068 motor family")
SP = "https://statics.solerpalau.com/media/import/documentation/EN_HXM.pdf"
add("Soler & Palau HXM-200 (plate-mounted, aluminium sheet blades, inlet guard)", "plain",
    0.200, None, 1350, 470 / 3600, 19,
    "catalogue maximum air volume, ISO 5801 measurement category A", SP, True, "nominal diameter 200; plate opening 205")
add("Soler & Palau HXM-250", "plain",
    0.250, None, 1380, 810 / 3600, 30,
    "catalogue maximum air volume, ISO 5801 measurement category A", SP, True, "nominal diameter 250; plate opening 255")
add("Soler & Palau HXM-300", "plain",
    0.300, None, 1360, 1180 / 3600, 41,
    "catalogue maximum air volume, ISO 5801 measurement category A", SP, True, "nominal diameter 300; plate opening 305")
add("Systemair AW 200E4 sileo (wall plate with nozzle, composite bionic blades, inlet guard)", "good",
    0.200, None, 1425, 0.1244, 30,
    "product card 'Air flow max'", "https://cdn.shopify.com/s/files/1/0355/3932/0965/files/Systemair_AW_200E4_sileo_Axial_fan.pdf",
    True, "nominal 200; nozzle throat D2 = 200")
add("Systemair AW 250E4 sileo", "good",
    0.250, None, 1370, 0.2731, 50,
    "product card 'Air flow max'", "https://cdn.shopify.com/s/files/1/0355/3932/0965/files/Systemair_AW_250E4_sileo_Axial_fan.pdf",
    True, "nominal 250, but nozzle throat D2 = 260: if the wheel is 255 the flow number drops 6 %")
add("Systemair AR 200E4 sileo (short duct casing, sheet-steel blades)", "plain",
    0.200, None, 1300, 0.117, 16,
    "product card 'Air flow max'", "https://cdn.shopify.com/s/files/1/0355/3932/0965/files/Systemair_AR_200E4_sileo_Axial_fan.pdf",
    True, "nominal 200 (duct 200)")
add("Orion OA254AP-11-1 (254 mm round tube-axial, PBT impeller, capacitor motor)", "good",
    0.230, None, 1650, 547 / CFM, 33,
    "data-sheet airflow at 60 Hz (50 Hz: 460 CFM at 1400 rpm); test standard not stated",
    "https://www.farnell.com/datasheets/3162365.pdf", True,
    "ESTIMATED: frame OD 254, bolt circle 246 -> impeller about 230 +-4; with 0.226/0.234 the flow number is 0.81/0.73")
add("Noctua NF-A20 PWM (200 mm PC case fan, low pitch, 0.96 W)", "lowpitch",
    0.190, None, 800, 146.9 / 3600, 0.96,
    "manufacturer specification (max airflow); seen only in a search summary, site returned HTTP 429",
    "https://www.noctua.at/en/products/nf-a20-pwm/specifications", False,
    "ESTIMATED: 200 mm frame, impeller about 190; with 0.200 the flow number is 0.38")


def derive(f):
    n = f["rpm"] / 60.0
    f["n"] = n
    f["FN"] = f["q"] / (n * f["D"] ** 3)
    f["U"] = math.pi * f["D"] * n
    if f["hub"]:
        a = math.pi / 4 * (f["D"] ** 2 - f["hub"] ** 2)
        f["A_ann"] = a
        f["phi"] = f["q"] / (a * f["U"])
        f["nu"] = f["hub"] / f["D"]
        if f["p_el"]:
            f["eta_wire_jet"] = RHO * f["q"] ** 3 / (2 * a * a) / f["p_el"]
    f["Q0_FN"] = f["FN"] * ND3_0                 # our fan, Q ~ n D^3
    if f.get("phi"):
        f["Q0_phi"] = f["phi"] * A_ANN0 * U0     # our fan, same annulus flow coefficient
    f["rpm_for_435"] = RPM0 * (435 / CFM / ND3_0) / f["FN"]
    return f


def main():
    for f in F:
        derive(f)

    print("OUR FAN: D=%.4f m hub=%.3f m n=%.0f rpm  nD^3=%.5f m3/s  A_ann=%.5f m2  A_disc=%.5f m2  U_tip=%.3f m/s"
          % (D0, DH0, RPM0, ND3_0, A_ANN0, A_DISC0, U0))
    q435 = 435 / CFM
    print("435 CFM = %.4f m3/s  -> Va(annulus)=%.2f m/s  phi=%.3f  Q/(nD^3)=%.3f"
          % (q435, q435 / A_ANN0, q435 / A_ANN0 / U0, q435 / ND3_0))
    print()
    hdr = "| # | Fan | D tip mm | hub mm | rpm | Q m3/h | Q m3/s | P el W | Q/(nD^3) | phi | scaled to ours: m3/s (CFM) by nD^3 | by phi | rpm needed for 435 CFM |"
    print(hdr)
    print("|" + "---|" * 13)
    for i, f in enumerate(F, 1):
        print("| %d | %s | %.0f | %s | %.0f | %.0f | %.4f | %s | %.3f | %s | %.3f (%.0f) | %s | %.0f |" % (
            i, f["name"], f["D"] * 1e3, ("%.0f" % (f["hub"] * 1e3)) if f["hub"] else "n/a", f["rpm"],
            f["q"] * 3600, f["q"], ("%g" % f["p_el"]) if f["p_el"] else "n/a", f["FN"],
            ("%.3f" % f["phi"]) if f.get("phi") else "n/a",
            f["Q0_FN"], f["Q0_FN"] * CFM,
            ("%.3f (%.0f)" % (f["Q0_phi"], f["Q0_phi"] * CFM)) if f.get("Q0_phi") else "n/a",
            f["rpm_for_435"]))
    print()
    for cls in ("good", "plain", "lowpitch"):
        v = sorted(f["FN"] for f in F if f["cls"] == cls)
        print("class %-8s n=%2d  FN min %.3f  median %.3f  max %.3f" % (
            cls, len(v), v[0], v[len(v) // 2] if len(v) % 2 else 0.5 * (v[len(v) // 2 - 1] + v[len(v) // 2]), v[-1]))
    v = sorted(f["phi"] for f in F if f.get("phi"))
    print("phi (hub known) n=%d: min %.3f max %.3f" % (len(v), v[0], v[-1]))
    print()
    print("wire-to-jet efficiency rho Q^3/(2 A_ann^2) / P_el  (hub known):")
    for f in F:
        if f.get("eta_wire_jet"):
            print("   %-70s %.1f %%" % (f["name"][:70], 100 * f["eta_wire_jet"]))
    print()

    # --- scaled range for our fan -------------------------------------------
    print("SCALED TO OUR FAN (Q = FN * n D^3, nD^3 = %.5f m3/s)" % ND3_0)
    for lab, fn in (("low-pitch / mediocre", 0.45), ("plain sheet-metal low", 0.55), ("best estimate", 0.65),
                    ("plain high / sickle low", 0.70), ("well-designed high", 0.80), ("published 435 CFM", q435 / ND3_0)):
        q = fn * ND3_0
        print("   %-26s FN=%.3f  Q=%.4f m3/s = %4.0f CFM  Va=%.2f m/s  phi=%.3f  rpm needed for 435 CFM: %.0f  D needed at 1250 rpm: %.0f mm"
              % (lab, fn, q, q * CFM, q / A_ANN0, q / A_ANN0 / U0, RPM0 * (q435 / ND3_0) / fn,
                 1e3 * D0 * ((q435 / ND3_0) / fn) ** (1 / 3)))
    print()

    # --- thrust-based rating arithmetic -------------------------------------
    print("AMCA 230 arithmetic for our fan (A_disc = %.5f m2; 9-in opening %.5f m2 -> disc area governs)" % (A_DISC0, A_OPEN0))
    k23 = CFM * math.sqrt(A_DISC0 / RHO)
    print("   230-12/-15/-23: CFM = %.1f * sqrt(T[N]);   230-99: CFM = %.1f * sqrt(T[N])" % (k23, k23 * math.sqrt(2)))
    t23 = RHO * q435 ** 2 / A_DISC0
    print("   thrust that rates 435 CFM: %.3f N per fan with 230-23, %.3f N per fan with 230-99" % (t23, t23 / 2))
    t99 = t23 / 2
    print("   if 435 CFM is a 230-99 number (T=%.3f N): 230-23 rating %.0f CFM; uniform jet over the annulus %.0f CFM; ideal open-rotor disc flow %.0f CFM"
          % (t99, 435 / math.sqrt(2), CFM * math.sqrt(t99 * A_ANN0 / RHO), CFM * math.sqrt(t99 * A_DISC0 / (2 * RHO))))
    for tt in (0.67, 1.27):
        t = tt / 2
        print("   TechGearLab sibling twin thrust %.2f N (%.3f N per fan): 230-23 %.0f CFM/fan, 230-99 %.0f CFM/fan, uniform annular jet %.0f CFM/fan"
              % (tt, t, k23 * math.sqrt(t), k23 * math.sqrt(2 * t), CFM * math.sqrt(t * A_ANN0 / RHO)))
    print()

    # --- energy check --------------------------------------------------------
    pj = RHO * q435 ** 3 / (2 * A_ANN0 ** 2)
    print("jet kinetic power at 435 CFM, uniform over the annulus: %.2f W = %.1f %% of 32.5 W per motor" % (pj, 100 * pj / 32.5))
    for eta in (0.03, 0.064, 0.10, 0.20):
        q = (2 * eta * 32.5 * A_ANN0 ** 2 / RHO) ** (1 / 3)
        print("   wire-to-jet %.1f %% of 32.5 W -> Q = %.3f m3/s = %.0f CFM" % (100 * eta, q, q * CFM))
    print()
    print("IS 555 minimum air delivery (3-diameter traverse, entrained air included):")
    for size, m3min in ((200, 14), (250, 20), (300, 30), (400, 65)):
        print("   %d mm: %d m3/min = %.0f CFM" % (size, m3min, m3min / 60 * CFM))
    print("   linear interpolation to 210.8 mm: %.1f m3/min = %.0f CFM"
          % (14 + 6 * (210.8 - 200) / 50, (14 + 6 * (210.8 - 200) / 50) / 60 * CFM))

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmarks.json")
    with open(out, "w") as fh:
        json.dump(dict(our_fan=dict(D=D0, hub=DH0, rpm=RPM0, nD3=ND3_0, A_ann=A_ANN0, A_disc=A_DISC0, U_tip=U0),
                       reference_fans=F), fh, indent=1)
    print("\nwrote", out)


if __name__ == "__main__":
    main()
