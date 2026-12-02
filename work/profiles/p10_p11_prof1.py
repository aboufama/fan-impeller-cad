"""diagnostic: L / chroma / b profiles across the band at several stations (straightened along the seed line)."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
for name in ['10','11']:
    bgr,L,a,b,C=load(name)
    z=np.load(O+f'p{name}_straight1.npz'); c=z['c']; n=z['n']
    SL,offs=straighten(L,c,n,half=40,dn=0.25)
    SC,_=straighten(C,c,n,half=40,dn=0.25)
    Sb,_=straighten(b,c,n,half=40,dn=0.25)
    Sa,_=straighten(a,c,n,half=40,dn=0.25)
    np.savez(O+f'p{name}_straight1_lab.npz',SL=SL,SC=SC,Sb=Sb,Sa=Sa,offs=offs)
    sts=np.arange(40,480,40)   # px arclength
    fig,ax=plt.subplots(3,4,figsize=(20,11))
    for k,s in enumerate(sts):
        i=int(s*2); sl=slice(i-4,i+5)
        A=ax.flat[k]
        A.plot(offs,SL[sl].mean(0),'k',label='L'); A.plot(offs,SC[sl].mean(0)*2,'r',label='2C'); A.plot(offs,Sb[sl].mean(0)*2,'b',label='2b')
        A.plot(offs,Sa[sl].mean(0)*2,'m',label='2a')
        A.set_title(f'{name} station {s}px'); A.grid(alpha=.3); A.set_ylim(-10,105)
        if k==0: A.legend()
    plt.tight_layout(); plt.savefig(O+f'p{name}_prof1.png',dpi=60); plt.close()
