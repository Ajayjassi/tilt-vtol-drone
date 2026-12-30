"""Import each part STEP into its own SolidWorks part. Resumable. Usage: imp.py [max_parts]"""
import win32com.client as w, pythoncom, time, json, os, sys, ctypes
R=os.getcwd()
class MS(ctypes.Structure): _fields_=[('l',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in('tp','ap','tc','ac','tv','av','x')]
def free():
    s=MS(); s.l=ctypes.sizeof(s); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); return s.ac>>20
V=lambda t,v:w.VARIANT(t,v); I=pythoncom.VT_BYREF|pythoncom.VT_I4; N=V(pythoncom.VT_DISPATCH,None)
g=lambda o,k:(lambda a:a() if callable(a) else a)(getattr(o,k))
sw=w.GetActiveObject('SldWorks.Application'); mass=json.load(open('masses.json'))
lim=int(sys.argv[1]) if len(sys.argv)>1 else 9999
log=json.load(open('import_log.json')) if os.path.exists('import_log.json') else {}
todo=[n for n in sorted(mass,key=lambda n:os.path.getsize(f'parts/{n}.step')) if n not in log][:lim]
old=sw.GetUserPreferenceToggle(691)
if not os.path.exists('sw_settings_before.json'): json.dump({'691':bool(old)},open('sw_settings_before.json','w'))
sw.SetUserPreferenceToggle(691,False); sw.DocumentVisible(False,1); t0=time.time()
try:
    for k,n in enumerate(todo):
        if free()<900: print('STOP low memory',free(),flush=True); break
        t=time.time(); e=V(I,0)
        d=sw.LoadFile4(rf'{R}\parts\{n}.step','r',N,e)
        if d is None: print('FAIL',n,e.value,flush=True); continue
        title=g(d,'GetTitle'); typ=g(d,'GetType')
        if typ!=1: print('NOT A PART',n,typ,flush=True); sw.CloseDoc(title); break
        b=d.GetBodies2(0,False) or (); vol=0
        x=d.Extension
        mp=x.CreateMassProperty
        vol=mp.Volume
        if mass[n] and mass[n][0] and vol>0: d.SetUserPreferenceDoubleValue(7,mass[n][0]/1000/vol)
        if mass[n]: x.CustomPropertyManager('').Add3('Material spec',30,str(mass[n][1]),2)
        a,c=V(I,0),V(I,0)
        ok=x.SaveAs(rf'{R}\sw\parts\{n}.SLDPRT',0,1,N,a,c)
        m2=x.CreateMassProperty
        log[n]={'bodies':len(b),'vol_mm3':vol*1e9,'g':m2.Mass*1000,'ok':bool(ok),'err':a.value,'s':round(time.time()-t,1)}
        sw.CloseDoc(g(d,'GetTitle')); d=None
        if k%10==0 or k<6: print(k,n,log[n],'free',free(),flush=True)
        if k%10==0: json.dump(log,open('import_log.json','w'))
finally:
    sw.DocumentVisible(True,1); sw.SetUserPreferenceToggle(691,old); json.dump(log,open('import_log.json','w'))
print('done',len(log),'of',len(mass),round(time.time()-t0),'s')
