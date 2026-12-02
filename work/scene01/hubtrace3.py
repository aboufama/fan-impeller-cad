import cv2, numpy as np
from ell import *
from hubtrace import trace, arcs, g, im
from hubtrace2 import collect, overlay, fit_constrained
R={}
R['sil_far_free']=collect((480.7,596.4,133,120,-5),[(arcs((185,355)),4,'grad',1.0)],name='sil_far_free',iters=4)
R['sil_far_dark']=collect((480.7,596.4,133,120,-5),[(arcs((185,355)),4,'grad-',1.0)],name='sil_far_gradminus',iters=4)
np.save('hubtrace3_tmp.npy',R,allow_pickle=True)
overlay(R,'hubtrace3_ov',S=4,box=(330,440,640,780))
