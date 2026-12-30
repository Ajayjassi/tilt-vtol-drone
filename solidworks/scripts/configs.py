from drive import *
F=C['fixed']; FM='Free move'; ST={'Hover':90,'Transition':45,'Cruise':0}; SPIN='Spin and tilt'; bad=[]
def sup(name,state,cfgs):
    f=d.FeatureByName(name); f._FlagAsMethod('SetSuppression2'); return f.SetSuppression2(state,3,A(pythoncom.VT_BSTR,cfgs))
def main():
    t=time.time()
    for u in UN:
        ok=mate(6,f'Set tilt {u}',C[f'tilt_{u}'].FeatureByName('Right Plane'),F.FeatureByName('Tilt datum'),140,align=0)
        if not ok: bad.append(u)
    for u in SF:
        if not mate(6,f'Set surface {u}',C[f'surf_{u}'].FeatureByName('Right Plane'),F.FeatureByName('Front Plane'),90,align=0): bad.append(u)
    print('drivers','%.1e'%err(),bad,round(time.time()-t),flush=True)
    base=d.ConfigurationManager.ActiveConfiguration.Name
    for u in UN: d.FeatureByName(f'Set tilt {u}').SetSuppression2(0,1,None)
    for u in SF: d.FeatureByName(f'Set surface {u}').SetSuppression2(0,1,None)
    for u in UN:
        if not mate(6,f'Limit tilt {u} (-5 to 105)',C[f'tilt_{u}'].FeatureByName('Right Plane'),F.FeatureByName('Tilt datum'),140,45,155,align=0): bad.append('L'+u)
    for u in SF:
        if not mate(6,f'Limit surface {u} (25 up, 25 down)',C[f'surf_{u}'].FeatureByName('Right Plane'),F.FeatureByName('Front Plane'),90,65,115,align=0): bad.append('L'+u)
    print('limits','%.1e'%err(),bad,round(time.time()-t),flush=True)
    d.GetConfigurationByName(base).Name=FM
    cm=d.ConfigurationManager; cm._FlagAsMethod('AddConfiguration2')
    for c in [*ST,SPIN]:
        cm.AddConfiguration2(c,'','',0,'','',False)
    names=list(d.GetConfigurationNames); print(names)
    T=[f'Set tilt {u}' for u in UN]; U=[f'Set surface {u}' for u in SF]
    LT=[f'Limit tilt {u} (-5 to 105)' for u in UN]; LU=[f'Limit surface {u} (25 up, 25 down)' for u in SF]
    for n in LT+LU: sup(n,0,[*ST,SPIN]); sup(n,1,[FM])
    for n in T+U: sup(n,1,[*ST,SPIN]); sup(n,0,[FM])
    for c,a in {**ST,SPIN:0}.items():
        for n in T: setdim(n,a+50,c)
        for n in U: setdim(n,90,c)
    print('configured',round(time.time()-t),'s',d.Save3(1,I(),I()))
if __name__=='__main__': main()
