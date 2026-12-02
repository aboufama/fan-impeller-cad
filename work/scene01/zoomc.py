import cv2, sys, numpy as np
# zoomc.py u0 v0 u1 v1 S out [contour.npy]: zoom crop with sub-pixel contour overlay
u0,v0,u1,v1=[int(x) for x in sys.argv[1:5]]; S=int(sys.argv[5]); out=sys.argv[6]
cf=sys.argv[7] if len(sys.argv)>7 else 'contour_refined.npy'
im=cv2.imread('/home/user/fan-cad/photos/01.png')
c=np.load(cf)
crop=cv2.resize(im[v0:v1,u0:u1],None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
pts=((c-[u0,v0])+0.5)*S-0.5
cv2.polylines(crop,[np.round(pts*16).astype(np.int32)],True,(0,0,255),1,cv2.LINE_AA,shift=4)
cv2.imwrite(out,crop)
