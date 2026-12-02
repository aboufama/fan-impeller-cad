import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from lib import *
img=load()
def enh(img):
    L,a,b=Lchan(img)
    blur=cv2.GaussianBlur(L,(0,0),12)
    sd=np.sqrt(cv2.GaussianBlur((L-blur)**2,(0,0),12))+1.5
    e=np.clip(128+60*(L-blur)/sd,0,255).astype(np.uint8)
    return cv2.cvtColor(e,cv2.COLOR_GRAY2BGR)
E=enh(img)
regions={
 'b0root':(280,225,420,305,7),
 'b1root':(450,235,560,375,6),
 'rwall':(480,300,550,460,6),
 'sliver':(385,430,525,540,6),
 'b4root':(290,445,410,525,7),
 'b5root':(255,325,335,435,7),
}
names=sys.argv[1:] or list(regions)
for n in names:
    u0,v0,u1,v1,z=regions[n]
    c,org=crop_zoom(img,u0,v0,u1,v1,z); grid(c,org,z)
    cv2.imwrite(f'z_raw_{n}.png',c)
    c,org=crop_zoom(E,u0,v0,u1,v1,z); grid(c,org,z)
    cv2.imwrite(f'z_enh_{n}.png',c)
