import json
src = open('/home/user/fan-impeller-cad/deliverables/AIRFLOW.md').read()
F = []
F.append(("""  "Why the published figure is higher". That figure ignores friction and lets every ring of the blade pass the flow
  at which it neither pushes nor brakes. Here the flow is spread evenly and friction is counted, so the flat outer
  blade already brakes while the inner blade still pushes. The shaft power falls to zero at 334–340 CFM.""",
"""  "Why the published figure is higher". That figure ignores friction. With friction counted, these thin curved
  sections stop lifting at a much smaller angle (about −2° at mid-span instead of about −12°), so every ring stops
  pushing at a lower flow. At the zero-thrust flow the flat outer blade and the blade root brake while the middle of
  the blade still pushes. The shaft power falls to zero at 334–340 CFM."""))
F.append(("""  ignores friction and lets every ring of the blade pass its own no-work flow, so the real one is lower: in the XFOIL
  estimate below, with friction and an even flow, the blade thrust falls to zero at 307–316 CFM.""",
"""  ignores friction, so the real one is lower: in the XFOIL estimate below, which counts friction, the blade thrust
  falls to zero at 307–316 CFM with an even flow."""))
F.append(("""**5. Speed can explain part of the gap; all of it only with a better housing as well.** The 1250 RPM figure comes from listings of sibling models,
and the same sentence appears on a listing of an older fan from another maker, so it may be inherited text. Airflow
rises in step with speed. A shaft power of 9–11 % of the electrical input is within what small fan motors of this
kind deliver, so it neither confirms nor rules out a higher real speed or a real blade that works harder than the
CAD one. Point 1 shows that speed alone cannot reach 870 CFM in the plain opening, because the shaft power needed is
more than the motor draws.""",
"""**5. Speed can explain part of the gap; all of it only with a better housing, or with three quarters or more of the motor's power at the shaft.** The 1250 RPM figure comes from listings of sibling models,
and the same sentence appears on a listing of an older fan from another maker, so it may be inherited text. Airflow
rises in step with speed. A shaft power of 9–11 % of the electrical input is within what small fan motors of this
kind deliver, so it neither confirms nor rules out a higher real speed or a real blade that works harder than the
CAD one. In the plain opening the simulation and the blade theory need more shaft power than the motor draws to reach
870 CFM (point 1); the XFOIL what-if below needs 75–78 % of it as a propeller in a hole, which would take a motor that
turns three quarters of its electricity into shaft power."""))
F.append(("""- **Speed could on paper, but only with a better housing.** 435 CFM needs about 2200–3000 RPM, depending on the""",
"""- **Speed could on paper: with a better housing, or in a plain opening with three quarters or more of the motor's
  power at the shaft.** 435 CFM needs about 2200–3000 RPM, depending on the"""))
F.append(("""(about 2700 RPM, 38 W) need more than the motor draws, so point 5 above stands: speed alone cannot reach 870 CFM
  there.""",
"""(about 2700 RPM, 38 W) need more than the motor draws, so of the three estimates only XFOIL leaves speed alone a
  chance there, and only with such a motor."""))
F.append(("""More pitch alone could lift the flow to the level of a typical catalogue fan (the
  XFOIL what-if peaks at about 275–280 CFM per impeller in this kind of opening, against 269), but not to 435.""",
"""On the XFOIL estimate's own level, which in this
  kind of opening is 20–23 % above the simulation, more pitch alone could just reach a typical catalogue fan (the
  what-if peaks at about 275–280 CFM per impeller, against 269); it could not reach 435."""))
for q, r in F:
    print(src.count(q), src.count(r))
s = src
for q, r in F:
    s = s.replace(q, r)
open('/home/user/fan-impeller-cad/analysis/report_check_last/merged/AIRFLOW_patched.md','w').write(s)
json.dump([{'quote': q, 'replacement': r} for q, r in F], open('/home/user/fan-impeller-cad/analysis/report_check_last/merged/findings_draft.json','w'), ensure_ascii=False, indent=1)
