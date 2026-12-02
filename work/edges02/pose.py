"""Helper: nominal pose (f = 1.0 H) from scene02/scale.json; map image points <-> hub wall cylinder (azimuth, z). Interpretation aid only."""
import json, numpy as np
SCENE='/home/user/fan-cad/work/scene02'
def load_pose(key='1.0'):
    s=json.load(open(SCENE+'/scale.json'))
    p=s['per_focal_length'][key]
    R=np.array(p['pose']['R_columns_ex_ey_ez']).T   # columns given as list of 3 column vectors
    t=np.array(p['pose']['t_mm']); f=p['f_px']
    d=p['dims']
    zr=-d['hub_wall_height_top_face_to_bottom_rim_mm_outline_model'] if 'hub_wall_height_top_face_to_bottom_rim_mm_outline_model' in d else d['hub_wall_bottom_rim_z_mm_r_fixed_to_far']
    return dict(R=R,t=t,f=f,cx=(800-1)/2,cy=(1124-1)/2,r_wall=d['hub_outer_diameter_mm']/2,z_rim=zr,z_rim2=d['hub_wall_bottom_rim_z_mm_r_fixed_to_far'],dims=d)
def project(P,X):
    X=np.atleast_2d(X); Xc=X@P['R'].T+P['t']
    return np.stack([P['f']*Xc[:,0]/Xc[:,2]+P['cx'],P['f']*Xc[:,1]/Xc[:,2]+P['cy']],1)
def ray_cyl(P,uv,r=None,near=True):
    """intersect pixel rays with cylinder of radius r about fan Z. returns (azimuth_deg, z_mm, X) ; nan if miss"""
    r=P['r_wall'] if r is None else r
    uv=np.atleast_2d(uv)
    dc=np.stack([(uv[:,0]-P['cx'])/P['f'],(uv[:,1]-P['cy'])/P['f'],np.ones(len(uv))],1)
    C=-P['R'].T@P['t']            # camera centre in fan frame
    D=dc@P['R']                   # ray dirs in fan frame (R^T d)
    a=D[:,0]**2+D[:,1]**2; b=2*(C[0]*D[:,0]+C[1]*D[:,1]); c=C[0]**2+C[1]**2-r*r
    disc=b*b-4*a*c
    out=np.full((len(uv),3),np.nan); az=np.full(len(uv),np.nan); z=np.full(len(uv),np.nan)
    ok=disc>=0
    s=np.where(ok,(-b-np.sqrt(np.maximum(disc,0)))/(2*a) if near else (-b+np.sqrt(np.maximum(disc,0)))/(2*a),np.nan)
    X=C[None,:]+s[:,None]*D
    az=np.degrees(np.arctan2(X[:,1],X[:,0])); z=X[:,2]
    return az,z,X,disc
if __name__=='__main__':
    P=load_pose()
    print(P['R'],P['t'],P['f'],P['r_wall'],P['z_rim'],P['z_rim2'])
    print('origin ->',project(P,[[0,0,0]]))
    for name,pts in {'b4 root':[[309,469],[320,478],[335,485],[350,489],[368,488.5]],
                     'b4 witness':[[371,488.3],[382.5,488.3],[395,503.5]],
                     'b3 sliver hub side':[[493,448],[480,463],[470,474],[458,484],[445,491.5],[432,499],[423,504.5]],
                     'b3 end':[[496.3,451]],
                     'thin dark line':[[503.6,436.4],[504.3,448.6]],
                     'b2 band inner':[[520,376],[521,390],[519,400],[515,415],[510,430],[505,445]],
                     'rim pts':[[380,502],[400,505],[419,504]]}.items():
        az,z,X,disc=ray_cyl(P,pts)
        print(name,[ (round(a,1),round(zz,1)) for a,zz in zip(az,z)])
