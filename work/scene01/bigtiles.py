import cv2, sys
# bigtiles.py src(4x overlay) prefix : cut tiles (in full-res coords) from the 4x image
src=sys.argv[1]; pre=sys.argv[2]; S=4
im=cv2.imread(src)
tiles=dict(
 b0a=(420,305,620,430), b0b=(420,400,620,520),
 b5a=(165,395,400,500), b5b=(165,480,400,600),
 b1a=(600,400,830,520), b1b=(600,500,830,640),
 b2a=(580,620,830,760), b2b=(580,740,830,870),
 b3a=(340,720,600,850), b3b=(340,830,600,960),
 b4a=(120,640,400,760), b4b=(120,740,400,860),
 hubL=(330,460,480,580), hubB=(360,660,620,760))
only=sys.argv[3:] 
for k,(u0,v0,u1,v1) in tiles.items():
    if only and k not in only: continue
    cv2.imwrite(f'{pre}_{k}.png',im[v0*S:v1*S,u0*S:u1*S])
