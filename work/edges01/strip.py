import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from trace import *
def strip_img(L, guide, hw=8, s=8, d_trace=None, pre=False, lo=None, hi=None, sx=24):
    g = guide if pre else resample(guide); n = normals(g)
    D = np.arange(-hw, hw+1e-6, 0.25)
    P = g[:,None,:] + D[None,:,None]*n[:,None,:]
    S = samp(L, P, order=3)                       # rows: along, cols: across (d from -hw..hw)
    lo = np.percentile(S,2) if lo is None else lo; hi = np.percentile(S,99.5) if hi is None else hi
    V = np.clip((S-lo)/(hi-lo+1e-9),0,1)
    V = (255*V).astype(np.uint8)
    V = cv2.resize(V, (V.shape[1]*sx//4, V.shape[0]*s), interpolation=cv2.INTER_CUBIC)
    V = cv2.cvtColor(V, cv2.COLOR_GRAY2BGR)
    xc = lambda d: int(round((d+hw)/0.25*sx/4))
    for i in range(0,len(g),5):
        y=int((i+0.5)*s); cv2.line(V,(0,y),(4 if i%10 else 10,y),(0,0,255),1)
        if i%10==0: cv2.putText(V,'%d (%.0f,%.0f)'%(i,g[i,0],g[i,1]),(V.shape[1]-110,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.33,(0,255,255),1,cv2.LINE_AA)
    cv2.line(V,(xc(0),0),(xc(0),6),(0,160,255),1)
    for dd in range(-int(hw),int(hw)+1,2): cv2.putText(V,str(dd),(xc(dd)-4,V.shape[0]-3),cv2.FONT_HERSHEY_SIMPLEX,0.3,(0,255,0),1)
    if d_trace is not None:
        q = np.stack([[xc(d) for d in d_trace], [(i+0.5)*s for i in range(len(d_trace))]],1).astype(np.int32)
        for (x,y) in q: cv2.circle(V,(int(x),int(y)),1,(0,255,0),-1)
    return V, S
if __name__=='__main__':
    import pickle
    L = load_L()
    R = pickle.load(open(OUT+'/feat1.pkl','rb'))
    for k in sys.argv[1:]:
        V,S = strip_img(L, R[k]['guide'], hw=8, s=8, d_trace=R[k]['d'], pre=True)
        cv2.imwrite(OUT+'/raw/s_%s.png'%k, V)
