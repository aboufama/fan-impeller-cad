import numpy as np, sys, time, pickle
from fitlib4 import *
t0 = time.time()
base = pickle.load(open('sol_rim0.5_free.pkl', 'rb')); st = dict(g=base['g'], cams=base['cams'], X=base['X'], phc=base['phc'])
FP = {'01': (1060.0, 0.075)}     # rule: width = 3/4 in at f~1000 px, rule axes orthogonal at f = 1123 px
runs = [('nominal', dict(f_mode='free', f_priors=FP)), ('free_noprior', dict(f_mode='free')), ('f0.8H', dict(f_mode=0.8)), ('f1.0H', dict(f_mode=1.0)), ('f1.3H', dict(f_mode=1.3))]
sel = sys.argv[1:] or [t for t, _ in runs]
for tag, kw in runs:
    if tag not in sel: continue
    R = run2(start=st, **kw); print(line(tag, R)); save('F_' + tag, R)
print('time %.0f' % (time.time() - t0))
