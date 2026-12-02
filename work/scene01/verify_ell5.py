# profiles across the thin dark line (one ellipse) along its normals, averaged in 20-degree sectors
from verify_ell import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
T=np.load(D+'verify_ell_traces4.npy',allow_pickle=True).item(); p=T['pdark']
def ell_pts_n(p,tdeg):
    t=np.radians(tdeg); th=np.radians(p[4]); c,s=np.cos(th),np.sin(th)
    x=p[2]*np.cos(t); y=p[3]*np.sin(t)
    P=np.c_[p[0]+x*c-y*s,p[1]+x*s+y*c]
    nx=p[3]*np.cos(t); ny=p[2]*np.sin(t); nn=np.hypot(nx,ny); nx/=nn; ny/=nn
    Nn=np.c_[nx*c-ny*s,nx*s+ny*c]
    return P,Nn
tdeg=np.arange(0,360,0.5); P,Nn=ell_pts_n(p,tdeg)
offs=np.arange(-12,16.01,0.25)
Sx=P[:,None,:]+offs[None,:,None]*Nn[:,None,:]
prof=ndi.map_coordinates(gray,[Sx[...,1],Sx[...,0]],order=3,mode='nearest')
np.save(D+'verify_ell_profstack.npy',prof.astype(np.float32))
# straightened image
img=np.clip(prof.T[::-1],0,255).astype(np.uint8)
cl=cv2.createCLAHE(clipLimit=6.0,tileGridSize=(2,8)); e=cl.apply(img)
e=cv2.resize(e,None,fx=2,fy=6,interpolation=cv2.INTER_CUBIC); e=cv2.cvtColor(e,cv2.COLOR_GRAY2BGR)
for k,o in enumerate(range(-12,17,2)):
    y=int((len(offs)-1-(o+12)/0.25)*6); e[y:y+1,0:12]=(0,255,255); cv2.putText(e,str(o),(14,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,255,255),1)
for a in range(0,360,30):
    x=int(a/0.5*2); e[0:10,x:x+1]=(0,255,0); cv2.putText(e,str(a),(x+2,10),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,255,0),1)
cv2.imwrite(D+'verify_tiles/ell5_straight.png',e)
fig,ax=plt.subplots(3,6,figsize=(19,9))
for k,a0 in enumerate(range(0,360,20)):
    a=ax.ravel()[k]; s=(tdeg>=a0)&(tdeg<a0+20)
    a.plot(offs,np.median(prof[s],axis=0),'k'); a.axvline(0,color='g'); a.grid(True); a.set_title('t %d..%d (0=right, 90=near, 270=far)'%(a0,a0+20),fontsize=8)
    a.set_xticks(range(-12,17,2)); a.tick_params(labelsize=6)
plt.tight_layout(); plt.savefig(D+'verify_tiles/ell5_profiles.png',dpi=65)
