"""Final computation on FRESH scene data. usage: run_all.py A|B   (two halves to keep each run under 2 minutes)"""
import numpy as np, sys, time, pickle, os
from fitlib4 import *
t0 = time.time()
base = pickle.load(open('sol_F_nominal.pkl' if os.path.exists('sol_F_nominal.pkl') else 'sol_rim0.5_free.pkl', 'rb')); st = dict(g=base['g'], cams=base['cams'], X=base['X'], phc=base['phc'])
FP = {'01': (1060.0, 0.075)}     # steel rule in photo 01: width = 3/4 in at f ~ 1000 px, rule axes orthogonal at f = 1123 px
A = [('nominal', dict(f_mode='free', f_priors=FP)), ('free_noprior', dict(f_mode='free')), ('f0.8H', dict(f_mode=0.8)), ('f1.0H', dict(f_mode=1.0)), ('f1.3H', dict(f_mode=1.3))]
B = [('v_rf_gneg', dict(f_priors=FP, rf_mode='gneg')), ('v_rf_min', dict(f_priors=FP, rf_mode='min')), ('v_rim1.0', dict(f_priors=FP, rim_sigma=1.0)),
     ('v_nopts', dict(f_priors=FP, w_points=1e-3)), ('v_ptsx3', dict(f_priors=FP, w_points=3.0)), ('v_scene_sets', dict(f_priors=FP, scene_sets=True))]
for tag, kw in (A if sys.argv[1] == 'A' else B):
    R = run2(start=st, **kw); print(line(tag, R)); save('F_' + tag, R)
    if tag == 'nominal': print_report(R['P'], R['x'], 'nominal')
print('time %.0f' % (time.time() - t0))
