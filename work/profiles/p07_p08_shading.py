"""Shading along the mid-lines of strips 2..6 in photos 02 and 05 (labelled face up on the bench): where does the surface tilt?"""
import numpy as np, cv2, json
from scipy.ndimage import map_coordinates
from p07_p08_lib import load, O
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,axs=plt.subplots(2,1,figsize=(13,9))
for ax,(ph,sc) in zip(axs,[('02','scene02'),('05','scene05')]):
    im,L,C,a,b=load(ph)
    d=json.load(open(f'/home/user/fan-cad/work/{sc}/strips.json'))
    for st in d['strips']:
        k=st['label']
        if k in (1,7): continue
        co=st['corners']
        if 'tip_side_left' in co: tl,tr,rl,rr=[np.array(co[x]) for x in ('tip_side_left','tip_side_right','root_side_left','root_side_right')]
        else: tl,tr,rl,rr=[np.array(co[x]) for x in ('tip_left','tip_right','root_left','root_right')]
        f=np.linspace(-0.03,1.03,220); out=[]
        for wq in np.linspace(0.3,0.7,9):
            p0=tl+(rl-tl)*wq; p1=tr+(rr-tr)*wq
            pts=p0[None,:]+(p1-p0)[None,:]*f[:,None]
            out.append(map_coordinates(L,[pts[:,1],pts[:,0]],order=1))
        prof=np.median(out,0)
        ax.plot(f,prof-12*(k-2),label=f'strip {k} (offset {-12*(k-2)})')
    ax.set_title(f'photo {ph}: L* along strip mid-band (median over 30-70% of width), x = fraction left->right'); ax.grid(True); ax.legend(fontsize=7); ax.set_ylim(20,100)
plt.tight_layout(); plt.savefig(O+'p07_p08_shading.png',dpi=70)
