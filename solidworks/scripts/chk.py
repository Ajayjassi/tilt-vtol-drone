"""After opening the file: does the Spin and tilt study still run?"""
from study2 import *
x=d.Extension; x._FlagAsMethod('GetMotionStudyManager'); m=x.GetMotionStudyManager(); m._FlagAsMethod('GetMotionStudy','ActivateMotionStudy')
d.ShowConfiguration2(SPIN); s=m.GetMotionStudy(SPIN); s._FlagAsMethod('Activate','SetTime','GetDuration','GetMotionFeaturesCount','GetMotionFeatures','Calculate'); s.Activate(); wait(3)
print('motors',s.GetMotionFeaturesCount(),sorted(f.Name for f in s.GetMotionFeatures() or ()),'calc',s.Calculate()); refetch()
for T in(0,2.5,5,8): s.SetTime(T); print(T,[tilt(u) for u in UN])
print([(k,[round(ang(u),1) for u in UN]) for k in range(3) if s.SetTime(6+k/30) or True])
s.SetTime(0); m.ActivateMotionStudy('Model'); d.ShowConfiguration2('Hover')
