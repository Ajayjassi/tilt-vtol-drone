from swc import *; import sys
want=sys.argv[1:] or [k for k in tree if k!='dolphin_style_vtol']
for g in want:
    p=rf'{S}\{g}.SLDASM'
    if os.path.exists(p): continue
    t=time.time(); d=new(); sw.DocumentVisible(True,2)
    r=add(d,[rf'{S}\parts\{n}.SLDPRT' for n in tree[g]],IDT)
    d.ClearSelection2(True)
    for c in r: c.Select4(True,N,False)
    d.FixComponent(); d.ClearSelection2(True)
    cs=d.GetComponents(True); bad=[c.Name2 for c in cs if not c.IsFixed or any(abs(a-b)>1e-9 for a,b in zip(c.Transform2.ArrayData[:12],IDT[:12]))]
    e=save(d,p); print(g,len(cs),'of',len(tree[g]),'moved or loose:',bad[:4],'warn',e,round(time.time()-t),'s',flush=True)
    sw.CloseDoc(d.GetTitle)
