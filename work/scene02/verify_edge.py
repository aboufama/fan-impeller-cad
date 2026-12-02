# Independent sub-pixel edge estimate along contour normals: gradient extremum and half-level crossing.
import sys, json, numpy as np, cv2
from scipy.ndimage import gaussian_filter1d, gaussian_filter
from verify_lib import *
def smooth_closed(c, sig):
    return np.stack([gaussian_filter1d(c[:,0],sig,mode='wrap'),gaussian_filter1d(c[:,1],sig,mode='wrap')],1)
def normals(c, sig=3.0):
    cs=smooth_closed(c,sig)
    t=np.roll(cs,-1,0)-np.roll(cs,1,0)
    t/=np.linalg.norm(t,axis=1)[:,None]
    nrm=np.stack([t[:,1],-t[:,0]],1)
    # orientation: shoelace
    area=0.5*np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1])
    if area<0: nrm=-nrm
    return nrm
def edge_offsets(img_f, c, nrm, R=6.0, dt=0.2, sig_px=0.8, win=3.0):
    """img_f: HxW float feature (bright inside, dark outside). returns offset of gradient extremum (signed, + = outward),
    half-level crossing offset, step contrast."""
    offs=np.arange(-R,R+1e-9,dt)
    P=c[:,None,:]+offs[None,:,None]*nrm[:,None,:]
    prof=sample(img_f,P,order=3)            # N x M
    profs=gaussian_filter1d(prof,sig_px/dt,axis=1,mode='nearest')
    g=np.gradient(profs,dt,axis=1)           # negative at a bright->dark edge going outward
    M=len(offs)
    sel=np.abs(offs)<=win
    gi=g.copy(); gi[:,~sel]=np.inf
    k=np.argmin(gi,axis=1)
    k=np.clip(k,1,M-2)
    g0=g[np.arange(len(c)),k-1]; g1=g[np.arange(len(c)),k]; g2=g[np.arange(len(c)),k+1]
    den=(g0-2*g1+g2); den[np.abs(den)<1e-9]=1e-9
    sub=0.5*(g0-g2)/den
    sub=np.clip(sub,-1,1)
    off_g=offs[k]+sub*dt
    gmin=g1
    at_border=(np.abs(offs[k])>=win-dt)
    # half level: plateau inside = median of profile for offs in [-R,-R+2], outside = [R-2,R]
    pin=np.median(prof[:,offs<=-R+2.5],axis=1); pout=np.median(prof[:,offs>=R-2.5],axis=1)
    half=0.5*(pin+pout)
    off_h=np.full(len(c),np.nan)
    for i in range(len(c)):
        d=profs[i]-half[i]
        # crossing from + to - nearest to off_g
        idx=np.where((d[:-1]>0)&(d[1:]<=0))[0]
        if len(idx)==0: continue
        xs=offs[idx]+dt*d[idx]/(d[idx]-d[idx+1])
        j=np.argmin(np.abs(xs-off_g[i]))
        off_h[i]=xs[j]
    return off_g, off_h, pin-pout, -gmin, at_border
if __name__=='__main__':
    src = sys.argv[1] if len(sys.argv)>1 else 'contour_fan.json'
    im=photo().astype(np.float32)
    c=np.array(json.load(open(D+src))['points'])
    nrm=normals(c)
    feats={'blue':im[...,0],'gray':cv2.cvtColor(im.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32),'min':im.min(2)}
    ign=cv2.imread(D+'mask_ignore.png',0)
    inign=ign[np.clip(np.round(c[:,1]).astype(int),0,ign.shape[0]-1),np.clip(np.round(c[:,0]).astype(int),0,ign.shape[1]-1)]>0
    res={}
    for name,f in feats.items():
        og,oh,con,gm,ab=edge_offsets(f,c,nrm)
        good=(con>40)&(~ab)&(~inign)
        print(f'{name:5s}: n_good={good.sum():4d}/{len(c)}  grad-max offset mean={og[good].mean():+.3f} med={np.median(og[good]):+.3f} std={og[good].std():.3f} | half-level mean={np.nanmean(oh[good]):+.3f} med={np.nanmedian(oh[good]):+.3f} std={np.nanstd(oh[good]):.3f}')
        res[name]=(og,oh,con,gm,ab)
    np.savez(D+'verify_edge_'+src.replace('.json','')+'.npz',c=c,nrm=nrm,inign=inign,**{k+'_'+n:v for k,(a,b,cc,d,e) in res.items() for n,v in zip(['og','oh','con','gm','ab'],(a,b,cc,d,e))})
    # per-run report: segments of 60 pts
    og,oh,con,gm,ab=res['blue']
    print('idx   u    v   con  off_g(blue) off_h(blue) off_g(gray)')
    for i0 in range(0,len(c),60):
        s=slice(i0,i0+60)
        print(f'{i0:5d} {c[i0,0]:6.1f} {c[i0,1]:6.1f} {np.median(con[s]):6.1f}  {np.median(og[s]):+.2f}  {np.nanmedian(oh[s]):+.2f}   {np.median(res["gray"][0][s]):+.2f}  ign={inign[s].mean():.2f} border={ab[s].mean():.2f}')
