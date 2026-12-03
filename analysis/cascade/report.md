# Analytical estimate B: free-delivery flow from cascade theory

One impeller of the twin window fan, 1250 rpm, rho = 1.20 kg/m3, nu = 1.5e-5 m2/s, 1 m3/s = 2118.88 CFM.
"CCW" and "CW" are the rotation seen from +Z. All numbers are per ONE impeller.
Everything here comes from `cascade.py` in this directory; every results table is copied from `results.json`.
The other analytical estimate (analysis/bemt/) was not read.

## Result in short

| case | rotation seen from +Z | air moves toward | Q best (low ... high), m3/s | CFM best (low ... high) | shaft power, W | thrust on the rotor, N | share of 435 CFM |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| ring | CCW | -Z | **0.104** (0.092 ... 0.120) | **220** (194 ... 253) | 3.9 | 0.61 toward +Z | 51 % |
| ring | CW | +Z | **0.080** (0.064 ... 0.089) | **169** (135 ... 189) | 3.4 | 0.28 toward -Z | 39 % |
| open | CCW | -Z | **0.097** (0.083 ... 0.106) | **205** (175 ... 225) | 4.2 | 0.67 toward +Z | 47 % |
| open | CW | +Z | **0.075** (0.056 ... 0.080) | **159** (118 ... 170) | 3.6 | 0.30 toward -Z | 37 % |

- **Favoured direction: CCW seen from +Z, air moves toward -Z.** In that direction the high-z edge leads at a
  small incidence and the hooked low-z edge is the trailing edge, where it works like a flap. The cascade then
  moves 30 % more air than in CW (ring: 220 against 169 CFM), with about twice the thrust and one
  third of the blade-row losses.
- **Against the published figure.** 870 CFM for the twin unit is 435 CFM per impeller. The best estimate for the
  ring case is 220 CFM, about half of it; the pair gives 440 CFM (389 ... 507). A bound that
  no loss model can raise (bellmouth duct, inviscid turning, no losses, no tip unloading) is 338 CFM.
  435 CFM is essentially the flow at which the inviscid cascade carries no load at all (431 CFM). The
  published number is therefore not a through-flow of this impeller at 1250 rpm. It is close to what a
  thrust-based rating with the old air-circulator formula would make of this fan (section 2.7).
- **Case ring, both closures asked for.** Duct-like (no jet contraction): 254 CFM CCW, 191 CFM CW.
  Open propeller in a hole: 205 / 159 CFM. I believe neither. The best estimate is a propeller in a wall:
  the jet contracts as for an open propeller, but the wall carries a suction force that an open propeller has
  to provide itself (section 1.9). It sits one third of the way from the open-propeller value to the duct-like one.
- **Largest uncertainties:** the closure (how much the jet contracts), the flow through the 8.9 mm tip gap, the
  radial pressure field of the swirling jet, and the viscous behaviour of a thin hooked plate at Reynolds
  numbers of 2 to 5 x 10^4. For CW the band is wide because the hooked edge then leads and is separated.

## 1. Method

### 1.1 Unrolled cascade and conventions (checked against sections.json)

At radius r the six blades are unrolled into a plane (u = r x angle, z) and become an infinite row of thin
cambered lines with spacing s = 2 pi r / 6. `sections.json` gives 18 stations from r = 41.88 to 103.88 mm; its
conventions as I read and tested them:

- x_c runs along the chord from the LOW-z edge to the HIGH-z edge; `low_edge_is` is "cw" at every station, so
  the low edge is the clockwise end of the blade seen from +Z;
- y_c is positive on the side of the chord whose normal has a +Z component;
- pitch_deg is the chord angle above the plane of rotation.

With +u counter-clockwise seen from +Z, a CCW rotor moves toward +u and its high edge leads; the face that looks
forward looks toward -Z, so the air is pushed toward -Z. A CW rotor leads with the low (hooked) edge and pushes
air toward +Z. Independent check: the flow at which my inviscid cascade carries no circulation, summed over the
annulus, is 0.2035 m3/s = 431 CFM (CCW) and 0.1192 m3/s = 253 CFM (CW); the geometry audit
(analysis/geomcheck) gives 430 and 254 CFM from thin-airfoil zero-lift angles. The zero-lift angles at
r = 79 mm are -12.9 deg (CCW) and +2.9 deg (CW) against -13.1 and +3.0 deg at r = 80 mm in the audit.

Radial discretisation: 12 strips, ten of 6.0 mm between the hub (39.99 mm) and r = 100 mm and two of 2.7 mm up
to the tip (105.40 mm). Chord, pitch and camber line are interpolated monotonically in r; the chord is taken
to zero at the tip following the outline of the last stations. 22 strips change the flow by -0.2 %.

### 1.2 Inviscid cascade solver

Periodic lumped-vortex method. The camber line is cut into 120 panels; each carries a point vortex at its
quarter point and a no-through-flow condition at its three-quarter point (this placement contains the Kutta
condition). An infinite row of vortices of strength G spaced s along u induces

    w_u - i w_z = -(i G / 2 s) cot( pi (zeta - zeta0) / s ),      zeta = u + i z,

so that far up- and downstream the row adds -/+ G / 2s to the tangential velocity. The solution is linear in the
inlet velocity (W1u, Wz) of the relative flow:

    G   = g_u W1u + g_z Wz                (blade circulation)
    W2u = a W1u + b Wz                    (tangential velocity far downstream),   tan(beta2) = Wz / W2u

a and b are the complete inviscid characteristic of the strip. a = dW2u/dW1u would be 0 for a cascade that
fixes the outlet angle and 1 for a row of far-apart blades. The no-load flow angle is where G = 0. The solver
also returns the leading-edge suction force (from the chordwise component of the local Kutta-Joukowski forces),
which a thin sharp plate cannot hold.

### 1.3 Validation

