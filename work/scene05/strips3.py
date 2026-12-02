import cv2, numpy as np, json
from scipy.spatial import cKDTree
from lib import *
im,L,C=load()
conts=np.load('strip_conts.npy',allow_pickle=True).item()
E=np.load('strip_edges.npy',allow_pickle=True).item(); cen,upp,low=E['cen'],E['upp'],E['low']
def plen(P): return float(np.hypot(*np.diff(P,axis=0).T).sum())
def path(P,i,j):
    """closed contour P (clockwise on screen), points from index i to j going forward"""
    return P[i:j+1] if j>=i else np.vstack([P[i:],P[:j+1]])
def ndist(A,B):
    """for each point of A: distance to polyline B (dense)"""
    Bd=resample_open(B,0.2); d,_=cKDTree(Bd).query(A); return d
def stations(A,B,fr=(0.1,0.3,0.5,0.7,0.9)):
    """width between open polylines A and B at fractional stations along A (mean of A->B and B->A nearest distances at the same fraction of arc length)"""
    Ad=resample_open(A,0.5); Bd=resample_open(B,0.5)
    dA=ndist(Ad,B); dB=ndist(Bd,A)
    out=[]
    for f in fr:
        ia=int(f*(len(Ad)-1)); ib=int(f*(len(Bd)-1))
        out.append(dict(frac=f,p_tipward=[round(float(x),2) for x in Ad[ia]],width_px=round(float(0.5*(dA[ia]+dB[ib])),2)))
    core=slice(int(0.1*len(Ad)),int(0.9*len(Ad)))
    return out,float(dA[core].mean()),float(dA[core].std())
