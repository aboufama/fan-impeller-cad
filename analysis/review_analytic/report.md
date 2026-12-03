# Adversarial review of the two analytical flow estimates (A: blade-element momentum, B: cascade)

Working directory `analysis/review_analytic/`. One impeller, 1250 rpm, rho = 1.20 kg/m3, nu = 1.5e-5 m2/s,
1 m3/s = 2118.88 CFM. "CCW" / "CW" = rotation seen from +Z. `analysis/cfd/` and `analysis/review_cfd/` were not read.
The tables below are written by `make_report.py` from the json files of my own runs; nothing was changed in
`analysis/bemt/` or `analysis/cascade/` (their modules were imported read-only).

## 1. Verdict

**Sound with corrections for CCW; indicative only for CW.** No sign, unit, area or conversion error was found in
either estimate. Both contain modelling inconsistencies in the momentum balance; in estimate A two of them nearly
cancel for the main case. Put on the same closure, the same swirl terms and the same tip treatment, A, B and my own
independent calculation agree within +/-5 % for CCW.

Corrected values, per impeller, free delivery, no grilles:

| case | rotation | air moves toward | Q low / best / high, m3/s | CFM low / best / high | shaft power, W | blade thrust, N | estimate A | estimate B |
|---|---|---|---|---|---|---|---|---|
| ring | CCW | -Z | 0.080 / **0.094** / 0.113 | 170 / **200** / 240 | 3.7 | 0.60 toward +Z | 196 (160-237) | 220 (194-253) |
| ring | CW | +Z | 0.047 / **0.070** / 0.090 | 100 / **148** / 190 | 3.0 | 0.25 toward -Z | 139 (97-180) | 169 (135-189) |
| open | CCW | -Z | 0.075 / **0.088** / 0.100 | 160 / **187** / 212 | 3.8 | 0.65 toward +Z | 165 (152-188) | 205 (175-225) |
| open | CW | +Z | 0.040 / **0.061** / 0.078 | 85 / **130** / 165 | 3.1 | 0.25 toward -Z | 112 (83-131) | 159 (118-170) |

The ring case under the two closures named in the task (same blade forces model, only the closure changes):

| closure for case ring | CCW: A / reviewer / B, CFM | CCW taken | CW: A / reviewer / B, CFM | CW taken | status |
|---|---|---|---|---|---|
| duct-like: jet at the area it has at the rotor, Q = sqrt(T_total A / rho), K_tot 1.0 | 242 / 253 / 271 | 255 (235-271) | 206 / 197 / 201 | 200 (183-206) | upper bound, not defensible for a sharp-edged opening |
| open propeller in a hole: slipstream contracts to half, Q = sqrt(T A / (2 rho)), K_tot 4.0 | 185 (165 without swirl terms) / 189 / 205 | 187 (165-205) | 112 / 89 without, 149 with swirl credit / 159 | 130 (85-160) | lower limit; equals case open |

- The same blade forces would give 41 % more flow under the duct-like closure than under the open-propeller one.
  The operating point moves along a steep fan curve, so the difference in delivered flow is 34 % (CCW, my model).
- **What is defensible for this geometry: the contracting jet, about 3 to 8 % above the open-propeller value.**
  The duct-like closure needs a forward suction force of 0.35 N on the housing. A flat wall with a sharp-edged
  hole can supply at most 0.08 to 0.13 N at these flows (section 4.2), and there is no other forward-facing
  surface. Granting a sharp-inlet loss of 0.5 heads lowers the need to 0.15 N, but that variant also needs the
  stream to re-attach and fill a ring of 0.2 diameters whose gap is open to the room behind it.
- Pair of impellers, CCW, ring: 400 CFM (340-480), 46 % of the published 870 CFM. 435 CFM per impeller stays
  out of reach under every closure (the inviscid no-load flow is 431 CFM).
