# Independent sub-pixel edge estimate along contour normals (linear-light colour projection,
# half-level crossing and gradient maximum).  Usage: verify_edge.py contour.json tag
import sys
from verify_common import *
from scipy import ndimage as ndi
src=sys.argv[1] if len(sys.argv)>1 else 'contour_fan.json'
tag=sys.argv[2] if len(sys.argv)>2 else 'orig'
c=np.array(json.load(open(D+src))); N=len(c)
# linear light
srgb=IM[...,::-1].astype(np.float64)/255.0
lin=np.where(srgb<=0.04045,srgb/12.92,((srgb+0.055)/1.055)**2.4)
gray=cv2.cvtColor(IM,cv2.COLOR_BGR2GRAY).astype(np.float64)
def normals(c,sig=3.0):
    cs=ndi.gaussian_filter1d(c,sig,axis=0,mode='wrap')
    t=np.roll(cs,-1,axis=0)-np.roll(cs,1,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)
    n=np.c_[t[:,1],-t[:,0]]
    return n
n=normals(c)
# orientation: contour clockwise on screen (u right, v down) -> outward normal = (t_v,-t_u)?? test with area
area=0.5*np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1])
m=cv2.imread(D+'mask_fan.png',0)>0
tst=c+3*n; ins=ndi.map_coordinates(m.astype(np.float32),[tst[:,1],tst[:,0]],order=1)
if ins.mean()>0.5: n=-n
print('signed area',area,'N',N)
step=0.25; offs=np.arange(-10,10+1e-9,step)
P=c[:,None,:]+offs[None,:,None]*n[:,None,:]
prof=np.stack([ndi.map_coordinates(lin[...,k],[P[...,1],P[...,0]],order=3,mode='nearest') for k in range(3)],-1)  # N x M x 3
gprof=ndi.map_coordinates(gray,[P[...,1],P[...,0]],order=3,mode='nearest')
np.save(D+'verify_prof_%s.npy'%tag,prof.astype(np.float32))
# light smoothing ALONG the contour (3 samples) to beat noise, none across
prof_s=ndi.uniform_filter1d(prof,3,axis=0,mode='wrap')
io=lambda a,b:(offs>=a)&(offs<=b)
res=np.full((N,6),np.nan)   # d_half, d_grad, contrast, d_half_gray, width, quality
for i in range(N):
    p=prof_s[i]
    cin=p[io(-6,-3)].mean(0); cout=p[io(3,6)].mean(0)
    dv=cin-cout; nn=dv@dv
    if nn<1e-4: continue
    s=(p-cout)@dv/nn        # 1 inside, 0 outside
    s=ndi.gaussian_filter1d(s,0.5/step)   # sigma 0.5 px across
    # half-level crossing nearest to 0 within +-4 px, going from >0.5 (inside) to <0.5 (outside)
    cr=np.nonzero((s[:-1]>=0.5)&(s[1:]<0.5))[0]
    if len(cr)==0: continue
    xs=offs[cr]+step*(s[cr]-0.5)/(s[cr]-s[cr+1])
    j=np.argmin(np.abs(xs)); d_half=xs[j]
    g=-np.gradient(s,step)
    w=np.abs(offs-d_half)<=2.0
    idx=np.nonzero(w)[0]; k=idx[np.argmax(g[idx])]
    if 0<k<len(g)-1:
        y0,y1,y2=g[k-1],g[k],g[k+1]; den=y0-2*y1+y2
        d_grad=offs[k]+(0.5*(y0-y2)/den*step if den<0 else 0)
    else: d_grad=np.nan
    # 10-90 width
    try:
        lo=np.nonzero(s[:cr[j]+1]<0.9)[0]; 
        x90=offs[np.nonzero(s[:cr[j]+1]>=0.9)[0][-1]]; x10=offs[cr[j]+1+np.nonzero(s[cr[j]+1:]<=0.1)[0][0]]
        wd=x10-x90
    except Exception: wd=np.nan
    # quality: monotonic-ish and plateau flatness
    flat_in=np.abs(s[io(-6,-3)]-1).max(); flat_out=np.abs(s[io(3,6)]).max()
    res[i]=[d_half,d_grad,np.sqrt(nn),np.nan,wd,max(flat_in,flat_out)]
