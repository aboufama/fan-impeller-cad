import numpy as np, cv2, json
from hub2 import *
from strip import strip
np.set_printoptions(linewidth=250,precision=2,suppress=True)
C=np.load('cont_fan_final.npy')
pts={}
# --- silhouette (far) from fan contour gaps between blades
pts['sil_gap01']=C[229:298]; pts['sil_gap45']=C[2027:2090]; pts['sil_gap50']=C[2664:2717]
e_sil,d,t=fit_geom(np.vstack([pts['sil_gap01'],pts['sil_gap45'],pts['sil_gap50']]))
# hub outline seen against the blades 5, 0, 1 (brightness step of either sign): trace |grad| max within +-2.5 px of e_sil
def trace_abs(e,tdeg,win=(-2.5,2.5),min_con=0.6):
    Pa,ca,oa,va,_=trace(G,e,tdeg,win=win,polarity=+1,mode='step',min_con=min_con)
    Pb,cb,ob,vb,_=trace(G,e,tdeg,win=win,polarity=-1,mode='step',min_con=min_con)
    use_a=ca>=cb
    P=np.where(use_a[:,None],Pa,Pb); v=np.where(use_a,va,vb); c=np.where(use_a,ca,cb)
    return P,c,v
tb=np.r_[np.arange(189,229.5,0.5),np.arange(251,303,0.5),np.arange(331,345,0.5)]
P,c,v=trace_abs(e_sil,tb)
d,t=ell_dist(e_sil,P); v&=np.abs(d)<2.0
pts['sil_vs_blades']=P[v]
print('sil_vs_blades n',v.sum(),'of',len(tb),'mean d',d[v].mean().round(2),'rms',np.sqrt((d[v]**2).mean()).round(2))
# --- bottom rim (near side) from the fan contour
pts['rim_right_upper']=C[1059:1102]; pts['rim_right_lower']=C[1113:1186]; pts['rim_bottom']=C[1352:1409]
# --- boss top edge
e_bt,Pi,P,info=fit_feature([496.5,461.5,44.5,41.5,0.0],[(0,359.5,'step',-1,(-4,4),0.5)],final_win=(-2.5,2.5),dt=0.5)
pts['boss_top_edge']=Pi; 
# --- bore
e_b0=np.array([497,461,11.5,10.5,0.0])
e_bore,Pi,P,info=fit_feature(e_b0,[(0,359,'step',+1,(-5,5),2.0)],final_win=(-3,3),dt=2.0,thr=0.8)
pts['bore']=Pi
np.save('tmp_bore.npy',e_bore); np.save('tmp_sil.npy',e_sil); np.save('tmp_boss_top.npy',e_bt)
np.savez('tmp_pts1.npz',**pts)
show('h_bore.png',[P,Pi],[e_bore],box=(476,440,518,482),s=24,lo=20,hi=250)
strip(G,e_sil,half=12,rs=6,out='s_sil',pts=[pts['sil_vs_blades'],np.vstack([pts['sil_gap01'],pts['sil_gap45'],pts['sil_gap50']])])
