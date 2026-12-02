import pickle, sys
from lib import *
img,lab=load()
D=pickle.load(open('final_work.pkl','rb'))
CLS={'hub_over_blade':(255,128,0),'blade_over_hub':(0,200,255),'root_line':(0,0,255),'cut_scar':(255,0,255),'other':(0,200,0),'rim_face':(220,220,0)}
names=[d['name'] for d in D['polylines']+D['sil']]
def draw(u0,v0,u1,v1,s,out,gamma=1.5,dis=True,labels=True):
    cr=img[v0:v1,u0:u1].astype(np.float32)/255
    cr=(255*cr**gamma).clip(0,255).astype(np.uint8)
    cr=cv2.resize(cr,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
    tr=lambda P: np.round((np.asarray(P,float)-[u0,v0]+0.5)*s*8).astype(np.int32)
    if dis:
        for d in D['distract']:
            if 'points' in d and len(d['points'])>=2:
                P=np.array(d['points']); 
                if ((P[:,0]>=u0)&(P[:,0]<u1)&(P[:,1]>=v0)&(P[:,1]<v1)).sum()<2: continue
                cv2.polylines(cr,[tr(P).reshape(-1,1,2)],False,(60,60,200),1,cv2.LINE_AA,shift=3)
            elif 'centre' in d:
                c=d['centre']
                if u0<=c[0]<u1 and v0<=c[1]<v1:
                    q=tr([c])[0]; cv2.circle(cr,(int(q[0]),int(q[1])),int(d.get('radius_px',4)*s*8),(60,60,200),1,cv2.LINE_AA,shift=3)
            elif 'bbox_u0v0u1v1' in d:
                b=d['bbox_u0v0u1v1']; q=tr([[b[0],b[1]],[b[2],b[3]]])//8
                cv2.rectangle(cr,(int(q[0,0]),int(q[0,1])),(int(q[1,0]),int(q[1,1])),(60,60,200),1)
    for i,d in enumerate(D['polylines']+D['sil']):
        P=np.array(d['points']); inb=(P[:,0]>=u0)&(P[:,0]<u1)&(P[:,1]>=v0)&(P[:,1]<v1)
        if inb.sum()<2: continue
        col=(150,150,150) if d.get('on_silhouette') else CLS[d['class']]
        cv2.polylines(cr,[tr(P).reshape(-1,1,2)],False,col,1,cv2.LINE_AA,shift=3)
        if labels:
            idx=np.nonzero(inb)[0]; m=idx[len(idx)//2]; q=tr(P[m:m+1])[0]//8
            cv2.putText(cr,str(i),(int(q[0])+4,int(q[1])-4),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,0),3,cv2.LINE_AA)
            cv2.putText(cr,str(i),(int(q[0])+4,int(q[1])-4),cv2.FONT_HERSHEY_SIMPLEX,0.45,col,1,cv2.LINE_AA)
    ticks(cr,u0,v0,u1,v1,s)
    atomic_png(out,cr)
if __name__=='__main__':
    if len(sys.argv)>1:
        u0,v0,u1,v1=map(int,sys.argv[1:5]); draw(u0,v0,u1,v1,float(sys.argv[5]),sys.argv[6],dis=(len(sys.argv)<8))
    else:
        k=0; tiles=[]
        for r in range(3):
            for q in range(4):
                u0=128+172*q; v0=143+216*r
                draw(u0,v0,u0+172,v0+216,4,OUT+'overlay_tile_%02d.png'%k); tiles.append([k,u0,v0,u0+172,v0+216,4]); k+=1
        for (u0,v0,u1,v1,s) in [(375,315,505,400,7),(338,430,398,545,7),(555,325,640,395,10),(400,578,515,638,8),(535,550,645,640,8),(600,440,662,580,7),(596,360,676,448,9)]:
            draw(u0,v0,u1,v1,s,OUT+'overlay_tile_%02d.png'%k); tiles.append([k,u0,v0,u1,v1,s]); k+=1
        draw(120,135,830,815,2,OUT+'overlay_full.png',labels=True)
        import json; atomic_json(OUT+'overlay_tiles_index.json',dict(tiles=[dict(k=t[0],u0=t[1],v0=t[2],u1=t[3],v1=t[4],scale=t[5]) for t in tiles],legend={'hub_over_blade':'blue','blade_over_hub':'orange-yellow','root_line':'red','cut_scar':'magenta','other':'green','rim_face':'cyan','silhouette reference':'grey','distractors':'dull red (thin)'},numbering=names))
        print(k,'tiles')
