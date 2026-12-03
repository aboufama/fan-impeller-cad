#!/usr/bin/env python3
"""Hand-written conclusions of the study -> scripts/readme_hand.json (read by readme_judgements.py)."""
import json, os
H = {}
H["grille"] = ("Grilles with K around 1 cost about a tenth of the flow; they do not change the comparison with the published figure. "
               "The K = 2 value for CCW rests on the unsettled 5 Pa point (+-0.005 m3/s).")
H["fan_curve"] = ("Near free delivery both curves fall by about 0.0035 m3/s per Pa (10 % of the flow for 2.5 Pa): the fan is weak against pressure, "
                  "as expected of a propeller in a hole. CCW is stalled and unsteady from about 5 Pa on; CW stays steady up to 5 Pa but loses flow "
                  "faster (0.058 m3/s at 5 Pa). The lumped K does not describe what a grille 20-40 mm from the blades does to the swirl, nor the "
                  "blockage by the solid 72 mm centre cap, which covers the hub and costs little.")
H["caveats"] = """1. **Housing (the largest unknown).** The real bore around the impeller, its lips, the motor on the -Z side, the three-armed mount, the 72 mm centre cap and both grilles are not modelled. The housing variants show how far the bore alone moves the flow; the grilles enter only as a lumped loss on the fan curve of the sharp ring. A grille close to the blades also changes the swirl and, for CW, may decide whether the discharge clings to the wall.
2. **Geometry.** The impeller is reverse-engineered from photos. Camber +-1 mm and scale +-2 % are worth about +-8 % of Q (geometry audit); this is the largest term of the error budget of every case.
3. **Steady frozen-rotor RANS.** The housing is axisymmetric, so no rotor-stator interaction is lost, but the stalled back-pressure points and the CW flow are unsteady: the steady solver returns one branch (coarse and medium mesh) or a limit cycle (fine mesh). The MRF zone ends 3.6 mm / 5 mm from the blade edges (the reviewer tests a longer zone); 5 % is assumed for this in the budget, it is not computed here.
4. **Low Reynolds number.** The chord Reynolds number is 2e4 ... 5e4. k-omega SST runs fully turbulent with wall functions on a mesh without prism layers (y+ on the blades 7-11 on average, up to 45). Laminar separation and transition are not modelled; the closure check gives the size of the effect, not the right answer.
5. **Convergence.** Residuals stall (U about 2e-2, p about 4e-5); the judgement rests on Q, force and torque. The variant and closure runs are single runs of 200-400 iterations on the coarse mesh.
6. **Domain.** A 1.3 m box with total-pressure boundaries 0.65 m from the fan cuts the far field of the jet. The mass balance closes within 0.3 % in every run.
7. **Speed.** 1250 rpm is taken from sibling models. Q scales with rpm, pressures and thrust with rpm^2, shaft power with rpm^3.
8. **Shaft power** is aerodynamic only (2-3 W per impeller). It cannot be compared with the 65 W nameplate input of two small induction motors."""
json.dump(H, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "readme_hand.json"), "w"), indent=1)
H["closest"] = ("**Closest to the product:** the sharp 9 in ring (`ring`) with a grille loss of about K = 1, with the rounded ring (`ringR`) as the "
                "favourable side for the lips; this is the product estimate above. Reasons: (1) the fan is sold as '9 inch' with an 8.3 in blade, so a bore "
                "of about 228.6 mm (tip gap about 9 mm) is the natural reading, while 250 mm is the visible grille opening and not necessarily the bore; "
                "(2) a moulded housing has edge radii of a few millimetres, between the sharp edge and the 15 mm of `ringR`; (3) a 3 mm tip gap over 85 mm "
                "(`duct`) is not credible for a low-cost moulded housing around a flexible one-piece impeller: it is the upper bound for a good housing; "
                "(4) the product has a grille on each side, and the fan curve shows that such losses cost flow directly.")
H["variants"] = ("Rounded lips, CCW: the flow rises by 9 % (0.0892 against 0.0820 m3/s on the same mesh size), the shaft power by 12 % and the rotor thrust "
                 "by 14 %. The rotor still carries 92 % of the axial force on the air (lips and wall 8 %) and the jet still fills only half of the opening "
                 "(D = 163 mm at the exit plane): rounding removes the separation at the sharp inlet edge and lets the blade tips work harder, but with a "
                 "tip gap of 8.9 mm the bore still does not act as a duct. The sharp edge costs about a tenth of the flow; it is not what holds the flow at "
                 "40 % of the published figure. Rounded lips, CW: 0.081 m3/s (x 0.98), NOT settled after 350 iterations: Q wanders between 0.067 and "
                 "0.089 m3/s without a regular cycle. The discharge is a wide, detached swirling jet here (forward flow 0.16 m3/s 0.1 m downstream, net "
                 "axial force on the air +0.15 N, of which the rotor gives 0.13 N), not the wall-attached state of the sharp ring on the coarse and medium "
                 "mesh. Together with the fine-mesh run of the sharp ring this shows that the two CW states lie close together and that small changes "
                 "(mesh, lip shape) decide between them; within that scatter the lips do not change the CW flow.")
