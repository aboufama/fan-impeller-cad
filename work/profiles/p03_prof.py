import numpy as np
d=np.load('p03_straight1.npz'); SL=d['SL']; SC=d['SC']; offs=d['offs']; s=d['s']
np.set_printoptions(linewidth=250,precision=0,suppress=True)
idx=np.nonzero((offs>=-18)&(offs<=18))[0][::4]   # every 1 px
print('offs',offs[idx])
for s0 in range(20,280,15):
    w=(s>=s0-4)&(s<s0+4)
    print('s',s0,'L',np.mean(SL[w][:,idx],axis=0))
    print('      C',np.mean(SC[w][:,idx],axis=0))
