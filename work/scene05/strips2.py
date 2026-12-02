import cv2, numpy as np, json
from scipy import ndimage as ndi
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import split, unary_union
from lib import *
im,L,C=load()
H,W=L.shape
bands=np.load('strip_bands.npy',allow_pickle=True).item()
U=np.load('cont_strips_ref.npy')
poly=Polygon(U).buffer(0)
def clean(b,col):
    """median + gaussian smoothing of a band curve v(u); keep only columns where the band is inside the union polygon; extend linearly"""
    u=b[:,0]; v=b[:,col]
    inside=np.array([poly.contains(Point(x,y)) for x,y in zip(u,b[:,1])])
    # largest run of inside points
    idx=np.where(inside)[0]
    u=u[idx[0]:idx[-1]+1]; v=v[idx[0]:idx[-1]+1]
    v=ndi.median_filter(v,size=7,mode='nearest'); v=ndi.gaussian_filter1d(v,1.5,mode='nearest')
    return np.c_[u,v]
def extend(P,n=12,ext=10):
    a=np.polyfit(P[:n,0],P[:n,1],1); b=np.polyfit(P[-n:,0],P[-n:,1],1)
    ul=np.arange(P[0,0]-ext,P[0,0]); ur=np.arange(P[-1,0]+1,P[-1,0]+ext+1)
    return np.vstack([np.c_[ul,np.polyval(a,ul)],P,np.c_[ur,np.polyval(b,ur)]])
cen={k:clean(b,1) for k,b in bands.items()}
upp={k:clean(b,2) for k,b in bands.items()}
low={k:clean(b,3) for k,b in bands.items()}
# split the union polygon by the extended centre lines
pieces=[poly]
for k in sorted(cen):
    ln=LineString(extend(cen[k]))
    new=[]
    for p in pieces:
        try: parts=list(split(p,ln).geoms)
        except Exception as ex: parts=[p]
        new+=parts
    pieces=new
pieces=[p for p in pieces if p.area>150]
pieces.sort(key=lambda p:p.centroid.y)
print('pieces',len(pieces),[round(p.area) for p in pieces],[ (round(p.centroid.x),round(p.centroid.y)) for p in pieces])
small=[p for p in pieces if p.area<1500]
strips=[p for p in pieces if p.area>=1500]
assert len(strips)==7, len(strips)
# attach small slivers (band-end artefacts) to the neighbouring strip with the longest shared boundary
for sp in small:
    j=int(np.argmax([sp.buffer(0.3).intersection(s).area for s in strips])); strips[j]=unary_union([strips[j],sp.buffer(0.05)]).buffer(0)
    print('  sliver area',round(sp.area),'-> strip',j+1)
label=np.zeros((H,W),np.uint8)
conts={}
for i,s in enumerate(strips):
    if s.geom_type!='Polygon': s=max(s.geoms,key=lambda g:g.area)
    P=np.array(s.exterior.coords)[:-1]
    P=resample_closed(P,1.0)
    if signed_area(P)<0: P=P[::-1]
    conts[i+1]=P
    big=np.zeros((H*4,W*4),np.uint8); cv2.fillPoly(big,[np.round((P+0.5)*4-0.5).astype(np.int32).reshape(-1,1,2)],255)
    label[cv2.resize(big,(W,H),interpolation=cv2.INTER_AREA)>=128]=i+1
cv2.imwrite('strips_label.png',label)
np.save('strip_conts.npy',conts,allow_pickle=True); np.save('strip_edges.npy',dict(cen=cen,upp=upp,low=low),allow_pickle=True)
print('label px per strip',[int((label==i).sum()) for i in range(1,8)])
