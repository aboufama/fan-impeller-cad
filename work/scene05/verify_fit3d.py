"""Independent coaxial-circle 3D hub fit (own implementation) for the scale audit.
Fan frame: Z = axis (+Z out of the closed face), origin on the axis in the plane of the recess top edge (annular top face).
Camera: X_cam = R X_fan + t, pinhole, principal point at the image centre, no distortion.
Gauge: recess floor edge radius = 26 model units (same gauge as the author, to compare numbers directly)."""
from verify_ell import *
W,Him=954,1360; PP=np.array([(W-1)/2,(Him-1)/2])
def rot_from(ax,ay):
    # fan Z axis direction in camera coords from two tilt angles about camera x,y applied to -z (looking at camera => +Z fan ~ -Z cam)
    cx,sx=np.cos(ax),np.sin(ax); cy,sy=np.cos(ay),np.sin(ay)
    Rx=np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]]); Ry=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])
    R0=np.diag([1.0,-1.0,-1.0])     # fan x -> cam x, fan y -> -cam y, fan z -> -cam z (top face toward the camera)
    return Ry@Rx@R0
def proj_circle(R,t,f,rad,z,n=64):
    a=np.linspace(0,2*np.pi,n,endpoint=False)
    X=np.c_[rad*np.cos(a),rad*np.sin(a),np.full(n,z)]@R.T+t
    return np.c_[f*X[:,0]/X[:,2]+PP[0], f*X[:,1]/X[:,2]+PP[1]]
def circ_ellipse(R,t,f,rad,z):
    return fit_ellipse_direct(proj_circle(R,t,f,rad,z))
def load_points():
    d=np.load(D+'verify_ell_pts.npz'); pk=np.load(D+'verify_recess_top_near_peaks.npy')
    bore=np.load(D+'verify_bore_pts.npy'); fits=json.load(open(D+'verify_ell_fits.json'))
    bd=ell_dist(fits['bore_round'],bore); bore=bore[np.isfinite(bd)&(np.abs(bd)<0.6)]
    P=np.array(json.load(open(D+'contour_fan.json'))['points'])
    return dict(boss_top=d['boss_top_edge'],boss_base=d['boss_base'],floor=np.vstack([d['recess_floor_edge_far'],d['recess_floor_edge_nearline']]),
                rtop=d['recess_top_edge'],rtop_near=pk[:,:2],bore=bore,sil=np.load(D+'verify_sil_gap_pts.npy'),
                rim=np.vstack([P[1126:1174],P[1362:1397]]),rim_scar=P[1059:1102])
RF=26.0
def unpack(p):
    return dict(ax=p[0],ay=p[1],t=p[2:5],z_f=p[5],R_bb=p[6],R_bt=p[7],z_bt=p[8],R_bore=p[9],R_rt=p[10],R_out=p[11],z_sil=p[12],R_rim=p[13],z_rim=p[14])
def residuals(p,f,pts,w_rim=1.0,parts=False):
    q=unpack(p); R=rot_from(q['ax'],q['ay']); t=q['t']
    spec=[('floor',RF,q['z_f'],1.0),('boss_base',q['R_bb'],q['z_f'],1.0),('boss_top',q['R_bt'],q['z_bt'],1.0),('bore',q['R_bore'],q['z_bt'],1.0),
          ('rtop',q['R_rt'],0.0,1.0),('rtop_near',q['R_rt'],0.0,0.3),('sil',q['R_out'],q['z_sil'],1.0),('rim',q['R_rim'],q['z_rim'],w_rim)]
    out=[];od={}
    for nm,rad,z,w in spec:
        e=circ_ellipse(R,t,f,rad,z); r=ell_dist(e,pts[nm]); od[nm]=r
        out.append(w*r/np.sqrt(len(r))*10)     # each feature weighted equally (rms-like), x10 for scaling
    return od if parts else np.concatenate(out)
def fit(f,pts,p0=None,fix=None):
    if p0 is None:
        Z0=f*RF/97.3
        p0=np.array([0.1,0.15,(499.5-PP[0])*Z0/f,(468.5-PP[1])*Z0/f,Z0,-2.5,14.8,12.2,2.5,3.0,27.8,39.8,-4.0,40.0,-30.0])
    free=np.ones(len(p0),bool)
    if fix:
        for k,v in fix.items(): p0[k]=v; free[k]=False
    def fun(x):
        p=p0.copy(); p[free]=x; return residuals(p,f,pts)
    r=least_squares(fun,p0[free],x_scale='jac',loss='soft_l1',f_scale=3.0,max_nfev=200)
    p=p0.copy(); p[free]=r.x
    return p,r
if __name__=='__main__':
    pts=load_points()
    print({k:len(v) for k,v in pts.items()})
    out={}
    for fr in (0.7,1.0,1.4):
        f=fr*Him; p,r=fit(f,pts); q=unpack(p); R=rot_from(q['ax'],q['ay']); od=residuals(p,f,pts,parts=True)
        zc=R[:,2]; ray=q['t']/np.linalg.norm(q['t'])
        tilt=np.rad2deg(np.arccos(abs(zc@ray))); plane_tilt=np.rad2deg(np.arccos(abs(zc[2])))
        # projected +Z direction at hub origin
        o=q['t']; a=o+zc*1.0; uo=f*o[:2]/o[2]; ua=f*a[:2]/a[2]; dz=ua-uo
        print('f=%.1fH: rms px: '%fr+' '.join('%s %.2f'%(k,np.sqrt((v**2).mean())) for k,v in od.items()))
        print('   tilt(axis,ray)=%.2f deg, plane tilt=%.2f, proj +Z dir %.1f deg, %.3f px/unit height ; t=%s'%(tilt,plane_tilt,np.rad2deg(np.arctan2(dz[1],dz[0])),np.hypot(*dz),np.round(q['t'],2)))
        print('   units: z_floor %.3f R_bb %.3f R_bt %.3f z_bt %.3f R_bore %.3f R_rt %.3f R_out %.3f z_sil %.2f R_rim %.2f z_rim %.2f'%(q['z_f'],q['R_bb'],q['R_bt'],q['z_bt'],q['R_bore'],q['R_rt'],q['R_out'],q['z_sil'],q['R_rim'],q['z_rim']))
        out['%.1f'%fr]=dict(p=p.tolist(),f=f,tilt=tilt)
        # rim variants: R_rim fixed = R_out
        p2,r2=fit(f,pts,p0=p.copy(),fix={13:q['R_out']}); q2=unpack(p2); od2=residuals(p2,f,pts,parts=True)
        print('   rim with R_rim=R_out: z_rim %.2f (rim rms %.2f) | scar-arc pts vs rim ellipse free: mean %+.2f, fixedR: mean %+.2f'%(q2['z_rim'],np.sqrt((od2['rim']**2).mean()),
              ell_dist(circ_ellipse(R,q['t'],f,q['R_rim'],q['z_rim']),pts['rim_scar']).mean(), ell_dist(circ_ellipse(rot_from(q2['ax'],q2['ay']),q2['t'],f,q2['R_rim'],q2['z_rim']),pts['rim_scar']).mean()))
        out['%.1f'%fr]['p_rimfixed']=p2.tolist()
    json.dump(out,open(D+'verify_fit3d.json','w'),indent=1)
