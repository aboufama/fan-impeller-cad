import cv2, numpy as np, json
from scipy import ndimage as ndi
from scipy.signal import find_peaks
from lib import *
from mask3 import raster
im=load(); H,W=im.shape[:2]; L=np.load('feat_L.npy')
c=np.load('cont_loose_ref.npy'); c=resample_closed(c,1.0)
area=0.5*np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1])
if area<0: c=c[::-1]
i0=np.argmin(c[:,1]); c=np.roll(c,-i0,0); n=len(c)
mask=raster(c); cv2.imwrite('mask_loose_blade.png',mask.astype(np.uint8)*255)
k=5
t1=c-np.roll(c,k,0); t2=np.roll(c,-k,0)-c
turn=np.rad2deg((np.arctan2(t2[:,1],t2[:,0])-np.arctan2(t1[:,1],t1[:,0])+np.pi)%(2*np.pi)-np.pi)
pk,_=find_peaks(np.r_[turn,turn[:20]],height=40,distance=8)
pk=sorted(set(pk%n))
for p in pk: print('convex corner',p,c[p].round(1),round(turn[p],1))
# root corners: the two convex corners with largest v on left and right
cand=[p for p in pk if c[p,1]>1000]
right=max(cand,key=lambda p:c[p,0]); left=min(cand,key=lambda p:c[p,0])
print('root corners idx',right,left,c[right].round(2),c[left].round(2))
# clockwise from top: goes right side down -> right root corner -> root edge -> left root corner -> left side up
root=c[right:left+1]
mould=np.vstack([c[left:],c[:right+1]])
mid_root=0.5*(c[right]+c[left])
d=np.hypot(*(c-mid_root).T); tip_i=int(np.argmax(d)); 
print('tip (farthest from root-chord midpoint)',c[tip_i].round(2),'dist',d[tip_i].round(2))
# blade axis: from root chord midpoint to tip; widths perpendicular
ax=c[tip_i]-mid_root; Lax=np.hypot(*ax); ax/=Lax; pr=np.array([-ax[1],ax[0]])
s=(c-mid_root)@ax; w=(c-mid_root)@pr
print('length along axis px',Lax.round(2),'root chord px',np.hypot(*(c[right]-c[left])).round(2),'max width px',(w.max()-w.min()).round(2))
# root edge sag (max deviation of root edge from chord)
ch=c[left]-c[right]; chn=np.array([-ch[1],ch[0]])/np.hypot(*ch)
sag=(root-c[right])@chn
print('root edge deviation from chord: min %.2f max %.2f (px, + = toward tip?)'%(sag.min(),sag.max()), 'sign check tip side',((c[tip_i]-c[right])@chn).round(1))
# highlight ridge: for rows, x of max smoothed L inside mask (restricted)
Ls=cv2.GaussianBlur(L,(0,0),2.5)
ridge=[]
for y in range(800,1000,4):
    xs=np.where(mask[y])[0]
    if len(xs)<40: continue
    xs=xs[(xs>xs.min()+12)&(xs<xs.max()-12)]
    row=Ls[y,xs]
    j=np.argmax(row)
    # sub-pixel parabola
    if 0<j<len(xs)-1:
        den=row[j-1]-2*row[j]+row[j+1]; sub=0.5*(row[j-1]-row[j+1])/den if abs(den)>1e-9 else 0
    else: sub=0
    prom=row[j]-np.median(row)
    ridge.append((xs[j]+sub,y,prom,row[j]))
ridge=np.array(ridge)
print('ridge rows',len(ridge)); print(np.round(ridge[::3],1))
np.save('loose_tmp.npy',dict(c=c,right=right,left=left,tip_i=tip_i,ridge=ridge,mid_root=mid_root,ax=ax,Lax=Lax),allow_pickle=True)
