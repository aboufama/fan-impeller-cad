"""Pack the impeller surface (with the computed surface pressure) and the streamlines for the web page -> ../web/flowdata.json
One JSON array, one record per line.  Coordinates: int16, unit 0.01 mm, base64 (little endian)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.makedirs(os.path.join(HERE, "work"), exist_ok=True); os.chdir(os.path.join(HERE, "work"))   # bulk files live in work/ (not in git)
import vtk, numpy as np, json, base64, pickle, os
from vtk.util.numpy_support import vtk_to_numpy as v2n
from scipy.spatial import cKDTree
RHO=1.20
def b64(a): return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
# ---- impeller surface: the delivered STL, thinned to about 36 000 triangles
rd=vtk.vtkSTLReader(); rd.SetFileName('../../../deliverables/fan.stl'); rd.Update()
cl=vtk.vtkCleanPolyData(); cl.SetInputConnection(rd.GetOutputPort()); cl.Update()
dec=vtk.vtkQuadricDecimation(); dec.SetInputConnection(cl.GetOutputPort()); dec.SetTargetReduction(1-36000/cl.GetOutput().GetNumberOfPolys()); dec.Update()
m=dec.GetOutput(); V=v2n(m.GetPoints().GetData()).astype(np.float64); T=v2n(m.GetPolys().GetConnectivityArray()).reshape(-1,3)
print('impeller', V.shape, T.shape, V.min(0), V.max(0))
# vertex normals (area weighted) to pick the right side of the thin blade when mapping pressure
fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); vn=np.zeros_like(V)
for k in range(3): np.add.at(vn,T[:,k],fn)
vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12)
P=np.load('patches.npz'); cp=[];cn=[];cv=[]
for name in ('rotorBlades','rotorHub','rotorCap'):
    pts=P[name+'_pts']*1e3; tri=P[name+'_tri']; a,b,c=pts[tri[:,0]],pts[tri[:,1]],pts[tri[:,2]]
    n=np.cross(b-a,c-a); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    cp.append((a+b+c)/3); cn.append(-n); cv.append(P[name+'_p'].astype(float)*RHO)     # patch normals point into the solid
cp=np.concatenate(cp); cn=np.concatenate(cn); cv=np.concatenate(cv)
tree=cKDTree(cp); d,i=tree.query(V,k=12)
score=d+ (1-(cn[i]*vn[:,None,:]).sum(2))*1.5        # prefer near faces whose normal agrees
j=i[np.arange(len(V)),score.argmin(1)]; pv=cv[j]; pv[d[np.arange(len(V)),score.argmin(1)]>1.5]=0.0   # inside of the hub cup: not a wetted wall in the simulation
print('pressure on vertices Pa: min %.1f max %.1f; share mapped within 1 mm %.3f'%(pv.min(),pv.max(),(d[np.arange(len(V)),score.argmin(1)]<1.0).mean()))
PMAX=100.0
rec=[dict(type='meta',unit_mm=0.01,rpm=1250,omega=130.899694,dt_ms=None,pressure_scale_Pa=PMAX,ring_bore_radius_mm=114.3,wall_z_mm=[-40.0,5.0],tip_radius_mm=105.4,
          source='flow simulation ring_ccw_h077, iteration 500: counter-clockwise seen from +Z, air toward -Z')]
rec.append(dict(type='impeller',nv=len(V),nt=len(T),pos=b64(np.round(V*100).astype('<i2')),idx=b64(T.astype('<u2') if len(V)<65536 else T.astype('<u4')),
                idx_bytes=2 if len(V)<65536 else 4,p=b64(np.clip(np.round(pv/PMAX*127),-127,127).astype('i1'))))
# ---- streamlines
D=pickle.load(open('lines.pkl','rb')); rec[0]['dt_ms']=D['DT']*1e3
WMAX,UMAX=23.0,14.0; rec[0]['w_scale']=WMAX; rec[0]['u_scale']=UMAX
npts=0
for L in D['lines']:
    Pm=L['P']*1e3; npts+=len(Pm)
    ret=(L['uz']>0.05).astype('u1')           # moving back toward the inflow side (+Z)
    # stretch shown when riding with the wheel: the pass through the blades, without the long spiral of the approach
    rr=np.hypot(Pm[:,0],Pm[:,1]); i0=int(round(-L['t0']/D['DT'])); i0=min(max(i0,0),len(Pm)-1)
    ok=(Pm[:,2]<13.0)&(rr<150.0)&(Pm[:,2]>(-72.0 if L['kind']=='rim' else -47.0))
    lo=i0
    while lo>0 and ok[lo-1]: lo-=1
    hi=i0
    while hi<len(Pm)-1 and ok[hi+1]: hi+=1
    rec.append(dict(type='line',kind=L['kind'],r=round(L['r_seed']*1e3,1),t0=round(L['t0']*1e3,2),n=len(Pm),win=[lo,hi],
        pos=b64(np.round(Pm*100).astype('<i2')),w=b64(np.clip(np.round(L['ws']/WMAX*255),0,255).astype('u1')),
        u=b64(np.clip(np.round(L['us']/UMAX*255),0,255).astype('u1')),back=b64(ret)))
os.makedirs('../web',exist_ok=True)
with open('../web/flowdata.json','w') as f:
    f.write('[\n'+',\n'.join(json.dumps(r,separators=(',',':')) for r in rec)+'\n]\n')
print('records',len(rec),'points',npts,'file kB',os.path.getsize('../web/flowdata.json')//1024)
print('speed check: max relative %.1f, max absolute %.1f'%(max(L['ws'].max() for L in D['lines']),max(L['us'].max() for L in D['lines'])))
