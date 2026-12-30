from shot import *; import sys
from study2 import wait,SPIN
import shot
for p in list(sw.GetDocuments):
    if p.GetType==1 and p.Visible and p.GetPathName.startswith(S): sw.CloseDoc(p.GetTitle)
d=sw.ActivateDoc3('Dolphin VTOL.SLDASM',False,2,I()) or sw.ActiveDoc; shot.d=d
d.ShowConfiguration2('Hover'); print('save',d.Save3(1,I(),I()))
d.ShowConfiguration2(SPIN)
x=d.Extension; x._FlagAsMethod('GetMotionStudyManager'); m=x.GetMotionStudyManager(); m._FlagAsMethod('GetMotionStudy'); s=m.GetMotionStudy(SPIN); s._FlagAsMethod('Activate','SetTime','Calculate','GetMotionFeaturesCount'); s.Activate(); wait(2)
print('motors',s.GetMotionFeaturesCount(),'calc',s.Calculate())
s.SetTime(0.5); s.SetTime(0); vw=d.ActiveView; sc=vw.Scale2*.8; os.makedirs('look/f',exist_ok=True); t=time.time(); bad=[]
for k in range(int(sys.argv[1]),int(sys.argv[2])):
    s.SetTime(min(k/30,8)); vw.Scale2=sc; T=min(k/30,8); refetch() if k%30==0 else 0; bad+=[k] if T>=5 and abs(tilt('front_R')-90)>.1 or T==0 and abs(tilt('front_R'))>.1 else []; d.SaveBMP(rf'{R}\look\f\{k:04d}.bmp',1280,720)
print('wrong pose',bad,'frames',round(time.time()-t))
s.SetTime(0)
