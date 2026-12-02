# photo 09, step 4: explore the -Z side boundary of the solid sawn face in the clean-edge-straightened frame
import cv2, numpy as np
cv2.setNumThreads(1)
from scipy.ndimage import gaussian_filter1d, gaussian_filter, median_filter
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
O='/home/user/fan-cad/work/profiles/'
d=np.load(O+'p09_straight_ce.npz'); offs=d['offs']; s=d['s']; L=d['L']; C=d['C']
Lf=gaussian_filter1d(L,2,axis=0)       # 1 px along station
tex=np.abs(L-gaussian_filter(L,(4,6)))  # high-pass magnitude (2 px / 1.5 px)
tex=gaussian_filter(tex,(4,4))
res=[]
for i in range(len(s)):
    j0=np.searchsorted(offs,1.0); j1=np.searchsorted(offs,4.0)
    Lb=np.median(Lf[i,j0:j1])
    out={}
    for drop in (4,8,14):
        jj=np.where((offs>3)&(Lf[i]<Lb-drop))[0]
        out[drop]=offs[jj[0]] if len(jj) else np.nan
    jj=np.where((offs>2)&(C[i]>14))[0]
    oc=offs[jj[0]] if len(jj) else np.nan     # end of achromatic (plastic incl. burr)
    jj=np.where((offs>2)&(tex[i]>2.0))[0]
    ot=offs[jj[0]] if len(jj) else np.nan
    res.append((s[i],Lb,out[4],out[8],out[14],oc,ot))
res=np.array(res); np.save(O+'p09_s4_bound.npy',res)
fig,ax=plt.subplots(2,1,figsize=(16,8),sharex=True)
ax[0].plot(res[:,0],res[:,2],label='L drop 4'); ax[0].plot(res[:,0],res[:,3],label='L drop 8'); ax[0].plot(res[:,0],res[:,4],label='L drop 14')
ax[0].plot(res[:,0],res[:,5],'k',label='chroma>14 (end of plastic+burr)'); ax[0].plot(res[:,0],res[:,6],'m',lw=0.7,label='texture onset')
ax[0].set_ylim(0,32); ax[0].legend(); ax[0].grid(True); ax[0].set_ylabel('offset from clean edge [px]')
ax[1].plot(res[:,0],res[:,1]); ax[1].set_ylabel('L body'); ax[1].grid(True); ax[1].set_xlabel('station [px]')
plt.tight_layout(); plt.savefig(O+'p09_s4_bound.png',dpi=70)
for st in range(0,305,10):
    r=res[int(st/0.5)]
    print('s=%3d Lb=%5.1f  d4=%5.1f d8=%5.1f d14=%5.1f  chroma_end=%5.1f tex=%5.1f'%tuple(r))
