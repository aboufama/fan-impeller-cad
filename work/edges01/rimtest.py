import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from trace import *
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
img = load_img(); L = load_L(img)
C = np.array(json.load(open(SC+'/contour_fan.json')),float); nC=len(C)
Cs = ndi.gaussian_filter1d(C, 2, axis=0, mode='wrap')
T = np.roll(Cs,-1,0)-np.roll(Cs,1,0); T/= np.linalg.norm(T,axis=1,keepdims=True)
Nc = np.stack([-T[:,1],T[:,0]],1)
def run(lo,hi,d0,hw,mode='edge',sign=-1,sigma=1.0,lam=2.0):
    idx = np.arange(lo,hi)%nC
    r = trace(L, Cs[idx]+d0*Nc[idx], mode, hw, sigma, sign=sign, lam=lam, pre_resampled=True)
    r['w'] = cKDTree(C).query(r['pts'])[0]; r['idx']=idx; return r
def show(name,u0,v0,w,h,s,traces,lo=185,hi=256):
    base = (255*np.clip((img[v0:v0+h,u0:u0+w].astype(np.float32)-lo)/(hi-lo),0,1)).astype(np.uint8)
    can = cv2.resize(base,(w*s,h*s),interpolation=cv2.INTER_CUBIC)
    cols=[(0,255,0),(255,0,255),(0,200,255)]
    for k,r in enumerate(traces):
        for (x,y) in to_crop(r['pts'],u0,v0,s): cv2.circle(can,(int(round(x)),int(round(y))),1,cols[k%3],-1,cv2.LINE_AA)
    for uu in range((u0//10+1)*10, u0+w, 10):
        x=int((uu-u0+0.5)*s-0.5); cv2.line(can,(x,0),(x,8),(0,0,255),1); cv2.putText(can,str(uu),(x+2,18),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,0,255),1,cv2.LINE_AA)
    for vv in range((v0//10+1)*10, v0+h, 10):
        y=int((vv-v0+0.5)*s-0.5); cv2.line(can,(0,y),(8,y),(0,0,255),1); cv2.putText(can,str(vv),(10,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,0,255),1,cv2.LINE_AA)
    cv2.imwrite(OUT+'/verify/%s.png'%name, can)
if __name__=='__main__':
    a = run(2740,2900,6.5,2.5)            # inner flank
    b = run(2740,2900,5.5,3.0,mode='bright',sign=0,sigma=1.0)   # arris ridge
    for r,nm in ((a,'edge'),(b,'ridge')):
        print(nm)
        for k in range(0,len(r['w']),10): print('  idx %d (%.1f,%.1f) w=%.2f score=%.2f'%(r['idx'][k],r['pts'][k,0],r['pts'][k,1],np.median(r['w'][k:k+10]),np.median(r['score'][k:k+10])))
    show('t_rim2tip',745,655,62,110,10,[a,b])
