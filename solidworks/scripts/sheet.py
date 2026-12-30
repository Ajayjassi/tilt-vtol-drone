from draw import *; import vis
ROLE={'F':('FIXED',(.80,.82,.85)),'M':('MOVES',(.25,.52,.85)),'D':('POWERED',(.95,.58,.15)),'S':('FASTENER',(.42,.45,.50))}
MAIN=(38,70,262,258)
def place(d,q,view,kt,ex):
    view._FlagAsMethod('ShowExploded','SetDisplayMode4','SetDisplayTangentEdges2'); view.ShowExploded(ex); view.UseSheetScale=False; view.ScaleRatio=A(pythoncom.VT_R8,[float(kt[0]),1.0])
    view.SetDisplayMode4(False,3,q.sp['no']==1,True,False); view.SetDisplayTangentEdges2(0); d.EditRebuild3
    M=view.ModelToViewTransform.ArrayData; p=view.Position; view.Position=A(pythoncom.VT_R8,[p[0]+kt[1][0]*mm-M[9],p[1]+kt[1][1]*mm-M[10]]); d.EditRebuild3
    M=view.ModelToViewTransform.ArrayData; return max(abs(M[9]-kt[1][0]*mm),abs(M[10]-kt[1][1]*mm))*1000
def hidden_line(pen,q,kt,Zb,a,b):
    """draw only the stretch of a path line that no part covers"""
    run=None
    for t in np.linspace(0,1,121):
        p=a+(b-a)*t; u=q.pt(p,kt); y,x=int(u[1]*vis.PX),int(u[0]*vis.PX); free=Zb[y,x]<=q.z@p+.5
        if free and run is None: run=u
        if (not free or t==1) and run is not None:
            if np.hypot(*(u-run))>1.2: pen.line(run,u)
            run=None
def free_spot(I,L,w,h,used):
    """nearest clear place for a label beside the arrow L"""
    c=np.mean(L,0); best=None
    for x in np.arange(42,262-w,2.):
        for y in np.arange(74+h,262,2.):
            if I[int((y-h-1.5)*vis.PX):int((y+1.5)*vis.PX),int((x-2)*vis.PX):int((x+w+2)*vis.PX)].any(): continue
            if any(x<u[2]+2 and x+w>u[0]-2 and y-h<u[3]+1 and y>u[1]-1 for u in used): continue
            e=min(np.hypot(max(x-p[0],0,p[0]-x-w),max(y-h-p[1],0,p[1]-y)) for p in L); s=(e if e>4 else 40)
            if best is None or s<best[0]: best=(s,x,y)
    return best
