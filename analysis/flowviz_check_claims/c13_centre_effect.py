"""Effect of the misplaced stored cell centres (field.npz C) on the page's numbers: the page's sampling rule (inverse-distance mean of the
nearest stored centres), re-written here, once with the stored centres and once with correct centres (mean of the cell's points)."""
import numpy as np
from scipy.spatial import cKDTree
F=np.load('../flowviz/work/field.npz'); Cst=F['C']; U=F['U']; Cm=np.load('Cm.npy'); CFM=2118.88
def idw(tree,X,k):
    d,i=tree.query(X,k=k); w=1/np.maximum(d,1e-9)**2; w/=w.sum(1,keepdims=True); return (U[i]*w[...,None]).sum(1)
for name,C in (('stored centres',Cst),('correct centres',Cm)):
    tree=cKDTree(C); rmax=0.1143; nr,nth=220,360
    r=(np.arange(nr)+0.5)/nr*rmax; th=np.arange(nth)/nth*2*np.pi; Rg,Tg=np.meshgrid(r,th,indexing='ij')
    for z in (-0.039,0.004):
        X=np.c_[(Rg*np.cos(Tg)).ravel(),(Rg*np.sin(Tg)).ravel(),np.full(Rg.size,z)]
        uz=idw(tree,X,4)[:,2].reshape(Rg.shape); q=uz*(rmax/nr)*(2*np.pi/nth)*Rg
        print(f"{name:16s} z={z*1e3:5.1f} mm: down {-q[q<0].sum()*CFM:6.1f}  back {q[q>0].sum()*CFM:5.1f}  net {-q.sum()*CFM:6.1f} CFM")
    th=np.linspace(0,2*np.pi,720,endpoint=False); row=[]
    rr=np.linspace(0.042,0.112,36); prof=[]
    for ri in rr:
        X=np.c_[ri*np.cos(th),ri*np.sin(th),np.full_like(th,-0.039)]; prof.append(idw(tree,X,6)[:,2].mean())
    print(f"{name:16s} table axial speeds at 45..102 mm:",[round(float(-np.interp(x,rr*1e3,prof)),2) for x in (45,55,65,75,85,95,102)])
