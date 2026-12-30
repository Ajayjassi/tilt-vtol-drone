from mates import *
def prop_dir(u):   # shaft axis (drone +Z) in assembly axes: +Y is up, +Z is forward
    a=C[f'tilt_{u}'].Transform2.ArrayData; return [round(v,4) for v in a[6:9]]
def surf(u): a=C[f'surf_{u}'].Transform2.ArrayData; return [round(v,4) for v in a[0:3]]  # drone +X (aft) in assembly axes
UN=['front_R','front_L','rear_R','rear_L']; SF=['aileron_R','aileron_L','elevon_R','elevon_L']
def setdim(name,deg,cfg=None):
    f=d.FeatureByName(name); dd=f.GetFirstDisplayDimension; dim=dd.GetDimension2(0) 
    dim._FlagAsMethod('SetSystemValue3'); r=dim.SetSystemValue3(rad(deg),2 if cfg is None else 3,None if cfg is None else A(pythoncom.VT_BSTR,[cfg])); return r
if __name__=='__main__':
    F=C['fixed']; t=time.time()
    print(mate(6,'Set tilt front_R',C['tilt_front_R'].FeatureByName('Right Plane'),F.FeatureByName('Tilt datum'),140,align=0),'err %.1e'%err(),prop_dir('front_R'),round(time.time()-t))
    print(mate(6,'Set surface aileron_R',C['surf_aileron_R'].FeatureByName('Right Plane'),F.FeatureByName('Front Plane'),90,align=0),'err %.1e'%err())
    for a in(50,95): print('set',a,setdim('Set tilt front_R',a),d.EditRebuild3,prop_dir('front_R'),round(time.time()-t))
    print(setdim('Set surface aileron_R',110),d.EditRebuild3,'surface aft axis',surf('aileron_R'),'rod',[round(v*1000,2) for v in C['rod_aileron_R'].Transform2.ArrayData[9:12]],'arm',[round(v,4) for v in C['arm_aileron_R'].Transform2.ArrayData[0:3]])
    setdim('Set tilt front_R',140); setdim('Set surface aileron_R',90); print(d.EditRebuild3,'back err %.1e'%err(),round(time.time()-t),'s')