- **Where A and B disagree.** Ring CCW (196 against 220): A's number is the closer one, B's reasoning is the better
  one. A is right by cancellation: its closure is too generous (+7 to +12 %) and it drops the swirl-pressure terms (-7 to -9 %).
  B derives its closure from the momentum balance and keeps the swirl pressure, but is about 10 % high: tip factor
  squared (+2 %), camber effectiveness 0.75 (+2 %), K_tot 3.0 where the balance gives 3.2 to 3.7 (+2 to 3 %), a
  more heavily loaded blade model (+3 %). Open CCW (165 against 205): the truth is between, A is 12 % low for the same reason
  (its own alternative with swirl terms gives 185). CW (139 against 169, 112 against 159): neither is reliable; A
  is at the low end (no swirl credit, lift plateau 0.35), B at the high end (full swirl credit, lift cap 0.8).

## 2. What was done

| step | script | result |
|---|---|---|
| Rerun both models without writing into their directories | `run_theirs.py` -> `theirs.json` | all published baseline numbers reproduced exactly |
| Perturb them: closure scan, swirl terms on / off, section-model switches, tip factor | `run_theirs.py`, `reconcile.py` | sections 4 and 6 |
| Own calculation from `sections.json`, written from scratch | `review_calc.py` -> `review_calc.json` | section 5 |
| A, B and mine at identical settings | `reconcile.py` -> `reconcile.json` | section 6 |
| Wall suction needed against available; CW lift variants; nozzle-like reference | `extra.py` -> `extra.json` | sections 4.2, 5, 7 |

All scripts run single-threaded in 5 to 25 s.

## 3. Signs, directions, units: no error found

**Direction, re-derived.** `sections.json` says: +u = r x theta is counter-clockwise seen from +Z, and the clockwise
edge of every section is its low-z edge. The blade surface therefore rises with theta: a right-handed helicoid.
A right-handed screw turned counter-clockwise (seen from the side its axis points to) advances along +Z. So:

| | CCW seen from +Z | CW seen from +Z |
|---|---|---|
| blade velocity | +u | -u |
| leading edge | high-z (counter-clockwise) edge | low-z, hooked edge |
| face that pushes | -Z face, normal (+sin beta, -cos beta) | +Z face |
| air moves toward | -Z | +Z |
| thrust on the rotor | +Z | -Z |
| camber bulge (+Z) is on | the suction side: positive camber, maximum 70 % of chord behind the leading edge | the pressure side: negative camber, leading edge hooked 25-35 deg away from the inflow |

This is what the geometry audit, estimate A and estimate B state. Numerical confirmation with my own cascade code
in the physical (u, z) plane: zero-lift (no-load) flow **431 CFM CCW and 253 CFM CW** (audit 430 / 254, B 431 / 253,
A 432 / 253), flat blades 274 CFM (audit 274). A wrong leading edge or camber sign would swap or change these.
My lift slope, zero-lift angle and shock-free angle agree with A's cascade values to 0.02 at every radius compared
(for example r = 77 mm, CCW: K 1.052, alpha0 -12.5 deg; A at r = 78.6 mm: 1.057, -12.8 deg).

**Units and areas, recomputed.** omega = 130.90 rad/s; tip speed 13.80 m/s; bladed annulus 0.02988 m2; opening
0.04104 m2 (0.03602 m2 less the hub); disc 0.03490 m2; n D^3 = 0.19515 m3/s = 413.5 CFM; A: 0.0923 m3/s x 2118.88 =
195.6 CFM, Q / (n D^3) = 0.473; B: 0.1039 m3/s = 220.2 CFM, 0.532. Thrust-rating side notes: sqrt(2 x 0.0349 x 0.65 /
1.2) = 0.194 m3/s = 412 CFM (A) and 0.71 N -> 431 CFM (B). All as reported. Both estimates count the flow through
the bladed annulus only and assign none to the hub or to the 8.9 mm gap, and both say so.

**Closure parameters are the same thing.** A's sigma_d (far-jet area / stream-tube area at the rotor) and B's K_tot
(rotor static pressure rise in dynamic heads at the rotor) are related by K_tot = 1 / sigma_d^2 (+ inlet loss):

