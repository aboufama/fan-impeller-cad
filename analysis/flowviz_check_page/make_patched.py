#!/usr/bin/env python3
"""Apply the proposed fixes to a COPY of the page (the original in ../flowviz/web is only read) and write
patched/impeller-flow-view.html and patched/local.html, so that the fixes can be tested with the same scripts
(PAGE_ROOT=patched node t1_layout.js ...).  Every replacement must match the source exactly once."""
import os, re, json
import shutil
HERE = os.path.dirname(os.path.abspath(__file__)); SNAP = os.path.join(HERE, 'snapshot_v2'); SRC = os.path.join(SNAP, 'impeller-flow-view.html')   # the revised page (02:43), as snapshotted
OUT = os.path.join(HERE, 'patched_v2'); os.makedirs(OUT, exist_ok=True)
for f in os.listdir(SNAP): shutil.copy2(os.path.join(SNAP, f), os.path.join(OUT, f))
for f in ('blade_cuts_wide.png', 'blade_cuts_tall.png', 'poster.jpg'):       # figures re-made by blade_cuts_fix.py, still picture by make_poster.js
    if os.path.exists(os.path.join(HERE, 'fig_fix', f)): shutil.copy2(os.path.join(HERE, 'fig_fix', f), os.path.join(OUT, f))
src = open(SRC, encoding='utf-8').read()
FIX = []          # (id, old, new)
def fix(name, old, new): FIX.append((name, old, new))

# ---------------------------------------------------------------- CSS
fix('css row headers keep their lower-case unit; legend ramps drawn by CSS (work without JavaScript)',
"tr.rev td:nth-child(4) { font-weight: 500; }",
"""tr.rev td:nth-child(4) { font-weight: 500; }
tbody th { font-family: var(--font-data); font-weight: 400; font-size: inherit; letter-spacing: 0; text-transform: none; color: var(--ink); }
#rampBar { background: linear-gradient(90deg,#0f4a96,#1b64be,#257de0,#519ced,#84b9f3,#b6d5f8,#cce3fd); }
#pBar { background: linear-gradient(90deg,#338ced,#8b939c,#eb6263); }
.controls[inert] { opacity: .45; }
.legend .hint { max-width: 27rem; }""")
fix('css notes on the stage stay readable over the wheel and over the still picture',
""".stage-note b { color: var(--stage-ink); font-weight: 500; }""",
""".stage-note b { color: var(--stage-ink); font-weight: 500; }
.stage-note > span, .status { background: rgba(18, 22, 27, .74); box-shadow: 0 0 0 .3rem rgba(18, 22, 27, .74); border-radius: 1px; }
.status { max-width: calc(100% - 1.6rem); }""")
fix('css phone: keep the inlet note, let the table fit',
"  .stage-note .where { display: none; }",
"""  .stage-note { flex-direction: column; gap: .2rem; }
  .stage-note .where { text-align: left; }
  .stage-note .where br { display: none; }
  th, td { padding: .34rem .28rem; }""")
