import cv2, numpy as np, json, sys
OUT='/home/user/fan-cad/work/video'
ids=[int(a) for a in sys.argv[1:]] or [s['frame'] for s in json.load(open(f'{OUT}/selection.json'))]
w,h=672,384
for s in range(0,len(ids),6):
    ch=ids[s:s+6]
    sheet=np.zeros((2*h,3*w,3),np.uint8)
    for k,i in enumerate(ch):
        ov=cv2.resize(cv2.imread(f'{OUT}/v{i:04d}/overlay.png'),(w,h),interpolation=cv2.INTER_AREA)
        r,c=divmod(k,3); sheet[r*h:(r+1)*h,c*w:(c+1)*w]=ov
    cv2.imwrite(f'{OUT}/sheets/ov_{ch[0]:04d}.png',sheet); print(f'{OUT}/sheets/ov_{ch[0]:04d}.png',ch)
