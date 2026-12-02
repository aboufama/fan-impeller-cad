import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from trace import *
from scipy import ndimage as ndi
mask=load_mask(); er=cv2.erode(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
L=Lsm(0.0)
med=cv2.medianBlur(np.clip(L*2.55,0,255).astype(np.uint8),11).astype(np.float32)/2.55
d=L-med
blob=(d<-7)&(er>0)
lab,n=ndi.label(blob,structure=np.ones((3,3)))
out=[]
for i,sl in enumerate(ndi.find_objects(lab),1):
    m=lab[sl]==i; area=int(m.sum())
    if area<2 or area>45: continue
    h,w=m.shape
    if max(h,w)>9: continue
    ys,xs=np.nonzero(m); wgt=-d[sl][m]
    u=float((xs*wgt).sum()/wgt.sum()+sl[1].start); v=float((ys*wgt).sum()/wgt.sum()+sl[0].start)
    out.append((round(u,1),round(v,1),area,round(float(d[sl][m].min()),1)))
print(len(out))
for o in out: print(o)
json.dump(out,open('specks_auto.json','w'))
