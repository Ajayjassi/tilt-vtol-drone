from swc import *; import sys
keys=json.load(open('keys.json')); done=json.load(open('painted.json')) if os.path.exists('painted.json') else {}
only=sys.argv[1:]; t0=time.time()
def paint(d,k):
    x=d.Extension; x._FlagAsMethod('CreateRenderMaterial','AddDisplayStateSpecificRenderMaterial')
    for b in d.GetBodies2(0,False) or ():
        for f in b.GetFaces():
            if f.MaterialPropertyValues is not None: f._FlagAsMethod('RemoveMaterialProperty2'); f.RemoveMaterialProperty2(2,None)
        b._FlagAsMethod('RemoveMaterialProperty'); b.RemoveMaterialProperty(2,None)
    q=d.FirstFeature
    while q is not None:
        if q.GetTypeName2 in('Imported','BaseBody','MBimport'): q._FlagAsMethod('RemoveMaterialProperty2'); q.RemoveMaterialProperty2(2,None)
        q=q.GetNextFeature
    rm=x.CreateRenderMaterial(rf'{S}\materials\drone {k}.p2m'); assert rm is not None
    if k in('carbon','tip','prop'):
        rm.FitWidth=False; rm.FitHeight=False; rm.Width=.016; rm.Height=.016
    rm._FlagAsMethod('AddEntity'); assert rm.AddEntity(d._oleobj_)
    a,b=I(),I(); ok=x.AddDisplayStateSpecificRenderMaterial(rm,2,None,a,b); return ok
if __name__=='__main__':
    for n in only or keys:
        if n in done and not only: continue
        d=sw.OpenDoc6(rf'{S}\parts\{n}.SLDPRT',1,1,'',I(),I()); ok=paint(d,keys[n])
        sv=d.Save3(1,I(),I()); done[n]=[keys[n],bool(ok),bool(sv)]
        if only: 
            print(n,done[n],[ (r.FileName,round(r.Width,4),round(r.Height,4),r.MappingType) for r in (d.Extension.GetRenderMaterials2(2,None) or ())])
        else: sw.CloseDoc(d.GetTitle)
        if not ok or not sv: print('PROBLEM',n,done[n],flush=True)
        if len(done)%25==0: json.dump(done,open('painted.json','w')); print(len(done),round(time.time()-t0),flush=True)
    json.dump(done,open('painted.json','w')); print('painted',len(done),round(time.time()-t0),'s')
