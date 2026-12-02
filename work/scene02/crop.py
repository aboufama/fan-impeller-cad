import cv2, sys
def crop(x0,y0,x1,y1,scale,out,src='/home/user/fan-cad/photos/02.png'):
    im=cv2.imread(src)
    c=im[y0:y1,x0:x1]
    c=cv2.resize(c,None,fx=scale,fy=scale,interpolation=cv2.INTER_LANCZOS4)
    cv2.imwrite(out,c)
if __name__=='__main__':
    a=sys.argv
    crop(int(a[1]),int(a[2]),int(a[3]),int(a[4]),float(a[5]),a[6], *(a[7:8]))
