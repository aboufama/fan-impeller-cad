# colour sanity test of pixels just inside / outside the contour
import json, numpy as np, cv2, sys
from verify_lib import *
from verify_edge import normals
im=photo(); H,W=im.shape[:2]
lab=cv2.cvtColor((im/255.0).astype(np.float32),cv2.COLOR_BGR2Lab)
lab=cv2.GaussianBlur(lab,(0,0),0.7)
c=np.array(json.load(open(D+(sys.argv[1] if len(sys.argv)>1 else 'contour_fan.json')))['points'])
nrm=normals(c)
def at(off):
    return sample(lab,c+off*nrm,order=1)
Lin=np.median([at(-o)[:,0] for o in (2,2.5,3)],0); Cin=np.median([np.hypot(at(-o)[:,1],at(-o)[:,2]) for o in (2,2.5,3)],0)
Lout=np.median([at(o)[:,0] for o in (2,2.5,3)],0); Cout=np.median([np.hypot(at(o)[:,1],at(o)[:,2]) for o in (2,2.5,3)],0)
ign=cv2.imread(D+'mask_ignore.png',0)>0
inign=ign[np.clip(np.round(c[:,1]).astype(int),0,H-1),np.clip(np.round(c[:,0]).astype(int),0,W-1)]
print('inside  L pct',np.percentile(Lin,[1,5,50,95]).round(1),' C pct',np.percentile(Cin,[5,50,95,99]).round(1))
print('outside L pct',np.percentile(Lout,[1,5,50,95,99]).round(1),' C pct',np.percentile(Cout,[1,5,50,95]).round(1))
# anomalies
a1=(Cin>14)                       # brownish inside
a2=(Cout<10)&(Lout>60)            # light grey/white outside
a3=(Lin<55)                       # dark inside
def runs(maskb,name):
    idx=np.where(maskb)[0]
    if len(idx)==0: print(name,'none'); return
    rr=np.split(idx,np.where(np.diff(idx)>2)[0]+1)
    for r in rr:
        print(f'  {name}: idx {r[0]}-{r[-1]} ({len(r)} pts) at {c[r[0]].round(1)} .. {c[r[-1]].round(1)} ign={inign[r].mean():.1f} Lin={Lin[r].mean():.0f} Cin={Cin[r].mean():.0f} Lout={Lout[r].mean():.0f} Cout={Cout[r].mean():.0f}')
runs(a1,'brown-inside'); runs(a2,'white-outside'); runs(a3,'dark-inside')
