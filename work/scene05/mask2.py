import cv2, numpy as np, json
from scipy import ndimage as ndi
from lib import *
im,L,C=load()
Cs=cv2.GaussianBlur(C,(0,0),1.0)
Ls=cv2.GaussianBlur(L,(0,0),0.7)
base=((Cs<16)&(Ls>65))
roi=np.zeros(L.shape,np.uint8)
poly=np.array([(465,598),(465,662),(560,662),(630,600),(646,560),(653,522),(656,496),(654,470),(651,452),(649,444),(640,444),(630,480),(620,540),(540,600)],np.int32)
cv2.fillPoly(roi,[poly],1)
lax=((Cs<17)&(Ls>50)&(roi>0))
m=(base|lax)
# thin sliver hanging from the low end of the cut stub (bench there has L<=42)
sl=np.zeros(L.shape,bool); sl[630:653,526:552]=True
m|=(sl&(L>47)&(C<14))
lab,n=ndi.label(m)
fan=(lab==lab[450,440])
fan=ndi.binary_fill_holes(fan)
op=ndi.binary_opening(fan,np.ones((2,2)))
fan=np.where(sl,fan,op)
# hand edits (each inspected at >=14x zoom, see z_*.png)
edit=np.zeros(L.shape,np.uint8)
cv2.fillPoly(edit,[np.array([(478,621),(491,621),(491,628),(477,628)],np.int32)],1)       # shaded wall patch at blade-4 high root corner
cv2.fillPoly(edit,[np.array([(404,588),(412,592),(410,596),(402,592)],np.int32)],1)       # shadow crevice hook at blade-4 low root corner
cv2.fillPoly(edit,[np.array([(661,428),(666,438),(676,431),(672,424)],np.int32)],1)       # shaded ragged corner of blade 1
fan=fan|(edit>0)
lab,n=ndi.label(fan); fan=(lab==lab[450,440])
fan=ndi.binary_fill_holes(fan)
cv2.imwrite('m1_fan.png',fan.astype(np.uint8)*255)
c0=mask_outer_contour(fan)
c0=resample_closed(c0,1.0)
c0=smooth_closed(c0,0.7)
np.save('cont_fan_init.npy',c0)
G=cv2.GaussianBlur(L,(0,0),0.8)
P=c0.copy()
for it in range(2):
    Pn,sh,con,N=refine_contour(G,P,search=3.0,sig_n=2.0,step=0.25)
    shm=ndi.median_filter(sh,size=7,mode='wrap')
    bad=(np.abs(sh-shm)>1.0)|(con<1.5)
    sh2=np.where(bad,shm,sh)
    sh2=ndi.gaussian_filter1d(sh2,0.8,mode='wrap')
    P=P+N*sh2[:,None]
    P=resample_closed(P,1.0)
    print('iter',it,'n',len(P),'mean|shift|',np.abs(sh).mean().round(3),'bad',bad.mean().round(3))
np.save('cont_fan_ref.npy',P)
np.save('cont_fan_contrast.npy',np.c_[con,sh])
print(len(P), signed_area(P))
