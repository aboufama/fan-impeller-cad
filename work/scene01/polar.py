import cv2, numpy as np
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/01.png')
g=cv2.cvtColor(im,cv2.COLOR_BGR2LAB)[...,0].astype(np.float32)
c0=np.array([476.0,603.0])
th=np.deg2rad(np.arange(0,360,0.25))      # angle from +u toward +v
r=np.arange(0,160,0.25)
U=c0[0]+r[None,:]*np.cos(th)[:,None]; V=c0[1]+r[None,:]*np.sin(th)[:,None]
P=ndi.map_coordinates(g,[V,U],order=3,mode='nearest')
np.save('polar_L.npy',P)
hp=P-cv2.GaussianBlur(P,(0,0),30)
e=np.clip(128+hp*6,0,255).astype(np.uint8)
# rows = angle (1440), cols = radius (640). transpose so radius is vertical, angle horizontal
cv2.imwrite('polar_enh.png',e.T)
cv2.imwrite('polar_enh_a.png',e.T[:, :720]); cv2.imwrite('polar_enh_b.png',e.T[:, 720:])
print(e.T.shape)
