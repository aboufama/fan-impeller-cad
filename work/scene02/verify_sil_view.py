import json, numpy as np, pickle, cv2
from verify_lib import *
from verify_ell import *
from verify_pose import *
from verify_sil import *
P=pickle.load(open(D+'verify_pose_out.pkl','rb')); results=P['results']
S=pickle.load(open(D+'verify_sil_out.pkl','rb')); allo=S['allo']; arcs=S['arcs']
im=photo()
def outline(fr,draft,h=None):
    r=results[fr]; o=allo[(fr,draft)]
    rs,zs=profile(o['Ro'],o['rho'],o['h'] if h is None else h,o['draft'])
    ang=np.deg2rad(np.arange(0,360,0.25))
    rad=envelope_radius(r['f'],r['R'],r['t'],rs,zs,o['cimg'],ang)
    return o['cimg'][None,:]+rad[:,None]*np.stack([np.cos(ang),np.sin(ang)],1)
c=np.array(json.load(open(D+'contour_fan.json'))['points'])
def view(name,x0,y0,x1,y1,S_):
    raw,(x0,y0)=crop_up(im,x0,y0,x1,y1,S_)
    ov=raw.copy()
    poly(ov,c,x0,y0,S_,(0,0,255),True,1)
    poly(ov,outline(1.0,False),x0,y0,S_,(0,220,0),True,1)
    poly(ov,outline(1.0,False,h=29.7526/27.7954),x0,y0,S_,(255,0,255),True,1)
    poly(ov,outline(0.7,True),x0,y0,S_,(255,200,0),True,1)
    cv2.imwrite(D+f'verify_tiles/{name}.png',ov)
view('sil_bottom',290,400,540,530,5)
view('sil_right',470,300,545,460,7)
view('sil_far',260,235,480,345,5)
