import numpy as np, time, mylib as L
t0=time.time(); L.grid(); print('grid',time.time()-t0)
rng=np.random.default_rng(0)
X=np.c_[rng.uniform(-.12,.12,100000),rng.uniform(-.12,.12,100000),rng.uniform(-.06,.02,100000)]
t0=time.time(); s=L.sample(X); print('100k probe',time.time()-t0,'valid',s['valid'].mean())
t0=time.time(); s2=L.sample(X[:2000]); print('2k probe',time.time()-t0)
print(np.abs(s['Uc'][s['valid']]-s['Up'][s['valid']]).mean(0))
# compare with stored cell arrays of field.npz: cell id order identical?
F=np.load('../flowviz/work/field.npz'); v=s['valid']
print('cell value equals field.npz U[cell]:', np.abs(F['U'][s['cell'][v]]-s['Uc'][v]).max())
