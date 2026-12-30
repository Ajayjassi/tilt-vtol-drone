import sys,glob,os,numpy as np
import cadquery as cq
fs=sorted(glob.glob('parts/*.step'))[int(sys.argv[1])::3]
for f in fs:
    o='tess/'+os.path.basename(f)[:-5]+'.npy'
    if os.path.exists(o): continue
    v,t=cq.importers.importStep(f).val().tessellate(.25,.35); V=np.array([p.toTuple() for p in v],np.float32); np.save(o,V[np.array(t)])
