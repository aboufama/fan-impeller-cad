# (1) lighter strip along the right-flank silhouette (blade-2 scar)   (2) colour inside the kerf wedge
from snaplib import *
import json
from scipy import ndimage as ndi
img,lab=load(); L=ndi.gaussian_filter(lab[...,0].astype(np.float64),0.6)
A=ndi.gaussian_filter(lab[...,1].astype(np.float64),0.8); B=ndi.gaussian_filter(lab[...,2].astype(np.float64),0.8)
C=np.array(json.load(open(SCENE+'contour_fan.json'))['points'],float); n=len(C)
T=np.roll(C,-3,0)-np.roll(C,3,0); T/=np.hypot(T[:,0],T[:,1])[:,None]; Nin=np.stack([-T[:,1],T[:,0]],1)
M=mask_fan(); t=C+3*Nin
if M[t[:,1].round().astype(int).clip(0,M.shape[0]-1),t[:,0].round().astype(int).clip(0,M.shape[1]-1)].mean()<0.5: Nin=-Nin
ds=np.arange(0,12.01,0.5)
print('--- right flank: L along inward normal, d =',ds[::2])
rows=[]; OUTJ={'right_flank_profiles':[], 'wedge_midline':[], 'refs':{}}
for i in range(1059,1186,6):
    idx=np.arange(i-2,i+3)
    pr=np.mean([ndi.map_coordinates(L,[C[j,1]+ds*Nin[j,1],C[j,0]+ds*Nin[j,0]],order=1) for j in idx],axis=0)
    print(i,C[i].round(1),pr[::2].round(0))
    OUTJ['right_flank_profiles'].append(dict(contour_index=i,point=C[i].round(1).tolist(),L_at_d_0_to_12_px_inward=pr[::2].round(1).tolist()))
print('--- kerf wedge: mid-line colour')
hub_side=C[978:1056]; blade_side=C[896:978][::-1]      # both from apex downward
from scipy.spatial import cKDTree
tr=cKDTree(blade_side)
for k in range(0,len(hub_side),5):
    p=hub_side[k]; d,j=tr.query(p); q=blade_side[j]; m=0.5*(p+q)
    f=lambda I: float(ndi.map_coordinates(I,[[m[1]],[m[0]]],order=1)[0])
    print('hub(%.1f,%.1f) blade(%.1f,%.1f) width %.1f  mid L=%.0f a=%.1f b=%.1f chroma=%.1f'%(p[0],p[1],q[0],q[1],d,f(L),f(A),f(B),np.hypot(f(A),f(B))))
    OUTJ['wedge_midline'].append(dict(hub_side=p.round(1).tolist(),blade_side=q.round(1).tolist(),mid=m.round(1).tolist(),width_px=round(float(d),1),L=round(f(L),1),a=round(f(A),1),b=round(f(B),1)))
# references
def ref(name,u,v,r=3):
    sl=(slice(v-r,v+r+1),slice(u-r,u+r+1)); OUTJ['refs'][name]=dict(at=[u,v],L=round(float(L[sl].mean()),1),a=round(float(A[sl].mean()),1),b=round(float(B[sl].mean()),1)); print('ref %-28s L=%.0f a=%.1f b=%.1f'%(name,L[sl].mean(),A[sl].mean(),B[sl].mean()))
ref('bench right of hub',680,480); ref('bench in hub shadow',660,520); ref('shaded wall (bottom)',520,605); ref('shaded wall right-lower',640,525); ref('top face',560,520); ref('ink (handwriting)',618,455,1)

atomic_json(OUT+'scar_wedge_meas.json',OUTJ)
