"""Own blade sections on cylinders from the meshed blade patch: chord, pitch, z of both ends; also triangle normals test."""
import numpy as np, json, mylib as L
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
P=np.load('../flowviz/work/patches.npz'); bp=P['rotorBlades_pts']; bt=P['rotorBlades_tri']
# six blades = connected components of the patch
_,inv=np.unique(np.round(bp*1e7).astype(np.int64),axis=0,return_inverse=True); inv=inv.ravel()   # merge the duplicate points at processor seams
n=inv.max()+1; e=inv[np.r_[bt[:,[0,1]],bt[:,[1,2]],bt[:,[2,0]]]]
nc,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False)
tl=lab[inv[bt[:,0]]]; print('components',nc,'triangles per component',np.bincount(tl))
a,b,c=bp[bt[:,0]],bp[bt[:,1]],bp[bt[:,2]]; nA=0.5*np.cross(b-a,c-a); area=np.linalg.norm(nA,axis=1); nh=nA/area[:,None]; cen=(a+b+c)/3
# which way do the triangle normals point?  test with the probe 0.3 mm on either side
idx=np.random.default_rng(0).choice(len(bt),4000,replace=False)
vp=L.sample(cen[idx]+3e-4*nh[idx])['valid'].mean(); vm=L.sample(cen[idx]-3e-4*nh[idx])['valid'].mean()
print('share of points in the fluid 0.3 mm along +normal: %.3f, along -normal: %.3f'%(vp,vm))
print('total blade area both faces cm2',area.sum()*1e4)
R=np.hypot(bp[:,0],bp[:,1])
def section(r,k):
    T=bt[tl==k]; Rt=R[T]; m=(Rt.min(1)<r)&(Rt.max(1)>r); pts=[]
    for i,j in ((0,1),(1,2),(2,0)):
        ra,rb=R[T[m,i]],R[T[m,j]]; cr=(ra-r)*(rb-r)<0; t=(r-ra[cr])/(rb[cr]-ra[cr])
        pts.append(bp[T[m,i]][cr]+t[:,None]*(bp[T[m,j]][cr]-bp[T[m,i]][cr]))
    X=np.concatenate(pts); th=np.arctan2(X[:,1],X[:,0]); th0=np.arctan2(np.sin(th).mean(),np.cos(th).mean())
    th=(th-th0+np.pi)%(2*np.pi)-np.pi; return np.c_[r*th,X[:,2]], th0
def chord(S):
    from scipy.spatial import ConvexHull
    h=S[ConvexHull(S).vertices]; D=np.linalg.norm(h[:,None]-h[None],axis=2); i,j=np.unravel_index(D.argmax(),D.shape)
    le,te=(h[i],h[j]) if h[i,0]>h[j,0] else (h[j],h[i])       # leading edge = end ahead in the sense of rotation (+theta)
    c=np.linalg.norm(le-te); pitch=np.degrees(np.arctan2(le[1]-te[1],le[0]-te[0]))
    # thickness: extent normal to the chord;  mean-line slope by least squares
    t=(le-te)/c; nrm=np.array([-t[1],t[0]]); d=(S-te)@nrm; fit=np.degrees(np.arctan(np.polyfit(S[:,0],S[:,1],1)[0]))
    return c,pitch,le,te,d.max()-d.min(),fit
rows={}
print('  r mm  chord  pitch(sd)   fit-line  zLE    zTE   zmin   zmax  thick  spacing solidity')
for rmm in [42,45,50,55,60,65,70,75,80,85,90,95,95.4,97,99,100,101,102,103,104,105]:
    r=rmm*1e-3; res=[]
    for k in range(nc):
        S,th0=section(r,k); c,pitch,le,te,th_,fit=chord(S); res.append([c*1e3,pitch,le[1]*1e3,te[1]*1e3,S[:,1].min()*1e3,S[:,1].max()*1e3,th_*1e3,fit])
    res=np.array(res); m=res.mean(0); sp=2*np.pi*r/6*1e3
    rows[str(rmm)]=dict(chord_mm=m[0],pitch_deg=m[1],pitch_sd=float(res[:,1].std()),z_le=m[2],z_te=m[3],zmin=m[4],zmax=m[5],thick=m[6],fit_deg=m[7])
    print(f"{rmm:6.1f} {m[0]:6.1f} {m[1]:6.2f}({res[:,1].std():.2f}) {m[7]:7.2f} {m[2]:6.1f} {m[3]:6.1f} {m[4]:6.1f} {m[5]:6.1f} {m[6]:5.2f} {sp:7.1f} {m[0]/sp:.2f}")
json.dump(rows,open('c20_blade_geom.json','w'),indent=1)
np.savez('blade_tri.npz',lab=tl,cen=cen,nh=nh,area=area)
ref=json.load(open('../flowviz/blade_sections_mesh.json'))
print('\ncompare pitch with blade_sections_mesh.json:',{k:(round(v['pitch_deg'],2),round(rows[k]['pitch_deg'],2)) for k,v in ref.items()})
print('tip radius', R.max()*1e3, ' hub-side min radius', R.min()*1e3)
