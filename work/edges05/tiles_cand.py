import sys
from lib import *
import pickle
img,lab=load()
c=pickle.load(open('cands.pkl','rb'))
COL={'E':(0,220,0),'S':(0,140,255),'N':(0,220,220),'V':(255,160,0),'R':(255,0,255)}
def tile(u0,v0,u1,v1,s,out,srcs='ESNVR',gamma=1.5,labels=True):
    cr=img[v0:v1,u0:u1].astype(np.float32)/255
    cr=(255*cr**gamma).clip(0,255).astype(np.uint8)
    cr=cv2.resize(cr,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    for p in c:
        if p['src'] not in srcs: continue
        P=p['P']
        inb=(P[:,0]>=u0)&(P[:,0]<u1)&(P[:,1]>=v0)&(P[:,1]<v1)
        if inb.sum()<3: continue
        Q=((P-[u0,v0]+0.5)*s).astype(np.int32)
        cv2.polylines(cr,[Q.reshape(-1,1,2)],False,COL[p['src']],1,cv2.LINE_AA)
        if labels:
            idx=np.nonzero(inb)[0]; m=idx[len(idx)//2]
            cv2.putText(cr,'%s%d'%(p['src'],p['id']),(int(Q[m,0])+3,int(Q[m,1])-3),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,0,0),2,cv2.LINE_AA)
            cv2.putText(cr,'%s%d'%(p['src'],p['id']),(int(Q[m,0])+3,int(Q[m,1])-3),cv2.FONT_HERSHEY_SIMPLEX,0.38,COL[p['src']],1,cv2.LINE_AA)
    ticks(cr,u0,v0,u1,v1,s)
    cv2.imwrite(out,cr)
if __name__=='__main__':
    if len(sys.argv)>1:
        u0,v0,u1,v1=map(int,sys.argv[1:5]); s=float(sys.argv[5]); out=sys.argv[6]
        srcs=sys.argv[7] if len(sys.argv)>7 else 'ESNVR'
        tile(u0,v0,u1,v1,s,out,srcs)
    else:
        k=0
        for r in range(3):
            for q in range(4):
                u0=128+172*q; v0=143+216*r
                tile(u0,v0,u0+172,v0+216,4,'cand_tile_%02d.png'%k); k+=1
