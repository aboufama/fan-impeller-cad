import sys, cProfile, pstats; sys.path.insert(0,'/home/user/fan-cad/harness')
import fanview as fv, score
parts=fv.load_model('/home/user/fan-cad/harness/baseline')
sc=score.get_scene(sys.argv[1])
pr=cProfile.Profile(); pr.enable()
res=fv.fit_camera(sc,parts,polish=(len(sys.argv)>2))
pr.disable()
print(res['metrics']['iou'], res['seconds'])
pstats.Stats(pr).sort_stats('cumulative').print_stats(28)
