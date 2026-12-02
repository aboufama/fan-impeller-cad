import cv2, numpy as np
P='/home/user/fan-cad/photos/'
def gridcrop(name,x0,y0,x1,y1,s,out,step=10,lab=50):
    im=cv2.imread(P+name)
    c=im[y0:y1,x0:x1]
    c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    for x in range((x0//step+1)*step,x1,step):
        X=int(round((x-x0)*s))
        if x%lab==0:
            cv2.line(c,(X,0),(X,c.shape[0]),(0,0,255),1)
            cv2.putText(c,str(x),(X+2,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
        else: cv2.line(c,(X,0),(X,6),(0,0,255),1)
    for y in range((y0//step+1)*step,y1,step):
        Y=int(round((y-y0)*s))
        if y%lab==0:
            cv2.line(c,(0,Y),(c.shape[1],Y),(0,0,255),1)
            cv2.putText(c,str(y),(2,Y-3),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
        else: cv2.line(c,(0,Y),(6,Y),(0,0,255),1)
    cv2.imwrite(out,c); print(out,c.shape)
if __name__=='__main__':
    gridcrop('02.png',95,765,335,1035,5,'p06_ref02_grid.png',step=10,lab=20)
    gridcrop('05.png',225,935,475,1215,5,'p06_ref05_grid.png',step=10,lab=20)
