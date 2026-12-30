from swc import *; import spec,sys,math,numpy as np,textwrap
BX=json.load(open('exbox.json')); OUT=S+r'\drawing\Dolphin VTOL exploded views.SLDDRW'; mm=.001
ALL=[spec.S1,*spec.SHEETS]
W,H=420,297
def cam(ex):
    z=np.array(ex,float); z/=np.linalg.norm(z); x=np.cross([0,1,0],z); x/=np.linalg.norm(x); return x,np.cross(z,x),z
asm=lambda p:np.array([-p[1],p[2],-p[0]],float)          # drone axes -> assembly axes
class Sheet:
    def __init__(s,sp):
        s.sp=sp; s.x,s.y,s.z=cam(sp['view']); s.b=BX[str(sp['no'])]; s.off={p:asm(spec.offset(r,p)) for r in sp['rows'] for p in r[3]}
    def raw(s,p): return np.array([s.x@p,s.y@p])
    def corners(s,n,ex=True):
        q=s.b[n]; o=s.off[n] if ex else 0; return [np.array([q[i],q[j+1],q[k+2]])+o for i in(0,3) for j in(0,3) for k in(0,3)]
    def ext(s,ex):
        P=np.array([s.raw(c) for n in s.b for c in s.corners(n,ex)]); return P.min(0),P.max(0)
    def fit(s,ex,box):
        lo,hi=s.ext(ex); k=min((box[2]-box[0])/(hi[0]-lo[0]),(box[3]-box[1])/(hi[1]-lo[1])); c=(lo+hi)/2; m=np.array([(box[0]+box[2])/2,(box[1]+box[3])/2]); return k,m-k*c
    def pt(s,p,kt): return kt[0]*s.raw(p)+kt[1]
def text(d,t,x,y,h,layer=None,bold=False,just=1):
    n=d.CreateText2(t,x*mm,y*mm,0,h*mm,0); a=n.GetAnnotation; f=a.GetTextFormat(0) if callable(getattr(a,'GetTextFormat',None)) else None
    if f is not None: f.TypeFaceName='Arial'; f.CharHeight=h*mm; f.Bold=bold; a._FlagAsMethod('SetTextFormat'); a.SetTextFormat(0,False,f._oleobj_)
    if just!=1: n._FlagAsMethod('SetTextJustification'); n.SetTextJustification(just)
    if layer: a.Layer=layer
    a._FlagAsMethod('SetPosition2'); a.SetPosition2(x*mm,y*mm,0); return n
class Pen:
    def __init__(s,d): s.sk=d.SketchManager; s.d=d; s.sk._FlagAsMethod('CreateLine','CreateCircleByRadius')
    def on(s,layer): s.d.SetCurrentLayer(layer); s.sk.AddToDB=True; s.sk.DisplayWhenAdded=False
    def off(s): s.sk.AddToDB=False; s.sk.DisplayWhenAdded=True; s.d.SetCurrentLayer('')
    def line(s,a,b): return s.sk.CreateLine(a[0]*mm,a[1]*mm,0,b[0]*mm,b[1]*mm,0)
    def poly(s,P):
        for a,b in zip(P,P[1:]): s.line(a,b)
    def rect(s,x0,y0,x1,y1): s.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)])
    def head(s,a,b,L=3.4):   # filled-looking arrow head at b
        v=np.array(b)-np.array(a); v=v/np.linalg.norm(v); n=np.array([-v[1],v[0]]); b=np.array(b)
        for w in np.linspace(-.32,.32,7): s.line(b,b-v*L+n*L*w)
        s.line(b-v*L-n*L*.32,b-v*L+n*L*.32)
def rgb(r,g,b): return r|g<<8|b<<16
def layers(d):
    d._FlagAsMethod('CreateLayer2','SetCurrentLayer')
    for n,c,st,w in (('Frame',rgb(40,46,58),0,1),('Fine',rgb(120,128,140),0,0),('Path',rgb(110,120,135),3,0),('Motion',rgb(200,30,40),0,2),('Text',rgb(20,24,32),0,0),('Balloon',rgb(20,24,32),0,0),('Accent',rgb(30,80,150),0,1)): d.CreateLayer2(n,'',c,st,w,True,True)
