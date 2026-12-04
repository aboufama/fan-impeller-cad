"""Blade sections on cylinders (from the meshed blade patch): pitch, chord, solidity."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.makedirs(os.path.join(HERE, "work"), exist_ok=True); os.chdir(os.path.join(HERE, "work"))   # bulk files live in work/ (not in git)
import numpy as np, json
from scipy.spatial import ConvexHull
P=np.load('patches.npz'); bp=P['rotorBlades_pts']; bt=P['rotorBlades_tri']
R=np.hypot(bp[:,0],bp[:,1])
def cyl_segments(r):
    Rt=R[bt]; m=(Rt.min(1)<r)&(Rt.max(1)>r); segs=[]
    for tri in bt[m]:
        pts=[]
        for a,b in ((0,1),(1,2),(2,0)):
            ra,rb=R[tri[a]],R[tri[b]]
            if (ra-r)*(rb-r)<0:
                t=(r-ra)/(rb-ra); pts.append(bp[tri[a]]+t*(bp[tri[b]]-bp[tri[a]]))
        if len(pts)==2: segs.append(pts)
    S=np.array(segs); return np.arctan2(S[...,1],S[...,0]), S[...,2]
def blades(r):
    th,z=cyl_segments(r); tm=np.arctan2(np.sin(th).mean(1),np.cos(th).mean(1))
    o=np.argsort(tm); ts=tm[o]; gaps=np.diff(np.r_[ts,ts[0]+2*np.pi]); cut=np.sort(np.argsort(gaps)[-6:])
    out=[]
    for c in range(6):
        i0=(cut[c-1]+1)%len(ts) if c>0 else (cut[-1]+1)%len(ts); i1=cut[c]
        idx=o[i0:i1+1] if i0<=i1 else np.r_[o[i0:],o[:i1+1]]
        t0=ts[i0]; tt=(th[idx]-t0+np.pi)%(2*np.pi)-np.pi+t0
        out.append((tt,z[idx]))
    return out
if __name__=='__main__':
    res={}
    for r in [0.045,0.055,0.065,0.075,0.085,0.095,0.102]:
        B=blades(r); row=[]
        for tt,zz in B:
            pts=np.c_[r*tt.ravel(),zz.ravel()]; h=pts[ConvexHull(pts).vertices]
            D=np.linalg.norm(h[:,None]-h[None],axis=2); i,j=np.unravel_index(D.argmax(),D.shape); a,b=h[i],h[j]
            if a[0]<b[0]: a,b=b,a          # a = end with the larger theta (ahead in counter-clockwise rotation)
            row.append((np.linalg.norm(a-b)*1e3, np.degrees(np.arctan2(a[1]-b[1],a[0]-b[0])), a[1]*1e3, b[1]*1e3, (pts[:,0].max()-pts[:,0].min())*1e3))
        row=np.array(row); m=row.mean(0); sp=2*np.pi*r/6*1e3
        res[f"{r*1e3:.0f}"]=dict(chord_mm=m[0],pitch_deg=m[1],z_ccw_end_mm=m[2],z_other_end_mm=m[3],spacing_mm=sp,solidity=m[0]/sp,spread_pitch_deg=float(row[:,1].std()))
        print(f"r={r*1e3:3.0f} mm chord={m[0]:5.1f} mm  pitch={m[1]:6.1f} deg (sd {row[:,1].std():.2f})  z at CCW-leading end={m[2]:6.1f}  z other end={m[3]:6.1f}  spacing={sp:5.1f}  solidity={m[0]/sp:.2f}")
    json.dump(res,open('../blade_sections_mesh.json','w'),indent=1)
