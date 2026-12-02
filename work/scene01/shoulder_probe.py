import cv2, numpy as np
from scipy import ndimage as ndi
from ell import *
from hubtrace import g
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=np.load('hubtrace_tmp.npy',allow_pickle=True).item()
pt=R['recess_top_edge']['p']   # top-face ellipse
print(pt)
# scale ellipse concentric with top edge: rho*a
fig,axs=plt.subplots(3,4,figsize=(18,11))
gs=cv2.GaussianBlur(g,(0,0),1.0)
for ax,tdeg in zip(axs.ravel(),[200,225,250,270,290,315,340,20,60,90,120,160]):
    rho=np.arange(0.9,1.6,0.002)
    P=np.array([ellipse_points((pt[0],pt[1],pt[2]*r,pt[3]*r,pt[4]),np.radians([tdeg]))[0] for r in rho])
    prof=ndi.map_coordinates(gs,[P[:,1],P[:,0]],order=1)
    ax.plot(rho*pt[2],prof); ax.set_title(f't={tdeg}'); ax.grid(True)
    ax.set_ylim(np.percentile(prof,5)-10,prof.max()+3)
plt.tight_layout(); plt.savefig('shoulder_profiles.png',dpi=60)
