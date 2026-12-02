from verify_edge import *
import sys
tag = sys.argv[1] if len(sys.argv)>1 else 'a'
maskf = sys.argv[2] if len(sys.argv)>2 else 'mask_fan.png'
contf = sys.argv[3] if len(sys.argv)>3 else 'contour_fan.json'
im=img(); m=cv2.imread(D+maskf,0)
P=np.array(json.load(open(D+contf))['points'])
B=resample_closed(P,1.0)
S=6; half=85; step=125
mb = mask_boundary(m)
ig=cv2.imread(D+'mask_ignore.png',0); igb=mask_boundary(ig)
k=0
for s in range(0,len(B),step):
    cu,cv_=B[min(s+step//2,len(B)-1)]
    u0=int(max(0,round(cu-half))); v0=int(max(0,round(cv_-half))); u1=min(im.shape[1],u0+2*half); v1=min(im.shape[0],v0+2*half)
    c=crop_up(im,u0,v0,u1,v1,S)
    for b in mb: draw_poly(c,b,u0,v0,S,(0,0,255),False,1)
    for b in igb: draw_poly(c,b,u0,v0,S,(255,0,255),False,1)
    draw_poly(c,np.vstack([P,P[:1]]),u0,v0,S,(0,220,0),False,1)
    # index ticks every 25 contour points
    for i in range(0,len(P),25):
        q=to_crop(P[i],u0,v0,S)
        if 0<=q[0]<c.shape[1] and 0<=q[1]<c.shape[0]:
            cv2.circle(c,(int(q[0]),int(q[1])),3,(255,255,0),-1,cv2.LINE_AA)
            if i%50==0: cv2.putText(c,str(i),(int(q[0])+5,int(q[1])-5),cv2.FONT_HERSHEY_SIMPLEX,0.45,(255,255,0),1,cv2.LINE_AA)
    cv2.putText(c,'tile %02d u0=%d v0=%d x%d'%(k,u0,v0,S),(8,18),cv2.FONT_HERSHEY_SIMPLEX,0.55,(0,255,255),1,cv2.LINE_AA)
    cv2.imwrite(D+'verify_tiles/%s_%02d.png'%(tag,k),c); k+=1
print(k,'tiles')
