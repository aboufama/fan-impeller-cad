import cv2, numpy as np
cv2.setNumThreads(1)
O='/home/user/fan-cad/work/profiles/'
def show(img,sc_end,name,omin,omax,zx=8,k=3,curves=None,grid=True):
    """img rows=station(0.5px) cols=offset(0.25px) restricted to [omin,omax]; curves: list of (stations, offsets, bgr)"""
    v_=cv2.resize(img,None,fx=zx*0.25,fy=zx*0.5,interpolation=cv2.INTER_CUBIC)
    if v_.ndim==2: v_=cv2.cvtColor(v_,cv2.COLOR_GRAY2BGR)
    v_=np.ascontiguousarray(np.rot90(v_,1))
    h,w_=v_.shape[:2]
    if curves:
        for st,of,col in curves:
            pts=np.c_[st*zx,(omax-of)*zx].astype(np.int32).reshape(-1,1,2)
            cv2.polylines(v_,[pts],False,col,1,cv2.LINE_AA)
    if grid:
        for st_px in range(0,int(sc_end),10):
            X=int(st_px*zx); cv2.line(v_,(X,h-1),(X,h-(7 if st_px%50 else 16)),(0,0,255),1)
            if st_px%50==0: cv2.putText(v_,str(st_px),(X+2,h-20),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
        for o in range(int(np.ceil(omin/5)*5),int(omax)+1,5):
            Y=int((omax-o)*zx); cv2.line(v_,(0,Y),(10,Y),(0,0,255),1); cv2.putText(v_,str(o),(12,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    for i in range(k):
        cv2.imwrite(O+f'{name}_{i}.png',v_[:,i*w_//k:(i+1)*w_//k])
    print(name,v_.shape)
if __name__=='__main__':
    d=np.load(O+'p09_straight_ce.npz'); offs=d['offs']; m=(offs>=-8)&(offs<=30)
    show(d['S'][:,m],d['s'][-1],'p09_st1',-8,30)
