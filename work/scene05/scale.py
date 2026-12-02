import numpy as np, json, cv2
from scipy.spatial import cKDTree
from fit3d import *
from lib import resample_open, resample_closed, signed_area
res=np.load('fit3d_results.npy',allow_pickle=True).item()
E=np.load('strip_edges.npy',allow_pickle=True).item(); cen,upp,low=E['cen'],E['upp'],E['low']
conts=np.load('strip_conts.npy',allow_pickle=True).item()
Lc=np.load('cont_loose_ref.npy'); Cf=np.load('cont_fan_final.npy')
def backproject(P,z,R,t,f):
    """image points -> fan-frame XY on the plane Z_fan=z (model units)"""
    P=np.atleast_2d(P)
    d=np.c_[(P[:,0]-PP[0])/f,(P[:,1]-PP[1])/f,np.ones(len(P))]      # ray dirs in camera frame
    # X_cam = s*d ; X_fan = R^T (X_cam - t) ; require X_fan_z = z
    Rt=R.T; a=d@Rt.T[:, :].T if False else (Rt@d.T).T; b=Rt@t
    s=(z+b[2])/a[:,2]
    X=a*s[:,None]-b
    return X[:,:2]
def ndist(A,B):
    Bd=resample_open(B,0.02) if len(B)<4000 else B
    d,_=cKDTree(Bd).query(A); return d
def plen(P): return float(np.hypot(*np.diff(P,axis=0).T).sum())
def analyse(fm,free_rim,g_units,kerf_mm=1.0,ink_frac=0.25,pitch_mm=10.0,verbose=False):
    p=res[(fm,free_rim)]; f=fm*H_img; R=rot(p[0],p[1]); t=p[2:5]; d=dict(zip(NAMES,p))
    zb=-(d['H_wall']+g_units)
    bp=lambda P:backproject(np.asarray(P,float),zb,R,t,f)
    # strip widths in bench-plane units
    W_white=[];W_cc=[];band=[]
    for k,(a,b) in {2:(12,23),3:(23,34),4:(34,45),5:(45,56),6:(56,67)}.items():
        la=bp(low[a]); ub=bp(upp[b]); ca=bp(cen[a]); cb=bp(cen[b])
        A=resample_open(ub,0.2); dd=ndist(A,la); n=len(dd); W_white.append(dd[int(0.15*n):int(0.85*n)].mean())
        A=resample_open(cb,0.2); dd=ndist(A,ca); n=len(dd); W_cc.append(dd[int(0.15*n):int(0.85*n)].mean())
    for b in (12,23,34,45,56,67):
        u_=bp(upp[b]); l_=bp(low[b]); A=resample_open(u_,0.2); dd=ndist(A,l_); n=len(dd); band.append(dd[int(0.1*n):int(0.9*n)].mean())
    W_white=np.array(W_white); W_cc=np.array(W_cc); band=np.array(band)
    # plastic width of strip k = white width + ink_frac*(band above + band below)/... : ink margin belongs mostly to the tipward edge of each strip
    W_pl=W_white+ink_frac*band[:5]
    unit_mm=(5*pitch_mm-5*kerf_mm)/W_pl.sum()          # mm per model unit
    out=dict(f_px=f,f_over_H=fm,free_rim=free_rim,g_units=g_units,unit_mm=unit_mm,W_white_units=W_white,W_cc_units=W_cc,band_units=band,pose=p,R=R,t=t,zb=zb,d=d)
    return out
def local_scale(pt,zb,R,t,f):
    """px per model unit on the plane z=zb at image point pt (mean of two directions) """
    X=backproject(np.array([pt]),zb,R,t,f)[0]
    q=[project(np.array([[X[0]+dx,X[1]+dy,zb]]),R,t,f)[0] for dx,dy in ((1,0),(0,1))]
    q0=project(np.array([[X[0],X[1],zb]]),R,t,f)[0]
    return float(np.hypot(*(q[0]-q0))),float(np.hypot(*(q[1]-q0)))
if __name__=='__main__':
    np.set_printoptions(linewidth=220,precision=3,suppress=True)
    rows=[]
    for fm in (0.7,1.0,1.4):
        for fr in (True,False):
            for g in (0.0,5.0):
                o=analyse(fm,fr,g)
                d=o['d']; u=o['unit_mm']
                sx,sy=local_scale((350,1070),o['zb'],o['R'],o['t'],o['f_px'])
                rows.append((fm,fr,g,u,2*d['R_out']*u,d['H_wall']*u,2*R_FLOOR*u,-d['z_floor']*u,2*d['R_bosstop']*u,(d['z_bosstop']-d['z_floor'])*u,d['z_bosstop']*u,2*d['R_bossbase']*u,2*d['R_bore']*u,2*d['R_recesstop']*u,0.5*(sx+sy)/u))
                print(f"f={fm} free_rim={fr} g={g}: unit={u:.4f} mm | OD={2*d['R_out']*u:.2f} H_wall={d['H_wall']*u:.1f} floor_d={2*R_FLOOR*u:.2f} recess_top_d={2*d['R_recesstop']*u:.2f} depth={-d['z_floor']*u:.2f} boss_top_d={2*d['R_bosstop']*u:.2f} boss_h={(d['z_bosstop']-d['z_floor'])*u:.2f} proud={d['z_bosstop']*u:.2f} boss_base_d={2*d['R_bossbase']*u:.2f} bore_d={2*d['R_bore']*u:.2f} | bench px/mm at strips={0.5*(sx+sy)/u:.3f} (aniso {sx/u:.3f},{sy/u:.3f})")
                print('     white widths mm',(o['W_white_units']*u).round(2),'c-c mm',(o['W_cc_units']*u).round(2),'bands mm',(o['band_units']*u).round(2))
    np.save('scale_rows.npy',np.array(rows,dtype=float))
