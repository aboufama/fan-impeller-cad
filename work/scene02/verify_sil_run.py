import json, numpy as np, pickle, cv2
from scipy.optimize import least_squares
from verify_lib import *
from verify_ell import *
from verify_pose import *
from verify_sil import *
P=pickle.load(open(D+'verify_pose_out.pkl','rb')); results=P['results']
c=np.array(json.load(open(D+'contour_fan.json'))['points'])
def seg(i0,i1): 
    return c[i0:i1+1] if i0<=i1 else np.vstack([c[i0:],c[:i1+1]])
arcs={'far_left':seg(2127+4,2187-4),'far_top':seg(166+4,238-4),'left_wall':seg(1592+6,1652-4),'bottom_rim':seg(1003,1059-3),'right_wall':seg(740,832)}
for k,v in arcs.items(): print(k,len(v),v[0].round(1),v[-1].round(1))
use=['far_left','far_top','left_wall','bottom_rim']
def run(fr, with_draft, use=use, verbose=True):
    r=results[fr]; f=r['f']; R=r['R']; t=r['t']
    cimg=project(f,R,t,np.array([[0,0,-0.5]]))[0]
    pts=np.vstack([arcs[k] for k in use])
    ang=np.arctan2(pts[:,1]-cimg[1],pts[:,0]-cimg[0]); rad=np.hypot(pts[:,0]-cimg[0],pts[:,1]-cimg[1])
    def resid(v):
        Ro,rho,h=v[:3]; dr=v[3] if with_draft else 0.0
        rs,zs=profile(Ro,rho,h,dr)
        return envelope_radius(f,R,t,rs,zs,cimg,ang)-rad
    x0=[1.415,0.15,0.95]+([0.0] if with_draft else [])
    s=least_squares(resid,x0,loss='soft_l1',f_scale=0.5,x_scale=[1,0.1,1]+([0.05] if with_draft else []))
    res=resid(s.x)
    o=dict(Ro=s.x[0],rho=s.x[1],h=s.x[2],draft=(s.x[3] if with_draft else 0.0),rms=float(np.sqrt(np.mean(res**2))))
    # per-arc residuals (model - data, + = model outside)
    k0=0; per={}
    for k in use:
        n=len(arcs[k]); per[k]=(float(res[k0:k0+n].mean()),float(res[k0:k0+n].std())); k0+=n
    # right wall residual (not used)
    pr=arcs['right_wall']; angr=np.arctan2(pr[:,1]-cimg[1],pr[:,0]-cimg[0]); radr=np.hypot(pr[:,0]-cimg[0],pr[:,1]-cimg[1])
    rs,zs=profile(o['Ro'],o['rho'],o['h'],o['draft'])
    rr=envelope_radius(f,R,t,rs,zs,cimg,angr)-radr
    o['per']=per; o['right_wall_res']=(float(rr.mean()),float(rr.std()),float(rr.min()),float(rr.max())); o['cimg']=cimg
    if verbose:
        print(f"f/H={fr:.1f} draft={'free' if with_draft else '0   '} Ro={o['Ro']:.4f} rho={o['rho']:.4f} h={o['h']:.4f} draft={o['draft']:+.4f} rms={o['rms']:.3f} | "+' '.join(f"{k}:{per[k][0]:+.2f}±{per[k][1]:.2f}" for k in use)+f" | right wall (unused): mean {rr.mean():+.2f} [{rr.min():+.2f},{rr.max():+.2f}]")
    return o
allo={}
for fr in (0.7,0.8,0.9,1.0,1.1,1.2,1.4):
    allo[(fr,False)]=run(fr,False); allo[(fr,True)]=run(fr,True)
pickle.dump(dict(allo=allo,arcs=arcs),open(D+'verify_sil_out.pkl','wb'))
