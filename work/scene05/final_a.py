import numpy as np, cv2, json
from scipy import ndimage as ndi
from lib import *
from tiles import draw
im,L,C_=load(); H,W=L.shape
C=np.load('cont_fan_final.npy'); n=len(C)
R2=lambda a:[round(float(x),2) for x in a]
# ---------------- contour_fan.json
json.dump(dict(photo='05',image_size=[W,H],closed=True,orientation='clockwise on screen (u right, v down)',spacing_px=1.0,n_points=n,
               note='sub-pixel outer boundary of mask_fan.png: gradient-maximum of smoothed L (sigma 0.8) along the local normal; inside the sliver box u 526..552, v 630..653 the hand-traced sliver polygon is used (+-1 px)',
               points=np.round(C,2).tolist()),open('contour_fan.json','w'))
# ---------------- mask_ignore.png
ign=np.zeros((H,W),np.uint8)
polys={
 'blade1_root_wedge_and_cut_corner':[(610,366),(626,360),(668,420),(700,398),(712,412),(674,448),(656,454),(640,448),(634,420)],
 'blade2_scar_bump_on_right_rim':[(645,486),(658,486),(658,508),(645,508)],
 'blade3_stub_and_sliver':[(618,558),(632,562),(634,578),(604,608),(566,634),(556,656),(522,658),(522,640),(538,622),(556,610),(596,582)],
 'blade4_high_root_corner_shaded_patch':[(474,616),(493,616),(493,632),(474,632)],
 'blade4_low_junction_crevice':[(402,585),(414,589),(412,598),(400,594)],
}
for k,p in polys.items(): cv2.fillPoly(ign,[np.array(p,np.int32)],255)
cv2.imwrite('mask_ignore.png',ign)
json.dump({k:[list(map(float,q)) for q in p] for k,p in polys.items()},open('mask_ignore_polygons.json','w'))
m=cv2.imread('mask_fan.png',0)
print('mask_fan px',int((m>0).sum()),'ignore px',int((ign>0).sum()),'ignore fraction of boundary', round(float(np.mean(ign[np.clip(np.round(C[:,1]).astype(int),0,H-1),np.clip(np.round(C[:,0]).astype(int),0,W-1)]>0)),3))
# ---------------- overlays of the mask
def overlay(box,s,out):
    u0,v0,u1,v1=box
    c=im[v0:v1,u0:u1].copy()
    c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    ig=cv2.resize(ign[v0:v1,u0:u1],None,fx=s,fy=s,interpolation=cv2.INTER_NEAREST)>0
    c[ig]=(0.65*c[ig]+0.35*np.array([255,0,255])).astype(np.uint8)
    Q=((C-[u0,v0]+0.5)*s).astype(np.int32); cv2.polylines(c,[Q.reshape(-1,1,2)],True,(0,0,255),1,cv2.LINE_AA)
    cv2.imwrite(out,c)
overlay((0,0,W,H),1,'overlay_mask_outline_1x.png')
overlay((125,135,835,825),4,'overlay_mask_outline_4x.png')
for nm,box in dict(b0=(270,140,510,400),b1=(560,180,830,450),b4=(240,560,500,825),b5=(125,370,420,600),hub_right=(560,340,720,600),hub_bottom=(380,540,660,670)).items():
    overlay(box,5,f'overlay_mask_tile_{nm}.png')