| case | lumped vortex | exact |
| --- | ---: | ---: |
| isolated flat plate, C_L at 2 / 5 / 10 deg | 0.2191 / 0.5472 / 1.0902 | 2 pi sin(alpha) = 0.2193 / 0.5476 / 1.0911 |
| same, leading-edge suction coefficient | 0.00764 / 0.04765 / 0.18916 | 0.00765 / 0.04773 / 0.18946 |
| isolated parabolic arc, 2 % camber, C_L at zero incidence | 0.2491 | 0.2513 (thin-airfoil theory) |
| flat-plate cascade (Weinig), lift relative to the isolated plate, solidity 0.75, plate at 90 / 60 / 30 / 15 deg to the row | 0.7019 / 0.7879 / 1.1683 / 1.6223 | 0.7019 / 0.7879 / 1.1683 / 1.6223 |
| same, solidity 0.4 | 0.8863 / 0.9344 / 1.0640 / 1.1290 | 0.8863 / 0.9344 / 1.0640 / 1.1290 |
| same, solidity 1.5 | 0.4169 / 0.4824 / 0.8437 / 1.6391 | 0.4169 / 0.4824 / 0.8437 / 1.6391 |
| unstaggered and fully staggered limits, solidity 0.75 | 0.7019 / 2.0492 | (2s / pi c) tanh(pi c / 2s) = 0.7019; (2s / pi c) tan(pi c / 2s) = 2.0492 |

The exact flat-plate cascade values come from my own conformal-map solution (in `cascade.py`,
`weinig_flat_plate`), checked in turn against the two closed-form limits. The outlet angle of the lumped-vortex
solution agrees with the exact one to better than 0.001 deg. Panel convergence on a real section:

| panels | 30 | 60 | 120 | 240 |
| --- | ---: | ---: | ---: | ---: |
| no-load flow angle at r = 79 mm, CCW, deg | 39.85 | 40.29 | 40.52 | 40.63 |
| a = dW2u/dW1u | 0.1305 | 0.1276 | 0.1261 | 0.1254 |
| b = dW2u/dWz | 1.0417 | 1.0290 | 1.0226 | 1.0194 |

120 panels are used; 240 panels change the rotor flow by +0.2 %.

### 1.4 Cascade characteristics of the blade

Geometric camber, inviscid. alpha0 = pitch minus no-load flow angle.

| r, mm | chord, mm | pitch, deg | solidity | CCW a | CCW b | CCW no-load flow angle, deg | CCW alpha0, deg | CW a | CW b | CW no-load flow angle, deg | CW alpha0, deg |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 43.0 | 39.5 | 35.6 | 0.88 | 0.080 | 1.181 | 37.9 | -2.4 | 0.068 | 1.024 | 42.3 | -6.7 |
| 49.0 | 43.0 | 34.3 | 0.84 | 0.089 | 1.115 | 39.3 | -5.0 | 0.091 | 1.146 | 38.4 | -4.1 |
| 55.0 | 46.7 | 32.9 | 0.81 | 0.095 | 1.087 | 39.8 | -6.9 | 0.113 | 1.260 | 35.1 | -2.2 |
| 61.0 | 50.5 | 31.8 | 0.79 | 0.098 | 1.048 | 40.7 | -8.9 | 0.134 | 1.372 | 32.3 | -0.5 |
| 67.0 | 53.9 | 30.6 | 0.77 | 0.104 | 1.025 | 41.2 | -10.5 | 0.160 | 1.472 | 29.7 | +0.9 |
| 73.0 | 56.8 | 29.2 | 0.74 | 0.114 | 1.022 | 40.9 | -11.7 | 0.192 | 1.566 | 27.3 | +2.0 |
| 79.0 | 59.4 | 27.7 | 0.72 | 0.126 | 1.023 | 40.5 | -12.9 | 0.233 | 1.664 | 24.7 | +2.9 |
| 85.0 | 60.0 | 25.3 | 0.67 | 0.156 | 1.046 | 38.9 | -13.6 | 0.305 | 1.749 | 21.7 | +3.6 |
| 91.0 | 56.8 | 21.1 | 0.60 | 0.245 | 1.110 | 34.2 | -13.1 | 0.452 | 1.743 | 17.5 | +3.7 |
| 97.0 | 48.4 | 14.6 | 0.48 | 0.451 | 1.140 | 25.7 | -11.1 | 0.687 | 1.530 | 11.5 | +3.0 |
| 101.3 | 37.6 | 8.3 | 0.35 | 0.695 | 1.001 | 17.0 | -8.7 | 0.889 | 1.179 | 5.4 | +2.9 |
| 104.0 | 21.3 | 3.8 | 0.20 | 0.897 | 0.593 | 9.9 | -6.1 | 0.991 | 0.633 | 0.8 | +2.9 |

Outlet flow angle against inlet flow angle, all angles measured from the plane of rotation. In brackets: the
deviation from the trailing-edge metal angle in deg, and the circulation G / (W1 c), positive when the blade
does work on the air.

| direction | r, mm | metal angle leading edge, deg | metal angle trailing edge, deg | inlet 10 deg | inlet 20 deg | inlet 30 deg | inlet 40 deg |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CCW | 55 | 45.8 | 54.7 | 31.6 (+23.1; +0.87) | 36.5 (+18.1; +0.59) | 38.6 (+16.1; +0.30) | 39.8 (+14.9; -0.01) |
| CCW | 79 | 31.0 | 62.9 | 29.9 (+33.0; +0.95) | 36.1 (+26.8; +0.66) | 38.9 (+24.1; +0.34) | 40.4 (+22.5; +0.02) |
| CCW | 97 | 16.0 | 44.7 | 15.1 (+29.6; +0.72) | 22.8 (+21.9; +0.26) | 27.5 (+17.2; -0.20) | 30.8 (+13.9; -0.66) |
| CW | 55 | 54.7 | 45.8 | 27.7 (+18.0; +0.81) | 32.5 (+13.3; +0.50) | 34.5 (+11.3; +0.17) | 35.6 (+10.1; -0.16) |
| CW | 79 | 62.9 | 31.0 | 18.5 (+12.5; +0.65) | 23.5 (+7.5; +0.21) | 25.8 (+5.2; -0.23) | 27.2 (+3.8; -0.67) |
| CW | 97 | 44.7 | 16.0 | 10.4 (+5.6; +0.09) | 16.3 (-0.3; -0.48) | 20.2 (-4.2; -1.04) | 23.1 (-7.0; -1.56) |

