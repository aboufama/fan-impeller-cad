import cv2, sys, numpy as np
# make tiles of an overlay: tiles.py src prefix scale
src=sys.argv[1]; pre=sys.argv[2]; s=float(sys.argv[3])
im=cv2.imread(src)
tiles=dict(t0=(420,300,640,520),l5=(160,380,400,600),r1=(600,400,830,640),r2=(580,620,830,870),b3=(340,720,600,960),l4=(120,620,400,860),hubL=(330,560,480,760),hubR=(520,440,680,640))
for k,(u0,v0,u1,v1) in tiles.items():
    c=cv2.resize(im[v0:v1,u0:u1],None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    cv2.imwrite(f'{pre}_{k}.png',c)