# ---------------------------------------------------------------- text
fix('eyebrow: seen from which side',
'<p class="eyebrow">Flow simulation · 1250 RPM · counter-clockwise</p>',
'<p class="eyebrow">Flow simulation · 1250 rpm · counter-clockwise seen from the inlet side</p>')
fix('lead',
'<p class="lead">Each line is the path of a parcel of air through the wheel, taken from the stored flow simulation of one impeller in a plain <span class="nb">9 inch</span> wall opening. Drag to turn the model, scroll or pinch to zoom.</p>',
'<p class="lead">Each line is the path of a small bit of air past the blades, as seen from the turning wheel. It comes from the flow simulation of one impeller in a plain round wall opening <span class="nb">9 inches</span> across. Drag to turn the model. Click it and scroll, or pinch, to zoom. Point at a line to read the speed there.</p>')
fix('inlet note: a space before the line break, so that it reads right when the break is dropped on phones',
'Air enters at the top<br>and leaves at the bottom',
'Air enters at the top <br>and leaves at the bottom')
fix('status: message without JavaScript',
'<div class="status" id="status">Loading the flow field…</div>',
'<div class="status" id="status">Loading the flow field…</div>\n    <noscript><div class="status">The 3D view needs JavaScript. The still picture shows the same flow.</div><style>#status { display: none; }</style></noscript>')
fix('speed legend: what the bright outer rings are',
'<div class="ramp"><span>0</span><span class="bar" id="rampBar"></span><span id="rampMax">23 m/s</span></div>',
'<div class="ramp"><span>0</span><span class="bar" id="rampBar"></span><span id="rampMax">23 m/s</span></div>\n      <span class="hint" id="legendHint">Outside the wheel this is mostly your own turning speed: that air is nearly still in the room.</span>')
fix('pressure legend',
'<span class="legend-title">Pressure on the blade surface (blue = suction)</span>',
'<span class="legend-title">Pressure on the wheel, compared with the room (blue = suction)</span>')
fix('controls are inert until the 3D view runs',
'<div class="controls">',
'<div class="controls" id="controls" inert>')
fix('band label', '<span class="ctl-name" id="lblBand">Show air that starts</span>', '<span class="ctl-name" id="lblBand">Show air that meets the wheel</span>')
fix('band all', '<button type="button" id="bandAll" aria-pressed="true">Everywhere</button>', '<button type="button" id="bandAll" aria-pressed="true">All</button>')
fix('play button: the label already says the state; a way back to the first view',
'<button type="button" class="play" id="play" aria-pressed="true">Pause</button></div>',
'<button type="button" class="play" id="play">Pause</button></div>\n    <div class="ctl"><span class="ctl-name">View</span>\n      <button type="button" class="play" id="reset">Reset</button></div>')
fix('fact 1 wording',
'No stalled region shows on the inner and middle blade.',
'Nowhere on the inner and middle blade does the air break away from the surface (no stall).')
fix('fact 1: plain words for mid-chord',
'closes again before mid-chord.',
'closes again before the middle of the blade.')
fix('fact 2: the same angle and the same word as in the table (16.7 degrees is shown there as 17)',
'(pitch <span class="nb">16°</span> at 95 mm, <span class="nb">4°</span> at the tip)',
'(blade angle <span class="nb">17°</span> at <span class="nb">95 mm</span>, <span class="nb">4°</span> at the tip)')
# with the figure re-made by blade_cuts_fix.py (same ramp as the 3D view). If the figure is NOT re-made, write instead:
#   '... the air enters from the top. Here dark blue is fast, the opposite of the 3D view.'
fix('caption: say what the colours mean',
'The blade moves to the right and the air enters from the top.</figcaption>',
'The blade moves to the right and the air enters from the top. Colours and scale as in the 3D view: light blue is fast.</figcaption>')
fix('table note: what the blade angle is measured from',
'<p>Speeds are averages around the circle on one flat plane,',
'<p>The blade angle is measured from the plane the wheel turns in. Speeds are averages around the circle on one flat plane,')
# ---------------------------------------------------------------- script
fix('js: table rows are written into the page by build_page.py (see below), not by script',
src[src.index("  /* table: radius, blade angle (deg)"):src.index("  /* colour ramps on the dark stage")],
"")
fix('js: ramps now in CSS',
"""  $('rampBar').style.background = 'linear-gradient(90deg,#0f4a96,#1b64be,#257de0,#519ced,#84b9f3,#b6d5f8,#cce3fd)';
  $('pBar').style.background = 'linear-gradient(90deg,#338ced,#8b939c,#eb6263)';
""", "")
fix('js: play button without aria-pressed',
"    $('play').setAttribute('aria-pressed', state.playing ? 'true' : 'false');\n", "")
fix('js: the hint belongs to the view from the wheel only',
"    $('rampMax').textContent = (room ? S ? S.meta.u_scale : 14 : S ? S.meta.w_scale : 23) + ' m/s';",
"    $('rampMax').textContent = (room ? S ? S.meta.u_scale : 14 : S ? S.meta.w_scale : 23) + ' m/s';\n    $('legendHint').hidden = room;")
fix('js: load error without the internal message',
"    statusEl.textContent = 'The 3D view could not load (' + e.message + '). The still picture shows the same flow.';",
"    if (window.console) console.warn('3D view: ' + e.message);\n    statusEl.textContent = 'The 3D view could not load. The still picture shows the same flow.';")
fix('js: wheel scrolls the page until the view is clicked; reset',
"""    controls.minDistance = 120; controls.maxDistance = 1100;
    controls.update();""",
"""    controls.minDistance = 120; controls.maxDistance = 1100;
    controls.update();
    controls.enableZoom = false;       // the mouse wheel scrolls the page until the view has been clicked or touched
    stage.addEventListener('pointerdown', function () { controls.enableZoom = true; });
    stage.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') controls.enableZoom = false; });
    $('reset').addEventListener('click', function () { camera.position.set(250, -330, 205); controls.target.set(0, 0, -28); controls.update(); });""")
