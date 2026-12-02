# Independent scale derivation: strip cut pitch (10 mm) back-projected to the bench plane, hub OD from own outline model.
import json, numpy as np, pickle
from shapely.geometry import LineString, Point
from verify_lib import *
from verify_ell import *
from verify_pose import *
P=pickle.load(open(D+'verify_pose_out.pkl','rb')); results=P['results']
S=pickle.load(open(D+'verify_sil_out.pkl','rb')); allo=S['allo']
st=json.load(open(D+'strips.json'))
cuts=[]
for s in st['strips'][:6]:
    cuts.append(np.array(s['edge_root_side']['centreline']))      # cut between strip k and k+1
def pitches_on_plane(f,R,t,z):
    L=[backproject_to_plane(f,R,t,c,z)[:,:2] for c in cuts]
    out=[]
    for a,b in zip(L[:-1],L[1:]):
        la,lb=LineString(a),LineString(b)
        # sample the shorter overlapping middle part: stations at 15..85 % of each line, distance to the other line, symmetric mean
        da=[lb.distance(la.interpolate(fr,normalized=True)) for fr in np.linspace(0.15,0.85,15)]
        db=[la.distance(lb.interpolate(fr,normalized=True)) for fr in np.linspace(0.15,0.85,15)]
        # keep only stations whose nearest point is interior to the other line (not its end)
        out.append(0.5*(np.median(da)+np.median(db)))
    return np.array(out)
def derive(fr, draft=False, strip_h_mm=3.0, hub_h_override=None, verbose=True):
    r=results[fr]; o=allo[(fr,draft)]
    f,R,t=r['f'],r['R'],r['t']
    h=o['h'] if hub_h_override is None else hub_h_override     # units of recess-top radius
    mm_per_unit=27.8
    for _ in range(6):
        zb=-h+strip_h_mm/mm_per_unit
        p=pitches_on_plane(f,R,t,zb)
        pos=np.r_[0,np.cumsum(p)]
        slope=np.polyfit(np.arange(len(pos)),pos,1)[0]
        mm_per_unit=10.0/slope
    res=dict(f_over_H=fr,mm_per_unit=mm_per_unit,pitch_mm=(p*mm_per_unit),hub_OD_mm=2*o['Ro']*mm_per_unit,recess_top_D_mm=2*mm_per_unit,
             recess_floor_D_mm=2*r['r'][1]*mm_per_unit,boss_base_D_mm=2*r['r'][2]*mm_per_unit,boss_top_D_mm=2*r['r'][3]*mm_per_unit,
             recess_depth_mm=-r['z'][1]*mm_per_unit,boss_base_z_mm=r['z'][2]*mm_per_unit,boss_top_z_mm=r['z'][3]*mm_per_unit,
             wall_height_mm=h*mm_per_unit,shoulder_radius_mm=o['rho']*mm_per_unit,draft_mm=o['draft']*mm_per_unit,
             cam_dist_mm=float(np.linalg.norm(t))*mm_per_unit)
    if verbose:
        print(f"f/H={fr:.1f} draft={'free' if draft else '0'} strip_h={strip_h_mm} mm/unit={mm_per_unit:.3f} pitches={np.round(res['pitch_mm'],2)} hubOD={res['hub_OD_mm']:.2f} recessTopD={res['recess_top_D_mm']:.2f} floorD={res['recess_floor_D_mm']:.2f} bossBaseD={res['boss_base_D_mm']:.2f} bossTopD={res['boss_top_D_mm']:.2f} depth={res['recess_depth_mm']:.2f} bossTopZ={res['boss_top_z_mm']:.2f} wallH={res['wall_height_mm']:.2f} rho={res['shoulder_radius_mm']:.2f}")
    return res
if __name__=='__main__':
    out={}
    for fr in (0.7,0.8,0.9,1.0,1.1,1.2,1.4):
        out[(fr,0)]=derive(fr)
    print('--- draft free')
    for fr in (0.7,1.0,1.4): out[(fr,1)]=derive(fr,draft=True)
    print('--- sensitivity at f=1.0H: strip height 0 / 6 mm')
    a=derive(1.0,strip_h_mm=0.0); b=derive(1.0,strip_h_mm=6.0)
    print('--- sensitivity at f=1.0H: bench plane lower/higher than hub rim by 5 mm (hub not resting on rim / h error)')
    h0=allo[(1.0,False)]['h']
    c=derive(1.0,hub_h_override=h0+5/27.8); d=derive(1.0,hub_h_override=h0-5/27.8)
    print('d(hubOD)/d(h) = %.3f mm per mm'%((c['hub_OD_mm']-d['hub_OD_mm'])/10))
    pickle.dump(out,open(D+'verify_scale_out.pkl','wb'))
