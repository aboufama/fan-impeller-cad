import cv2, numpy as np, json
from scipy import ndimage as ndi
from skimage import measure
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import split, unary_union
from lib import *
from mask3 import raster
im=load(); H,W=im.shape[:2]
res=np.load('sep_raw.npy',allow_pickle=True).item()
cu=np.load('cont_strips_ref.npy')
union_mask=raster(cu)
dist=ndi.distance_transform_edt(union_mask)
upoly=Polygon(cu).buffer(0)
def med(x,w=9): return ndi.median_filter(x,size=w,mode='nearest')
seps={}
for key,r in res.items():
    cen=r['cen'].copy(); up=r['up'].copy(); lo=r['lo'].copy(); mn=r['mn']
    # validity: inside union by >=2.5 px and band depth ok
    d=bilinear(dist,mn)
    ok=(d>=2.5)&(r['dep']>15)
    idx=np.where(ok)[0]; i0,i1=idx[0],idx[-1]
    sl=slice(i0,i1+1)
    # robust smoothing of offsets: median filter each coordinate along the line
    def sm(a):
        a=a[sl]
        return np.stack([ndi.gaussian_filter1d(med(a[:,0]),1.0,mode='nearest'),ndi.gaussian_filter1d(med(a[:,1]),1.0,mode='nearest')],1)
    cen_s,up_s,lo_s=sm(cen),sm(up),sm(lo)
    # extend centreline to cut the union
    def ext(p,n=12,L=14):
        a=p[:n]; dirv=a[0]-a[-1]; dirv/=np.hypot(*dirv)
        return p[0]+dirv*np.arange(L,0,-1)[:,None]
    cen_ext=np.vstack([ext(cen_s),cen_s,ext(cen_s[::-1])[::-1]])
    line=LineString(cen_ext).intersection(upoly)
    if line.geom_type!='LineString':
        line=max(line.geoms,key=lambda g:g.length)
    cut=np.array(line.coords)
    seps[key]=dict(cen=cen_s,up=up_s,lo=lo_s,cut=cut,wid=med(r['wid'][sl]))
    print(key,'valid',i0,i1,'cut ends',cut[0].round(1),cut[-1].round(1),'bandwidth med %.2f'%np.median(seps[key]['wid']))
np.save('seps.npy',seps,allow_pickle=True)
# label image: split union polygon by cut lines
keys=['12','23','34','45','56','67']
pieces=[upoly]
for k in keys:
    ln=LineString(np.vstack([seps[k]['cut'][0]+(seps[k]['cut'][0]-seps[k]['cut'][1])*3/np.hypot(*(seps[k]['cut'][0]-seps[k]['cut'][1])),seps[k]['cut'],seps[k]['cut'][-1]+(seps[k]['cut'][-1]-seps[k]['cut'][-2])*3/np.hypot(*(seps[k]['cut'][-1]-seps[k]['cut'][-2]))]))
    new=[]
    for p in pieces:
        try:
            g=split(p,ln); new+=list(g.geoms)
        except Exception as e:
            new.append(p)
    pieces=new
pieces=[p for p in pieces if p.area>30]
pieces.sort(key=lambda p:p.centroid.y)
print('n pieces',len(pieces),[round(p.area) for p in pieces])
label=np.zeros((H,W),np.uint8)
polys={}
for i,p in enumerate(pieces[:7]):
    c=np.array(p.exterior.coords)[:-1]
    polys[i+1]=c
    label[raster(c)]=i+1
cv2.imwrite('strips_label.png',label)
np.save('strip_polys.npy',polys,allow_pickle=True)
vis=im.copy()
cols=[(0,0,255),(0,200,0),(255,0,0),(0,200,255),(255,0,255),(255,200,0),(128,0,255)]
from zoomc import zoom
conts=[polys[i] for i in range(1,8)]
zoom('strip_polys',95,762,335,1032,4,conts,cols=cols,closed=True)
