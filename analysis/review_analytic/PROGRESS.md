# PROGRESS - adversarial review of the analytic estimates (analysis/review_analytic/)

Session 1 started 2026-12-03. Nothing done yet.

## Plan
1. Read geomcheck report/result, research notes, sections.json conventions.
2. Read bemt/ and cascade/ reports and code; run both scripts; perturb.
3. Write own independent calc (ring, both directions) from sections.json: review_calc.py
4. Decide on closure; corrected low/best/high; write report.md.

## Done
(nothing yet)

## Milestone 1 (done): read everything, reran both models read-only
- Read geomcheck report, both research notes, bemt/report.md + bemt.py, cascade/report.md + cascade.py.
- run_theirs.py imports both modules (no main(), no writes outside this dir) -> theirs.json. Both baselines reproduce
  exactly (A: 195.6/139.2 ring, 242.1/206.2 duct, 164.9/112.1 open; B: 220.2/169.0 ring K3, 254.5/190.7 K1.5, 204.7/159.0 K4).
- Findings so far (to verify with own calc):
  * signs/directions: both agree with audit and with my own re-derivation (right-handed helicoid: CCW -> air to -Z).
  * closure mapping: A's sigma_d <-> B's K_tot = 1/sigma_d^2. A best 0.65 = K 2.37; B best K 3.0 = sigma 0.577.
    A's OWN momentum balance gives sigma 0.52-0.59 (K 2.9-3.7); A then picks 0.65 by judgment -> not momentum-consistent.
  * A drops swirl-pressure terms for contracting jets (-7..-12 % CCW); B keeps a partial version (SRE, no contraction growth).
    I showed the full swirl terms cancel in the global momentum balance (except a hub-core term), so including them
    with the same sigma_d IS momentum-consistent -> A is biased low there.
  * A with swirl terms + CW + sigma<=0.58: solver finds no operating point (58/60 strips idle) = breakdown of the
    uniform-contraction assumption, not physics. B's SRE works but makes loss-generated swirl "help" the flow (drag x3 -> +1 % CW).
  * tip factor: A uses thrust ~ F*K*q_b (Glauert), B uses F^2*K*q_b -> B needs less blade force near the tip (+ few % flow).
  * CW section model is the main A/B gap: A lift plateau 0.35 + extra drag, B cap 0.8. A 'no collapse' -> 169; B cap 0.5 -> 154, 0.35 -> 135.
- Next: own independent strip model review_calc.py (own cascade LVM, own polar, Glauert F, full swirl terms,
  momentum-consistent sigma_d from wall suction), then report.md.

## Milestone 2 (done): own independent calculation + reconciliation
- review_calc.py (own cascade LVM in the physical plane, own polar, strip momentum with tip/swirl variants, momentum-
  consistent sigma_d) -> review_calc.json.  Self-tests pass (Weinig closed forms to 4 decimals; no-load flow 431 / 253 CFM
  = audit 430 / 254; my K, a0, a_ideal equal A's to 0.02).
- reconcile.py (A, B and mine at identical closures) -> reconcile.json.  Key numbers, ring CCW, K_tot 3.0, swirl terms on:
  A 199, reviewer 205, B 216 (Glauert tip) / 220 (as delivered).  K_tot 1.0: 242 / 253 / 271.  K_tot 4.0: 185 / 189 / 205.
  CW at K_tot 3.0: no swirl terms 127 / 109 / 140; SRE 162 (mine) / 169 (B); full swirl terms: no solution (A and mine).
- Momentum-consistent closure: wall suction c_w = 3.05 (point sink) / 5.54 (uniform sink over blades; B has 5.59) /
  7.26 (Kirchhoff orifice filled) rho Q^2 -> sigma_d 0.52-0.56, K_tot 3.2-3.7 -> ring CCW 194-201 CFM (mine).
  Duct-like needs 0.27-0.30 N of forward suction; a flat wall gives at most 0.08 N -> duct-like = upper bound only.
- DECISIONS: corrected best ring CCW 200 CFM (170-240), ring CW ~148 (100-190), open CCW ~187 (160-212),
  open CW ~130 (85-165).  A's ring CCW number is right by cancellation (closure too generous +7 %, swirl terms dropped -9 %);
  B's formulation is better founded but ~7 % high (F^2 tip, k_c 0.75, K 3.0 vs 3.2-3.7).
- Next: extra.py (a few CW perturbations), make_report.py -> report.md, then StructuredOutput.

## Milestone 3 (done): report written
- extra.py -> extra.json: CW lift-cap variants, nozzle-like reference (K_tot 1, F = 1: 291 / 209 CFM), wall suction needed
  against available for each closure (K 1.0: 0.35 N needed, 0.05-0.13 N available; K 1.5 as a contracting jet 0.29 N,
  as B's parallel jet with 0.5 heads inlet loss 0.15 N against 0.11 N at most; K 3.0: 0.10 against 0.08; K 3.4: balanced).
- make_report.py -> report.md (12 sections) and corrected.json (low / best / high per case and direction, plus the
  ring case under the duct-like and the open-propeller closures).  Rerun order if anything changes:
  run_theirs.py, review_calc.py, reconcile.py, extra.py, make_report.py (each 5-25 s, single thread).
- Wording corrected against the numbers: B is about 10 % high for ring CCW (not 7 %); A's closure error is +7 to +12 %,
  its dropped swirl terms -7 to -9 %, net about zero for ring CCW.
- FINAL (per impeller, 1250 rpm): ring CCW 200 CFM (170-240), 3.7 W, 0.60 N, air -Z; ring CW 148 (100-190), 3.0 W, 0.25 N,
  air +Z; open CCW 187 (160-212), 3.8 W, 0.65 N; open CW 130 (85-165), 3.1 W, 0.25 N.
  Ring under duct-like closure 255 / 200 (upper bound, not defensible), under open-propeller closure 187 / 130.
- Nothing was written outside analysis/review_analytic/; analysis/cfd/ and analysis/review_cfd/ were not read.
- STATUS: all deliverables done. Only the final structured answer is left.
