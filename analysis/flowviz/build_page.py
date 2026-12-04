#!/usr/bin/env python3
"""Fill the table of the flow-view page from the data and write the page that is published (web/impeller-flow-view.html is the
source; the rows go between <!--ROWS--> and <!--END-->, as HTML, so that the table also shows without JavaScript) plus a
stand-alone copy for local viewing."""
import json, os, re, numpy as np
from decimal import Decimal, ROUND_HALF_UP
HERE=os.path.dirname(os.path.abspath(__file__)); W=os.path.join(HERE,'web')
prof=json.load(open(os.path.join(HERE,'cfd_radial_profiles.json'))); sec=json.load(open(os.path.join(HERE,'blade_sections_mesh.json')))
OMEGA=130.899694
below=prof['circumferential_averages']['below_z-39mm']; rb=np.array([x['r_mm'] for x in below]); uz=np.array([x['Uz'] for x in below])
bf=prof['blade_force_per_radius']; rf=np.array(bf['r_mm']); dT=np.array(bf['dFz_dr'])
rows=[]
for r in (45,55,65,75,85,95,102):
    rows.append([r, round(sec[str(r)]['pitch_deg'],1), round(OMEGA*r/1000,2), round(float(-np.interp(r,rb,uz)),2), round(float(np.interp(r,rf,dT)),2)])
src=open(os.path.join(W,'impeller-flow-view.html'),encoding='utf-8').read()
def fx(x, nd):        # round half up on the stored number, as the page did before with JavaScript's toFixed
    return str(Decimal(x).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))
def row_html(r):      # radius, blade angle, blade speed, axial speed below the blade (negative = back), thrust per mm
    cells = ['%d mm' % r[0], fx(r[1], 0) + '°', fx(r[2], 1) + ' m/s', ('−' if r[3] < 0 else '') + fx(abs(r[3]), 1) + ' m/s', fx(r[4], 1) + ' mN']
    return '<tr%s><th scope="row">%s</th>%s</tr>' % (' class="rev"' if r[3] < 0 else '', cells[0], ''.join('<td>%s</td>' % c for c in cells[1:]))
assert len(re.findall(r'<!--ROWS-->.*?<!--END-->', src, flags=re.S)) == 1, 'row marker missing in the page'
out=re.sub(r'<!--ROWS-->.*?<!--END-->', lambda m:'<!--ROWS-->'+''.join(row_html(r) for r in rows)+'<!--END-->', src, flags=re.S)
open(os.path.join(W,'impeller-flow-view.html'),'w',encoding='utf-8').write(out)
skeleton='<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>body{margin:0;font:14px system-ui}img{max-width:100%}[hidden]{display:none!important}</style></head><body>'
open(os.path.join(W,'local.html'),'w',encoding='utf-8').write(skeleton+out+'</body></html>')
print(rows)