def cross(a,b,c,e):
    o=lambda p,q,r:(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return o(a,b,c)*o(a,b,e)<0 and o(c,e,a)*o(c,e,b)<0
def place_balloons(q,kt,names,I,rows,red,path=(),fixed={}):
    """short leaders that avoid other parts, other leaders and the red arrows; balloons on a 5 mm grid"""
    occ=I>0
    for u,z in path:
        for k in np.linspace(0,1,400): p=(u+(z-u)*k)*vis.PX; occ[int(p[1]),int(p[0])]=True
    pad=int(4.6*vis.PX); K=occ.copy()
    for s_ in range(int(math.log2(pad))+1):       # grow the parts by the balloon radius
        k=min(2**s_,pad); G=K.copy(); G[k:]|=K[:-k]; G[:-k]|=K[k:]; G[:,k:]|=K[:,:-k]; G[:,:-k]|=K[:,k:]; K=G
    grid=[np.array([x,y],float) for x in range(18,280,5) for y in range(75,266,5) if not K[y*vis.PX,x*vis.PX]]
    A=[]
    for r in rows:
        c=[(vis.anchor(names,I,[p])) for p in r[3]]; c=[(a,m) for a,m in c if a is not None and m>25]; A.append([a for a,m in sorted(c,key=lambda t:-t[1])[:4]])
    own=[{names.index(p)+1 for p in r[3]} for r in rows]; res=[None]*len(rows)
    order=sorted(range(len(rows)),key=lambda i:len(A[i]) and -np.hypot(*(A[i][0]-np.array([150,165]))))
    B=np.array(grid); TT=np.linspace(0,1,60); cand=[]
    for i,aa in enumerate(A):
        c=[]
        for k,a in enumerate(aa):
            L=np.hypot(*(B-a).T); ix=np.where((L>11)&(L<95))[0]; P=(a[None,None]+(B[ix]-a)[:,None]*TT[None,:,None])*vis.PX; ids=I[P[...,1].astype(int),P[...,0].astype(int)]
            f=((ids>0)&~np.isin(ids,list(own[i]))).mean(1)*L[ix]; e=L[ix]+7*f; c+=[(float(v),k,a,B[z]) for v,z in zip(e,ix)]
        c.sort(key=lambda t:t[0]); keep=[]
        for q_ in c:                                  # keep a varied short list
            if len(keep)<90 and sum(np.hypot(*(q_[3]-w[3]))<5.1 for w in keep)<3: keep.append(q_)
        cand.append(keep)
    def extra(a,b,others):
        e=0
        for o in others:
            if o is None: continue
            c,g=o; h=np.hypot(*(g-b)); e+=1e4 if h<9.5 else 0; e+=400 if cross(a,b,c,g) else 0
            u=np.linspace(0,1,14)[:,None]; e+=300*(np.hypot(*(c+(g-c)*u-b).T).min()<5); e+=300*(np.hypot(*(a+(b-a)*u-g).T).min()<5)
        for l in red:
            for u,z in zip(l[::3],l[3::3]): e+=300 if cross(a,b,u,z) else 0
            e+=1e4 if min(np.hypot(*(z-b)) for z in l)<6 else 0
        return e
    for no,(a,b) in fixed.items():
        a,b=np.array(a),np.array(b); g=I[int(a[1]*vis.PX),int(a[0]*vis.PX)]; assert g in own[no-1],(no,names[g-1]); cand[no-1]=[]; res[no-1]=(a,b)
    for sweep in range(3):
        for i in order:
            if not cand[i]: continue
            oth=[r for j,r in enumerate(res) if j!=i]; best=None
            for v,k,a,b in cand[i]:
                if best and v>=best[0]: break
                e=v+extra(a,b,oth)
                if best is None or e<best[0]: best=(e,a,b)
            res[i]=(best[1],best[2])
    return res
def make(d,sp):
    T0=time.time(); tick=lambda m:print('   ',m,round(time.time()-T0,1),flush=True)
    q=Sheet(sp); f=rf'{S}\drawing\{sp["name"]}.SLDASM'; pen=Pen(d); rep=[]
    v=d.CreateDrawViewFromModelView3(f,'Sheet view',.14,.16,0); kt=q.fit(True,MAIN); e=place(d,q,v,kt,True)
    w=d.CreateDrawViewFromModelView3(f,'Sheet view',.05,.04,0); k2=q.fit(False,(16,17,76,54)); e2=place(d,q,w,k2,False); rep.append(f'view error mm {e:.3f} {e2:.3f}')
    tick('views')
    names,Zb,I=vis.cached(q,kt,sp['no']);    red=[]
    for A_ in sp['arcs']:
        T=np.radians(np.linspace(A_['a0'],A_['a1'],40)); c=np.array(A_['c'],float); r=A_['r']
        g=(lambda t:c+r*np.array([math.sin(t),0,math.cos(t)])) if A_['axis']=='y' else (lambda t:c+r*np.array([math.cos(t),math.sin(t),0]))
        red.append([q.pt(asm(g(t)),kt) for t in T])
    for A_ in sp.get('arrows',[]): a,b=q.pt(asm(A_['p']),kt),q.pt(asm(A_['q']),kt); red.append([a+(b-a)*t for t in np.linspace(0,1,10)])
    path=[]
    for ax,_,_,nn in sp['chains']:
        a=dict(x=0,y=1,z=2)[ax]; c=next(z for z in sp['chains'] if z[3] is nn); fix={'y':lambda t:(c[1],t,c[2]),'z':lambda t:(c[1],c[2],t),'x':lambda t:(t,c[1],c[2])}[ax]; rng=[]
        for n in nn:
            b=q.b[n]; D=sorted([(-b[5],-b[2]),(-b[3],-b[0]),(b[1],b[4])][a]); o=[-q.off[n][2],-q.off[n][0],q.off[n][1]][a]; rng.append((D[0]+o,D[1]+o))
        rng.sort()
        for (l0,h0),(l1,h1) in zip(rng,rng[1:]):
            if l1-h0>1: path.append((asm(fix(h0)),asm(fix(l1))))
    res=place_balloons(q,kt,names,I,sp['rows'],red,[(q.pt(u,kt),q.pt(z,kt)) for u,z in path],sp.get('fixed',{})); ok=[i for i,z in enumerate(res) if z]; an=[z and z[0] for z in res]; pos=[res[i][1] for i in ok]
    rep+=[f'HIDDEN {i+1} {r[0]}' for i,r in enumerate(sp['rows']) if not res[i]]; d.ClearSelection2(True); tick('balloons planned'); d.ActiveView.EnableGraphicsUpdate=False
    d._FlagAsMethod('ActivateSheet'); d.ActivateSheet(d.GetCurrentSheet.GetName); g=d.GetCurrentSheet; g._FlagAsMethod('SetScale'); g.SetScale(1,1,False,False);  # sheet lines shrink with the sheet scale, which the first view changes
    d.ClearSelection2(True)
    pen.on('Path')
    for u,w_ in path: hidden_line(pen,q,kt,Zb,u,w_)
    pen.off(); pen.on('Motion'); labels=[]
    for A_,L in zip([*sp['arcs'],*sp.get('arrows',[])],red):
        if 'c' in A_:
            pen.poly(L); pen.head(L[-3],L[-1])
            if A_['axis']=='y' or 'YAW' in A_['text']: pen.head(L[2],L[0])
        else: pen.line(L[0],L[-1]); pen.head(L[0],L[-1])
        labels.append((A_['text'],L))
    pen.off()
    pen.on('Balloon')
    for j,i in enumerate(ok):
        a,b=an[i],pos[j]; u=(a-b)/np.linalg.norm(a-b); pen.line(b+u*3.6,a); pen.sk.CreateCircleByRadius(b[0]*mm,b[1]*mm,0,3.6*mm); pen.sk.CreateCircleByRadius(a[0]*mm,a[1]*mm,0,.45*mm)
    pen.off()
    for j,i in enumerate(ok): text(d,str(i+1),pos[j][0],pos[j][1]+1.55,3,'Balloon',True,2)
    used=[(*np.minimum(an[i],pos[j]),*np.maximum(an[i],pos[j])) for j,i in enumerate(ok) if False]
    for t,L in labels:
        L=np.array(L); wd=len(t)*2.45; b=free_spot(I,L[::4] if len(L)>8 else L,wd,3,used+[(a[0]-3,a[1]-3,a[0]+3,a[1]+3) for A0,B0 in [(an[i],pos[j]) for j,i in enumerate(ok)] for a in [A0+(B0-A0)*z for z in np.linspace(0,1,30)]])
        text(d,t,b[1],b[2],2.8,'Motion',True)
    tick('lines'); furniture(d,pen,sp); tick('texts'); d.ActiveView.EnableGraphicsUpdate=True; return rep
from PIL import ImageFont
AR=ImageFont.truetype('arial.ttf',100); MMU=119/AR.getlength('Four rubber dampers (2) hang the camera below the body plate (1) and')   # measured on the PDF
def wrap(t,wd):
    out=['']
    for w in t.split():
        n=(out[-1]+' '+w).strip()
        if AR.getlength(n)*MMU<=wd: out[-1]=n
        else: out.append(w)
    return out
def furniture(d,pen,sp):
    pen.on('Frame'); pen.rect(8,8,W-8,H-8); pen.line((284,8),(284,H-8)); pen.line((284,44),(W-8,44)); pen.line((8,66),(284,66)); pen.off()
    text(d,sp['title'],14,H-12,6.5,'Text',True); text(d,sp['sub'],14,H-21.5,3,'Text')
    text(d,'ASSEMBLED',14,64,2.5,'Accent',True); text(d,'COLOURS',96,64,2.5,'Accent',True)
    x=96
    for k,(n,c) in ROLE.items():
        L='Role '+k; d.CreateLayer2(L,'',rgb(*[int(255*v) for v in c]),0,2,True,True); pen.on(L)
        for h in np.arange(.15,5,.3): pen.line((x,50+h),(x+8,50+h))
        pen.off(); pen.on('Fine'); pen.rect(x,50,x+8,55); pen.off(); text(d,n,x+10,54.2,2.6,'Text'); x+=36 if k!='D' else 38
    if sp['chains']: pen.on('Path'); pen.line((96,41),(110,41)); pen.off(); text(d,'Line the parts slide along to go together',113,42.4,2.6,'Text')
    if sp['arcs'] or sp.get('arrows'): pen.on('Motion'); pen.line((96,33),(110,33)); pen.head((96,33),(110,33)); pen.off(); text(d,'Movement or force',113,34.4,2.6,'Text')
    text(d,'Numbers match the parts list. Not to scale. For explanation only, not for manufacture.',96,17,2.4,'Text')
    text(d,'PARTS',289,H-12,3.2,'Accent',True); y=H-19; pen.on('Fine'); pen.line((289,y+1.2),(W-12,y+1.2)); pen.off()
    for i,r in enumerate(sp['rows'],1):
        text(d,str(i),289,y,2.5,'Text',True); text(d,r[0]+(f'  x{len(r[3])}' if len(r[3])>1 else ''),296,y,2.5,'Text',True); text(d,r[2],335,y,2.25,'Text'); y-=6.5
    y-=2; pen.on('Fine'); pen.line((289,y+1.5),(W-12,y+1.5)); pen.off(); text(d,'HOW IT WORKS',289,y-1.5,3.2,'Accent',True); y-=9
    for i,h in enumerate(sp['how'],1):
        ls=wrap(h,112); text(d,str(i)+'.',289,y,2.6,'Text',True); text(d,'\n'.join(ls),295,y,2.75,'Text'); y-=4.4*len(ls)+2.4
    sp['ylow']=y
    text(d,'DOLPHIN VTOL DRONE',289,40,4,'Text',True); text(d,sp['title'].capitalize(),289,33,3,'Text'); text(d,'Exploded views of the mechanisms',289,27,2.6,'Text')
    text(d,'Sheet',380,40,2.4,'Text'); text(d,f"{sp['no']} of 8",380,36,4.5,'Text',True); text(d,'Paper A3',380,24,2.4,'Text'); text(d,'30 Dec 2026',289,16,2.4,'Text'); text(d,'Units: mm and degrees',330,16,2.4,'Text')
