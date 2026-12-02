import numpy as np, sys, time, pickle
from fitlib4 import *
base = pickle.load(open('sol_F_nominal.pkl', 'rb')); st = dict(g=base['g'], cams=base['cams'], X=base['X'], phc=base['phc'])
FP = {'01': (1060.0, 0.075)}
R = run2(start=st, f_priors=FP, scene_sets=True); print(line('v_scene_sets', R)); save('F_v_scene_sets', R); print_report(R['P'], R['x'], 'scene sets')
# same but starting from the shallow-recess basin
st2 = dict(st); st2['g'] = dict(st['g']); st2['g'].update(z_f=-1.6, z_bt=2.3, rho=3.0)
R = run2(start=st2, f_priors=FP, scene_sets=True); print(line('v_scene_sets(start shallow)', R))
R = run2(start=st2, f_priors=FP); print(line('nominal(start shallow)', R))
