import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from scipy import ndimage as ndi
img = load_img(); L = load_L(img)
C = np.array(json.load(open(SC+'/contour_fan.json')),float); n=len(C)
N = np.load(OUT+'/unroll_N.npy')
ds = np.arange(-3,17.01,0.25)
prof = np.zeros((len(ds),n),np.float32)
for i,d in enumerate(ds):
    p = C+d*N
    prof[i] = ndi.map_coordinates(L,[p[:,1],p[:,0]],order=3)
np.save(OUT+'/unroll_L.npy',prof)
ref = np.median(prof[(ds>=9)&(ds<=16)],axis=0)
dif = prof-ref[None]
vis = np.clip(127+dif*12,0,255).astype(np.uint8)   # +-10 L units full range
vis = cv2.applyColorMap(vis, cv2.COLORMAP_TWILIGHT_SHIFTED)
per=300; SX=3; SY=3
strips=[]
for r in range(0,n,per):
    seg = vis[:,r:r+per]
    seg = cv2.resize(seg,(seg.shape[1]*SX, seg.shape[0]*SY),interpolation=cv2.INTER_NEAREST)
    pad = np.zeros((seg.shape[0]+20, per*SX,3),np.uint8); pad[20:,:seg.shape[1]]=seg
    for ci in range(r, min(r+per,n)):
        if ci%10==0:
            x=(ci-r)*SX; cv2.line(pad,(x,14 if ci%50 else 8),(x,20),(0,0,255),1)
            if ci%50==0: cv2.putText(pad,str(ci),(x+2,11),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1,cv2.LINE_AA)
    for dd in (0,2,4,6,8,10,12,14,16):
        yy = 20+int(round((dd-ds[0])/0.25*SY)); cv2.line(pad,(0,yy),(8 if dd else 20,yy),(0,255,0),1)
        cv2.putText(pad,str(dd),(10,yy+4),cv2.FONT_HERSHEY_SIMPLEX,0.33,(0,255,0),1,cv2.LINE_AA)
    strips.append(pad)
for j in range(0,len(strips),4):
    cv2.imwrite(OUT+'/unrollD_%d.png'%(j//4), np.vstack(strips[j:j+4]))
