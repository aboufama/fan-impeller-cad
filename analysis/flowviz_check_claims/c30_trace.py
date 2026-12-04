"""Claim 2: where does the air that moves back toward +Z through the plane z = -39 mm come from and where does it go?
Own tracer: RK4 with a fixed step length, velocity from the own probe of grid.vtu.
frame 'hybrid': velocity relative to the wheel inside the rotating zone of the run (r<110 mm, -38<z<3 mm), velocity in the room outside
               (this is how a parcel moves in the frozen-rotor model);  frame 'rel': relative velocity everywhere (as the page's lines).
usage: python3 c30_trace.py hybrid|rel Up|Uc fwd|bwd"""
import numpy as np, sys, time, vtk, mylib as L
vtk.vtkObject.GlobalWarningDisplayOff()
frame,field,direc=sys.argv[1],sys.argv[2],sys.argv[3]; sgn=1.0 if direc=='fwd' else -1.0
import os
DS=float(os.environ.get('DS','1.0e-3')); DTMAX=1.0e-3; NMAX=int(os.environ.get('NMAX','4500')); TMAX=float(os.environ.get('TMAX','0.6')); NTH=int(os.environ.get('NTH','36')); TAG=os.environ.get('TAG','')
def vel(X):
    s=L.sample(X); U=s[field].astype(float).copy(); v=s['valid']
    if frame=='rel': m=np.ones(len(X),bool)
    else: m=L.in_mrf(X)
    U[m,0]+=L.OMEGA*X[m,1]; U[m,1]-=L.OMEGA*X[m,0]
    return sgn*U, v
# seeds on z=-39 mm where the air moves toward +Z, weight = volume flow of the seed's patch
nr,nth=70,NTH; r=0.090+(np.arange(nr)+0.5)/nr*(L.R_BORE-0.090); g=0.6180339887
X0=[]; dA=[]
for i,ri in enumerate(r):
    th=(np.arange(nth)+(i*g)%1.0)/nth*2*np.pi
    X0.append(np.c_[ri*np.cos(th),ri*np.sin(th),np.full(nth,-0.039)]); dA.append(np.full(nth,ri*(L.R_BORE-0.090)/nr*2*np.pi/nth))
X0=np.concatenate(X0); dA=np.concatenate(dA); s=L.sample(X0); uz=s['Uc'][:,2]; keep=s['valid']&(uz>0.02)
X0=X0[keep]; w=(uz*dA)[keep]*L.CFM; n=len(X0)
print(frame,field,direc,'seeds',n,'back flow carried by the seeds (CFM)',w.sum(),flush=True)
X=X0.copy(); T=np.zeros(n); alive=np.ones(n,bool); status=np.zeros(n,int)   # 0 running 1 z<-100 2 z>+30 3 r>200 4 lost at a wall 5 time/step limit
path=np.full((NMAX+1,n,4),np.nan,np.float32); path[0,:,:3]=X; path[0,:,3]=0
t0=time.time()
for it in range(1,NMAX+1):
    ia=np.where(alive)[0]
    if len(ia)==0: break
    x=X[ia]; k1,v1=vel(x); sp=np.maximum(np.linalg.norm(k1,axis=1),1e-6); dt=np.minimum(DS/sp,DTMAX)[:,None]
    k2,v2=vel(x+0.5*dt*k1); k3,v3=vel(x+0.5*dt*k2); k4,v4=vel(x+dt*k3)
    xn=x+dt/6*(k1+2*k2+2*k3+k4); ok=v1&v2&v3&v4
    _,vn=vel(xn); ok&=vn
    # a parcel whose step leaves the fluid: retry with a quarter step (Euler), else it is counted as lost at a wall
    bad=np.where(~ok)[0]
    if len(bad):
        xb=x[bad]+0.25*dt[bad]*k1[bad]; _,vb=vel(xb); xn[bad]=np.where(vb[:,None],xb,x[bad]); dt[bad]*=0.25
        lost=bad[~vb]; status[ia[lost]]=4; alive[ia[lost]]=False
    X[ia]=xn; T[ia]+=dt[:,0]
    path[it,ia,:3]=xn; path[it,ia,3]=T[ia]
    rr=np.hypot(xn[:,0],xn[:,1]); z=xn[:,2]
    for code,m in ((1,z<-0.100),(2,z>0.030),(3,rr>0.200),(5,T[ia]>TMAX)):
        j=ia[m&alive[ia]]; status[j]=code; alive[j]=False
    if it%250==0: print(it,'alive',alive.sum(),'elapsed',round(time.time()-t0),'s',flush=True)
status[alive]=5
np.savez_compressed(f'trace_{frame}_{field}_{direc}{TAG}.npz',path=path[:it+1],w=w,status=status,X0=X0)
for code,nm in ((1,'below z=-100 mm'),(2,'above z=+30 mm'),(3,'beyond r=200 mm'),(4,'lost at a wall'),(5,'still inside after the limit')):
    print(f'  {nm:32s}: {w[status==code].sum():6.2f} CFM = {100*w[status==code].sum()/w.sum():5.1f} %')
