#!/usr/bin/env python3
"""The hand-written judgements of README.md -> scripts/readme_judgements.json (read by readme_notes.py)."""
import json, os
J = {}
J["mesh"] = ("The CCW result does not depend on the mesh. The CW result does: the coarse and the medium mesh converge to a steady "
             "solution in which the discharge turns outward and runs along the wall; the fine mesh gives a different, oscillating state "
             "with 12 % less flow (see the momentum diagnosis). The CW best estimate is the mean of the three meshes and the spread is in its band.")
J["convergence"] = ("The CCW points at 5 and 10 Pa lie in the stalled part of the fan curve, where a steady frozen-rotor solution does not "
                    "exist: the flow wanders by +-15 % around 0.067 m3/s at 5 Pa, and at 10 Pa it fell from 0.066 to 0.041 m3/s during the "
                    "250 iterations (mean of the last 50). They are given as indications only. Neither was continued: the CPU time went into "
                    "the housing variants.")
J["momentum"] = (
    "Sharp ring, CCW: an open propeller in a hole. The rotor carries 97 % of the axial force, ring and wall together 3 %. At the exit "
    "plane the jet fills only 49 % of the opening area (58 % of the rotor disc; a free propeller slipstream contracts to 50 %), and "
    "0.019 m3/s of the 0.103 m3/s that the blades pump run back through the tip gap. The axial impulse is conserved downstream "
    "(0.43 / 0.43 / 0.42 N at 1 mm / 0.1 m / 0.3 m against 0.44 N of total force), which closes the balance within 5 %. "
    "Q = 1.05 x the propeller limit sqrt(F_rotor A_disc / (2 rho)) = 0.079 m3/s and 0.68 x the duct limit sqrt(F_total A_ring / rho) = 0.123 m3/s. "
    "The short sharp ring with its 8.9 mm gap carries no load: it is a hole, not a duct.")
J["cw_thrust"] = (
    "**Why the CW rotor thrust is only a third of the CCW one at the same flow.** Thrust follows the axial momentum the rotor has to "
    "give the air, not the volume flow. CCW: the blades work with their camber (zero-lift flow bound 0.203 m3/s), the air leaves as a "
    "fast annular jet between r = 45 and 93 mm (peak 6.2 m/s; momentum flux 0.66 N at the exit plane) and keeps going straight; its "
    "impulse of 0.43 N comes from the rotor alone. CW: the blades work against their camber (bound 0.120 m3/s), the same volume flow "
    "leaves slower through a wider annulus (r = 53 ... 100 mm, peak 4.2 m/s, no backflow in the gap; momentum flux 0.35 N), and on the "
    "coarse and medium mesh this swirling discharge does not form an axial jet at all: it turns outward and runs along the downstream "
    "face of the wall. 0.1 m downstream the forward flow is 0.005 m3/s and the air on the axis moves back toward the fan. The low "
    "pressure under that wall jet pulls back on wall and ring with 0.16 N, which cancels the 0.15 N of the rotor: the net axial force "
    "on the air is zero. The rotor only has to hold the pressure difference between its two faces (about 5 Pa on the bladed annulus "
    "instead of 14 Pa for CCW), and the shaft power is a third lower as well (1.9 W against 2.8 W).")
J["caveats"] = "TBD"
json.dump(J, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "readme_judgements.json"), "w"), indent=1)