![cascade characteristic](fig_cascade.png)

What the cascade says about this blade:

- Solidity is 0.7 to 0.9 inboard and falls to 0.2 at the tip. Up to r = 85 mm a is 0.07 to 0.3: the row nearly
  fixes the outlet angle. Outboard of r = 95 mm a rises to 0.45 to 0.99: the blades act more and more as
  isolated plates.
- CCW: the no-load flow angle is 38 to 41 deg up to r = 85 mm although the chord sits at 25 to 36 deg. That is the
  hook acting as a trailing-edge flap. The deviation from the hooked trailing edge is 14 to 33 deg, so the
  metal angle of the hook is no guide to the outlet angle.
- CW: outboard of r = 65 mm the no-load flow angle is below the chord angle (alpha0 up to +3.7 deg): the camber
  then works against the pumping direction, and the hooked edge meets the flow at a large incidence.
- Summed over the annulus the no-load flow is 431 CFM (CCW) and 253 CFM (CW). No loaded operating
  point can reach it.

### 1.5 From the inviscid cascade to blade forces (loss model)

At the operating point the chord Reynolds number is 17000 to 49000. The blade is a thin plate with sharp
edges. The model, with the baseline values and the range used in the sensitivity study:

| element | baseline | range | reason |
| --- | --- | --- | --- |
| circulation G = k_v x inviscid | k_v = 0.90 | 0.80 ... 1.00 | boundary-layer displacement lowers the lift slope of thin plates at this Reynolds number |
| effective camber = k_c x geometric | k_c = 0.75 | 0.60 ... 0.90 | the hook is a 20 to 35 deg deflection over the last part of the chord; a flap of that deflection at low Reynolds number delivers 60 to 90 % of its inviscid effect (judgement, not a sourced value) |
| leading-edge suction | all lost (k_le = 1) | half kept | a sharp thin edge cannot carry the suction peak; the pressure force is then normal to the plate. This is the incidence loss of the model |
| profile drag | D = rho W2^2 theta, theta / c = 0.0035 (1 + 3.5 DF + 37 DF^4) x (2e5 / Re)^0.5, factor limited to 1 ... 4 | x 0.5 ... x 2 | Lieblein-type wake momentum thickness against the diffusion factor DF, with a laminar-type Reynolds correction (factor 2.0 to 3.5 here). The polynomial is quoted from memory and was not checked against the source; the flow is insensitive to it |
| lift cap | C_L <= 1.1 (CCW), 0.8 (CW), on the mean relative velocity | +/- 0.2 | stall of a thin cambered plate at low Reynolds number; lower for CW because the hooked edge leads. Beyond the cap circulation and edge suction are scaled together |
| tip | Prandtl tip factor F for a free blade tip | F = 1 | the 8.9 mm gap is 14 % of the blade span, far too wide for the ring to seal the tips |

DF = 1 - W2 / W1 + |W2u - W1u| / (2 sigma W1), evaluated with the lift-induced turning. Lift acts normal to the
mean of inlet and outlet relative velocity, drag along it.

Tip gap: there is no separate tip-gap loss coefficient. The gap is treated as an open tip: F unloads the outer
15 to 20 mm of the blade (F = 0.86 at r = 85 mm, 0.69 at 97 mm, 0.46 at 104 mm for CCW), the blades see the
local velocity v / F, and no flow is assigned to the gap annulus at free delivery. Setting F = 1 raises the flow
by 9 % (ring CCW). Under back pressure the gap is given a back-flow (section 2.4).

### 1.6 Stage relations per strip

Momentum theorem for one blade passage with the blade-local axial velocity v_b (the same up- and downstream):

    W2u  = W1u - F_u / (rho v_b s)           tangential force -> exit swirl c_u = U - |W2u|
    dp_s = F_axial / s                       axial force -> static pressure rise of the blade row
    dp_0 = rho U c_u                         Euler work per unit volume
    loss = dp_0 - dp_s - 0.5 rho c_u^2       total-pressure loss in the row (profile drag and lost edge suction)

Shaft power = sum of rho U c_u v_b dA (equal to torque x omega). Rotor thrust = sum of dp_s dA. Flow =
sum of v dA with v = F v_b over the bladed annulus (0.02988 m2). No flow is assigned to the hub or to the gap.

### 1.7 Energy balance and closure at the operating point

Upstream the air comes from rest at ambient pressure: p1 = p_amb - (1 + K_in) 0.5 rho v^2, with K_in an inlet
loss if there is one. Downstream the stream ends as a jet of velocity V_j at the pressure of the receiving
space. Along a stream tube through the strip at radius r:

    dp_s(v_b) = dp_back + K_tot 0.5 rho v^2 - p_sw(r)

    K_tot   = (V_j / v)^2 + K_in = 1 / Cc^2 + K_in          Cc = final jet area / annulus area
    p_sw(r) = integral from r to R_tip of rho c_u^2 / r dr   (pressure deficit inside the swirling jet)
    dp_back = static pressure of the outlet space minus that of the inlet space (0 at free delivery)

The swirl kinetic energy 0.5 rho c_u^2 is part of the Euler work but never appears as pressure: it is carried
away and not recovered. The operating point of each strip is the largest v_b that satisfies the equation.

K_tot is the one number that describes the installation:

| situation | Cc | K_in | K_tot |
| --- | ---: | ---: | ---: |
| ideal duct with bellmouth | 1 | 0 | 1.0 |
| duct-like ring: jet leaves parallel, sharp-edged inlet loss | 1 | 0.5 | 1.5 |
| propeller in a wall (section 1.9) | 0.55 ... 0.61 | 0 | 2.7 ... 3.3, best 3.0 |
| open propeller in free air | 0.5 | 0 | 4.0 |