H["open"] = ("**Bare rotor** (`open_ccw_h077`, medium mesh settings without the wall, 543 k cells): thrust 0.56 N and shaft power 3.5 W, both larger than in "
             "the sharp ring (0.43 N, 2.8 W). In free air the blade tips draw air in radially, which the wall prevents; the sharp ring makes the rotor work "
             "less, not more. For the same reason the flow of the open rotor has no single value: 0.066 m3/s cross the tip-radius disc 4 mm ahead of the "
             "rotor and 0.104 m3/s the disc 5 mm behind it. The tabulated 0.085 m3/s is their mean and half the difference (22 %) is in the band. "
             "Momentum theory for a free propeller with this thrust gives sqrt(T A_disc / (2 rho)) = 0.090 m3/s. "
             "CW (`open_cw_h077`): 0.068 m3/s through the disc (0.060 ahead, 0.076 behind), thrust 0.14 N, 1.9 W; the run is not settled after 500 "
             "iterations (the disc flow wanders between 0.065 and 0.072 m3/s, the thrust between 0.12 and 0.17 N) and was not continued. Against its "
             "camber the bare rotor moves a fifth less air than with it, at a quarter of the thrust.")
H["open_headline"] = ("The disc flow depends on where the disc is put (CCW: 0.066 m3/s ahead of the rotor, 0.104 m3/s behind it; the number given is "
                      "the mean), and the CW run is not settled (band 10 %).")
H["housing"] = ("Opening diameter and tip gap were NOT tested: the `ring250` and `duct` variants are prepared but were not run (see 'Not done' under "
                "Details), so this study does not say what a close, long duct would deliver. Momentum theory gives a ceiling only: if the rotor of the "
                "sharp ring put its axial force into a jet that fills the opening, the flow would be sqrt(F A_ring / rho) = 0.123 m3/s (x 1.5), and an "
                "ideal duct at the same ideal power gives x 1.59 of an open propeller; that is about 0.13 m3/s = 275 CFM per impeller, still far from "
                "435 CFM. Treat it as a bound from theory, not as a result.")
H["momentum"] = ("Sharp ring, CW, coarse and medium mesh: the discharge clings to the wall, the net axial force on the air is zero, no jet is left 0.1 m "
                 "downstream. Sharp ring, CW, fine mesh and rounded ring, CW: a detached, unsteady swirling jet (see the lines above for the forces). "
                 "Rounded ring, CCW: still a propeller in a hole (rotor 92 % of the force, jet on 51 % of the opening area). Open rotor: the propeller "
                 "limit sqrt(T A_disc / (2 rho)) is 0.090 m3/s for CCW, between the disc flows ahead of and behind the rotor. No variant that was run "
                 "behaves as a duct (jet at the opening area, rotor carrying half of the force).")
H["dropped"] = ("**Not done (CPU time).** For most of the session three job queues shared the four cores (the lead's queue4, the reviewer's two "
                "medium-mesh runs, this one), and a serial job of another agent slowed the solver for some minutes. Dropped from the list: the `duct` "
                "variant (both directions), the `ring250` variant (both directions), the k-epsilon restart, the laminar restart for CW, and the "
                "continuation of the points that are not settled (`ring_ccw_h077_bp5`, `ring_ccw_h077_bp10`, `ring_cw_h060`, `open_cw_h077`). The cases are "
                "prepared: `touch RUN_TAIL5; scripts/queue5b.sh` runs the variants and restarts (about 20 minutes on four free cores); the pipeline "
                "(`collect.py`, `finalize.py`, `readme_judgements.py`, `readme_notes.py`, `readme_fill.py`) then updates every table, and the hand-written "
                "conclusions in `scripts/readme_hand.py` have to be revisited. Changed against the plan: the housing variant and the closure check ran on "
                "the coarse mesh settings (h0 = 102.4 mm), not the medium ones; `plot_data/` therefore holds the coarse-mesh fields for them.")
H["closure"] = ("The flow rate hardly depends on the closure: thin blades with sharp edges fix the separation lines, and the forces are pressure forces. "
                "A floor of 3 % is kept in the error budget, because this is one restart of 150 iterations on the coarse mesh, for CCW only.")
H["closure_detail"] = ("The laminar restart settles within 150 iterations (band 0.2 %) and changes Q by +1.4 %, the shaft power by +0.4 % and the rotor thrust "
                       "by +3 %; the flow pattern stays that of a propeller in a hole. On this mesh a 'laminar' run is not a resolved laminar flow (the "
                       "mesh and the upwind-biased scheme supply dissipation), so this measures the sensitivity to the turbulence model, not the truth at "
                       "Re = 2e4 ... 5e4. The k-epsilon restart and the CW restart were not run.")
json.dump(H, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "readme_hand.json"), "w"), indent=1)