| | sigma_d | K_tot | wall share of jet momentum |
|---|---|---|---|
| duct-like (A's closure A) | 1.00 | 1.0 | 50 % |
| B's duct-like (with 0.5 heads inlet loss) | 0.82 equivalent | 1.5 | 25 % |
| A's best for ring | 0.65 | 2.37 | 23 % |
| disc filling a sharp-edged hole (Kirchhoff) | 0.611 | 2.68 | 18 % |
| B's best for ring | 0.577 | 3.0 | 13 % |
| reviewer, from the momentum balance | 0.52-0.56 | 3.2-3.7 | 5-11 % |
| open propeller | 0.50 | 4.0 | 0 |

## 4. The momentum and energy balance

### 4.1 Energy equation: correct in both

Air from rest at p0, p1 = p0 - rho v^2 / 2 ahead of the rotor, Bernoulli behind it to a jet at ambient pressure:
rotor static rise = rho v^2 / (2 sigma_d^2) - rho S. I re-derived the swirl term for a stream tube that contracts by
sigma_d with its angular momentum conserved, S = I / sigma_d - (v_theta^2 / 2)(1 / sigma_d - 1), I = integral of
v_theta^2 / r from r to the tip; it is the expression in A's code. A's swirl and axial strip equations, the closed
form for W and the Prandtl factor are correct; B's passage momentum relations (exit swirl, static rise, Euler work,
power = blade force x blade speed) are correct, signs included.

### 4.2 Which sigma_d: the axial momentum balance decides, and neither estimate applies it fully

Jet momentum = blade thrust + suction on the upstream wall face (+ hub forces, small). For a uniform stream this is
1 / sigma_d - 1 / (2 sigma_d^2) = f, with f = F_wall / (rho Q v). f = 0 gives the open propeller, f = 0.5 the bellmouth
duct. The wall suction follows from the inflow along the wall, F_wall = c_w rho Q^2:

| inflow pattern | c_w, 1/m2 | f on the bladed annulus |
|---|---|---|
| point sink in the half-space, wall from r = 114.3 mm | 3.05 | 0.091 |
| uniform sink over the bladed annulus (my integral; B has 5.59) | 5.54 | 0.166 |
| sharp-edged orifice filled by a uniformly loaded disc (Kirchhoff, Cc 0.611): the largest a flat wall can give | 7.26 | 0.217 |

Wall suction each closure needs against what the wall can give (my model, CCW, swirl terms on):

| sigma_d | K_tot | Q, CFM | blade thrust, N | wall suction needed, N | flat wall can give, N |
|---|---|---|---|---|---|
| 1.000 | 1.00 | 253 | 0.318 | **0.354** | 0.052 - 0.125 |
| 0.816 | 1.50 | 238 | 0.416 | **0.293** | 0.046 - 0.110 |
| 0.650 | 2.37 | 217 | 0.536 | **0.179** | 0.038 - 0.091 |
| 0.577 | 3.00 | 205 | 0.599 | **0.103** | 0.034 - 0.082 |
| 0.541 | 3.42 | 198 | 0.631 | **0.058** | 0.032 - 0.076 |
| 0.500 | 4.00 | 189 | 0.666 | **0.000** | 0.029 - 0.069 |

- The balance closes for K_tot between 3.2 (Kirchhoff limit) and 3.7 (point sink). With the non-uniform velocity
  profile of the rotor (momentum factor 1.17) the uniform-sink value gives sigma_d = 0.541, K_tot = 3.41.
- **Estimate A, sigma_d = 0.65:** needs 0.15 to 0.18 N; available 0.04 to 0.09 N. A's own text states that the
  momentum balance gives sigma_d = 0.52 to 0.59 and then moves to 0.65 by judgement, toward a "sealed" limit of
  0.84. That limit divides the orifice jet of the whole bore by the bladed annulus and would need 40 % of the jet
  momentum as wall suction. It is not a physical limit.
- **Estimate B, K_tot = 3.0:** needs 0.10 N; available at most 0.08 N. Slightly generous; B's balance assumes a
  uniform velocity over the annulus. With the real profile K_tot is 3.2 to 3.4. Effect on flow: -1.5 to -3 %.