Free-delivery flow against K_tot (CFM, best-estimate blade model):

| K_tot | 1 | 1.2 | 1.5 | 2 | 2.7 | 3 | 3.3 | 3.6 | 4 | 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CCW | 271 | 264 | 254 | 241 | 226 | 220 | 215 | 210 | 205 | 189 |
| CW | 201 | 197 | 191 | 182 | 173 | 169 | 166 | 163 | 159 | 148 |

![closure](fig_closure.png)

### 1.8 Radial treatment

Strip-wise, with one coupling. Each strip has its own axial velocity and its own operating point; there is no
radial shift of stream tubes, no streamline curvature and no mixing between strips, so this is not a
radial-equilibrium through-flow solution. The coupling is the pressure field of the swirling exit jet in
simple radial equilibrium, p_sw(r) above, iterated to convergence: inboard strips discharge into a pressure
below ambient. Switching it off (every strip discharges to ambient) lowers the flow by 7 % (ring CCW), 17 %
(ring CW), 11 % (open CCW) and 24 % (open CW); these enter the low side of the band. It matters most for CW
because that direction makes much swirl for little pressure. Not modelled: the swirl and its pressure deficit
both grow as the jet contracts; the two effects have opposite signs in the balance and I estimate their net
at 2 to 3 % of the flow.

### 1.9 Which closure for case ring

The ring reaches from z = +5 to z = -40 mm; the blades occupy z = -1.4 to -34.4 mm (geometry audit). The ring
therefore overhangs the blade row by about 6 mm at each end and stands 8.9 mm clear of the tips.

**Duct-like (K_tot 1.5).** The jet would have to fill the annulus and leave the ring parallel at ambient
pressure. The whole pressure rise then appears as suction in front of the rotor, and wall plus ring lip must
carry a forward force of 0.25 rho A v^2 (0.5 with a bellmouth). A sharp lip has no forward-facing area: the
inflow separates there, and the stream would have to re-attach, re-expand and mix inside a ring that ends 6 mm
behind the blades, with a tip gap of 14 % of the span (ducted fans work with a few per cent). I take this
closure as an upper bound only.

**Open propeller in a hole (K_tot 4.0).** This ignores the wall. The wall forces the whole inflow to come from
the front half-space, radially inward along the wall face; the pressure on that face is below ambient, and the
resulting suction is axial force that the rotor does not have to provide. I take this closure as a lower bound.

**Propeller in a wall (best).** The stream passes the rotor without inlet loss and contracts behind it as for
an open propeller. With the wall suction F_wall = f rho A v^2, the axial momentum balance rho Q V_j =
T_rotor + F_wall and T_rotor = 0.5 rho V_j^2 A give

    V_j / v = 1 + sqrt(1 - 2 f),      K_tot = (V_j / v)^2

f = 0 returns the open propeller (K_tot 4), f = 0.5 the bellmouth duct (K_tot 1). Three estimates of f:

| estimate of the wall suction | f | K_tot |
| --- | ---: | ---: |
| uniform sink over the bladed annulus, wall from the ring radius outward (numerical integral in `cascade.py`; radial velocity at the lip 0.73 v) | 0.167 | 3.30 |
| inflow like that of a sharp-edged orifice (Kirchhoff, contraction 0.611), the same flow spread over the whole 228.6 mm opening | 0.216 | 3.07 |
| inflow like that of a sharp-edged orifice filled by the rotor disc | 0.297 | 2.68 |

Best estimate K_tot = 3.0 (f = 0.23). The band uses K_tot = 2.0 to 3.6. The first draft of this study used
K_tot = 2.0 as best; the momentum balance above showed that this needs more wall suction (f = 0.41) than
either inflow pattern provides, so the best value was moved to 3.0 (recorded in PROGRESS.md).

What the ring itself does in this picture: its wall is parallel to the axis and carries no axial force; it
keeps the radial inflow away from the tips. I could not determine where along the 45 mm ring the wall is
attached. If the ring protrudes on the inlet side (re-entrant, Borda-like), the wall suction is smaller and
K_tot moves toward 4; this can differ between CCW and CW because the two directions enter the ring from
opposite ends.

## 2. Results

### 2.1 Free delivery, case ring, by closure

| closure for case ring | K_tot | CCW m3/s | CCW CFM | CCW W | CCW N | CW m3/s | CW CFM | CW W | CW N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| hard upper bound: bellmouth duct, inviscid cascade turning, no losses, no tip unloading | 1.0 | 0.1596 | 338 | 3.30 | 0.51 | 0.1026 | 217 | 0.97 | 0.23 |
| optimistic bound: jet fills the whole opening after mixing, no tip unloading, real losses | 1.2 | 0.1403 | 297 | 3.25 | 0.46 | 0.0978 | 207 | 2.59 | 0.19 |
| duct-like: jet fills the bladed annulus, leaves the ring parallel; sharp-inlet loss 0.5 q | 1.5 | 0.1201 | 254 | 3.22 | 0.43 | 0.0900 | 191 | 2.69 | 0.20 |
| propeller in a wall, wall suction as for a sharp-edged hole filled by the disc (f = 0.30) | 2.7 | 0.1065 | 226 | 3.82 | 0.58 | 0.0814 | 173 | 3.27 | 0.27 |
| **propeller in a wall, best (f = 0.23)** | 3.0 | 0.1039 | 220 | 3.93 | 0.61 | 0.0798 | 169 | 3.38 | 0.28 |
| propeller in a wall, wall suction of a uniform sink over the bladed annulus (f = 0.17) | 3.3 | 0.1015 | 215 | 4.03 | 0.63 | 0.0783 | 166 | 3.48 | 0.29 |
| open propeller in a hole: wall carries no force (same as case open) | 4.0 | 0.0966 | 205 | 4.23 | 0.67 | 0.0750 | 159 | 3.65 | 0.30 |

