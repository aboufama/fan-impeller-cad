import numpy as np
from p03_p04_lib import *
d=np.load(O+'p04_straight2.npz'); s=d['s']
e=np.load(O+'p04_edges4.npz'); top=e['top']; bi=e['bot_in']; bo=e['bot_out']; sB=e['silB']; sT=e['silT']
ok=np.isfinite(bi)&np.isfinite(bo)&(np.abs(bi-bo)<0.8)&(s>45)&(s<330)&np.isfinite(top)
T=0.5*(bi+bo)-top
print('consistent samples',ok.sum(),'of',((s>45)&(s<330)).sum())
for a,b in [(45,80),(80,115),(115,150),(150,185),(185,220),(220,255),(255,290),(290,330)]:
    w=ok&(s>=a)&(s<b)
    if w.sum(): print(a,b,'n',w.sum(),'T pct10/25/50/75/90',np.round(np.percentile(T[w],[10,25,50,75,90]),2),' sil thickness med',np.round(np.nanmedian((sB-sT)[(s>=a)&(s<b)]),2),' top med',np.round(np.nanmedian(top[(s>=a)&(s<b)]),2))
# histogram of T
h,edges=np.histogram(T[ok],bins=np.arange(4,24,1.0))
for hh,ee in zip(h,edges): print(f'{ee:5.1f} {"#"*int(hh//2)} {hh}')
