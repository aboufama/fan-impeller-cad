# Unroll a band along the silhouette (from 4 px outside to 16 px inside) to see rim-face bands.
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from scipy import ndimage as ndi
img = load_img(); L = load_L(img)
C = np.array(json.load(open(SC+'/contour_fan.json')),float)
print(C.shape, C[:3], C[-2:])
n=len(C)
# smoothed tangent / inward normal (contour is clockwise on screen => inward normal = rotate tangent by +90deg (cw on screen))
Cs = ndi.gaussian_filter1d(C, 3, axis=0, mode='wrap')
T = np.roll(Cs,-1,0)-np.roll(Cs,1,0); T/= np.linalg.norm(T,axis=1,keepdims=True)
N = np.stack([-T[:,1],T[:,0]],1)   # for clockwise-on-screen (u right, v down): tangent (1,0) at top -> inward (0,1)
m = load_mask()
# check sign
p = C+3*N; ins = m[np.clip(np.round(p[:,1]).astype(int),0,m.shape[0]-1), np.clip(np.round(p[:,0]).astype(int),0,m.shape[1]-1)]>0
print('inside fraction', ins.mean())
ds = np.arange(-4,16.01,0.25)
prof = np.zeros((len(ds),n),np.float32)
st = np.load(OUT+'/raw/stretch.npy').astype(np.float32)
profc = np.zeros((len(ds),n,3),np.float32)
for i,d in enumerate(ds):
    p = C+d*N
    prof[i] = ndi.map_coordinates(L,[p[:,1],p[:,0]],order=1)
    for ch in range(3): profc[i,:,ch] = ndi.map_coordinates(st[...,ch],[p[:,1],p[:,0]],order=1)
np.save(OUT+'/unroll_L.npy',prof); np.save(OUT+'/unroll_N.npy',N)
B = json.load(open(SC+'/blades.json'))
rows=[]
per=880
for r in range(0,n,per):
    seg = profc[:,r:r+per]
    seg = cv2.resize(seg,(seg.shape[1]*2, seg.shape[0]*2),interpolation=cv2.INTER_LINEAR).astype(np.uint8)
    pad = np.zeros((seg.shape[0]+22, per*2,3),np.uint8); pad[22:,:seg.shape[1]]=seg
    for ci in range(r, min(r+per,n)):
        if ci%50==0:
            x=(ci-r)*2; cv2.line(pad,(x,14),(x,22),(0,0,255),1); cv2.putText(pad,str(ci),(x+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,255,255),1,cv2.LINE_AA)
    # d=0 line marker ticks at left
    y0 = 22+int((0-ds[0])/0.25*2); cv2.line(pad,(0,y0),(pad.shape[1],y0),(0,0,255),1)
    for dd in (4,8,12):
        yy = 22+int((dd-ds[0])/0.25*2); cv2.line(pad,(0,yy),(6,yy),(0,255,0),1)
    rows.append(pad)
cv2.imwrite(OUT+'/unroll_strip.png', np.vstack(rows))
for b in B['blades']: print(b['index'], b['contour_index_range'], 'tip', b['tip']['contour_index'])
