import time,sys,json,math,numpy as np,spec,vis
exec(open('draw.py').read().split('def text(')[0].replace('from swc import *; import spec,sys,math,numpy as np,textwrap','').replace("OUT=S+r'\\drawing\\Dolphin VTOL exploded views.SLDDRW'; ",''))
MAIN=(38,70,262,258)
for s in [a for a in ALL if str(a['no']) in sys.argv[1:]]:
    t=time.time(); q=Sheet(s); kt=q.fit(True,MAIN); n,Z,I=vis.cached(q,kt,s['no']); bad=[]
    for i,r in enumerate(s['rows'],1):
        a,k=vis.anchor(n,I,r[3])
        if a is None or k<150: bad.append((i,r[0],k))
    print(s['no'],'scale 1:%.2f'%(1/kt[0]),'barely visible:',bad,round(time.time()-t,1),'s',flush=True)
