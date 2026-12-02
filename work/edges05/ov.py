import sys, pickle
from lib import *
img,lab=load()
CLS={'hub_over_blade':(255,128,0),'blade_over_hub':(0,200,255),'root_line':(0,0,255),'cut_scar':(255,0,255),'other':(0,220,0),'rim_face':(255,255,0),'blade_over_blade':(128,0,255),'silhouette_ref':(160,160,160)}
def draw(u0,v0,u1,v1,s,out,E,gamma=1.6,labels=True,raw=False,thick=1,blank=False,bg='gamma',sg=4.0,rng=4.0):
    if bg=='lcn':
        L=lab[...,0]; d=(L-cv2.GaussianBlur(L,(0,0),sg))[v0:v1,u0:u1]
        g=(127.5+127.5*d/rng).clip(0,255).astype(np.uint8); cr=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR)
    else:
        cr=img[v0:v1,u0:u1].astype(np.float32)/255
        cr=(255*cr**gamma).clip(0,255).astype(np.uint8)
    cr=cv2.resize(cr,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    if not blank:
      for i,e in enumerate(E):
        P=e['P']; inb=(P[:,0]>=u0)&(P[:,0]<u1)&(P[:,1]>=v0)&(P[:,1]<v1)
        if inb.sum()<2: continue
        col=CLS.get(e['cls'],(255,255,255))
        Q=np.round((P-[u0,v0]+0.5)*s*8).astype(np.int32)
        cv2.polylines(cr,[Q.reshape(-1,1,2)],False,col,thick,cv2.LINE_AA,shift=3)
        if raw and 'Praw' in e:
            for q in np.round((e['Praw']-[u0,v0]+0.5)*s).astype(int): cv2.circle(cr,(int(q[0]),int(q[1])),1,(255,255,255),-1)
        if labels:
            idx=np.nonzero(inb)[0]; m=idx[len(idx)//2]; q=Q[m]//8
            cv2.putText(cr,str(i),(int(q[0])+4,int(q[1])-4),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,0),3,cv2.LINE_AA)
            cv2.putText(cr,str(i),(int(q[0])+4,int(q[1])-4),cv2.FONT_HERSHEY_SIMPLEX,0.45,col,1,cv2.LINE_AA)
    ticks(cr,u0,v0,u1,v1,s)
    cv2.imwrite(out,cr)
if __name__=='__main__':
    E=pickle.load(open(sys.argv[8] if len(sys.argv)>8 else 'edges_work.pkl','rb'))
    u0,v0,u1,v1=map(int,sys.argv[1:5]); s=float(sys.argv[5])
    opt=sys.argv[7] if len(sys.argv)>7 else ''
    draw(u0,v0,u1,v1,s,sys.argv[6],E,raw=('raw' in opt),blank=('blank' in opt),bg=('lcn' if 'lcn' in opt else 'gamma'))