np.save(D+'verify_edge_%s.npy'%tag,res)
ign=cv2.imread(D+'mask_ignore.png',0)>0
ig=ndi.map_coordinates(ign.astype(np.float32),[c[:,1],c[:,0]],order=0)>0
ok=np.isfinite(res[:,0])&np.isfinite(res[:,1])&(res[:,2]>0.12)&(res[:,5]<0.35)&~ig&(np.abs(res[:,0])<4)
print('usable',ok.sum(),'of',N,' ignored',ig.sum())
for nm,k in (('half-level (linear light)',0),('gradient max (linear light)',1)):
    d=res[ok,k]; print('%-28s mean %+.3f  median %+.3f  std %.3f  p5 %+.2f p95 %+.2f'%(nm,d.mean(),np.median(d),d.std(),*np.percentile(d,[5,95])))
print('10-90 width median',np.nanmedian(res[ok,4]))
# per-segment
B=json.load(open(D+'blades.json'))
segs=[]
for b in B['blades']:
    a,e=b['contour_index_range']; idx=np.arange(a,e+1) if e>=a else np.r_[np.arange(a,N),np.arange(0,e+1)]
    tip=b['tip']['contour_index']
    k=np.nonzero(idx==tip)[0][0]
    segs.append(('blade%d ccw/high edge'%b['index'],idx[:k])); segs.append(('blade%d cw/low edge'%b['index'],idx[k:]))
for nm,rng in B['gaps'].items():
    if nm=='note': continue
    a,e=rng; segs.append(('gap '+nm,np.arange(a,e+1)))
for nm,idx in segs:
    o=ok[idx]
    if o.sum()<3: print('%-26s n=%d'%(nm,o.sum())); continue
    print('%-26s n=%4d/%4d  half %+.2f +- %.2f   grad %+.2f +- %.2f  contrast %.2f width %.2f'%(nm,o.sum(),len(idx),res[idx][o,0].mean(),res[idx][o,0].std(),res[idx][o,1].mean(),res[idx][o,1].std(),res[idx][o,2].mean(),np.nanmedian(res[idx][o,4])))
# straightened strips for visual inspection
SA=3; SX=12
strip=(np.clip(prof,0,1)**(1/2.2)*255).astype(np.uint8)[...,::-1]   # N x M x 3 (BGR), display gamma
strip=np.transpose(strip,(1,0,2))[::-1]      # rows: outside at top, inside at bottom
big=cv2.resize(strip,(N*SA,int(len(offs)*step*SX)),interpolation=cv2.INTER_CUBIC)
Hs=big.shape[0]; mid=Hs/2
def yof(d): return mid-d*SX
chunk=390
for k0 in range(0,N,chunk):
    k1=min(N,k0+chunk)
    img=big[:,k0*SA:k1*SA].copy()
    for i in range(k0,k1):
        x=int((i-k0+0.5)*SA)
        if i%10==0: img[int(mid)-1:int(mid)+1,x-1:x+1]=(0,0,255)      # current contour = centre row (sparse red dots)
        if np.isfinite(res[i,0]) and ok[i] and i%2==0:
            y=int(round(yof(res[i,0]))); 
            if 0<=y<Hs: img[y,x]=(0,255,0)
        if ig[i]: img[0:4,x-1:x+2]=(255,255,0)
        if i%50==0: cv2.putText(img,str(i),(x,Hs-4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(255,0,255),1,cv2.LINE_AA)
    cv2.imwrite(D+'verify_tiles/strip_%s_%04d.png'%(tag,k0),img)
