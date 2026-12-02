import numpy as np, cv2, json
from hub2 import *
from strip import strip
np.set_printoptions(linewidth=250,precision=2,suppress=True)
pts=dict(np.load('tmp_pts1.npz'))
e_ref=np.load('tmp_recess_top.npy')     # reference ellipse through the near-side dark line
# --- recess: near-side thin dark line (valley), t in [35,150] where it is a clean isolated line
Pn,cn,on,vn,_=trace(G,e_ref,np.arange(32,150.1,0.5),win=(-3,3),mode='valley',min_con=1.0)
pts['recess_line_near']=Pn[vn]
# --- recess: sharp inner edge of the dark band (bright floor inside -> dark band outside), t in [178,378]
t=np.arange(178,378.1,0.5)
# predicted offset model from the first pass (-2.7-7.5cos(t-268)) used as window centre
pred=-2.7-7.5*np.cos(np.deg2rad(t-268)); 
P_in=[];P_out=[]
for ti,pi in zip(t,pred):
    P,c,o,v,_=trace(G,e_ref,[ti],win=(pi-3,pi+3),polarity=-1,mode='step',min_con=0.8)
    if v[0]: P_in.append(P[0])
    # soft outer edge of the band (dark band inside -> bright top face outside)
    P,c,o,v,_=trace(G,e_ref,[ti],win=(pi+2.5,pi+14),polarity=+1,mode='step',min_con=0.6)
    if v[0]: P_out.append(P[0])
pts['recess_band_inner']=np.array(P_in); pts['recess_band_outer_soft']=np.array(P_out)
for k in ('recess_line_near','recess_band_inner','recess_band_outer_soft'):
    e,d,t_=fit_geom(pts[k]); print(k,len(pts[k]),'free fit',to_json(e),'rms',np.sqrt(np.mean(d**2)).round(2))
# --- boss base: outer edge of the shaded flank band; window from model 8.9+5.6cos(t-100) relative to boss top ellipse
e_bt=np.load('tmp_boss_top.npy')
t=np.arange(0,360,0.5); pred=8.9+5.6*np.cos(np.deg2rad(t-100))
Pb=[];tb=[]
for ti,pi in zip(t,pred):
    P,c,o,v,_=trace(G,e_bt,[ti],win=(pi-3.5,pi+3.5),polarity=+1,mode='step',min_con=0.7)
    if v[0]: Pb.append(P[0]); tb.append(ti)
Pb=np.array(Pb); tb=np.array(tb)
pts['boss_band_outer_all']=Pb
near=(tb>=10)&(tb<=190)
pts['boss_band_outer_near']=Pb[near]
e,d,t_=fit_geom(Pb); print('boss band outer all',len(Pb),to_json(e),'rms',np.sqrt(np.mean(d**2)).round(2))
e,d,t_=fit_geom(Pb[near]); print('boss band outer near',near.sum(),to_json(e),'rms',np.sqrt(np.mean(d**2)).round(2))
np.savez('tmp_pts2.npz',**pts)
strip(G,e_ref,half=16,rs=6,out='s_recess2',pts=[pts['recess_band_inner'],pts['recess_band_outer_soft'],pts['recess_line_near']],clahe=False,lo=76,hi=95)
strip(G,e_bt,half=20,rs=6,out='s_boss2',pts=[pts['boss_band_outer_all'],pts['boss_top_edge']],clahe=False,lo=74,hi=95)
show('h_recess2.png',[pts['recess_band_inner'],pts['recess_band_outer_soft'],pts['recess_line_near'],pts['boss_band_outer_all'],pts['boss_top_edge']],[],box=(385,350,610,575),s=5)