The W and N columns are shaft power and thrust on the rotor. Case open equals the last row (K_tot 4.0); its
band uses K_tot 3.2 to 4.8.

### 2.2 Radial distributions, case ring, best closure

F = tip factor, v = mean axial velocity of the strip, c_u = exit swirl, dp_s = static pressure rise of the
blade row, loss = total-pressure loss of the blade row, incidence = leading-edge metal angle minus inlet flow
angle.

| r, mm | CCW F | CCW v, m/s | CCW c_u, m/s | CCW dp_s, Pa | CCW loss, Pa | CCW C_L | CCW DF | CCW incidence, deg | CW F | CW v, m/s | CW c_u, m/s | CW dp_s, Pa | CW loss, Pa | CW C_L | CW DF | CW incidence, deg |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 43.0 | 1.00 | 2.91 | 2.05 | 6.2 | 5.1 | 0.63 | 0.34 | +23.9 | 1.00 | 3.25 | 1.87 | 7.6 | 2.9 | 0.61 | 0.33 | +14.8 |
| 49.0 | 1.00 | 3.17 | 2.50 | 9.9 | 5.6 | 0.76 | 0.39 | +20.4 | 1.00 | 3.30 | 2.21 | 8.9 | 5.1 | 0.65 | 0.34 | +20.4 |
| 55.0 | 1.00 | 3.42 | 2.88 | 13.8 | 6.0 | 0.84 | 0.42 | +17.2 | 1.00 | 3.34 | 2.58 | 10.2 | 8.1 | 0.68 | 0.35 | +24.6 |
| 61.0 | 0.99 | 3.69 | 3.24 | 18.5 | 6.2 | 0.91 | 0.45 | +14.1 | 0.99 | 3.34 | 3.05 | 11.2 | 12.5 | 0.71 | 0.36 | +29.1 |
| 67.0 | 0.98 | 3.95 | 3.50 | 23.3 | 6.2 | 0.96 | 0.47 | +11.3 | 0.99 | 3.31 | 3.55 | 12.1 | 17.7 | 0.75 | 0.37 | +32.8 |
| 73.0 | 0.96 | 4.17 | 3.62 | 27.9 | 5.8 | 0.96 | 0.47 | +8.6 | 0.98 | 3.25 | 3.98 | 12.8 | 23.4 | 0.77 | 0.37 | +35.6 |
| 79.0 | 0.92 | 4.35 | 3.60 | 31.9 | 5.0 | 0.92 | 0.45 | +5.6 | 0.96 | 3.12 | 4.39 | 13.0 | 29.9 | 0.77 | 0.37 | +38.1 |
| 85.0 | 0.86 | 4.37 | 3.30 | 33.3 | 4.3 | 0.83 | 0.40 | +2.2 | 0.93 | 2.90 | 4.51 | 12.4 | 35.7 | 0.71 | 0.33 | +39.1 |
| 91.0 | 0.78 | 4.00 | 2.55 | 28.3 | 4.2 | 0.65 | 0.31 | -1.0 | 0.88 | 2.55 | 3.88 | 10.4 | 36.1 | 0.52 | 0.24 | +36.0 |
| 97.0 | 0.69 | 3.00 | 1.47 | 16.1 | 5.1 | 0.38 | 0.17 | -3.2 | 0.83 | 1.88 | 2.55 | 5.8 | 29.2 | 0.25 | 0.11 | +28.0 |
| 101.3 | 0.59 | 1.83 | 0.80 | 6.0 | 6.4 | 0.17 | 0.07 | -5.3 | 0.80 | 1.01 | 1.84 | 1.6 | 25.7 | 0.08 | 0.03 | +20.0 |
| 104.0 | 0.46 | 0.85 | 0.48 | 1.3 | 6.4 | 0.06 | 0.02 | -6.4 | 0.84 | 0.29 | 2.47 | 0.1 | 36.6 | 0.01 | 0.00 | +13.3 |

![radial distributions](fig_radial.png)

- CCW: the mean axial velocity is 3.48 m/s over the bladed annulus (Q / (n D^3) = 0.53), peaking near
  r = 85 mm. The leading edge meets the flow at +24 deg at the hub and within 6 deg outboard of r = 79 mm.
  Inboard of r = 95 mm C_L is 0.6 to 0.96 and DF up to 0.47: the blades are heavily loaded at free delivery,
  because a contracting jet asks for a pressure rise of three dynamic heads.
- CW: 2.67 m/s (Q / (n D^3) = 0.41). The hooked leading edge is at +13 to +39 deg incidence over the
  whole span; the lost edge suction makes swirl (up to 4.5 m/s) without making pressure, and the blade-row loss
  reaches 36 Pa where the static rise is 10 to 13 Pa. C_L is 0.6 to 0.77, just under its cap of 0.8.

### 2.3 Power budget

| case | direction | shaft power, W | blade-row losses, W | exit swirl kinetic energy, W | static-pressure work, W | pressure work / shaft | axial kinetic energy of the final jet, W |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ring | CCW | 3.93 | 0.63 | 0.60 | 2.69 | 69 % | 2.69 |
| ring | CW | 3.38 | 1.89 | 0.61 | 0.88 | 26 % | 1.30 |
| open | CCW | 4.23 | 0.73 | 0.76 | 2.74 | 65 % | 2.84 |
| open | CW | 3.65 | 1.99 | 0.77 | 0.89 | 24 % | 1.44 |

Shaft power = blade-row losses + exit swirl kinetic energy + static-pressure work on the through-flow. The
last column is larger than the pressure work where the swirling jet core is below ambient pressure. The shaft
power is aerodynamic only: no bearing, motor or grille losses. A 65 W twin unit has about 32 W electrical per
motor, so 3.4 to 3.9 W of shaft power means a motor efficiency of 10 to 12 %, which is plausible for a small
shaded-pole motor but was not verified.

### 2.4 Fan curve, case ring, 1250 rpm

