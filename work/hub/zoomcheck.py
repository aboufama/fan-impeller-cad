import numpy as np, cv2, sys, pickle
import overlay as ov
from fitlib import *
cv2.setNumThreads(1)
sol = pickle.load(open(sys.argv[1], 'rb')); tag = sys.argv[2]
REG = {'01': [('rimL', 375, 690, 465, 750), ('rimR', 520, 690, 610, 750), ('limbL', 330, 570, 390, 660), ('limbR', 585, 560, 645, 650), ('far', 380, 465, 600, 525), ('boss', 425, 540, 535, 640), ('nearstep', 400, 630, 580, 690)],
       '02': [('rimB', 340, 465, 460, 520), ('sideL', 265, 400, 335, 480), ('sideR', 480, 350, 545, 460), ('far', 270, 235, 480, 300), ('boss', 340, 305, 450, 410), ('nearstep', 320, 395, 480, 445)],
       '05': [('rimB', 460, 590, 570, 650), ('sideR', 600, 430, 670, 590), ('far', 350, 320, 600, 400), ('boss', 440, 410, 560, 530), ('nearstep', 430, 520, 600, 580), ('left', 345, 400, 420, 560)]}
S = 8
for p in sol['cams']:
    for name, u0, v0, u1, v1 in REG[p]:
        ov.CROP[p] = (u0, v0, u1, v1)
        c = ov.overlay(p, sol['cams'][p], sol['g'], None, S=S, names=False)
        cv2.imwrite(f'zc_{tag}_{p}_{name}.png', c)
