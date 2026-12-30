"""Named camera per assembly, and each component's box (assembly axes, collapsed, mm)."""
from prev import *
out=json.load(open('exbox.json')) if os.path.exists('exbox.json') else {}
for s in [spec.S1,*spec.SHEETS]:
    if sys.argv[1:] and str(s['no']) not in sys.argv[1:]: continue
    t=time.time(); f=rf'{S}\drawing\{s["name"]}.SLDASM'; sw.OpenDoc6(f,2,1,'',I(),I()); d=sw.ActivateDoc3(os.path.basename(f),False,2,I()) or sw.ActiveDoc
    d._FlagAsMethod('ShowExploded2','NameView','DeleteNamedView'); d.ShowExploded2(False,'Exploded View1'); b={}
    for c in d.GetComponents(True):
        c._FlagAsMethod('GetBox'); q=c.GetBox(False,False); n=c.Name2.rsplit('-',1)[0]; b[n]=[round(v*1000,2) for v in q]
    out[str(s['no'])]=b; d.DeleteNamedView('Sheet view'); orient(d,s['view']); d.NameView('Sheet view'); print(s['no'],len(b),d.Save3(1,I(),I()),round(time.time()-t),'s',flush=True); sw.CloseDoc(d.GetTitle); json.dump(out,open('exbox.json','w'))
