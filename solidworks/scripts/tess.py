from swc import *; import numpy as np,spec
os.makedirs('tess',exist_ok=True); t0=time.time(); need=[p for s in spec.SHEETS for r in s['rows'] for p in r[3]]+[p for v in spec.modules().values() for p in v]; n=0
for p in dict.fromkeys(need):
    f=f'tess/{p}.npy'
    if os.path.exists(f): continue
    d=sw.OpenDoc6(rf'{S}\parts\{p}.SLDPRT',1,3,'',I(),I()); T=[]
    for b in d.GetBodies2(0,False) or ():
        for q in b.GetFaces():
            q._FlagAsMethod('GetTessTriangles'); a=q.GetTessTriangles(True)
            if a: T.append(np.array(a,np.float32))
    np.save(f,np.concatenate(T).reshape(-1,3,3)*1000); sw.CloseDoc(d.GetTitle); n+=1
    if time.time()-t0>150: print('slice'); break
print(n,'done, have',len(os.listdir('tess')),'of',len(dict.fromkeys(need)),round(time.time()-t0),'s')