dp is the static pressure of the outlet space minus that of the inlet space. "Rotor" is the flow through the
bladed annulus. "Net of gap back-flow" subtracts a leak through the open tip gap, Q_leak = 0.6 x 0.00614 m2 x
sqrt(2 dp / rho); the discharge coefficient 0.6 is an assumption. Best closure (K_tot 3.0):

| dp, Pa | CCW rotor, m3/s | CCW rotor, CFM | CCW net of gap back-flow, CFM | CCW shaft, W | CCW state | CW rotor, m3/s | CW rotor, CFM | CW net of gap back-flow, CFM | CW shaft, W | CW state |
| ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| 0 | 0.1039 | 220 | 220 | 3.93 | ok | 0.0798 | 169 | 169 | 3.38 | ok |
| 1 | 0.1028 | 218 | 208 | 3.97 | ok | 0.0782 | 166 | 156 | 3.44 | ok |
| 2 | 0.1017 | 216 | 201 | 4.01 | ok | 0.0773 | 164 | 149 | 3.51 | ok |
| 3 | 0.1006 | 213 | 196 | 4.06 | ok | 0.0764 | 162 | 144 | 3.58 | ok |
| 4 | 0.0995 | 211 | 191 | 4.10 | ok | 0.0756 | 160 | 140 | 3.64 | ok |
| 5 | 0.0984 | 208 | 186 | 4.14 | ok | 0.0748 | 158 | 136 | 3.70 | ok |
| 6 | 0.0973 | 206 | 181 | 4.19 | ok | 0.0740 | 157 | 132 | 3.75 | 1 of 10 strips lift-capped |
| 7 | 0.0961 | 204 | 177 | 4.23 | ok | 0.0733 | 155 | 129 | 3.79 | 2 of 10 strips lift-capped |
| 8 | 0.0950 | 201 | 173 | 4.27 | ok | 0.0700 | 148 | 120 | 3.72 | 4 of 10 strips lift-capped |
| 9 | 0.0937 | 199 | 168 | 4.30 | 2 of 10 strips lift-capped | 0.0690 | 146 | 116 | 3.74 | 4 of 10 strips lift-capped |
| 10 | 0.0923 | 196 | 164 | 4.32 | 3 of 10 strips lift-capped | 0.0681 | 144 | 112 | 3.76 | 4 of 10 strips lift-capped |
| 12 | 0.0891 | 189 | 154 | 4.33 | 5 of 10 strips lift-capped | 0.0668 | 142 | 107 | 3.81 | 5 of 10 strips lift-capped |
| 14 | 0.0845 | 179 | 141 | 4.27 | 6 of 10 strips lift-capped | - | - | - | - | - |
| 16 | 0.0806 | 171 | 131 | 4.22 | 7 of 10 strips lift-capped | - | - | - | - | - |
| 18 | 0.0764 | 162 | 119 | 4.15 | 7 of 10 strips lift-capped | - | - | - | - | - |
| 20 | 0.0722 | 153 | 108 | 4.08 | 8 of 10 strips lift-capped | - | - | - | - | - |
| 22 | 0.0682 | 144 | 97 | 4.02 | 8 of 10 strips lift-capped | - | - | - | - | - |

"Stall onset" is the pressure at which the first of the ten strips inboard of r = 100 mm reaches its lift cap.
Beyond it the model keeps pumping with capped strips until no operating point is left; a real fan stalls
somewhere between the two, and the dip of a real curve is not predicted.

| closure | direction | free delivery, CFM | stall onset, Pa | last point before stall onset | last operating point of the model |
| --- | --- | ---: | ---: | ---: | ---: |
| best (K_tot 3.0) | CCW | 220 | 8.5 | 8.0 Pa, 201 CFM | 22.0 Pa, 144 CFM |
| best (K_tot 3.0) | CW | 169 | 5.5 | 5.0 Pa, 158 CFM | 12.0 Pa, 142 CFM |
| duct-like (K_tot 1.5) | CCW | 254 | 15.0 | 14.0 Pa, 210 CFM | 14.0 Pa, 210 CFM |
| duct-like (K_tot 1.5) | CW | 191 | 14.0 | 13.0 Pa, 158 CFM | 13.0 Pa, 158 CFM |
| open propeller in hole (K_tot 4.0) | CCW | 205 | 0.0 | 0.0 Pa, 205 CFM | 22.0 Pa, 131 CFM |
| open propeller in hole (K_tot 4.0) | CW | 159 | 0.0 | 0.0 Pa, 159 CFM | 11.0 Pa, 131 CFM |

Operating points on the system curves dp = K x 0.5 rho (Q / A)^2, A = 0.03602 m2 (opening minus hub):

