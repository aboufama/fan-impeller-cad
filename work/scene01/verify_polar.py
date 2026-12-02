from verify_common import *
from scipy import ndimage as ndi
C0=np.array([481.0,589.0]); K=0.90
srgb=IM[...,::-1].astype(np.float64)/255.0
gray=cv2.cvtColor(IM,cv2.COLOR_BGR2GRAY).astype(np.float64)
phis=np.radians(np.arange(0,360,0.5)); rs=np.arange(0,150,0.25)
U=C0[0]+rs[None,:]*np.cos(phis)[:,None]; V=C0[1]+K*rs[None,:]*np.sin(phis)[:,None]
pol=ndi.map_coordinates(gray,[V,U],order=3,mode='nearest')     # (n_phi, n_r)
np.save(D+'verify_polar.npy',pol.astype(np.float32))
img=np.clip(pol.T[::-1],0,255).astype(np.uint8)       # rows: r decreasing downward->  top = large r
cl=cv2.createCLAHE(clipLimit=8.0,tileGridSize=(4,8))
e=cl.apply(img)
e=cv2.resize(e,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
e=cv2.cvtColor(e,cv2.COLOR_GRAY2BGR)
for r in range(0,150,10):
    y=int((len(rs)-1-r/0.25)*2); cv2.putText(e,str(r),(2,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
    e[y:y+1,0:20]=(0,255,255)
for p in range(0,360,30):
    x=int(p/0.5*2); cv2.putText(e,str(p),(x+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,0),1); e[0:16,x:x+1]=(0,255,0)
cv2.imwrite(D+'verify_tiles/polar_clahe.png',e); print(e.shape)
