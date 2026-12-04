"""Streamlines of the velocity relative to the wheel (W = U - omega x r), traced both ways from seeds just above the blades.
Each line is resampled at a constant time step so that a point index is a time."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.makedirs(os.path.join(HERE, "work"), exist_ok=True); os.chdir(os.path.join(HERE, "work"))   # bulk files live in work/ (not in git)
import vtk, time, numpy as np, json, sys
from vtk.util.numpy_support import vtk_to_numpy as v2n, numpy_to_vtk as n2v
OMEGA=130.899694; DT=4.0e-4          # s between stored points
ZMAX,ZMIN,RMAX=0.060,-0.130,0.170    # region kept
rd=vtk.vtkXMLUnstructuredGridReader(); rd.SetFileName('grid.vtu'); rd.Update(); g=rd.GetOutput()
pts=v2n(g.GetPoints().GetData()).astype(np.float64); U=v2n(g.GetPointData().GetArray('U')).astype(np.float64)
W=U.copy(); W[:,0]+=OMEGA*pts[:,1]; W[:,1]-=OMEGA*pts[:,0]
a=n2v(W,deep=1); a.SetName('W'); g.GetPointData().AddArray(a); g.GetPointData().SetActiveVectors('W')
# seeds: rings just above the blades (inflow side) + rings just below them near the rim (return flow)
seeds=[]; meta=[]
RAD=[0.046,0.054,0.062,0.070,0.078,0.086,0.093,0.099,0.104,0.109]
for ir,r in enumerate(RAD):
    n=18
    for j in range(n):
        th=2*np.pi*(j+0.5*(ir%2))/n
        seeds.append((r*np.cos(th),r*np.sin(th),0.006)); meta.append(('top',r))
for ir,r in enumerate([0.100,0.105,0.110]):
    n=12
    for j in range(n):
        th=2*np.pi*(j+0.33*ir)/n
        seeds.append((r*np.cos(th),r*np.sin(th),-0.037)); meta.append(('rim',r))
seeds=np.array(seeds)
def trace(direction):
    sp=vtk.vtkPolyData(); vp=vtk.vtkPoints()
    for s in seeds: vp.InsertNextPoint(*s)
    sp.SetPoints(vp)
    st=vtk.vtkStreamTracer(); st.SetInputData(g); st.SetSourceData(sp)
    st.SetIntegratorTypeToRungeKutta45(); st.SetIntegrationStepUnit(vtk.vtkStreamTracer.CELL_LENGTH_UNIT)
    st.SetInitialIntegrationStep(0.2); st.SetMinimumIntegrationStep(0.02); st.SetMaximumIntegrationStep(0.4); st.SetMaximumError(1e-5)
    st.SetMaximumPropagation(3.0); st.SetMaximumNumberOfSteps(60000); st.SetTerminalSpeed(1e-3)
    (st.SetIntegrationDirectionToForward if direction>0 else st.SetIntegrationDirectionToBackward)()
    st.Update(); o=st.GetOutput()
    P=v2n(o.GetPoints().GetData()).astype(np.float64); T=v2n(o.GetPointData().GetArray('IntegrationTime')).astype(np.float64)
    Wv=v2n(o.GetPointData().GetArray('W')).astype(np.float64); Uv=v2n(o.GetPointData().GetArray('U')).astype(np.float64)
    sid=v2n(o.GetCellData().GetArray('SeedIds')); rs=v2n(o.GetCellData().GetArray('ReasonForTermination'))
    conn=v2n(o.GetLines().GetConnectivityArray()); off=v2n(o.GetLines().GetOffsetsArray())
    out={}
    for c in range(o.GetNumberOfLines()):
        idx=conn[off[c]:off[c+1]]; out[int(sid[c])]=(P[idx],T[idx],Wv[idx],Uv[idx],int(rs[c]))
    return out
t0=time.time(); fw=trace(+1); bw=trace(-1); print('traced',round(time.time()-t0,1),'s', len(fw), len(bw))
lines=[]
for i in range(len(seeds)):
    parts=[]
    if i in bw:
        P,T,Wv,Uv,r=bw[i]; parts.append((P[::-1],T[::-1],Wv[::-1],Uv[::-1]))
    if i in fw:
        P,T,Wv,Uv,r=fw[i]; s=1 if parts else 0; parts.append((P[s:],T[s:],Wv[s:],Uv[s:]))
    if not parts: continue
    P=np.concatenate([q[0] for q in parts]); T=np.concatenate([q[1] for q in parts]); Wv=np.concatenate([q[2] for q in parts]); Uv=np.concatenate([q[3] for q in parts])
    # keep the connected stretch around the seed that stays inside the region
    R=np.hypot(P[:,0],P[:,1]); ok=(P[:,2]<ZMAX)&(P[:,2]>ZMIN)&(R<RMAX)
    i0=int(np.argmin(np.abs(T)))                     # seed (T=0)
    lo=i0
    while lo>0 and ok[lo-1]: lo-=1
    hi=i0
    while hi<len(P)-1 and ok[hi+1]: hi+=1
    P,T,Wv,Uv=P[lo:hi+1],T[lo:hi+1],Wv[lo:hi+1],Uv[lo:hi+1]
    keep=np.r_[True,np.diff(T)>0]; P,T,Wv,Uv=P[keep],T[keep],Wv[keep],Uv[keep]
    if len(P)<5 or T[-1]-T[0]<8*DT: continue
    tt=np.arange(np.ceil(T[0]/DT),np.floor(T[-1]/DT)+1)*DT
    Pi=np.c_[[np.interp(tt,T,P[:,k]) for k in range(3)]].T
    ws=np.interp(tt,T,np.linalg.norm(Wv,axis=1)); us=np.interp(tt,T,np.linalg.norm(Uv,axis=1)); uz=np.interp(tt,T,Uv[:,2])
    lines.append(dict(kind=meta[i][0], r_seed=meta[i][1], t0=float(tt[0]), P=Pi, ws=ws, us=us, uz=uz))
n=sum(len(L['P']) for L in lines); print(len(lines),'lines',n,'points; duration ms min/median/max',
      *[round(1e3*x,1) for x in np.percentile([len(L['P'])*DT for L in lines],[0,50,100])])
import pickle; pickle.dump(dict(DT=DT,lines=lines),open('lines.pkl','wb'))
# classify: where does each line end?
end=[(L['P'][-1][2], np.hypot(*L['P'][-1][:2])) for L in lines]
print('end z < -0.12:',sum(e[0]<-0.12 for e in end),' end z> 0.05:',sum(e[0]>0.05 for e in end),' other:',sum(-0.12<=e[0]<=0.05 for e in end))
