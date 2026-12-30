from verify import *
from configs import sup,SPIN
def wait(k=2):
    for _ in range(int(k*10)): pythoncom.PumpWaitingMessages(); time.sleep(.1)
def ang(u): a=C[f'prop_{u}'].Transform2.ArrayData; return math.degrees(math.atan2(-a[2],a[0]))
W=90*2*math.pi/60
if __name__=='__main__':
    d.ShowConfiguration2(SPIN)
    for u in UN: sup(f'Set tilt {u}',1,[SPIN]); setdim(f'Set tilt {u}',50,SPIN)
    d.EditRebuild3
    for u in UN: sup(f'Set tilt {u}',0,[SPIN])
    d.EditRebuild3; refetch(); print('pose',[tilt(u) for u in UN])
    x=d.Extension; x._FlagAsMethod('GetMotionStudyManager'); m=x.GetMotionStudyManager(); m._FlagAsMethod('CreateMotionStudy','GetMotionStudyNames')
    s=m.CreateMotionStudy(); s.Name=SPIN; s._FlagAsMethod('Activate','CreateDefinition','CreateFeature','SetDuration','Calculate','SetTime','GetMotionFeaturesCount','GetMotionFeatures','GetProperties'); s.Activate(); wait(3)
    J={j[0]:j for j in joints()}
    def motor(name,g,base,ax,fn,rev):
        b=J[g]
        for k in range(4):
            c0=s.GetMotionFeaturesCount(); f=s.CreateDefinition(78); face=cyl(C[g],b[2],b[3],b[6],b[7],ax)
            f.Location=face._oleobj_; f.DirectionReference=face._oleobj_; f.RelativeComponent=C[base]._oleobj_; fn(f); f.ReverseDirection=rev
            q=s.CreateFeature(f); wait(.7)
            if q is not None: q.Name=name; return True
            if s.GetMotionFeaturesCount()>c0: print('created late',name); return True
            wait(2)
        return False
    def dist(f): f._FlagAsMethod('DistanceMotor'); f.DistanceMotor(rad(90),0.0,5.0)
    def spin(f): f._FlagAsMethod('ConstantSpeedMotor'); f.ConstantSpeedMotor(W)
    for u in UN:
        print(u,motor(f'Tilt motor {u}',f'tilt_{u}','fixed','Y',dist,u.endswith('L')),motor(f'Propeller motor {u}',f'prop_{u}',f'tilt_{u}','Z',spin,u.endswith('R')),flush=True)
    s.SetDuration(8.0); p=s.GetProperties(1); p._FlagAsMethod('SetFrameRate'); p.SetFrameRate(30); wait(1)
    print('motors',s.GetMotionFeaturesCount()); t=time.time(); print('calc',s.Calculate(),round(time.time()-t)); refetch()
    for f in s.GetMotionFeatures(): q=f.GetDefinition; print('  ',f.Name,round(q.Velocity,3),q.ReverseDirection)
    for T in(0,1.25,2.5,5,8): s.SetTime(T); print(T,[tilt(u) for u in UN],[srf(u) for u in SF])
    print([(k,[round(ang(u),1) for u in UN]) for k in range(7) if s.SetTime(6+k/30) or True])
    s.SetTime(0); print('save',d.Save3(1,I(),I()),m.GetMotionStudyNames())
