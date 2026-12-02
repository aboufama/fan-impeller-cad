"""Seeds (from visual inspection of zoomed crops / candidate chains) and guided snapping for every interior feature of photo 02."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from trace import *
import pickle
hub=json.load(open(SCENE+'/hub.json')); far=[f for f in hub['features'] if f['name']=='wall_silhouette_far'][0]
bl=json.load(open(SCENE+'/blades.json'))['blades']
cont=np.array(json.load(open(SCENE+'/contour_fan.json'))['points'])
def cseg(i0,i1,inset):
    """contour points i0..i1 (clockwise, may wrap) offset inward by inset px"""
    n=len(cont); idx=np.arange(i0,i1+1 if i1>=i0 else i1+1+n)%n
    P=cont[idx]; k=4
    T=cont[(idx+k)%n]-cont[(idx-k)%n]; T/=np.hypot(T[:,0],T[:,1])[:,None]
    N=np.stack([-T[:,1],T[:,0]],1)
    return P+inset*N, idx
F={}
def add(name,seed,**kw):
    r=snap(seed,**kw); r['seed']=np.asarray(seed,float); r['kw']=kw; F[name]=r
    print(f"{name:28s} n={len(r['points']):4d} contrast={np.mean(r['contrast']):6.2f} (min {np.min(np.abs(r['contrast'])):5.2f}) rough={r['roughness']:.2f} winedge={int(r['hit_window_edge'].sum())}")
    return r
# ---- hub outline seen against far-side blades (clockwise travel, hub on the right-hand side => polarity +1)
j0=bl[0]['junction_first']; j1=bl[0]['junction_last']
add('hub_over_blade_0',ellipse_pts(far,(j0['u'],j0['v']),(j1['u'],j1['v']),120),mode='edge',polarity=+1,win=3,sigma=1.5,lam=6.0)
j0=bl[1]['junction_first']
s1=ellipse_pts(far,(j0['u'],j0['v']),(519.5,324),80)
add('hub_over_blade_1',np.vstack([s1,[[521.5,333],[522.8,345],[523.6,355.5]]]),mode='edge',polarity=+1,win=2.5,sigma=1.0,lam=3.0,smooth_seed=False)
add('hub_over_blade_5',[[279.8,413.3],[277,405],[274,395],[272,380],[271,365],[270.5,355],[271.2,348],[272.9,343.4]],mode='edge',polarity=+1,win=3,sigma=1.5,lam=6.0)
# ---- blade 4 root / edge over hub
add('root_line_4',[[310.5,469],[315,473.5],[320,477.5],[325,480.5],[330,483.5],[340,487],[350,488.5],[360,489.5],[366,489.5],[370,488.7]],mode='edge',polarity=+1,win=3,sigma=1.0,lam=3.0)
add('blade_over_hub_4',[[370.3,488.6],[368.5,492],[366.5,495.5],[364.3,499.3]],mode='edge',polarity=+1,win=2.5,sigma=1.0,lam=3.0,smooth_seed=False)
add('witness_4_top',[[371.5,488.3],[377,488.3],[382.5,488.3]],mode='ridge',win=2.0,sigma=0.8,lam=4.0,smooth_seed=False)
add('witness_4_diag',[[386.5,489.5],[389,493],[392,498.5],[395.5,504]],mode='edge',polarity=-1,win=2.5,sigma=1.0,lam=4.0,smooth_seed=False)
# ---- blade 3 sliver
add('sliver_S2_ribbon_hub_side',[[493,448],[486,456],[480,463],[470,474],[458,484],[450,487.5],[440,494],[430,500.5],[424.5,505]],mode='edge',polarity=-1,win=2.5,sigma=1.0,lam=3.0)
add('sliver_S3_ribbon_outer',[[500,454],[492,463],[484,470],[474,478.5],[462,487.5],[450,494],[438,500.5],[428,507]],mode='edge',polarity=+1,win=2.5,sigma=1.0,lam=3.0)
add('sliver_S1_lightband_upper',[[487,447],[480,456],[472,465],[462,474],[450,482],[440,488.5],[430,494.5]],mode='edge',polarity=-1,win=3.5,sigma=1.5,lam=6.0)
add('sliver_end',[[492.5,447.5],[496,450.5],[499.8,453.8]],mode='edge',polarity=0,win=2.0,sigma=1.0,lam=4.0,smooth_seed=False)
add('sliver_tip_upper',[[424,504.5],[420,507.5],[416,511.5],[413,515.5],[411,519]],mode='edge',polarity=-1,win=2.5,sigma=1.0,lam=3.0)
# ---- blade 2 scar zone
add('thin_dark_line',[[502.7,433.5],[503.5,441],[504.6,449.5]],mode='valley',win=2.0,sigma=0.8,lam=4.0,smooth_seed=False)
add('b2_band_inner',[[520.5,366],[521,380],[521,390],[519,400],[515.5,415],[510.5,430],[506.5,441]],mode='edge',polarity=0,win=2.5,sigma=1.2,lam=5.0)
# ---- kerf wedge beside blade 1
add('wedge_blade1_side',[[517.5,316],[520,323],[526,333],[532,343],[535.5,351]],mode='edge',polarity=-1,win=3,sigma=1.0,lam=3.0)
# ---- rim faces: inner boundary of bright band along counter-clockwise (high) edges; travel clockwise along contour, +normal = inward; band brighter than interior => polarity -1
for name,(i0,i1) in {'rim_face_1':(238,345),'rim_face_4':(1059,1215),'rim_face_5':(1652,1810),'rim_face_0':(2187,2345)}.items():
    seed,idx=cseg(i0,i1,3.8)
    r=add(name,seed,mode='edge',polarity=-1,win=2.8,sigma=1.0,lam=4.0,smooth_seed=False)
    r['contour_idx']=(i0,i1)
pickle.dump(F,open('F.pkl.tmp','wb')); os.replace('F.pkl.tmp','F.pkl')
