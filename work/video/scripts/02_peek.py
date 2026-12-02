import cv2, numpy as np, sys
FR='/home/user/fan-cad/video/frames/f%04d.png'
ids=[int(x) for x in sys.argv[2:]]
out=sys.argv[1]
tiles=[]
for i in ids:
    im=cv2.imread(FR%i)
    im=cv2.resize(im,None,fx=4,fy=4,interpolation=cv2.INTER_LANCZOS4)
    cv2.putText(im,str(i),(6,28),cv2.FONT_HERSHEY_SIMPLEX,0.9,(0,0,0),4)
    cv2.putText(im,str(i),(6,28),cv2.FONT_HERSHEY_SIMPLEX,0.9,(0,255,255),2)
    tiles.append(im)
cols=2
rows=(len(tiles)+cols-1)//cols
sheet=np.zeros((rows*512,cols*896,3),np.uint8)
for k,t in enumerate(tiles):
    r,c=divmod(k,cols); sheet[r*512:(r+1)*512,c*896:(c+1)*896]=t
cv2.imwrite(out,sheet)
