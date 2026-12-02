def chains(E):
    from skimage.morphology import thin
    from scipy import ndimage as ndi
    import numpy as np
    E=thin(E)
    K=np.ones((3,3)); K[1,1]=0
    nb=ndi.convolve(E.astype(int),K,mode='constant')*E
    ys,xs=np.nonzero(E)
    pts=set(zip(ys.tolist(),xs.tolist()))
    visited=set()
    def neigh(p):
        y,x=p; out=[]
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if dy==0 and dx==0: continue
                q=(y+dy,x+dx)
                if q in pts: out.append(q)
        return out
    res=[]
    starts=[p for p in pts if nb[p]!=2]
    def trace(p0,p1):
        ch=[p0,p1]; visited.add((p0,p1)); visited.add((p1,p0))
        prev,cur=p0,p1
        while nb[cur]==2:
            nxt=[q for q in neigh(cur) if q!=prev]
            if not nxt: break
            q=nxt[0]
            if (cur,q) in visited: break
            visited.add((cur,q)); visited.add((q,cur))
            ch.append(q); prev,cur=cur,q
        return ch
    used=np.zeros_like(E,bool)
    for p in starts:
        for q in neigh(p):
            if (p,q) in visited: continue
            ch=trace(p,q); res.append(ch)
            for c in ch: used[c]=True
    for p in pts:
        if not used[p] and nb[p]==2:
            q=neigh(p)[0]
            ch=trace(p,q); res.append(ch)
            for c in ch: used[c]=True
    return res