- **Duct-like, K_tot 1.0:** needs 0.35 N, about three times the largest available value. A short sharp-edged ring
  has no forward-facing surface, and its cylindrical wall carries no axial force whatever the flow inside does.
  This is the known behaviour of shrouded propellers: the static benefit of a duct is lip suction, and it is lost
  when the lip is sharp. The duct-like closure is an upper bound for this geometry, as both authors say.
- **Duct-like with a sharp-inlet loss, K_tot 1.5 (B's definition: parallel jet, 0.5 heads lost):** the same strip
  solution then needs 0.15 N against at most 0.11 N. The shortfall is moderate, so momentum alone does not rule it
  out. What rules it out is that the separated stream would have to re-attach and mix inside the ring, as in a
  short-tube orifice. That takes a bore of 0.5 to 1 diameter; this ring is 0.2 diameters long, ends 6 to 29 mm
  behind the blades, and its 8.9 mm gap is open to the room on the downstream side. I keep 229 to 254 CFM (CCW)
  as the upper edge of what cannot be excluded.
- Position of the wall along the 45 mm ring is not given. If the ring stands proud of the wall on the inlet side
  the suction falls toward the point-sink value or below, and the ring case approaches the open rotor.

### 4.3 Swirl-pressure terms: A drops them where they matter, B keeps a partial form

The swirl behind this rotor is large: 0.8 to 1.0 times the axial velocity for CCW, 1.3 to 1.8 times for CW.

- I checked the global balance: with the full S above, the swirl contributions to blade thrust and to jet momentum
  cancel for every sigma_d except for a hub-core term. Keeping S is therefore consistent with the momentum balance
  that fixes sigma_d. Dropping it is the small-swirl approximation of propeller theory, which does not hold here.
- **A** keeps S for the duct-like closure and drops it for contracting jets and for the open rotor. Rerun with S on
  (A's own switch): ring CCW 196 -> 210 CFM at sigma_d 0.65, open CCW 165 -> 185 CFM. A's baselines for contracting
  jets are 7 to 12 % low. Without S the inner quarter of A's blade is stalled (alpha 10 to 17 deg); with S the hub
  strips run at 2 to 3 deg in my model. A's statement that the inboard sections are stalled is a consequence of this choice.
- **B** uses the radial-equilibrium deficit at the rotor exit (S = I) and neglects the growth of swirl in the
  contracting jet. For CCW I get the same flow with either form (205 against 206 CFM at K_tot 3.0), so B's estimate
  of 2 to 3 % for the neglected part holds.
- **CW breaks the model.** With the full S neither A's solver nor mine finds an operating point for sigma_d below
  about 0.8 (A: 54 to 58 of 60 strips idle). The swirl energy exceeds the axial energy, and a uniform contraction
  with conserved angular momentum would ask the blade for more than it can give. That is a failure of the uniform
  contraction assumption, not zero flow: such a jet does not contract, it spreads. B's partial form has a solution
  and takes a large credit (+21 % ring, +31 % open), part of it for swirl made by losses: tripling B's profile drag
  raises its CW flow by 1 %. The CW results therefore span a factor of 1.5 on the swirl treatment alone
  (ring, K_tot 3.0: 109 / 140 CFM without, 162 / 169 CFM with credit, reviewer / B).

### 4.4 Tip factor: B squares it

A uses the classical form: blade thrust per unit annulus area = F x K_tot x q at the blade, flow = F x v at the blade.
B evaluates the blade force at the blade-local velocity but closes the energy equation with the mean velocity,
which makes the required blade force F^2 x K_tot x q. Along a streamline through the blade passage Bernoulli needs
the local velocity, so B's form is not energy-consistent. Patched to the classical form, B gives 216 instead of
220 CFM (ring CCW) and 168 instead of 169 CFM (CW). Small, but systematic.

Both use the full Prandtl factor (free tip). With the tip 16 mm (CCW) or 27 mm (CW) behind a sharp inlet edge the
layer that separates from that edge would lie at about r = 104 to 107 mm at the rotor plane (shape of an orifice
jet, my estimate), and the gap is open to the room behind the rotor, where the pressure is higher than in front
of the blades. Air can therefore return through the gap and around the tips as on a free propeller. A free tip is
the right picture. Removing the factor adds 9 to 13 % in all three models; that is the size of the doubt about
the tip and gap flow.

## 5. Own independent calculation (`review_calc.py`)

Built from `sections.json` only: 36 strips; my own periodic lumped-vortex cascade in the physical plane (checks:
isolated plate slope 1.0000 x 2 pi, Weinig flat-plate cascades to four decimals, 5 % arc -5.63 deg CCW and +5.63 deg
when run backwards); a deliberately simple section model (lift slope x 0.90, 65 % of the inviscid zero-lift shift,
lift cap 0.75 + 4.5 x equivalent camber for CCW and 0.55 for CW, half of the leading-edge suction lost for CCW and
all of it for CW); classical tip factor; full swirl terms; sigma_d from the momentum balance of section 4.2.

| closure (ring unless noted) | sigma_d | K_tot | CCW CFM | CCW blade thrust, N | CCW shaft, W | CW CFM (swirl credit as B) | CW thrust, N | CW shaft, W |
|---|---|---|---|---|---|---|---|---|
| wall suction of a point sink | 0.521 | 3.68 | **194** | 0.649 | 3.74 | 153 | 0.256 | 3.30 |
| wall suction of a uniform sink over the blades (reference) | 0.541 | 3.41 | **198** | 0.631 | 3.72 | 156 | 0.255 | 3.27 |
| wall suction of a filled sharp-edged orifice | 0.557 | 3.22 | **201** | 0.617 | 3.70 | 159 | 0.254 | 3.25 |
| case open: no wall | 0.500 | 4.00 | **189** | 0.666 | 3.74 | 149 | 0.255 | 3.33 |

Sensitivity of my model at K_tot 3.0 (ring): camber effectiveness 0.50 / 0.80: -3.2 / +3.0 % (CCW); lift slope
0.80 / 1.00: -1.7 / +1.4 %; lift caps -0.2 / +0.2: -0.6 / +0.2 % (CCW), -8.3 / +1.9 % (CW); drag x 0.5 / x 2:
+1.2 / -1.9 % (CCW); camber -15 / +15 %: -1.6 / +1.4 %; pitch -1 / +1 deg: -1.8 / +1.8 %; no cascade
interference: +0.4 %; 18 or 72 strips: within 0.2 %. The section model moves the CCW flow by a few per cent
only, as both authors found: the fan curve is steep and the closure sets the operating point.

Operating state, ring CCW at K_tot 3.0: chord angle of attack +2 deg inboard falling to -3 deg at the tip, 4 to 5 deg
above shock-free entry, lift coefficient 0.6 to 0.95 between r = 52 and 90 mm against a cap of 1.0 to 1.3. The
sections are attached, at 60 to 75 % of their assumed maximum lift at free delivery (A: 50 to 60 % of its limit,
B: up to 87 % of its cap); under the open-propeller closure my mid-span reaches 1.0 to 1.14. Added resistance
(grilles) pushes the blade toward stall. CW: lift at its cap over most of the span, lift-to-drag ratio below 2.

## 6. A, B and the reviewer at identical settings

Ring, classical tip factor unless noted. First number without, second with swirl-pressure terms (reviewer: none /
full / radial-equilibrium form). `*` = strips without an operating point.

| closure | K_tot | CCW A | CCW reviewer | CCW B (own tip) | CCW B (classical tip) | CW A | CW reviewer | CW B (own tip) |
|---|---|---|---|---|---|---|---|---|
| duct-like, jet at rotor area | 1.0 | 235 / 242 | 248 / 253 / 253 | 266 / 271 | 268 | 191 / 206 | 183 / 197 / 197 | 192 / 201 |
| duct-like with 0.5 heads inlet loss | 1.5 | 219 / 229 | 230 / 238 / 238 | 247 / 254 | 250 | 164 / 182 | 164 / 183* / 187 | 178 / 191 |
| propeller in a wall (B's best) | 3.0 | 182 / 199 | 192 / 205 / 206 | 205 / 220 | 216 | 127 / 13* | 109 / 0* / 162 | 140 / 169 |
| momentum-consistent (reviewer) | 3.4 | 175 / 193 | 184 / 198 / 199 | 196 / 213 | 209 | 120 / 10* | 100 / 0* / 156 | 132 / 165 |
| open propeller in a hole = case open | 4.0 | 165 / 185 | 172 / 189 / 190 | 182 / 205 | 200 | 112 / 4* | 89 / 0* / 149 | 122 / 159 |

Where the gap between A (196) and B (220) for ring CCW comes from, step by step:

| step | CFM |
|---|---|
| A as delivered (sigma_d 0.65, no swirl terms) | 195.6 |
| A at K_tot 3.0, no swirl terms | 182.1 |
| A at K_tot 3.0, swirl terms on | 199.2 |
| A at K_tot 3.0, swirl on, camber effectiveness 0.75 | 205.9 |
| reviewer, K_tot 3.0, classical tip, full swirl terms | 205.1 |
| B at K_tot 3.0, classical tip, radial-equilibrium swirl term, k_c 0.65 | 211.5 |
| B at K_tot 3.0, classical tip, radial-equilibrium swirl term | 215.5 |
| B as delivered (K_tot 3.0, F^2, radial-equilibrium swirl term, k_c 0.75) | 220.2 |

With closure, swirl terms and tip treatment aligned the three models give 199 / 205 / 216 CFM at K_tot 3.0 and
193 / 198 / 209 CFM at K_tot 3.4. The remaining spread is the section model. That agreement is between three
strip models with the same structure; it says nothing about what they share (section 9).

## 7. Section-lift model

- **Zero-lift angle from the camber line, cascade correction:** verified three ways (A, B, mine) and against the
  audit. Correct. The interference factor is 1.00 to 1.17 (CCW) and 0.92 to 1.37 (CW); switching it off changes the
  flow by less than 1.5 %.
- **Viscous knock-down of the camber:** A 0.58 (fitted to circular-arc plates at Re 4e4 to 6e4; I checked the fit
  arithmetic against the tabulated points, not the sources), B 0.75 (judgement). A plain flap deflected 25 to 35 deg
  keeps roughly 55 to 65 % of its linear effect (textbook flap-effectiveness curves, quoted from memory), so A's
  value is the better supported; the difference is 3 % of flow.
- **Drag:** A's attached drag matches the plate data it quotes (half of the leading-edge suction lost). B removes
  all leading-edge suction, which over-states the incidence loss for CCW, and quotes a Lieblein polynomial from
  memory. Neither matters for flow (below 2 %); B's shaft power is 0.3 to 0.5 W higher because of it.
- **Stall, CCW:** no section is beyond its lift limit at the ring operating point once the swirl terms are kept.
  Diffusion factors of 0.42 to 0.47 at mid-span (B) are high for Re 3e4; the margin is thin.
- **CW, against the camber:** A switches to a lift plateau of 0.35 with extra drag, based on one data point of a
  10 % arc at -2.4 deg; with that switch off A gives 169 instead of 139 CFM. B caps the lift at 0.8 and removes the
  edge suction; with a cap of 0.5 / 0.35 B gives 154 / 135 CFM instead of 169. Neither has data for this shape.
  One physical point that neither weighs: chord / radius is 0.5 to 0.9 on this blade, and on rotating blades of
  that proportion separated sections keep much more lift than in two dimensions (rotational stall delay). That
  argues against a plateau as low as 0.35. In my model the CW flow without swirl credit is 66 / 109 / 137 CFM for
  a cap of 0.35 / 0.55 / 0.80, and 149 / 162 / 166 CFM with it.

## 8. Hard bounds and outside benchmarks

| check | value | verdict |
|---|---|---|
| inviscid no-load flow, CCW / CW (audit 430 / 254 CFM) | mine 431 / 253 | every result of A, B and this review is below it |
| A's duct-like CW value 206 CFM against the CW no-load flow 254 CFM | 81 % | allowed, but only with a lightly loaded blade; consistent |
| catalogue fans in nozzles, Q / (n D^3) 0.54 to 0.79 (benchmark research) | this wheel in a nozzle-like closure without tip loss: A 0.67, mine 0.70, B 0.72 to 0.82 | the blade-force models are in the catalogue range, B at its upper edge |
| ring, corrected best, CCW | Q / (n D^3) = 0.48, flow coefficient 0.23 | below every nozzle-mounted catalogue fan, as it must be for a sharp-edged hole with a free tip |
| benchmark agent's expectation for the ring: 0 to 15 % below the nozzle value (245 CFM) | not supported | the momentum balance puts the ring 25 to 30 % below the nozzle value; the 0 to 15 % was labelled a judgement |
| shaft power 3 to 4 W per impeller against 32 W electrical per motor | 10 to 12 % | plausible for a small shaded-pole motor; no constraint |

## 9. Errors and weaknesses found

| # | estimate | finding | severity | effect on the result |
|---|---|---|---|---|
| 1 | A | Ring closure sigma_d = 0.65 does not satisfy the axial momentum balance A itself sets up (needs 0.15-0.18 N of wall suction, a flat wall gives 0.04-0.09 N; A's own balance says 0.52-0.59). | major | ring flow 7 to 12 % too high from this alone (against K_tot 3.0 to 3.4, swirl terms off in both) |
| 2 | A | Swirl-pressure terms kept for the duct-like closure but dropped for contracting jets and for the open rotor, although the swirl is 0.8-1.0 x the axial velocity. | major | ring CCW -7 %, open CCW -12 %; makes the inner quarter of the blade look stalled. Cancels the first item for ring CCW (196 against corrected 200), not for open CCW (165 against 187) |
| 3 | A | Upper closure bound sigma_d = 0.84 mixes two areas (orifice jet of the whole bore over the bladed annulus) and needs 40 % of the jet momentum as wall suction. | minor | upper edge of A's band too high (237 CFM) |
| 4 | A | Against-camber lift plateau 0.35 rests on one data point and ignores rotational stall delay (chord / radius 0.5-0.9). | moderate | CW probably 10-20 % low (139 -> 155-169 CFM with the switch relaxed) |
| 5 | A | "No operating point" for CW with swirl terms is reported as the limit of the method; it is the uniform-contraction assumption that fails. | moderate | A's CW values carry no swirl credit: low end |
| 6 | B | Tip factor enters the axial balance squared (energy closure on the mean velocity, blade force on the local one). | moderate | +2 % ring CCW, +0.5 % CW |
| 7 | B | K_tot = 3.0 needs slightly more wall suction (0.10-0.11 N) than a flat wall can give at that flow (0.08-0.09 N at most); the balance was made for a uniform velocity profile. | minor | +1.5 to +3 % flow |
| 8 | B | Swirl term is the rotor-exit radial-equilibrium deficit only. Harmless for CCW (<1 %). For CW it supplies 21-31 % of the flow, partly from swirl made by losses (more drag -> more flow). | moderate for CW | CW at the high end |
| 9 | B | Camber effectiveness 0.75, lift caps 1.1 / 0.8 and the drag polynomial are unsourced. | minor | +2 % CCW from 0.75 against 0.65; shaft power +0.3-0.5 W |
| 10 | A and B | Thrust-rating side note: both add a wall suction of 0.11-0.15 N to get 0.65-0.71 N per impeller and 825-863 CFM for the pair. A flat wall gives 0.03-0.08 N. | minor | with 0.63-0.69 N the old formula gives 405-425 CFM per impeller, 810-850 for the pair: still in the neighbourhood of 870, but B's "within 1 %" is a coincidence |
| 11 | A and B | "Thrust on the rotor" is the blade force only; pressure forces on the hub faces are not included. | minor | a few hundredths of a newton either way; matters when comparing with a CFD force on the whole rotor |
| 12 | A and B | Signs, leading edge, camber sign, air direction, rpm, areas, CFM conversion. | none | no error found |

## 10. How the corrected values were set

- **Ring CCW, best 200 CFM.** Three models at the momentum-consistent closure with swirl terms: 193 / 198 / 209
  (K_tot 3.4) and 199 / 205 / 216 (K_tot 3.0); median about 202; I take three quarters of the swirl credit because
  the hub wake and the decay of swirl limit it. Low 170: no swirl credit (-7 %), point-sink wall suction or a
  proud ring (-5 %), back-flow through the gap (-6 %), section model (-4 %), model spread (-5 %), hub separation
  (-3 %), root-sum-square -13 %, widened slightly. High 240: tip relief or forward gap flow (+10 %), Kirchhoff-limit
  closure or better (+8 %), section model (+4 %), model spread (+5 %), root-sum-square +14 %, widened to 240 to
  admit that the swirling jet may spread instead of contracting, which no strip model can settle.
- **Open CCW, best 187 CFM.** A with swirl terms 185, mine 189, B with the classical tip factor 200; without swirl
  terms 165 / 172 / 182.
- **Ring CW, best 148 CFM; open CW, best 130 CFM.** Midway between no swirl credit and full credit, lift between
  A's plateau and B's cap. Bands 100-190 and 85-165: these are brackets, not error bars.
- Shaft power and blade thrust are the middle of the three models at the chosen closure (ring CCW: A 3.5 W /
  0.55 N, mine 3.7 W / 0.60-0.63 N, B 3.9-4.1 W / 0.61-0.65 N).
- 1250 rpm is taken as given. Flow scales with speed (+/-5 % in rpm is +/-5 % in flow and +/-15 % in power).

## 11. Doubts that remain

1. **Jet shape.** Everything rests on a uniformly contracting, loss-free jet. The swirl number is about 0.5 (CCW)
   and about 1 (CW), with a bluff hub of 38 % of the diameter. A CCW jet may contract less than assumed; a CW jet
   almost certainly spreads, with a recirculation zone behind the hub. Only a flow computation or a traverse one
   diameter downstream can decide. If the jet does not contract at all the ring flow is 235 to 270 CFM (CCW), but
   then the axial momentum has to come from somewhere, and I found no surface that supplies it.
2. **Wall position along the ring** is not specified. Flush with the inlet edge: as computed. Ring proud of the
   wall: toward the open-rotor value (-5 %), and possibly different for the two flow directions.
3. **Tip gap.** Net flow through the 8.9 mm gap at free delivery is not computed by any of the three models.
   Allowance -6 / +10 %.
4. **CW section behaviour.** No data for a plate with a 30 % hook leading at 30 to 40 deg incidence, rotating, at
   Re 2e4 to 5e4. Rotational stall delay could lift it above every value used here.
5. **Swirl credit near the hub.** Full credit assumes the low pressure behind the hub is available to the inner
   stream tubes; hub separation (closed face upstream in CCW) and the motor behind it are not modelled.
6. **The three models share their structure** (cylindrical strips, Prandtl factor, no radial flow, the same
   sections). Their agreement is not independent confirmation of that structure.
7. **Plate polars** behind A's section model were read from figures by A's first session; I checked the model
   against the tabulated points, not against the sources.
8. **Camber sign and handedness** of the real part rest on the photo reconstruction (audit, section 4). If the part
   were the mirror image the labels CCW and CW would swap; the magnitudes would stand.
9. **1250 rpm** is a sibling listing, not a measurement.
10. The product's grilles, 72 mm centre cap, motor, neighbouring impeller and real bore are outside this review.
    With the blade at 60 to 85 % of its assumed maximum lift already at free delivery, they will cost flow.

## 12. Files

| file | content |
|---|---|
| `report.md` | this report (written by `make_report.py`) |
| `review_calc.py`, `review_calc.json` | independent strip calculation, closure scan, momentum-consistent closure, sensitivities |
| `run_theirs.py`, `theirs.json` | reruns and perturbations of A and B (read-only import) |
| `reconcile.py`, `reconcile.json` | A, B and the reviewer at identical settings; B with the classical tip factor |
| `extra.py`, `extra.json` | wall suction needed against available, CW lift variants, nozzle-like reference |
| `corrected.json` | corrected low / best / high per case and direction, and the ring case under both closures |
| `PROGRESS.md` | work log and decisions |
