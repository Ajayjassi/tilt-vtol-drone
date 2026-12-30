from swc import *; import spec,sys,numpy as np
from PIL import Image
def orient(d,ex):
    z=np.array(ex,float); z/=np.linalg.norm(z); x=np.cross([0,1,0],z); x/=np.linalg.norm(x); y=np.cross(z,x)
    mu=sw.GetMathUtility; mu._FlagAsMethod('CreateTransform'); mt=mu.CreateTransform(A(pythoncom.VT_R8,[float(v) for v in [x[0],y[0],z[0],x[1],y[1],z[1],x[2],y[2],z[2],0,0,0,1,0,0,0]])); d.ActiveView.Orientation3=mt; d.ViewZoomtofit2()
if __name__=='__main__':
    w=Image.new('RGB',(1800,1000)); ns=[int(a) for a in sys.argv[1:]]
    for i,n in enumerate(ns):
        s=[q for q in [spec.S1,*spec.SHEETS] if q['no']==n][0]; f=rf'{S}\drawing\{s["name"]}.SLDASM'
        d=sw.OpenDoc6(f,2,1,'',I(),I()); d=sw.ActivateDoc3(os.path.basename(f),False,2,I()) or sw.ActiveDoc; d._FlagAsMethod('ShowExploded2')
        print(n,d.GetTitle,d.GetExplodedViewNames,flush=True); d.ShowExploded2(True,'Exploded View1'); d.ActiveView.DisplayMode=5; orient(d,s['view']); d.GraphicsRedraw2(); p=rf'{R}\look\{n}.bmp'; d.SaveBMP(p,1200,1000)
        k=2 if len(ns)<5 else 3; W=1800//k; H=500; im=Image.open(p); im.thumbnail((W,H)); w.paste(im,((i%k)*W,(i//k)*H)); os.remove(p); sw.CloseDoc(d.GetTitle)
    w.save('look/prev.png')