S={}
bk={1:(None,12),2:(12,23),3:(23,34),4:(34,45),5:(45,56),6:(56,67),7:(67,None)}
for k in range(1,8):
    P=conts[k]
    c=P.mean(0); X=P-c
    # principal axis (along the strip), oriented left->right ; y' toward the root (down)
    w,V=np.linalg.eigh(np.cov(X.T)); ax=V[:,1]
    if ax[0]<0: ax=-ax
    ay=np.array([-ax[1],ax[0]]); 
    if ay[1]<0: ay=-ay
    x=X@ax; y=X@ay; cc=2.0
    iTL=int(np.argmax(-x-cc*y)); iTR=int(np.argmax(x-cc*y)); iBR=int(np.argmax(x+cc*y)); iBL=int(np.argmax(-x+cc*y))
    if k==1:
        # tip cap: two corners only (ends of the cut edge); "tipward edge" is the moulded tip outline
        iTL=iBL; iTR=iBR
    top=path(P,iTL,iTR); right=path(P,iTR,iBR); bot=path(P,iBR,iBL)[::-1]; left=path(P,iBL,iTL)
    d=dict(label=k,contour=np.round(P,2).tolist(),axis_dir_deg=round(float(np.rad2deg(np.arctan2(ax[1],ax[0]))),2),centroid=[round(float(v),2) for v in c],area_px=round(float(abs(signed_area(P))),1))
    d['corners']=dict(tip_left=np.round(P[iTL],2).tolist(),tip_right=np.round(P[iTR],2).tolist(),root_right=np.round(P[iBR],2).tolist(),root_left=np.round(P[iBL],2).tolist())
    d['edge_tipward']=dict(polyline=np.round(top,2).tolist(),length_px=round(plen(top),2),chord_px=round(float(np.hypot(*(top[-1]-top[0]))),2),
                           kind='moulded tip outline' if k==1 else f'sawn (centre of dark band {bk[k][0]})')
    d['edge_rootward']=dict(polyline=np.round(bot,2).tolist(),length_px=round(plen(bot),2),chord_px=round(float(np.hypot(*(bot[-1]-bot[0]))),2),
                            kind='rough sawn root cut (blade removed from hub)' if k==7 else f'sawn (centre of dark band {bk[k][1]})')
    d['end_left']=dict(polyline=np.round(left,2).tolist(),mid=np.round(left[len(left)//2],2).tolist(),length_px=round(plen(left),2))
    d['end_right']=dict(polyline=np.round(right,2).tolist(),mid=np.round(right[len(right)//2],2).tolist(),length_px=round(plen(right),2))
    st,wm,ws=stations(top,bot)
    d['width_stations']=st; d['width_centre_to_centre_px']=dict(mean=round(wm,2),std=round(ws,2),note='perpendicular distance tipward->rootward edge over the central 80%')
    # alternative width definitions from the band boundaries
    a,b=bk[k]
    if a and b:
        ua=upp[a]; la=low[a]; ub=upp[b]; lb=low[b]; 
        def md(A,B):
            Ad=resample_open(A,0.5); dd=ndist(Ad,B); n=len(dd); core=dd[int(0.15*n):int(0.85*n)]; return round(float(core.mean()),2),round(float(core.std()),2)
        d['width_white_px']=dict(zip(('mean','std'),md(ub,la))); d['width_white_px']['note']='lower boundary of dark band above -> upper boundary of dark band below (clean un-inked plastic)'
        d['pitch_upper_to_upper_px']=dict(zip(('mean','std'),md(ub,ua))); d['pitch_upper_to_upper_px']['note']='sharp upper boundary of band above -> sharp upper boundary of band below'
        d['pitch_lower_to_lower_px']=dict(zip(('mean','std'),md(lb,la)))
    S[k]=d
    print(k,'area',d['area_px'],'axis',d['axis_dir_deg'],'tip edge len',d['edge_tipward']['length_px'],'root edge len',d['edge_rootward']['length_px'],'chords',d['edge_tipward']['chord_px'],d['edge_rootward']['chord_px'],
          'W cc',d['width_centre_to_centre_px'], 'white',d.get('width_white_px',{}).get('mean'),'pitch uu',d.get('pitch_upper_to_upper_px',{}).get('mean'),'ll',d.get('pitch_lower_to_lower_px',{}).get('mean'))
    print('    stations',[s['width_px'] for s in st])
G={}
for b in sorted(cen):
    w=low[b][:,1]-upp[b][:,1]; n=len(w); core=w[int(0.1*n):int(0.9*n)]
    sl=np.polyfit(cen[b][:,0],cen[b][:,1],1)[0]
    G[b]=dict(dark_band_width_px=dict(mean=round(float(core.mean()),2),min=round(float(core.min()),2),max=round(float(core.max()),2)),
              slope_deg=round(float(np.rad2deg(np.arctan(sl))),2),centre_polyline=np.round(cen[b],2).tolist(),upper_boundary=np.round(upp[b],2).tolist(),lower_boundary=np.round(low[b],2).tolist(),
              u_range=[float(cen[b][0,0]),float(cen[b][-1,0])],length_px=round(plen(cen[b]),2))
    print('band',b,G[b]['dark_band_width_px'],'slope',G[b]['slope_deg'],'len',G[b]['length_px'])
json.dump(dict(strips=S,bands=G),open('strips_raw.json','w'))
# overlay
box=(215,925,480,1220); s=5; u0,v0,u1,v1=box
c=im[v0:v1,u0:u1].astype(np.float32); c=np.clip((c-20)/(250-20),0,1)*255
c=cv2.resize(c.astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
cols=[(0,0,255),(0,180,0),(255,0,0),(0,160,255),(255,0,255),(180,180,0),(0,255,255)]
tr=lambda P:((np.asarray(P,float)-[u0,v0]+0.5)*s).astype(np.int32)
for k in range(1,8):
    cv2.polylines(c,[tr(conts[k]).reshape(-1,1,2)],True,cols[k-1],1,cv2.LINE_AA)
    for nm,p in S[k]['corners'].items(): cv2.circle(c,tuple(int(x) for x in tr(p)),5,cols[k-1],1,cv2.LINE_AA)
    q=tr(S[k]['centroid']); cv2.putText(c,f'#{k}',(int(q[0])+90,int(q[1])+10),cv2.FONT_HERSHEY_SIMPLEX,0.8,cols[k-1],2)
    for stn in S[k]['width_stations']:
        q=tr(stn['p_tipward']); cv2.circle(c,(int(q[0]),int(q[1])),2,(0,0,0),-1); cv2.putText(c,f"{stn['width_px']:.1f}",(int(q[0])-14,int(q[1])+22),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,0),1)
cv2.imwrite('overlay_strips_5x.png',c)
