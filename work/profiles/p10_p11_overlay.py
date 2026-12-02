"""overlay of the traced curves on the photo crop (>=3x), plus 6x detail tiles for checking."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
ROI={'10':(380,500,580,1000),'11':(490,580,690,1070)}
def run(name,zoom=4,tiles=True):
    bgr=cv2.imread(P+name+'.png'); z=np.load(O+f'p{name}_trace.npz')
    s=z['s']; v0,v1=z['vis']; m=(s>=v0)&(s<=v1); mp=(s>=float(z['vanish']))&(s<=v0)
    x0,y0,x1,y1=ROI[name]
    def make(zoom,x0,y0,x1,y1,th=1):
        im=crop_up(bgr,x0,y0,x1,y1,zoom)
        draw_poly(im,z['U'][m],x0,y0,zoom,(0,0,255),th); draw_poly(im,z['Lw'][m],x0,y0,zoom,(255,0,0),th); draw_poly(im,z['C'][m],x0,y0,zoom,(0,220,0),th)
        draw_poly(im,z['C'][mp],x0,y0,zoom,(0,220,220),th)
        # tick marks every 50 px of station along the centre line
        for st in range(int(np.ceil(v0/50)*50),int(v1)+1,50):
            i=int(st*2); pC=z['C'][i]; nn=z['nU'][i]
            a=((pC-12*nn)-[x0,y0]+0.5)*zoom-0.5; b=((pC-16*nn)-[x0,y0]+0.5)*zoom-0.5
            cv2.line(im,tuple(np.int32(a)),tuple(np.int32(b)),(0,255,255),1,cv2.LINE_AA)
            cv2.putText(im,str(st),tuple(np.int32(((pC-30*nn)-[x0,y0])*zoom)),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
        return ticks(im,x0,y0,x1,y1,zoom)
    im=make(zoom,x0,y0,x1,y1); cv2.imwrite(O+f'p{name}_overlay.png',im); print(name,im.shape)
    if tiles:
        C=z['C'][m]; k=0
        for a in range(0,len(C),int(len(C)/4)+1):
            seg=C[a:a+int(len(C)/4)+1]; cx0=int(seg[:,0].min()-22); cx1=int(seg[:,0].max()+22); cy0=int(seg[:,1].min()-6); cy1=int(seg[:,1].max()+6)
            cv2.imwrite(O+f'p{name}_overlay_t{k}.png',make(8,cx0,cy0,cx1,cy1)); k+=1
if __name__=='__main__':
    for nm in ['10','11']: run(nm)
