from sheet import *
ns=[int(a) for a in sys.argv[2:] if a!="resume"]; out=rf"{R}\\look\\{sys.argv[1]}" if sys.argv[1]!="final" else rf"{S}\\drawing\\Dolphin VTOL exploded views"
RES="resume" in sys.argv
t=sw.GetUserPreferenceStringValue(10); d=(sw.GetOpenDocumentByName(out.replace("\\\\","\\")+".SLDDRW") or sw.OpenDoc6(out+".SLDDRW",3,1,"",I(),I())) if RES else sw.NewDocument(t,12,W*mm,H*mm); RES and print("have",d.GetSheetNames); d._FlagAsMethod("CreateDrawViewFromModelView3","CreateText2","ActivateSheet","NewSheet4"); RES or layers(d); ti=None
for k,n in enumerate(ns):
    t0=time.time(); sp=[s for s in ALL if s["no"]==n][0]; f=rf"{S}\\drawing\\{sp['name']}.SLDASM"; nm=f"{n} {sp['title'].capitalize()}"
    sw.OpenDoc6(f,2,1,"",I(),I()); sw.ActivateDoc3(d.GetTitle,False,2,I())
    if k==0 and not RES: g=d.GetCurrentSheet; g._FlagAsMethod("SetName"); g.SetName(nm)
    else: print("new sheet",d.NewSheet4(nm,12,13,1,1,False,"",W*mm,H*mm,"",0,0,0,0,0,0)); d.ActivateSheet(nm)
    print(n,make(d,sp),"text ends at y",round(sp["ylow"]),round(time.time()-t0),"s",flush=True)
    print("save",d.Save3(1,I(),I()) if d.GetPathName else save(d,out+".SLDDRW"))
o=sorted(d.GetSheetNames,key=lambda z:int(z.split()[0])); d._FlagAsMethod("ReorderSheets"); print("order",d.ReorderSheets(A(pythoncom.VT_BSTR,o)),d.GetSheetNames); d.ActivateSheet(o[0]); print("save",d.Save3(1,I(),I())); ns=[int(z.split()[0]) for z in d.GetSheetNames]
a,b=I(),I(); x=sw.GetExportFileData(1); x._FlagAsMethod("SetSheets"); x.SetSheets(1,None); x.ViewPdfAfterSaving=False
print("pdf",d.Extension.SaveAs(out+".pdf",0,1,x,a,b),a.value)
import pymupdf
p=pymupdf.open(out+".pdf"); print("pages",len(p)); [p[i].get_pixmap(dpi=140).save(rf"{R}\\look\\p{ns[i]}.png") for i in range(len(p))]
