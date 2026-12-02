from tiles_cand import *
k=0
for r in range(3):
    for q in range(4):
        u0=128+172*q; v0=143+216*r
        tile(u0,v0,u0+172,v0+216,4,'cand_tile_%02d.png'%k,'ESVR'); k+=1
