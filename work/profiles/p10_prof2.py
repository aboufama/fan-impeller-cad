"""diagnostic for photo 10: upper-edge profiles where the background is a blurred white strip."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
name='10'
bgr,L,a,b,C=load(name)
z=np.load(O+f'p{name}_straight1.npz'); c=z['c']; n=z['n']
# texture energy in the original image: |L - gauss(L,2)| smoothed
hp=np.abs(L-cv2.GaussianBlur(L,(0,0),2.0)); E=cv2.GaussianBlur(hp,(0,0),1.5)
SL,offs=straighten(L,c,n,half=40,dn=0.25); Sb,_=straighten(b,c,n,half=40,dn=0.25); SE,_=straighten(E,c,n,half=40,dn=0.25)
Sa,_=straighten(a,c,n,half=40,dn=0.25)
fig,ax=plt.subplots(3,4,figsize=(22,12))
for k,s in enumerate([170,185,200,215,230,245,260,275,290,305,320,335]):
    i=int(s*2); sl=slice(i-6,i+7); A=ax.flat[k]
    A.plot(offs,SL[sl].mean(0),'k',label='L'); A.plot(offs,Sb[sl].mean(0)*5+40,'b',label='5b+40'); A.plot(offs,SE[sl].mean(0)*10+40,'g',label='10E+40')
    A.plot(offs,Sa[sl].mean(0)*5+60,'m',label='5a+60')
    A.set_xlim(-30,15); A.set_ylim(30,105); A.grid(alpha=.3); A.set_title(f'st {s}'); A.set_xticks(np.arange(-30,16,2))
    if k==0: A.legend()
plt.tight_layout(); plt.savefig(O+'p10_prof2.png',dpi=55)
