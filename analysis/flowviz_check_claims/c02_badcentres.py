import numpy as np, vtk
from vtk.util.numpy_support import vtk_to_numpy as v2n
F=np.load('../flowviz/work/field.npz'); C=F['C']; V=F['V']; U=F['U']; Cm=np.load('Cm.npy')
h=np.cbrt(V); d=np.linalg.norm(Cm-C,axis=1); bad=d>0.5*h
rC=np.hypot(C[:,0],C[:,1]); rM=np.hypot(Cm[:,0],Cm[:,1])
inW=lambda X:(np.hypot(X[:,0],X[:,1])<0.16)&(X[:,2]>-0.08)&(X[:,2]<0.03)
print('bad', bad.sum(), ' true position in wheel region', (bad&inW(Cm)).sum(), ' stored (wrong) position in wheel region', (bad&inW(C)).sum())
print('stored position outside the mesh bounds (|x|or|y|>0.655 or z out):', (bad&((np.abs(C[:,0])>0.655)|(np.abs(C[:,1])>0.655)|(C[:,2]>0.674)|(C[:,2]<-0.709))).sum())
b2=bad&inW(C)
print('of those with stored position in the wheel region: displacement mm percentiles', np.percentile(d[b2]*1e3,[5,25,50,75,95,100]))
print('displacement of all bad cells mm percentiles', np.percentile(d[bad]*1e3,[5,25,50,75,95,100]))
# where are the bad cells truly (r,z)?
print('true r mm percentiles of bad cells', np.percentile(rM[bad]*1e3,[5,25,50,75,95]), ' true z mm', np.percentile(Cm[bad,2]*1e3,[5,25,50,75,95]))
# verify my centres lie inside their own cells (sample)
rd=vtk.vtkXMLUnstructuredGridReader(); rd.SetFileName('../flowviz/work/grid.vtu'); rd.Update(); g=rd.GetOutput()
loc=vtk.vtkStaticCellLocator(); loc.SetDataSet(g); loc.BuildLocator()
rng=np.random.default_rng(1)
def test(idx,X,label):
    ok=0; none=0
    for i in idx:
        c=loc.FindCell(X[i].tolist())
        ok+= c==i; none+= c<0
    print(label,'own cell found for',ok,'of',len(idx),' no cell:',none)
ib=rng.choice(np.where(bad)[0],2000,replace=False); ig=rng.choice(np.where(~bad)[0],2000,replace=False)
test(ib,Cm,'bad cells, my centre:'); test(ib,C,'bad cells, stored centre:'); test(ig,Cm,'good cells, my centre:'); test(ig,C,'good cells, stored centre:')
# cell volume check with my own estimate for hexahedra only