fix('js: lines step back when the surface pressure is shown',
"      lineObj.visible = state.view === 'blade';",
"      lineObj.visible = state.view === 'blade';\n      lineObj.material.opacity = state.surf === 'p' ? 0.3 : 0.8;")
fix('js: portrait stage shows the whole ring',
"      camera.fov = w / h < 1 ? 44 : 32; camera.updateProjectionMatrix(); draw();",
"      camera.fov = w / h < 1 ? 54 : 32; camera.updateProjectionMatrix(); draw();")
fix('js: no tooltip for a line that the wheel hides',
"""      var hits = ray.intersectObject(lineObj), hit = null;
      for (var h = 0; h < hits.length; h++) { if (shown(lines[segLine[hits[h].index >> 1]])) { hit = hits[h]; break; } }""",
"""      var hits = ray.intersectObject(lineObj), hit = null;
      var solid = hits.length ? ray.intersectObject(mesh) : [], dm = solid.length ? solid[0].distance : Infinity;   // the wheel hides what is behind it
      for (var h = 0; h < hits.length && hits[h].distance < dm + 15; h++) {
        if (!shown(lines[segLine[hits[h].index >> 1]])) continue;
        if (hits[h].distance > dm - 3 && behindWheel(hits[h].point)) continue;
        hit = hits[h]; break;
      }""")
fix('js: helper for the tooltip',
"    var ray = new THREE.Raycaster(); ray.params.Line.threshold = 2.2;",
"""    var ray = new THREE.Raycaster(); ray.params.Line.threshold = 2.2;
    var ray2 = new THREE.Raycaster(), dir2 = new THREE.Vector3();
    function behindWheel(pt) {         // is this point of a line hidden by the wheel, seen from the camera?
      var len = dir2.copy(pt).sub(camera.position).length();
      ray2.set(camera.position, dir2.divideScalar(len)); ray2.far = len - 0.5;
      return ray2.intersectObject(mesh).length > 0;
    }""")
fix('js: controls come alive when the view is ready',
"    $('poster').hidden = true;",
"    $('poster').hidden = true;\n    $('controls').removeAttribute('inert');")

out = src
for name, old, new in FIX:
    n = out.count(old)
    assert n == 1, (name, n)
    out = out.replace(old, new)

# static table rows, as build_page.py would write them (proposed change of build_page.py):
rows = json.loads(re.search(r'/\*ROWS\*/(.*?)/\*END\*/', src, flags=re.S).group(1))
from decimal import Decimal, ROUND_HALF_UP
def fx(x, nd):        # the same rounding as JavaScript toFixed (ties of the stored number go up), so the table reads as before
    return str(Decimal(x).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))
def row_html(r):
    cells = ['%d mm' % r[0], fx(r[1], 0) + '°', fx(r[2], 1) + ' m/s', ('−' if r[3] < 0 else '') + fx(abs(r[3]), 1) + ' m/s', fx(r[4], 1) + ' mN']
    return '<tr%s><th scope="row">%s</th>%s</tr>' % (' class="rev"' if r[3] < 0 else '', cells[0], ''.join('<td>%s</td>' % c for c in cells[1:]))
tb = '<tbody id="rows"></tbody>'; assert out.count(tb) == 1
out = out.replace(tb, '<tbody id="rows"><!--ROWS-->' + ''.join(row_html(r) for r in rows) + '<!--END--></tbody>')

open(os.path.join(OUT, 'impeller-flow-view.html'), 'w', encoding='utf-8').write(out)
skeleton = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>body{margin:0;font:14px system-ui}img{max-width:100%}[hidden]{display:none!important}</style></head><body>'
open(os.path.join(OUT, 'local.html'), 'w', encoding='utf-8').write(skeleton + out + '</body></html>')
json.dump([dict(what=n, old=o, new=w) for n, o, w in FIX], open(os.path.join(HERE, 'proposed_replacements.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(FIX), 'replacements applied; wrote', OUT)
