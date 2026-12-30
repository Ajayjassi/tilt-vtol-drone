from shot import *
d.ShowConfiguration2('Hover'); refetch(); d.ClearSelection2(True); view((-.75,.45,1),2); snap('SolidWorks hover')
v=d.ActiveView; C['tilt_front_L'].Select4(False,N,False); d.ViewZoomToSelection(); d.ClearSelection2(True); v.ZoomByFactor(.45); d.GraphicsRedraw2(); snap('SolidWorks motor and carbon arm',1500,1000)
d.ShowConfiguration2('Cruise'); view((-.75,.45,1),2); snap('SolidWorks cruise'); d.ShowConfiguration2('Hover'); view((-.75,.45,1),2); print('save',d.Save3(1,I(),I()))
