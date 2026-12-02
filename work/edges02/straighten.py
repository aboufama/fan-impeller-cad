import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from lib import *
from scipy.ndimage import map_coordinates, gaussian_filter1d
img=load(); L,a,b=Lchan(img)
cj=json.load(open(SCENE+'/contour_fan.json')); P=np.array(cj['points'])
n=len(P)
# smooth tangent
k=4
T=np.roll(P,-k,0)-np.roll(P,k,0); T/=np.hypot(T[:,0],T[:,1])[:,None]
# clockwise on screen (v down): inward normal = rotate tangent +90deg in image coords => (-ty, tx)
N=np.stack([-T[:,1],T[:,0]],1)
# check: test point inward lies in mask
m=load_mask()
t=P+3*N; ins=m[np.clip(np.round(t[:,1]).astype(int),0,m.shape[0]-1),np.clip(np.round(t[:,0]).astype(int),0,m.shape[1]-1)].mean()
print('inward fraction',ins)
d=np.arange(-4,18.01,0.25)
S=np.zeros((len(d),n,3),np.float32)
for j,dd in enumerate(d):
    q=P+dd*N
    for c in range(3):
        S[j,:,c]=map_coordinates(img[...,c].astype(np.float32),[q[:,1],q[:,0]],order=1,mode='nearest')
np.save('straight_rgb.npy',S)
SL=np.zeros((len(d),n),np.float32)
for j,dd in enumerate(d):
    q=P+dd*N
    SL[j]=map_coordinates(L,[q[:,1],q[:,0]],order=1,mode='nearest')
np.save('straight_L.npy',SL); np.save('straight_d.npy',d); np.save('straight_N.npy',N)
# render pieces
blades=json.load(open(SCENE+'/blades.json'))['blades']
piece=490
for i in range(5):
    s=S[:,i*piece:(i+1)*piece]
    im=cv2.resize(s,None,fx=3,fy=3,interpolation=cv2.INTER_LINEAR)   # 0.25px rows *3 => 12 px per px vertical; 3px per contour px
    im=np.clip(im,0,255).astype(np.uint8)
    # enhanced version: contrast stretch on L
    sl=SL[:,i*piece:(i+1)*piece]
    e=np.clip((sl-70)/(100-70)*255,0,255).astype(np.uint8)
    e=cv2.cvtColor(cv2.resize(e,None,fx=3,fy=3,interpolation=cv2.INTER_LINEAR),cv2.COLOR_GRAY2BGR)
    for im_ in (im,e):
        for idx in range(i*piece,(i+1)*piece):
            if idx%50==0:
                x=(idx-i*piece)*3
                cv2.line(im_,(x,0),(x,8),(0,0,255),1)
                cv2.putText(im_,str(idx),(x+2,10),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1)
        for dd in (0,5,10,15):
            y=int((dd+4)/0.25*3)
            cv2.line(im_,(0,y),(6,y),(0,255,0),1)
    cv2.imwrite(f'z_straight_{i}.png',np.vstack([im,e]))
