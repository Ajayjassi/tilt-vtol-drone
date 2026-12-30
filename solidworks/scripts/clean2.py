from verify import *
x=d.Extension; x._FlagAsMethod('GetMotionStudyManager','DeleteSelection2'); m=x.GetMotionStudyManager(); m._FlagAsMethod('GetMotionStudyNames','GetMotionStudy','DeleteMotionStudy','CreateMotionStudy')
def wait(k=2):
    for _ in range(k*10): pythoncom.PumpWaitingMessages(); time.sleep(.1)
for n in m.GetMotionStudyNames():
    s=m.GetMotionStudy(n); s._FlagAsMethod('Activate','GetMotionFeatures','GetMotionFeaturesCount'); s.Activate(); wait(); c=s.GetMotionFeaturesCount()
    for _ in range(3):
        for f in list(s.GetMotionFeatures() or ()):
            d.ClearSelection2(True); f.Select2(False,0); x.DeleteSelection2(0)
        wait(1)
    print(n,'had',c,'now',s.GetMotionFeaturesCount())
a=m.GetMotionStudy('Motion Study 1'); a._FlagAsMethod('Activate'); a.Activate(); wait(1)
for n in m.GetMotionStudyNames():
    if n!='Motion Study 1': print('delete',n,m.DeleteMotionStudy(n))
d.ShowConfiguration2('Free move'); print(m.GetMotionStudyNames())
