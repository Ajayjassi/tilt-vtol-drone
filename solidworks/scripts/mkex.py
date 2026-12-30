from ex import *; import spec,sys
COL={'F':(.80,.82,.85),'M':(.25,.52,.85),'D':(.95,.58,.15),'S':(.42,.45,.50)}
only=[int(a) for a in sys.argv[1:]] or range(1,9)
if 1 in only:
    for k,v in spec.modules().items():
        p=rf'{S}\drawing\EX1 {k}.SLDASM'
        if os.path.exists(p): continue
        d=new(); r=add(d,[rf'{S}\parts\{n}.SLDPRT' for n in v],IDT); d.ClearSelection2(True)
        for c in r: c.Select4(True,N,False)
        d.FixComponent(); d.ClearSelection2(True); save(d,p); sw.CloseDoc(d.GetTitle); print(k,len(v),flush=True)
for s in [spec.S1,*spec.SHEETS]:
    if s['no'] not in only: continue
    t=time.time(); it=[(p,spec.offset(r,p)) for r in s['rows'] for p in r[3]]; d,r=build(s['name'],it)
    role=[r_[1] for r_ in s['rows'] for _ in r_[3]]
    for c,k in zip(r,role):
        q=COL[k]; c._FlagAsMethod('SetMaterialPropertyValues2'); c.SetMaterialPropertyValues2(A(pythoncom.VT_R8,[*q,.55,.75,.25,.3,0.,0.]),2,None)
    keys=json.load(open('keys.json')); x=d.Extension; x._FlagAsMethod('CreateRenderMaterial','AddDisplayStateSpecificRenderMaterial')
    for c,k,(p,_) in zip(r,role,it):
        if keys.get(p) in('carbon','tip','prop'):
            rm=x.CreateRenderMaterial(rf'{S}\materials\role {k}.p2m'); rm._FlagAsMethod('AddEntity'); rm.AddEntity(c._oleobj_); x.AddDisplayStateSpecificRenderMaterial(rm,2,None,I(),I())
    check(d,r,it); d.ShowExploded2(False,d.GetExplodedViewNames[0]); e1,e2=I(),I(); save_=d.Save3(1,e1,e2); (time.sleep(2),d.Save3(1,e1,e2)) if not save_ else 0; print('saved',save_,e1.value,round(time.time()-t),'s',flush=True); sw.CloseDoc(d.GetTitle)
