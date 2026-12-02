import cv2, numpy as np, json
from scipy import ndimage as ndi
from lib import *
from mask3 import raster, lab, labs
im=load(); H,W=im.shape[:2]
c=np.load('cont_fan_final.npy')   # clockwise on screen, 1 px spacing, starts at top-most point
mask=raster(c)
mask=ndi.binary_fill_holes(mask)
cv2.imwrite('mask_fan.png',mask.astype(np.uint8)*255)
# contrast along final contour (Lab distance between 2.5..4 px inside and outside)
nrm=normals_closed(c,k=3)
offs=np.arange(-4,4.01,0.5)
P=c[:,None,:]+offs[None,:,None]*nrm[:,None,:]
prof=cubic(labs,P.reshape(-1,2)).reshape(len(c),len(offs),3)
cin=prof[:,offs<=-2.5].mean(1); cout=prof[:,offs>=2.5].mean(1)
contrast=np.linalg.norm(cout-cin,axis=1)
# check outward normal: outside should be bench => mask value at +2px = 0
outside_ok=(bilinear(mask.astype(np.float32),c+2*nrm)<0.5).mean()
print('normals outward fraction',outside_ok,'contrast pct',np.percentile(contrast,[1,5,25,50]))
ign=np.zeros((H,W),np.uint8)
polys={
 'stub_blade3_sliver':[(396,498),(430,497),(470,468),(494,440),(512,440),(513,458),(482,492),(442,516),(416,531),(400,531)],
 'blade2_scar_and_blade1_root_corner':[(513,305),(527,305),(545,338),(582,322),(592,338),(548,363),(533,367),(532,400),(522,444),(494,440),(512,400),(515,360)],
}
for k,p in polys.items(): cv2.fillPoly(ign,[np.array(p,np.int32)],255)
low=contrast<9
for p in c[low]: cv2.circle(ign,(int(round(p[0])),int(round(p[1]))),3,255,-1)
print('low contrast contour pts',int(low.sum()),'ignore px',int((ign>0).sum()))
# where are low contrast pts
idx=np.where(low)[0]
if len(idx):
    runs=np.split(idx,np.where(np.diff(idx)>3)[0]+1)
    for r in runs: print('  low-contrast run idx',r[0],r[-1],c[r[0]].round(0),c[r[-1]].round(0))
cv2.imwrite('mask_ignore.png',ign)
jdump(dict(photo='02',image_size=[W,H],orientation='clockwise on screen (u right, v down)',spacing_px=1.0,start='top-most point of blade 0',
           n_points=len(c),points=np.round(c,3),edge_contrast_lab=np.round(contrast,1),
           note='Sub-pixel polyline from which mask_fan.png was rasterised (pixel centre inside polygon). edge_contrast_lab = Lab colour distance between 2.5-4 px inside and outside the contour (values <9 flagged in mask_ignore).'),'contour_fan.json')
np.save('cont_fan_contrast_final.npy',contrast)
json.dump(polys,open('ignore_polys.json','w'))
# overlay full
ov=cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_LANCZOS4)
draw_poly(ov,c,0,0,2,(0,0,255),True,1)
tint=cv2.resize(ign,None,fx=2,fy=2,interpolation=cv2.INTER_NEAREST)>0
ov[tint]=(0.6*ov[tint]+0.4*np.array([255,0,255])).astype(np.uint8)
cv2.imwrite('overlay_mask_fan_2x.png',ov[160:1320,120:1400])
