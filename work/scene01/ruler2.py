import cv2, numpy as np
from scipy import ndimage as ndi
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
strip=np.load('ruler_strip.npy')   # rows: frac -0.08..1.08 step 1/432 ; cols: u 225..800 step 1/6
S=6; u_of=lambda x: 225+x/S
row=lambda f:int(round((f+0.08)*432))
bands=dict(top_a=(0.03,0.09),top_b=(0.10,0.16),top_c=(0.20,0.30),bot_a=(0.91,0.97),bot_b=(0.84,0.90),bot_c=(0.70,0.80))
prof={k:strip[row(a):row(b)].mean(0) for k,(a,b) in bands.items()}
np.save('ruler_profiles.npy',prof,allow_pickle=True)
uu=u_of(np.arange(strip.shape[1]))
fig,axs=plt.subplots(6,1,figsize=(30,22))
for i in range(3):
    lo=225+i*192; hi=lo+200
    m=(uu>=lo)&(uu<=hi)
    for j,ks in enumerate((('top_a','top_b','top_c'),('bot_a','bot_b','bot_c'))):
        ax=axs[i*2+j]
        for k in ks: ax.plot(uu[m],prof[k][m],label=k)
        ax.set_xticks(np.arange(lo,hi+1,5)); ax.grid(True); ax.legend(loc='upper right'); ax.tick_params(labelsize=7)
plt.tight_layout(); plt.savefig('ruler_profiles.png',dpi=50)
