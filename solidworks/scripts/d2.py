from sheet import *
ns=[int(a) for a in sys.argv[1:]]; t=sw.GetUserPreferenceStringValue(10)
for n in ns:
    t0=time.time(); sp=[s for s in ALL if s['no']==n][0]; f=rf'{S}\drawing\{sp["name"]}.SLDASM'; sw.OpenDoc6(f,2,1,'',I(),I())
    d=sw.NewDocument(t,12,W*mm,H*mm); d._FlagAsMethod('CreateDrawViewFromModelView3','CreateText2','ActivateSheet'); layers(d); g=d.GetCurrentSheet; g._FlagAsMethod('SetName'); g.SetName(f"{n} {sp['title'].capitalize()}")
    rep=make(d,sp); print(n,rep,'text ends at y',round(sp['ylow']),round(time.time()-t0),'s',flush=True)
    p=rf'{R}\look\s{n}.pdf'; a,b=I(),I(); print(d.Extension.SaveAs(p,0,1,N,a,b),a.value); save(d,rf'{R}\look\s{n}.SLDDRW'); sw.CloseDoc(d.GetTitle); sw.CloseDoc(sp['name']+'.SLDASM')
    import pymupdf; pymupdf.open(p)[0].get_pixmap(dpi=140).save(rf'{R}\look\s{n}.png')
