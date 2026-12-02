import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from show import *
import pickle
F=pickle.load(open('F.pkl','rb'))
P={k:v['points'] for k,v in F.items()}
R={'b4':(300,460,402,512,12),'sl1':(396,470,460,528,12),'sl2':(445,430,512,496,12),'rw':(492,355,532,455,10),'wedge':(498,296,545,362,14),
   'hob1':(460,252,525,325,14),'hob5':(258,335,300,420,14),'hob0':(295,238,405,298,14),
   'rf1a':(465,195,545,265,12),'rf1b':(535,175,615,215,12),'rf4a':(330,485,375,545,14),'rf4b':(290,535,345,600,14),'rf4c':(250,585,305,640,14),
   'rf5a':(215,395,290,425,14),'rf5b':(140,400,225,430,14),'rf0a':(275,225,315,300,14),'rf0b':(240,160,290,240,14),'rf0c':(235,120,300,175,14)}
names=sys.argv[1:] or list(R)
for n in names:
    u0,v0,u1,v1,z=R[n]
    check(f'k_{n}.png',P,u0,v0,u1,v1,z,side_by_side=True)
