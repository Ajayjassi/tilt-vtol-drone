from verify import *
x=d.Extension; x._FlagAsMethod('GetMotionStudyManager'); m=x.GetMotionStudyManager(); m._FlagAsMethod('GetMotionStudyNames','GetMotionStudy')
for n in m.GetMotionStudyNames():
    s=m.GetMotionStudy(n); s._FlagAsMethod('GetMotionFeaturesCount','GetMotionFeatures','GetDuration'); print(n,'active',s.IsActive,'type',s.StudyType,s.GetDuration(),s.GetMotionFeaturesCount())
    for f in s.GetMotionFeatures() or ():
        q=f.GetDefinition; print('   ',f.Name,f.GetTypeName2,'err',f.GetErrorCode,'sup',f.IsSuppressed,q and (q.MotionType,q.DriveType,round(q.Magnitude,3),q.Velocity,q.ReverseDirection))
