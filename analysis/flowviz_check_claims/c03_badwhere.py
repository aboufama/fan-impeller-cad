import numpy as np
F=np.load('../flowviz/work/field.npz'); C=F['C']; V=F['V']; U=F['U']; Cm=np.load('Cm.npy')
h=np.cbrt(V); d=np.linalg.norm(Cm-C,axis=1); bad=d>0.5*h
rC=np.hypot(C[:,0],C[:,1]); rM=np.hypot(Cm[:,0],Cm[:,1])
print('stored (wrong) r mm pct', np.percentile(rC[bad]*1e3,[1,5,25,50,75,95,99]))
print('stored (wrong) z mm pct', np.percentile(C[bad,2]*1e3,[1,5,25,50,75,95,99]))
H,re,ze=np.histogram2d(rC[bad]*1e3,C[bad,2]*1e3,bins=[np.arange(0,170,10),np.arange(-80,40,10)])
print('histogram of wrong positions: rows r 0..160 step 10, cols z -80..30 step 10'); print(H.astype(int))
H2,_,_=np.histogram2d(rM[bad]*1e3,Cm[bad,2]*1e3,bins=[np.arange(0,170,10),np.arange(-80,40,10)])
print('histogram of true positions'); print(H2.astype(int))
for i in np.where(bad)[0][:8]:
    print('true',(Cm[i]*1e3).round(1),'stored',(C[i]*1e3).round(1),'h mm',round(h[i]*1e3,2),'U',U[i].round(2))
# density of cells in bands: how many good cells vs misplaced cells land around z=-39, r<114.3 (the balance plane)
for z0 in (-0.039,0.004):
    m=(np.abs(C[:,2]-z0)<0.001)&(rC<0.1143)
    print('z',z0,'cells with stored centre within 1 mm of the plane, r<114.3:',m.sum(),' of them misplaced:',(m&bad).sum())
    m=(np.abs(Cm[:,2]-z0)<0.001)&(rM<0.1143); print('   true:',m.sum())
