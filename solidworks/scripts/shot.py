from verify import *
from PIL import Image
def view(ex,dn):   # look from point direction ex (assembly axes), up = +Y
    import numpy as np
    z=np.array(ex,float); z/=np.linalg.norm(z); x=np.cross([0,1,0],z); x/=np.linalg.norm(x); y=np.cross(z,x)
    mu=sw.GetMathUtility; mu._FlagAsMethod('CreateTransform'); mt=mu.CreateTransform(A(pythoncom.VT_R8,[float(v) for v in [x[0],y[0],z[0],x[1],y[1],z[1],x[2],y[2],z[2],0,0,0,1,0,0,0]])); v=d.ActiveView; v.Orientation3=mt; d.ViewZoomtofit2()
    for _ in range(dn): v.ZoomByFactor(1.15)
    d.GraphicsRedraw2()
def snap(n,w=1800,h=1000): p=rf'{R}\look\{n}.bmp'; d.SaveBMP(p,w,h); Image.open(p).convert('RGB').save(f'look/{n}.png'); os.remove(p)
