import sys, time, json; sys.path.insert(0,'/home/user/fan-cad/harness')
import numpy as np, fanview as fv, score
parts=fv.load_model('/home/user/fan-cad/harness/baseline')
cams=json.load(open('baseline/score/cams.json'))['views']
cams.update(json.load(open('baseline/score_video_tmp/cams.json'))['views'])
for sid in ['01','v0037']:
    sc=score.get_scene(sid)
    t=time.time(); r=fv.fit_camera(sc,parts,init=fv.Camera.from_dict(cams[sid]['camera']),missing=cams[sid]['missing_model'],polish=True); 
    print(sid,'refit+polish',round(time.time()-t,2),'s', r['polish'], 'iou',r['metrics']['iou'], 'mean',r['metrics']['boundary_px']['mean'])
# fixed-camera timing
views=['01','02','05']+fv.list_views('core')
score.score_model(parts,cams=cams,refit=False,views=views)
t=time.time(); res=score.score_model(parts,cams=cams,refit=False,views=views); dt=time.time()-t
print('fixed cams: total',round(dt,2),'s for',len(views),'views')
for sid in ['01','v0037']:
    sc=score.get_scene(sid); t=time.time()
    for i in range(5): fv.evaluate_view(sc,parts,fv.Camera.from_dict(cams[sid]['camera']),cams[sid]['missing_model'])
    print(sid,'evaluate_view',round((time.time()-t)/5,3),'s')
    t=time.time(); r=score.view_residuals(parts,sid,cams[sid],units='mm'); print(sid,'view_residuals',round(time.time()-t,3),'s', {k:(v.shape if hasattr(v,'shape') else v) for k,v in r.items()})
t=time.time(); res=score.score_model(parts,cams=cams,refit=True,fast=True,views=views); print('refit fast: total',round(time.time()-t,2),'s')
