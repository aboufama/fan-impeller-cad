import sys, numpy as np, cv2
sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p12_p13_lib import *
np.set_printoptions(linewidth=250, precision=0, suppress=True)
for ph in ['12','13']:
    d = np.load(OUT+f'p{ph}_straight1.npz')
    S, off, s = d['S'], d['off'], d['s']
    W = whiteness(S); L = lab(S)
    print('=====',ph, S.shape)
    for sv in [15,40,70,100,130,150,170,190,210,230,245,260]:
        i = int(sv/0.25)
        sl = slice(i-8,i+9)
        w = W[sl].mean(0); l = L[sl,:,0].mean(0)*100/255; b = L[sl,:,2].mean(0)-128
        idx = np.arange(0,len(off),4)   # every 1 px
        m = (off[idx]>=-26)&(off[idx]<=26)
        print('s=',sv)
        print(' off', off[idx][m])
        print(' W  ', w[idx][m])
        print(' L  ', l[idx][m])
        print(' b  ', b[idx][m])
