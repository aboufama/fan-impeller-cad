# Rim-face bands: trace the inner boundary (step from the brighter rim band down to the blade surface)
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from trace import *
from scipy import ndimage as ndi
import zoom, pickle
img = load_img(); L = load_L(img)
C = np.array(json.load(open(SC+'/contour_fan.json')),float); nC=len(C)
Cs = ndi.gaussian_filter1d(C, 2, axis=0, mode='wrap')
T = np.roll(Cs,-1,0)-np.roll(Cs,1,0); T/= np.linalg.norm(T,axis=1,keepdims=True)
N = np.stack([-T[:,1],T[:,0]],1)
def rim(lo,hi,d0,hw=3.5,sigma=1.0,lam=2.0):
    idx = np.arange(lo,hi)%nC
    guide = Cs[idx]+d0*N[idx]
    r = trace(L, guide, 'edge', hw, sigma, sign=-1, lam=lam, pre_resampled=True)
    r['idx']=idx
    # width = distance from the traced point to the silhouette contour (nearest contour point)
    from scipy.spatial import cKDTree
    r['width'] = cKDTree(C).query(r['pts'])[0]
    # bright ridge position between contour and inner boundary
    return r
RIMS = dict(b4=(392,620,5.5), b5=(1027,1215,5.5), b0=(1569,1700,6.5), b2=(2613,2830,6.0), b3=(3250,3513+70,5.5), b1=(2064,2200,4.0))
R={}
for k,(lo,hi,d0) in RIMS.items():
    r = rim(lo,hi,d0); R[k]=r
    w=r['width']; s=r['score']
    print(k, 'n',len(w))
    for a in range(0,len(w),20):
        print('   idx %4d: width %.2f +- %.2f  grad %.2f  d %.2f atlim %d'%(r['idx'][a], np.median(w[a:a+20]), np.std(w[a:a+20]), np.median(s[a:a+20]), np.median(r['d'][a:a+20]), r['at_limit'][a:a+20].sum()))
pickle.dump(R, open(OUT+'/rim.pkl','wb'))
imgf = img.astype(np.float32)
zoom.A = (255*np.clip((imgf-170)/(256-170),0,1)).astype(np.uint8)
def show(name,u0,v0,w,h,s,keys):
    zoom.zoom(name,u0,v0,w,h,s,polys=[(R[k]['pts'],(0,255,0)) for k in keys]+[(C,(255,0,255))],both=False,tick=10)
show('r_b4',245,690,155,80,8,['b4'])
show('r_b5',225,495,125,100,8,['b5'])
show('r_b0',425,335,60,155,8,['b0'])
show('r_b2',610,612,170,90,8,['b2'])
show('r_b3a',505,715,60,130,8,['b3'])
show('r_b3b',400,840,160,115,8,['b3'])
