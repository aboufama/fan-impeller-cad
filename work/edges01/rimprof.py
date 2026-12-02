import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
prof = np.load(OUT+'/unroll_L.npy')   # rows d=-3..17 step .25
ds = np.arange(-3,17.01,0.25)
sel = [np.argmin(abs(ds-d)) for d in np.arange(-1,12.01,0.5)]
print('d:        '+' '.join('%4.1f'%ds[j] for j in sel))
def show(lo,hi,step=20):
    for a in range(lo,hi,step):
        idx = np.arange(a,a+step)%prof.shape[1]
        p = np.median(prof[:,idx],axis=1)
        print('%4d-%4d: '%(a,a+step)+' '.join('%4.0f'%p[j] for j in sel))
for name,(lo,hi) in dict(b4=(380,700),b5=(1024,1260),b0=(1567,1760),b1=(2062,2420),b2=(2611,2900),b3=(3247,3513+80)).items():
    print('==',name); show(lo,hi)
