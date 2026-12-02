import numpy as np, sys, time, pickle
from fitlib3 import *
t0 = time.time()
R = run('free', verbose=True, n_outer=2)
print_report(R['P'], R['x'], 'free f (fast)')
print('time', time.time() - t0)
pickle.dump({k: R[k] for k in ('x', 'g', 'cams', 'X', 'phc', 'cost')}, open('sol_free.pkl', 'wb'))
