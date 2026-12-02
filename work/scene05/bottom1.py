import cv2, numpy as np
from scipy import ndimage as ndi
from lib import *
from tiles import draw
im,L,C=load()
Cs=cv2.GaussianBlur(C,(0,0),1.0); Ls=cv2.GaussianBlur(L,(0,0),0.7)
base=((Cs<16)&(Ls>62))
lab,n=ndi.label(base)
loose=(lab==lab[1080,590]); strips_white=np.zeros_like(base)
# all white components inside the strips bbox
box=np.zeros_like(base); box[925:1225,222:475]=True
sizes=ndi.sum(base,lab,range(1,n+1))
for i in range(1,n+1):
    if sizes[i-1]>60 and box[lab==i].all(): strips_white|=(lab==i)
print('loose px',loose.sum(),'strips white px',strips_white.sum())
# union: close the dark ink bands / digits
un=ndi.binary_closing(strips_white,np.ones((9,9)),iterations=1)
un=ndi.binary_fill_holes(un)
lab2,n2=ndi.label(un); un=(lab2==lab2[1080,330])
cv2.imwrite('m_strips_union_raw.png',un.astype(np.uint8)*255); cv2.imwrite('m_loose_raw.png',loose.astype(np.uint8)*255)
G=cv2.GaussianBlur(L,(0,0),0.8)
out={}
for nm,m in (('strips',un),('loose',ndi.binary_fill_holes(loose))):
    c0=smooth_closed(resample_closed(mask_outer_contour(m),1.0),0.7)
    P=c0.copy()
    for it in range(2):
        Pn,sh,con,N=refine_contour(G,P,search=3.0,sig_n=2.0,step=0.25)
        shm=ndi.median_filter(sh,size=7,mode='wrap'); bad=(np.abs(sh-shm)>1.0)|(con<1.5)
        sh2=ndi.gaussian_filter1d(np.where(bad,shm,sh),0.8,mode='wrap')
        P=resample_closed(P+N*sh2[:,None],1.0)
        print(nm,'iter',it,'mean|shift|',np.abs(sh).mean().round(3),'bad',bad.mean().round(3))
    if signed_area(P)<0: P=P[::-1]
    np.save(f'cont_{nm}_ref.npy',P); out[nm]=P
draw([out['strips'],out['loose']],(215,920,715,1225),3,'t_bottom.png',lo=0,hi=255)
draw([out['strips']],(225,930,470,1075),6,'t_strips_top.png'); draw([out['strips']],(225,1060,470,1215),6,'t_strips_bot.png')
