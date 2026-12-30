"""Exploded assemblies for the drawing. Offsets are in drone axes (x aft, y right, z up), mm."""
from swc import *
AX={'x':('Front Plane',-1),'y':('Right Plane',-1),'z':('Top Plane',1)}   # assembly plane whose normal carries that drone axis, and the sign
def path(n): return rf'{S}\{n}.SLDASM' if os.path.exists(rf'{S}\{n}.SLDASM') else (rf'{S}\drawing\{n}.SLDASM' if os.path.exists(rf'{S}\drawing\{n}.SLDASM') else rf'{S}\parts\{n}.SLDPRT')
def build(name,items):
    """items: [(component, (dx,dy,dz))]"""
    p=rf'{S}\drawing\{name}.SLDASM'; o=sw.GetOpenDocumentByName(p)
    if o is not None: sw.CloseDoc(o.GetTitle)
    if os.path.exists(p): os.remove(p)
    d=new(); r=add(d,[path(n) for n,_ in items],LVL); d.ClearSelection2(True)
    for c in r: c.Select4(True,N,False)
    d.FixComponent(); d.ClearSelection2(True); save(d,p)
    d._FlagAsMethod('CreateExplodedView','ShowExploded2'); print(name,len(r),'exploded view',d.CreateExplodedView())
    cfg=d.ConfigurationManager.ActiveConfiguration; cfg._FlagAsMethod('AddExplodeStep','GetNumberOfExplodeSteps')
    cfg._FlagAsMethod('DeleteExplodeStep','GetExplodeStep')
    while cfg.GetNumberOfExplodeSteps(): cfg.DeleteExplodeStep(cfg.GetExplodeStep(0).Name)
    groups={}
    for c,(n,v) in zip(r,items):
        for a,q in zip('xyz',v):
            if q: groups.setdefault((a,q),[]).append(c)
    sm=d.SelectionManager; bad=[]
    for (a,q),cs in groups.items():
        pl,sg=AX[a]; d.ClearSelection2(True); sd=sm.CreateSelectData; sd.Mark=1
        for c in cs: c.Select4(True,sd,False)
        d.FeatureByName(pl).Select2(True,2)
        st=cfg.AddExplodeStep(abs(q)/1000,(q*sg)<0,True,False)
        if st is None: bad.append((a,q))
    d.ClearSelection2(True); print('steps',cfg.GetNumberOfExplodeSteps(),'of',len(groups),'failed',bad[:5]); return d,r
def check(d,r,items):
    d.ShowExploded2(True,d.GetExplodedViewNames[0]); w=0
    for c,(n,v) in zip(r,items):
        t=c.Transform2; a=[x*1000 for x in t.ArrayData[9:12]]; g=(-a[2],-a[0],a[1]); w=max(w,max(abs(x-y) for x,y in zip(g,v)))
    print('largest offset error mm',round(w,2))
