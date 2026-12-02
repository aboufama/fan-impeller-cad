"""Reference crops for the photo 10 / 11 strip traces (p10_*, p11_*)."""
import cv2, numpy as np
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'; O='/home/user/fan-cad/work/profiles/'
def gridcrop(name,x0,y0,x1,y1,s,out,step=10,lab=50,enh=False):
    im=cv2.imread(P+name)
    c=im[y0:y1,x0:x1]
    c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    if enh:
        lab_=cv2.cvtColor(c,cv2.COLOR_BGR2LAB)
        cl=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(4,4))
        lab_[...,0]=cl.apply(lab_[...,0])
        c=cv2.cvtColor(lab_,cv2.COLOR_LAB2BGR)
    for x in range((x0//step+1)*step,x1,step):
        X=int(round((x-x0)*s))
        if x%lab==0:
            cv2.line(c,(X,0),(X,18),(0,0,255),1)
            cv2.putText(c,str(x),(X+2,30),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
        else: cv2.line(c,(X,0),(X,6),(0,0,255),1)
    for y in range((y0//step+1)*step,y1,step):
        Y=int(round((y-y0)*s))
        if y%lab==0:
            cv2.line(c,(0,Y),(18,Y),(0,0,255),1)
            cv2.putText(c,str(y),(20,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
        else: cv2.line(c,(0,Y),(6,Y),(0,0,255),1)
    cv2.imwrite(O+out,c); print(out,c.shape)
if __name__=='__main__':
    gridcrop('02.png',95,765,335,1035,5,'p10_ref02_strips.png',lab=20)
    gridcrop('05.png',225,935,475,1215,5,'p10_ref05_strips.png',lab=20)
    # held strip
    gridcrop('10.png',330,480,640,1020,3,'p10_strip.png')
    gridcrop('11.png',440,560,720,1090,3,'p11_strip.png')
    # bench
    gridcrop('10.png',280,600,720,1120,3,'p10_bench.png',enh=False)
    gridcrop('10.png',280,600,720,1120,3,'p10_bench_enh.png',enh=True)
    gridcrop('11.png',240,620,700,1130,3,'p11_bench.png',enh=False)
    gridcrop('11.png',240,620,700,1130,3,'p11_bench_enh.png',enh=True)
