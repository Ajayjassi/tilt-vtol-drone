from top import *
d=sw.ActivateDoc3('Dolphin VTOL.SLDASM',False,2,I()) or sw.ActiveDoc; assert 'Dolphin VTOL' in d.GetTitle,d.GetTitle
C={c.Name2.rsplit('-',1)[0]:c for c in d.GetComponents(True)}
def err(): return max(abs(a-b) for c in C.values() for a,b in zip(c.Transform2.ArrayData[:12],LVL[:12]))
def mate(kind,name,a,b,ang=None,lo=None,hi=None,align=2,flip=False):
    if d.FeatureByName(name): return True
    d.ClearSelection2(True)
    sel=lambda o,ap:(o.Select2(ap,1) if hasattr(o,'GetTypeName2') else o.Select2(ap,1))
    assert sel(a,False) and sel(b,True),name
    e=I(); z=rad(ang) if ang is not None else 0
    m=d.AddMate5(kind,align,flip,0,0,0,1,1,z,rad(hi) if hi is not None else z,rad(lo) if lo is not None else z,False,False,0,e)
    if e.value not in(0,1) or m is None: print('MATE FAIL',name,e.value); return False
    d.FeatureByPositionReverse(0)
    q=d.Extension.GetLastFeatureAdded; q.Name=name
    return True
if __name__=='__main__':
    t=time.time(); n=0; bad=[]
    for m,b,p,r,q,rq,x,o,a in joints():
        tag=f"{m} on {b}"
        ok=mate(1,'Axis '+tag,cyl(C[m],p,r,x,o,a),cyl(C[b],q,rq,x,o,a))
        pl='Top Plane' if a=='Y' else 'Front Plane'
        if not(m.startswith('rod') and b.startswith('surf')):
            ok&=mate(0,'Side '+tag,C[m].FeatureByName(pl),C[b if a=='Z' else 'fixed'].FeatureByName(pl),align=0)
        n+=1
        if not ok: bad.append(tag)
        print(n,tag,ok,'%.1e'%err(),flush=True)
        if time.time()-t>400: print('time slice over, run again'); break
    d.ClearSelection2(True); print('bad',bad,'save',d.Save3(1,I(),I()),round(time.time()-t),'s')
