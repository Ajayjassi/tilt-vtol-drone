"""Top assembly: airframe fixed, 20 rigid moving groups on real joints, 4 configurations."""
from swc import *; import math,sys
TOP=S+r'\Dolphin VTOL.SLDASM'; groups=tree['dolphin_style_vtol']; rad=math.radians
# ---- 1. tilt datum plane inside the airframe: 50 deg from horizontal, so tilt t reads t+40 and never crosses 0
def datum():
    p=S+r'\fixed.SLDASM'; e,x=I(),I(); d=sw.OpenDoc6(p,2,1,'',e,x)
    if d.FeatureByName('Tilt datum'): return
    f=[]; q=d.FirstFeature
    while q is not None:
        if q.GetTypeName2=='RefPlane': f.append(q)
        q=q.GetNextFeature
    d.ClearSelection2(True); f[0].Select2(False,0); f[2].Select2(True,0); assert d.InsertAxis2(True)
    ax=d.FeatureByPositionReverse(0); ax.Name='Tilt datum axis'
    d.ClearSelection2(True); f[0].Select2(False,0); ax.Select2(True,1)
    # 16 = angle constraint, 4 = coincident
    pl=d.FeatureManager.InsertRefPlane(16,rad(50),4,0,0,0); assert pl; pl.Name='Tilt datum'
    print('datum normal',[round(v,4) for v in pl.GetSpecificFeature2.Transform.ArrayData[:9]]); e,x=I(),I(); d.Save3(1,e,x)
def plane(c,i):
    q=c.FirstFeature; k=0
    while q is not None:
        if q.GetTypeName2=='RefPlane':
            if k==i: return q
            k+=1
        q=q.GetNextFeature
def cyl(c,part,r,x,o,ax):
    """cylinder of radius r mm on a part of group c whose axis passes (x, o): o=z for a Y axis, o=y for a Z axis"""
    for k in c.GetChildren:
        if k.Name2.split('/')[-1].rsplit('-',1)[0]!=part: continue
        for b in k.GetBodies2(0) or ():
            for f in b.GetFaces():
                s=f.GetSurface
                if not s.IsCylinder: continue
                p=[v*1000 for v in s.CylinderParams[:3]]+[s.CylinderParams[6]*1000]
                if abs(p[3]-r)<.006 and abs(p[0]-x)<.01 and abs(p[2 if ax=='Y' else 1]-o)<.01: return f
    raise SystemExit(f'no r{r} on {part}')
def joints():
    """(moving group, base group, moving part, r, base part, r, axis x, axis other, axis letter)"""
    J=[]
    for s,g in (('R',1),('L',-1)):
        for u,x,y,z in (('front',150,310,-21.091),('rear',727,210,-9.267)):
            J.append((f'tilt_{u}_{s}','fixed',f'{u}_tilt_horn_{s}',2.52,f'{u}_tilt_servo_{s}',1.52,x,z,'Y'))
            J.append((f'prop_{u}_{s}',f'tilt_{u}_{s}',f'{u}_motor_shaft_{s}',2.5,f'{u}_motor_base_{s}',4.0,x,g*y,'Z'))
        for t,xs,zs,L,xh,zb in (('aileron',401,4.855,21,486,-22.191),('elevon',965,13.022,17,1030,-5.932)):
            J.append((f'arm_{t}_{s}','fixed',f'{t}_servo_arm_{s}',1.05,f'{t}_servo_{s}',1.02,xs,zs,'Y'))
            J.append((f'surf_{t}_{s}','fixed',f'{t}_{s}',1.05,f'{t}_hinge_rod_{s}',1.0,xh,zb+L,'Y'))
            J.append((f'rod_{t}_{s}',f'arm_{t}_{s}',f'{t}_link_a_{s}',1.55,f'{t}_arm_ball_{s}',1.3,xs,zs-L,'Y'))
            J.append((f'rod_{t}_{s}',f'surf_{t}_{s}',f'{t}_link_b_{s}',1.55,f'{t}_horn_ball_{s}',1.3,xh,zb,'Y'))
    return J
if __name__=='__main__' and sys.argv[1:]==['datum']:
    datum(); 
if __name__=='__main__' and sys.argv[1:]==['insert']:
    t=time.time(); d=new(); r=add(d,[rf'{S}\{g}.SLDASM' for g in groups],LVL)
    d.ClearSelection2(True); print([c.Name2 for c in r][:3],'fixed flags',[c.IsFixed for c in r][:4])
    r[0].Select4(False,N,False); d.FixComponent()
    for c in r[1:]:
        if c.IsFixed: d.ClearSelection2(True); c.Select4(False,N,False); d._FlagAsMethod('UnfixComponent'); d.UnfixComponent()
    cs=d.GetComponents(True)
    print(len(cs),'groups; total comps',d.GetComponentCount(False),'fixed:',[c.Name2 for c in cs if c.IsFixed],'max pose error',max(abs(a-b) for c in cs for a,b in zip(c.Transform2.ArrayData[:12],LVL[:12])))
    print('warn',save(d,TOP),round(time.time()-t),'s')
