import numpy as np, sys, time, pickle
from fitlib4 import *
t0 = time.time()
base = pickle.load(open('sol_F_nominal.pkl', 'rb')); st = dict(g=base['g'], cams=base['cams'], X=base['X'], phc=base['phc'])
FP = {'01': (1060.0, 0.075)}
runs = [('v_rf_gneg', dict(f_priors=FP, rf_mode='gneg')), ('v_rf_min', dict(f_priors=FP, rf_mode='min')), ('v_rim1.0', dict(f_priors=FP, rim_sigma=1.0)),
        ('v_nopts', dict(f_priors=FP, w_points=1e-3)), ('v_ptsx3', dict(f_priors=FP, w_points=3.0)), ('v_dzbb', dict(f_priors=FP, fix=None))]
for tag, kw in runs:
    if tag == 'v_dzbb':
        import fitlib
        fitlib.G_NAMES.append('dz_bb'); fitlib.G_INIT['dz_bb'] = 0.0; st2 = dict(st); st2['g'] = dict(st['g']); st2['g']['dz_bb'] = 0.0
        R = run2(start=st2, **kw); print(line(tag, R), 'dz_bb=%.3f' % R['g']['dz_bb']); save('F_' + tag, R); fitlib.G_NAMES.pop()
    else:
        R = run2(start=st, **kw); print(line(tag, R)); save('F_' + tag, R)
print('time %.0f' % (time.time() - t0))
