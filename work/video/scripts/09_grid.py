import cv2, numpy as np, sys
OUT='/home/user/fan-cad/work/video'
ids=[int(a) for a in sys.argv[1:]]
for s in range(0,len(ids),4):
    ch=ids[s:s+4]; sheet=np.zeros((1024,1792,3),np.uint8)
    for k,i in enumerate(ch):
        ov=cv2.imread(f'{OUT}/v{i:04d}/overlay.png')
        for x in range(0,896,50):
            cv2.line(ov,(x,0),(x,511),(0,200,0) if x%100==0 else (0,110,0),1)
            if x%100==0: cv2.putText(ov,str(x),(x+2,40),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
        for y in range(0,512,50):
            cv2.line(ov,(0,y),(895,y),(0,200,0) if y%100==0 else (0,110,0),1)
            if y%100==0: cv2.putText(ov,str(y),(2,y-2),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
        r,c=divmod(k,2); sheet[r*512:(r+1)*512,c*896:(c+1)*896]=ov
    cv2.imwrite(f'{OUT}/sheets/grid_{ch[0]:04d}.png',sheet); print(f'{OUT}/sheets/grid_{ch[0]:04d}.png',ch)