| closure | direction | system K | rotor annulus only | net of back-flow through the tip gap |
| --- | --- | ---: | --- | --- |
| best (K_tot 3.0) | CCW | 0.5 | 215 CFM (0.1013 m3/s) at 2.4 Pa | 201 CFM (0.0948 m3/s) at 2.1 Pa |
| best (K_tot 3.0) | CCW | 1 | 210 CFM (0.0989 m3/s) at 4.5 Pa | 192 CFM (0.0905 m3/s) at 3.8 Pa |
| best (K_tot 3.0) | CCW | 2 | 201 CFM (0.0946 m3/s) at 8.3 Pa * | 179 CFM (0.0844 m3/s) at 6.6 Pa |
| best (K_tot 3.0) | CW | 0.5 | 165 CFM (0.0778 m3/s) at 1.4 Pa | 154 CFM (0.0727 m3/s) at 1.2 Pa |
| best (K_tot 3.0) | CW | 1 | 162 CFM (0.0766 m3/s) at 2.7 Pa | 148 CFM (0.0699 m3/s) at 2.3 Pa |
| best (K_tot 3.0) | CW | 2 | 158 CFM (0.0746 m3/s) at 5.2 Pa * | 140 CFM (0.0660 m3/s) at 4.0 Pa |
| duct-like (K_tot 1.5) | CCW | 0.5 | 246 CFM (0.1159 m3/s) at 3.1 Pa | 230 CFM (0.1086 m3/s) at 2.7 Pa |
| duct-like (K_tot 1.5) | CCW | 1 | 237 CFM (0.1121 m3/s) at 5.8 Pa | 218 CFM (0.1029 m3/s) at 4.9 Pa |
| duct-like (K_tot 1.5) | CCW | 2 | 224 CFM (0.1055 m3/s) at 10.3 Pa | 201 CFM (0.0947 m3/s) at 8.3 Pa |
| duct-like (K_tot 1.5) | CW | 0.5 | 185 CFM (0.0871 m3/s) at 1.8 Pa | 173 CFM (0.0816 m3/s) at 1.5 Pa |
| duct-like (K_tot 1.5) | CW | 1 | 181 CFM (0.0853 m3/s) at 3.4 Pa | 165 CFM (0.0780 m3/s) at 2.8 Pa |
| duct-like (K_tot 1.5) | CW | 2 | 174 CFM (0.0823 m3/s) at 6.3 Pa | 155 CFM (0.0730 m3/s) at 4.9 Pa |
| open propeller in hole (K_tot 4.0) | CCW | 0.5 | 200 CFM (0.0943 m3/s) at 2.1 Pa * | 187 CFM (0.0883 m3/s) at 1.8 Pa * |
| open propeller in hole (K_tot 4.0) | CCW | 1 | 195 CFM (0.0920 m3/s) at 3.9 Pa * | 178 CFM (0.0842 m3/s) at 3.3 Pa * |
| open propeller in hole (K_tot 4.0) | CCW | 2 | 186 CFM (0.0877 m3/s) at 7.1 Pa * | 166 CFM (0.0783 m3/s) at 5.7 Pa * |
| open propeller in hole (K_tot 4.0) | CW | 0.5 | 155 CFM (0.0731 m3/s) at 1.2 Pa * | 145 CFM (0.0683 m3/s) at 1.1 Pa * |
| open propeller in hole (K_tot 4.0) | CW | 1 | 152 CFM (0.0719 m3/s) at 2.4 Pa * | 139 CFM (0.0656 m3/s) at 2.0 Pa * |
| open propeller in hole (K_tot 4.0) | CW | 2 | 148 CFM (0.0696 m3/s) at 4.5 Pa * | 131 CFM (0.0617 m3/s) at 3.5 Pa * |

`*` = the crossing lies beyond stall onset (on the lift-capped branch) and is outside the validity of the model.

![fan curve](fig_fancurve.png)

The curve is steep. For CCW with the best closure a system resistance of K = 1 costs 5 % of the rotor flow
(13 % with the gap leak) and K = 2 costs 9 % (19 %). The stall margin depends on the closure, because the
closure sets how hard the blades already work at free delivery: with the duct-like closure stall onset is at
14 to 15 Pa, with the best closure at 8.5 Pa (CCW) and 5.5 Pa (CW), and with the open-propeller closure the
inboard strips are at their cap already at free delivery.

### 2.5 Sensitivities and the low / best / high band

One change at a time, change of the free-delivery flow in per cent:

| variant (change of the free-delivery flow, %) | ring CCW | ring CW | open CCW | open CW |
| --- | ---: | ---: | ---: | ---: |
| camber -15 % (geometry) | -2.3 | +1.3 | -2.1 | +1.3 |
| camber +15 % (geometry) | +2.2 | -2.2 | +1.6 | -2.2 |
| pitch -1 deg | -2.0 | -3.5 | -1.8 | -3.1 |
| pitch +1 deg | +1.9 | +2.6 | +1.4 | +1.5 |
| viscous decambering k_c 0.60 | -3.1 | +1.7 | -2.9 | +1.7 |
| viscous decambering k_c 0.90 | +2.9 | -2.6 | +2.1 | -2.7 |
| circulation factor k_v 0.80 | -2.8 | -2.7 | -3.1 | -2.6 |
| circulation factor k_v 1.00 | +2.5 | +2.4 | +1.9 | +1.6 |
| profile drag x 0.5 | +0.2 | -0.2 | +0.2 | -0.4 |
| profile drag x 2 | -0.3 | +0.6 | -0.3 | +0.9 |
| half the edge suction kept (k_le 0.5) | +0.3 | +1.4 | +0.4 | +0.9 |
| lift cap -0.2 | -0.4 | -3.5 | -4.1 | -7.4 |
| lift cap +0.2 | +0.0 | +0.0 | +0.0 | +0.2 |
| no tip unloading (F = 1) | +9.0 | +4.4 | +7.2 | +3.9 |
| strips fully independent (no radial equilibrium) | -6.7 | -17.2 | -10.9 | -23.5 |
| rpm -5 % | -5.0 | -5.0 | -5.0 | -5.0 |
| rpm +5 % | +5.0 | +5.0 | +5.0 | +5.0 |
| numerics: 240 panels | +0.2 | -0.0 | +0.1 | -0.1 |
| closure, lower K_tot | +9.4 (K 2.0) | +7.7 (K 2.0) | +5.9 (K 3.2) | +5.0 (K 3.2) |
| closure, higher K_tot | -4.4 (K 3.6) | -3.6 (K 3.6) | -6.1 (K 4.8) | -5.5 (K 4.8) |
| numerics: 22 strips | -0.2 | -0.2 | -0.2 | -0.2 |
| gap flow at free delivery, not modelled (allowance) | -6 / +6 | -6 / +6 | - | - |
| hub separation, not modelled (allowance) | -3 | -3 | -3 | -3 |
| **band (root-sum-square, see text)** | **-12 / +15** | **-20 / +12** | **-14 / +10** | **-26 / +7** |

![sensitivities](fig_sensitivity.png)

- Band = root-sum-square over the groups (camber, pitch, decambering, circulation factor, drag, edge suction,
  lift cap, tip model, radial treatment, closure, and the two allowances), taking the worst deviation of each
  sign per group. The allowances are not computed: +/- 6 % for the unmodelled flow through the tip gap at free
  delivery (ring only) and -3 % for separated flow off the bluff hub.
