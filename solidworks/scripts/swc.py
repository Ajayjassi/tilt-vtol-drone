import win32com.client as w, pythoncom, json, os, time
R=os.getcwd(); S=R+r'\sw'
V=lambda t,v:w.VARIANT(t,v); I=lambda:V(pythoncom.VT_BYREF|pythoncom.VT_I4,0); N=V(pythoncom.VT_DISPATCH,None)
A=lambda t,v:V(pythoncom.VT_ARRAY|t,v)
sw=w.GetActiveObject('SldWorks.Application'); tree=json.load(open('tree.json'))
IDT=[1,0,0,0,1,0,0,0,1,0,0,0,1,0,0,0]; LVL=[0,0,-1,-1,0,0,0,1,0,0,0,0,1,0,0,0]
def add(d,paths,xf):
    d._FlagAsMethod('AddComponents3','FixComponent','GetComponents')
    r=d.AddComponents3(A(pythoncom.VT_BSTR,paths),A(pythoncom.VT_R8,[float(x) for _ in paths for x in xf]),A(pythoncom.VT_BSTR,['']*len(paths)))
    assert r and len(r)==len(paths),(r and len(r)); return r
def new(): 
    d=sw.NewDocument(sw.GetUserPreferenceStringValue(9),0,0,0); assert d; return d
def save(d,p):
    a,b=I(),I(); ok=d.Extension.SaveAs(p,0,1,N,a,b); assert ok,(p,a.value); return b.value
