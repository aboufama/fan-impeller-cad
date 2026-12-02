import cv2, numpy as np
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'; O='/home/user/fan-cad/work/profiles/'
def enh(name,x0,y0,x1,y1,s,out):
    im=cv2.imread(P+name)[y0:y1,x0:x1]
    im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    L=cv2.cvtColor(im,cv2.COLOR_BGR2LAB)[...,0].astype(np.float32)
    # local contrast: subtract heavy blur
    bg=cv2.GaussianBlur(L,(0,0),12*s/4)
    d=L-bg
    d=np.clip(128+d*6,0,255).astype(np.uint8)
    out_im=np.hstack([im,cv2.cvtColor(d,cv2.COLOR_GRAY2BGR)])
    step=10
    for x in range((x0//step+1)*step,x1,step):
        X=int(round((x-x0)*s)); cv2.line(out_im,(X,0),(X,6 if x%50 else 14),(0,0,255),1)
        if x%50==0: cv2.putText(out_im,str(x),(X+2,26),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
    for y in range((y0//step+1)*step,y1,step):
        Y=int(round((y-y0)*s)); cv2.line(out_im,(0,Y),(6 if y%50 else 14,Y),(0,0,255),1)
        if y%50==0: cv2.putText(out_im,str(y),(16,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
    cv2.imwrite(O+out,out_im); print(out,out_im.shape)
enh('10.png',300,640,420,840,4,'p10_lab_left.png')
enh('10.png',460,620,660,880,4,'p10_lab_right.png')
enh('11.png',270,690,410,900,4,'p11_lab_left.png')
enh('11.png',410,630,580,880,4,'p11_lab_right.png')
