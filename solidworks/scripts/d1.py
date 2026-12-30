from draw import *
sp=[s for s in ALL if s['no']==2][0]; q=Sheet(sp)
t=sw.GetUserPreferenceStringValue(10); print('template',t)
d=sw.NewDocument(t,12,W*mm,H*mm); print(d.GetTitle); d._FlagAsMethod('SetupSheet6','CreateDrawViewFromModelView3','CreateText2','ActivateView','ActivateSheet')
print('sheet',d.SetupSheet6('2 Motor tilt',12,12,1,1,False,'',W*mm,H*mm,'',False,0,0,0,0,0,0)); layers(d)
f=rf'{S}\drawing\{sp["name"]}.SLDASM'; sw.OpenDoc6(f,2,1,'',I(),I()); sw.ActivateDoc3(d.GetTitle,False,2,I())
v=d.CreateDrawViewFromModelView3(f,'Sheet view',.14,.16,0); print('view',v is not None and v.Name)
v._FlagAsMethod('ShowExploded','SetDisplayMode4','SetDisplayTangentEdges2'); print('expl',v.ShowExploded(True),v.IsExploded); v.UseSheetScale=False
kt=q.fit(True,(40,72,256,262)); v.ScaleRatio=A(pythoncom.VT_R8,[kt[0],1.0]); print('mode',v.SetDisplayMode4(False,3,False,True,False)); v.SetDisplayTangentEdges2(0); d.EditRebuild3
print('scale',v.ScaleRatio,kt); 
M=v.ModelToViewTransform.ArrayData; print('M',[round(x,4) for x in M]); print('want T',kt[1],'pos',[round(p*1000,2) for p in v.Position],'outline',[round(p*1000,1) for p in v.GetOutline])
