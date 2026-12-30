import mates
from drive import *
def refetch():
    C.clear(); C.update({c.Name2.rsplit('-',1)[0]:c for c in d.GetComponents(True)})
def tilt(u): p=prop_dir(u); return round(math.degrees(math.atan2(p[1],p[2])),2)
def srf(u): p=surf(u); return round(math.degrees(math.atan2(p[1],-p[2])),2)
def mate_errors():
    bad=[]; q=d.FirstFeature
    while q is not None:
        if q.GetTypeName2=='MateGroup':
            s=q.GetFirstSubFeature
            while s is not None:
                e=s.GetErrorCode
                e=e[0] if isinstance(e,tuple) else e
                if e and not s.IsSuppressed: bad.append((s.Name,e))
                s=s.GetNextSubFeature
        q=q.GetNextFeature
    return bad
if __name__=='__main__':
    for c in d.GetConfigurationNames:
        t=time.time(); d.ShowConfiguration2(c); refetch()
        print(c,'tilt',[tilt(u) for u in UN],'surf',[srf(u) for u in SF],'mate errors',mate_errors(),round(time.time()-t),'s',flush=True)
    d.ShowConfiguration2('Free move'); refetch()
    print('parts',sum(1 for c in d.GetComponents(False) if c.Name2.count('/')==1),'suppressed',sum(1 for c in d.GetComponents(False) if c.IsSuppressed))
    mp=d.Extension.CreateMassProperty; print('mass g',round(mp.Mass*1000,1),'CG (assembly mm)',[round(v*1000,1) for v in mp.CenterOfMass])
    b=[v*1000 for v in d.GetBox(0)]; print('box mm',[round(v,1) for v in b],'span',round(b[3]-b[0],1))
