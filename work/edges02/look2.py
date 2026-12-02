import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from lib import *
img=load()
def enh(img,s=12,g=60):
    L,a,b=Lchan(img)
    blur=cv2.GaussianBlur(L,(0,0),s)
    sd=np.sqrt(cv2.GaussianBlur((L-blur)**2,(0,0),s))+1.5
    e=np.clip(128+g*(L-blur)/sd,0,255).astype(np.uint8)
    return cv2.cvtColor(e,cv2.COLOR_GRAY2BGR)
E=enh(img)
name=sys.argv[1]; u0,v0,u1,v1,z=map(int,sys.argv[2:7])
c,org=crop_zoom(img,u0,v0,u1,v1,z); grid(c,org,z)
c2,org=crop_zoom(E,u0,v0,u1,v1,z); grid(c2,org,z)
if c.shape[1]*2<=1700:
    cv2.imwrite(f'z_pair_{name}.png',np.hstack([c,c2]))
else:
    cv2.imwrite(f'z_pair_{name}.png',np.vstack([c,c2]))