- rpm is a definition here, not an uncertainty, and is left out of the band: the flow scales linearly with rpm
  (+/- 5 % in rpm gives +/- 5.0 % in flow and -14 / +15 % in shaft power). 1250 rpm is a sibling's
  listing, not a measured speed of this fan.
- Geometry (camber +/- 15 %, pitch +/- 1 deg) moves the flow by 1 to 4 %. The profile drag hardly matters (below
  1 % for a factor of two), because the operating point is set by the balance between turning and jet dynamic
  pressure, not by efficiency.
- The large terms are the modelling choices. For ring CCW: closure +9 / -4 %, tip model +9 %, radial treatment
  -7 %. For ring CW the radial treatment alone is -17 %.

### 2.6 Comparison with the published figure and other references

| reference | per impeller, CFM | this estimate (ring, CCW) relative to it |
| --- | ---: | --- |
| published "up to 870 CFM" for the twin unit | 435 | 220 CFM = 51 % (band 45 to 58 %) |
| inviscid no-load flow of the cascade (geometry audit: 430) | 431 | cannot be reached under any load |
| hard upper bound: bellmouth duct, inviscid turning, no losses, no tip unloading | 338 | 65 % of the bound |
| catalogue axial fans scaled to this size and speed (analysis/research_benchmarks): 186 / 269 / 331 | 269 | inside the range, below the median, as expected for an open ring with a wide gap |
| sibling 9 in twin fan, reviewer's box measurement 754.5 CFM for the pair | 377 | 58 %; the method of that measurement is coarse |

To deliver 435 CFM as a through-flow this rotor would have to turn at about 2470 rpm.

### 2.7 Side note: what a thrust-based rating would report

Air-circulator standards rate airflow from thrust: Q = sqrt(A F / rho) in the current AMCA 230 and
Q = sqrt(2 A F / rho) in the 1999 edition (analysis/research_benchmarks), with A the tip-circle area
(0.0349 m2). The total axial force on the fan is the rotor thrust plus the wall suction.

| case | direction | through-flow, CFM | rotor thrust, N | wall suction, N | total axial force, N | rating by sqrt(A F / rho), CFM | rating by sqrt(2 A F / rho), CFM |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ring, best | CCW | 220 | 0.61 | 0.11 | 0.71 | 305 | 432 |
| ring, best | CW | 169 | 0.28 | 0.07 | 0.34 | 212 | 300 |
| ring, duct-like | CCW | 254 | 0.43 | 0.16 | 0.59 | 277 | 391 |
| ring, duct-like | CW | 191 | 0.20 | 0.09 | 0.29 | 195 | 275 |
| open | CCW | 205 | 0.67 | 0.00 | 0.67 | 296 | 419 |
| open | CW | 159 | 0.30 | 0.00 | 0.30 | 200 | 282 |

For the ring case in CCW the total force is 0.71 N per impeller (0.61 N rotor + 0.11 N wall),
1.43 N for the pair. The 1999 formula turns that into 432 CFM per impeller, 863 CFM for the
pair, within 1 % of the published 870 CFM. That is a consistency, not proof of how the figure was made: the
benchmark notes show that 870 CFM under the 1999 formula needs 0.72 N per impeller, and this model gives
0.71 N. The same force under the current formula rates 305 CFM, and the air actually passing the
rotor is 220 CFM. A reviewer's thrust reading for a sibling twin fan is 0.67 N in a table and 1.27 N in the
text of the same review (analysis/research_specs); this model gives 1.43 N for the pair.

## 3. Assumptions, and what could not be determined

Assumptions that carry the result:

1. Two-dimensional cascade flow on cylindrical strips, although pitch falls from 36 deg to 4 deg and the chord
   to zero toward the tip. No radial flow, no hub or tip vortices beyond the Prandtl factor.
2. The closure K_tot = 3.0 for the ring (propeller in a wall) and 4.0 for the open rotor.
3. Free blade tip (Prandtl factor) in both cases; no net flow through the tip gap at free delivery.
4. Viscous factors k_v = 0.90 and k_c = 0.75, all leading-edge suction lost, lift caps 1.1 / 0.8.
5. Simple radial equilibrium of the exit jet.
6. Uniform, swirl-free, loss-free inflow; no motor, struts, grille, housing or neighbouring impeller.

Not determined:

- The real jet contraction and wall force. The band K_tot = 2.0 to 3.6 is my judgement; it moves the flow by
  +9 / -4 %. Where the wall sits along the ring is not known to me.
- The flow through the tip gap. It can add entrained forward flow or, under any back pressure, recirculate.
  The +/- 6 % allowance is a guess.
- The viscous behaviour of the hook at Reynolds numbers of 2 to 5 x 10^4, above all in CW where it leads and is
  separated. The CW numbers are the least certain of the four results.
- The stall point. It rests on assumed lift caps; only the pressure range is indicative.
- Whether the swirling jet reaches radial equilibrium within the short distance that matters.
- Bearing, motor and grille losses, and therefore electrical power and the real speed under load.
- The camber sign and the pitch come from `sections.json` as given; the direction check against the geometry
  audit agrees, but both rest on the same CAD model.

## 4. Files

| file | content |
| --- | --- |
| `cascade.py` | the whole study; `python3 analysis/cascade/cascade.py` rewrites `results.json` and the figures in about 100 s on one thread; `--validate-only`, `--figures-only`, `--no-figures` |
| `results.json` | all numbers: validation, cascade characteristics, every case with its strips, flow against K_tot, fan curves with system points, sensitivities, summary |
| `run.log` | console output of the run that produced `results.json` |
| `fig_cascade.png`, `fig_radial.png`, `fig_closure.png`, `fig_fancurve.png`, `fig_sensitivity.png` | figures used above |
| `PROGRESS.md` | work log and decisions |
