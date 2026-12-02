import json, numpy as np, pickle
from verify_lib import *
from verify_ell import *
from verify_pose import *
hub=json.load(open(D+'hub.json')); F={f['name']:f for f in hub['features']}
out=pickle.load(open(D+'verify_ell_out.pkl','rb'))
sets={}
e,p,inl=out['recess_top_edge_far']; sets['recess_top_edge']=p[inl]
e,p,inl=out['recess_floor_edge']; sets['recess_floor_edge']=p[inl]
e,p,inl=out['boss_base']; sets['boss_base']=p[inl]
e,p,inl=out['boss_top_edge']
phi=np.degrees(np.arctan2(p[:,1]-F['boss_top_edge']['cy'],p[:,0]-F['boss_top_edge']['cx']))%360
near=(phi<205)|(phi>335)
sets['boss_top_edge']=p[near]; sets_far_boss=p[~near]
names=['recess_top_edge','recess_floor_edge','boss_base','boss_top_edge']
for k in names: print(k,len(sets[k]))
# initial guess: axis direction. +Z projects toward (-0.318,-0.948) on screen and points toward the camera.
# camera frame: x right, y down, z forward. Fan Z in camera coords ~ (-0.32*s, -0.95*s, -c) with s=sin(tilt), c=cos(tilt)
results={}
for fr in (0.6,0.7,0.8,0.9,1.0,1.1,1.2,1.4,1.6):
    f=fr*1124
    best=None
    for tilt in (20,28,36):
        s,c=np.sin(np.deg2rad(tilt)),np.cos(np.deg2rad(tilt))
        zc=np.array([-0.318*s,-0.948*s,-c])
        # rot_axis(ax,ay)@[0,0,1] = Ry@[0,-sin ax, cos ax] = [sy*cos ax, -sin ax, cy*cos ax]
        ax=np.arcsin(-zc[1]); ax=np.pi-ax      # cos ax negative (Z toward camera)
        ay=np.arctan2(zc[0]/np.cos(ax), zc[2]/np.cos(ax))
        tz=f/F['recess_top_edge']['a']
        t0=np.array([(F['recess_top_edge']['cx']-PP[0])/f*tz,(F['recess_top_edge']['cy']-PP[1])/f*tz,tz])
        x0=np.r_[ax,ay,t0,[0.925,0.53,0.444],[-0.065,-0.075,0.075]]
        r=fit_pose(f,sets,names,x0=x0)
        if best is None or r['cost']<best['cost']: best=r
    r=best; results[fr]=r
    zc=r['R'][:,2]
    # angle between view ray to hub centre and fan axis
    ray=r['t']/np.linalg.norm(r['t'])
    tilt_ray=np.degrees(np.arccos(abs(ray@zc))); tilt_opt=np.degrees(np.arccos(abs(zc[2])))
    # vanishing point of the axis
    vp=r['f']*zc[:2]/zc[2]+PP
    # far boss points residual vs model
    ebt=circle_ellipse(f,r['R'],r['t'],r['r'][3],r['z'][3])
    dfar=ell_dist(sets_far_boss,ebt)[0]
    print(f"f/H={fr:.1f} cost={r['cost']:.2f} rms={r['rms']:.3f} tilt(ray)={tilt_ray:.2f} tilt(optax)={tilt_opt:.2f} VP=({vp[0]:.0f},{vp[1]:.0f}) r={np.round(r['r'],4)} z={np.round(r['z'],4)} farBossRes={dfar.mean():+.2f}")
pickle.dump(dict(results=results,sets=sets,names=names,sets_far_boss=sets_far_boss),open(D+'verify_pose_out.pkl','wb'))
r=results[1.0]
print('ellipses of the joint model at f=1.0H vs author:')
for i,nm in enumerate(names):
    e=circle_ellipse(r['f'],r['R'],r['t'],r['r'][i],r['z'][i]); a=F[nm]
    print(f"  {nm:18s} model: cx={e['cx']:.2f} cy={e['cy']:.2f} a={e['a']:.2f} b={e['b']:.2f} th={e['theta_deg']:.2f} b/a={e['b']/e['a']:.4f} | author: {a['cx']:.2f} {a['cy']:.2f} {a['a']:.2f} {a['b']:.2f} {a['theta_deg']:.2f} {a['b']/a['a']:.4f}")
