"""Final guided tracing of the interior features of photo 02 (seeds from visual inspection; see notes in edges.json)."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from trace import *
import pickle
hub=json.load(open(SCENE+'/hub.json')); far=[f for f in hub['features'] if f['name']=='wall_silhouette_far'][0]
bl=json.load(open(SCENE+'/blades.json'))['blades']
cont=np.array(json.load(open(SCENE+'/contour_fan.json'))['points'])
def ell_t(e,tdeg):
    t=np.deg2rad(np.asarray(tdeg,float)); th=np.deg2rad(e['theta_deg']); c,s=np.cos(th),np.sin(th)
    x=e['a']*np.cos(t); y=e['b']*np.sin(t)
    return np.stack([e['cx']+x*c-y*s,e['cy']+x*s+y*c],1)
def par(e,pt):
    th=np.deg2rad(e['theta_deg']); c,s=np.cos(th),np.sin(th)
    x=pt[0]-e['cx']; y=pt[1]-e['cy']; xr=x*c+y*s; yr=-x*s+y*c
    return np.rad2deg(np.arctan2(yr/e['b'],xr/e['a']))%360
def shift_in(p,d):
    c=np.array([far['cx'],far['cy']]); v=c-p; v/=np.hypot(v[:,0],v[:,1])[:,None]; return p+d*v
def cseg(i0,i1,inset):
    n=len(cont); idx=np.arange(i0,i1+1 if i1>=i0 else i1+1+n)%n
    P=cont[idx]; k=4
    T=cont[(idx+k)%n]-cont[(idx-k)%n]; T/=np.hypot(T[:,0],T[:,1])[:,None]
    N=np.stack([-T[:,1],T[:,0]],1)
    return P+inset*N, idx
F={}
def add(name,seed,**kw):
    r=snap(seed,**kw); r['seed']=np.asarray(seed,float); r['kw']=kw; F[name]=r
    print(f"{name:30s} n={len(r['points']):4d} contrast={np.mean(r['contrast']):6.2f} (min|c| {np.min(np.abs(r['contrast'])):5.2f}) rough={r['roughness']:.2f} winedge={int(r['hit_window_edge'].sum())}")
    return r
# ---------- hub outline against far-side blades (clockwise travel; +normal = toward hub centre) ----------
t0=par(far,(bl[0]['junction_first']['u'],bl[0]['junction_first']['v'])); t1=par(far,(bl[0]['junction_last']['u'],bl[0]['junction_last']['v']))
print('blade0 t',t0,t1)
F['hub_over_blade_0_inferred']=dict(points=resample(ell_t(far,np.arange(t0,274.5,0.25)),1.0),inferred=True)
add('hub_over_blade_0_measured',ell_t(far,np.arange(274.5,t1,0.25)),mode='edge',polarity=+1,win=1.75,sigma=1.0,lam=5.0,smooth_seed=False)
add('limb_shading_0',shift_in(ell_t(far,np.arange(t0+2,272.5,0.25)),2.8),mode='edge',polarity=+1,win=1.75,sigma=1.5,lam=8.0,smooth_seed=False)
t0=par(far,(bl[1]['junction_first']['u'],bl[1]['junction_first']['v']))
print('blade1 t',t0)
add('hub_over_blade_1',np.vstack([ell_t(far,np.arange(t0,356.0,0.25))]),mode='edge',polarity=+1,win=1.3,sigma=0.7,lam=4.0,smooth_seed=False)
add('crevice_1_centre',np.vstack([ell_t(far,np.arange(t0+1,356.0,0.25))]),mode='valley',win=1.5,sigma=0.7,lam=4.0,smooth_seed=False)
add('kerf_wedge_hub_side',[[517.3,317.5],[519.5,323.5],[521.5,332],[522.8,343],[523.6,355.5]],mode='edge',polarity=+1,win=2.0,sigma=0.8,lam=3.0)
add('kerf_wedge_blade_side',[[518.5,316],[520.5,322],[526,332.5],[531,341],[535,349.5]],mode='edge',polarity=-1,win=2.5,sigma=0.8,lam=3.0)
t1=par(far,(273.4,343.6)); print('blade5 t1',t1)
add('hub_over_blade_5_lower',np.vstack([[[279.6,413.0]],ell_t(far,np.arange(177,202.01,0.25))]),mode='edge',polarity=-1,win=1.75,sigma=1.0,lam=5.0,smooth_seed=False)
add('hub_over_blade_5_upper',ell_t(far,np.arange(203.5,t1,0.25)),mode='edge',polarity=+1,win=1.75,sigma=1.0,lam=5.0,smooth_seed=False)
add('limb_shading_5',shift_in(ell_t(far,np.arange(180,202,0.25)),3.0),mode='edge',polarity=+1,win=1.75,sigma=1.5,lam=8.0,smooth_seed=False)
# ---------- blade 4 ----------
add('root_line_4',[[310.5,469],[315,473.5],[320,477.5],[325,480.5],[330,483.5],[340,487],[350,488.5],[360,489.5],[366,489.5],[370,488.7]],mode='edge',polarity=+1,win=3,sigma=1.0,lam=3.0)
add('blade_over_hub_4',[[370.3,488.6],[368.5,492],[366.5,495.5],[364.3,499.3]],mode='edge',polarity=+1,win=2.5,sigma=1.0,lam=3.0,smooth_seed=False)
add('pad_4_top',[[371.5,488.1],[377,488.1],[382.6,488.1]],mode='ridge',win=1.5,sigma=0.7,lam=4.0,smooth_seed=False)
add('pad_4_side',[[387.5,490.2],[389.5,494.5],[390.6,496.5],[391.6,499.5],[392.3,501.3],[393,503.5]],mode='valley',win=1.5,sigma=0.8,lam=4.0,smooth_seed=False)
# ---------- blade 3 stub (sliver) ----------
add('sliver_upper',[[492.6,447.6],[486,456],[480,463],[470,474],[458,484],[450,487.5],[440,494],[430,500.5],[424.5,505]],mode='edge',polarity=-1,win=2.5,sigma=1.0,lam=3.0)
add('sliver_lower',[[499.8,454.5],[492,463],[484,470],[474,478.5],[462,487.5],[450,494],[438,500.5],[428,507]],mode='edge',polarity=+1,win=2.5,sigma=1.0,lam=3.0)
add('sliver_end',[[492.5,447.5],[496,450.5],[499.8,453.8]],mode='edge',polarity=0,win=1.5,sigma=0.8,lam=4.0,smooth_seed=False)
add('sliver_tip_upper',[[424,504.5],[420,507.5],[416,511.5],[413,515.5],[411,519]],mode='edge',polarity=-1,win=2.5,sigma=1.0,lam=3.0)
add('pad_3_side',[[502.7,433.5],[503.5,441],[504.6,449.5]],mode='valley',win=1.5,sigma=0.7,lam=4.0,smooth_seed=False)
# ---------- grey band along the right limb: inner boundary (candidate blade-2 scar / sawn flat) ----------
add('b2_band_inner',[[522.6,363.5],[521.3,372],[519.5,380],[517.5,386],[515.5,392],[513.5,398],[511,404],[508.5,410],[507,413]],mode='edge',polarity=+1,win=2.0,sigma=1.0,lam=4.0)
# ---------- shoulder shading terminator on the near side (distractor) ----------
add('shoulder_terminator',resample(ell_t(far,np.arange(4,128,0.5)),1.0)[::-1],mode='edge',polarity=0,win=3.0,sigma=1.5,lam=6.0,smooth_seed=False)
# ---------- rim faces ----------
for name,(i0,i1) in {'rim_face_1':(238,345),'rim_face_4':(1059,1215),'rim_face_5':(1652,1810),'rim_face_0':(2187,2345)}.items():
    seed,idx=cseg(i0,i1,3.8)
    r=add(name,seed,mode='edge',polarity=-1,win=2.8,sigma=1.0,lam=4.0,smooth_seed=False)
    r['contour_idx']=(i0,i1)
pickle.dump(F,open('F.pkl.tmp','wb')); os.replace('F.pkl.tmp','F.pkl')
