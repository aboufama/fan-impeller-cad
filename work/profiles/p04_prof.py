import numpy as np
d=np.load('p04_straight1.npz'); SL=d['SL']; SC=d['SC']; offs=d['offs']; s=d['s']
np.set_printoptions(linewidth=250,precision=0,suppress=True)
sel=(offs>=-12)&(offs<=14)
idx=np.nonzero(sel)[0][::2]   # every 0.5 px
print('offs',offs[idx])
for s0 in range(30,340,20):
    w=(s>=s0-5)&(s<s0+5)
    print('s',s0,'L med',np.median(SL[w][:,idx],axis=0))
    print('     L p85',np.percentile(SL[w][:,idx],85,axis=0))
    print('     C med',np.median(SC[w][:,idx],axis=0))
