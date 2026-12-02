# pass 2: straighten the photo-09 strip along its (clean) right edge and look at it
import cv2, numpy as np
from p06_p09_lib import *
bgr,L,a,b,C=load('09.png')
rows=np.load(O+'p09_rows.npy')
m=(rows[:,0]>=484)&(rows[:,0]<=700)
y=rows[m,0]; xr=rows[m,2]
# robust smooth fit x_right(y)
knots=np.linspace(y[0],y[-1],8)[1:-1]
sp=LSQUnivariateSpline(y,xr,knots,k=3)
for it in range(3):
    r=xr-sp(y); sig=1.4826*np.median(abs(r-np.median(r)))+1e-3
    w=(abs(r)<3*sig).astype(float)+1e-3
    sp=LSQUnivariateSpline(y,xr,knots,k=3,w=w)
print('right-edge row fit: mad sigma px',sig)
yy=np.arange(470,775,1.0)
# linear extrapolation outside the fitted range using end slopes
def xr_fit(yq):
    yq=np.asarray(yq,float); out=sp(np.clip(yq,y[0],y[-1]))
    lo=yq<y[0]; hi=yq>y[-1]
    out[lo]+=sp.derivative()(y[0])*(yq[lo]-y[0]); out[hi]+=sp.derivative()(y[-1])*(yq[hi]-y[-1])
    return out
edge=np.c_[xr_fit(yy),yy]
cl,s=resample_polyline(edge,0.5)
np.save(O+'p09_edge_init.npy',cl)
gray=cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY).astype(np.float32)
S=[]
for ch in range(3):
    st,offs,n=straighten(bgr[...,ch].astype(np.float32),cl,45,0.25,order=3)
    S.append(st)
S=np.clip(np.stack(S,-1),0,255).astype(np.uint8)   # rows: stations (0.5px), cols: offset (0.25px)
Sv=cv2.resize(S,None,fx=1.5,fy=3,interpolation=cv2.INTER_LINEAR)  # -> 6x along normal?  (0.25px*1.5 -> 6 px/px ; 0.5px *3 -> 6px/px)
Sv=np.ascontiguousarray(np.rot90(Sv,1))  # strip horizontal: station left->right ; offsets vertical
# tick marks: station in px of arc
h,w=Sv.shape[:2]
for st_px in range(0,int(s[-1]),10):
    X=int(st_px*6); cv2.line(Sv,(X,0),(X,10 if st_px%50 else 25),(0,0,255),1)
    if st_px%50==0: cv2.putText(Sv,str(st_px),(X+2,40),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,0,255),1)
# offset ticks: after rot90, row index r corresponds to offset = +45 - r/6
for o in range(-40,41,10):
    Y=int((45-o)*6); cv2.line(Sv,(0,Y),(w,Y),(0,0,255) if o else (0,255,0),1)
    cv2.putText(Sv,str(o),(3,Y-3),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
cv2.imwrite(O+'p09_straight1_a.png',Sv[:,:w//2]); cv2.imwrite(O+'p09_straight1_b.png',Sv[:,w//2:])
print(Sv.shape, 'arc length px',s[-1], 'normal n0',n[0], ' (offset +n is to the',('right' if n[0,0]>0 else 'left'),')')
