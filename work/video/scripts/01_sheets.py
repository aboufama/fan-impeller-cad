import cv2, numpy as np, os
FR='/home/user/fan-cad/video/frames/f%04d.png'
OUT='/home/user/fan-cad/work/video/sheets'
N=659
cols,rows=8,7
step=2
ids=list(range(1,N+1,step))
per=cols*rows
for s in range(0,len(ids),per):
    chunk=ids[s:s+per]
    sheet=np.zeros((rows*128,cols*224,3),np.uint8)
    for k,i in enumerate(chunk):
        im=cv2.imread(FR%i)
        r,c=divmod(k,cols)
        cv2.putText(im,str(i),(3,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,0),3)
        cv2.putText(im,str(i),(3,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,255,255),1)
        sheet[r*128:(r+1)*128,c*224:(c+1)*224]=im
    cv2.imwrite(f'{OUT}/sheet_{chunk[0]:04d}_{chunk[-1]:04d}.png',sheet)
    print(chunk[0],chunk[-1])
