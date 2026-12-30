"""Which part is on top at each point of the sheet: a depth buffer from the part meshes."""
import numpy as np, spec
PX=5   # samples per mm of paper
MODS=None
def tris(n):
    global MODS
    if n.startswith('EX1 '):
        MODS=MODS or spec.modules(); return np.concatenate([np.load(f'tess/{p}.npy') for p in MODS[n[4:]]])
    return np.load(f'tess/{n}.npy')
def buffer(q,kt,W=420,H=297):
    Z=np.full(W*PX*H*PX,-1e9,np.float32); I=np.zeros(W*PX*H*PX,np.int16); names=list(q.b); rng=np.random.default_rng(1)
    for i,n in enumerate(names,1):
        t=tris(n); a=np.stack([-t[...,1],t[...,2],-t[...,0]],-1)+q.off[n]; u=(kt[0]*(a@q.x)+kt[1][0])*PX; v=(kt[0]*(a@q.y)+kt[1][1])*PX; w=a@q.z
        e=np.maximum.reduce([np.hypot(u[:,k]-u[:,k-1],v[:,k]-v[:,k-1]) for k in range(3)]); m=np.clip(np.ceil(e*1.6),1,1500).astype(int)
        big=np.where(e>40)[0]
        for j in big:
            x0,x1=max(0,int(u[j].min())),min(W*PX-1,int(u[j].max())+1); y0,y1=max(0,int(v[j].min())),min(H*PX-1,int(v[j].max())+1)
            if x1<x0 or y1<y0: continue
            X,Y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5); dt=(v[j,1]-v[j,2])*(u[j,0]-u[j,2])+(u[j,2]-u[j,1])*(v[j,0]-v[j,2])
            if abs(dt)<1e-6: continue
            a0=((v[j,1]-v[j,2])*(X-u[j,2])+(u[j,2]-u[j,1])*(Y-v[j,2]))/dt; a1=((v[j,2]-v[j,0])*(X-u[j,2])+(u[j,0]-u[j,2])*(Y-v[j,2]))/dt; a2=1-a0-a1
            D=(a0*w[j,0]+a1*w[j,1]+a2*w[j,2]).astype(np.float32); r=Z.reshape(H*PX,W*PX)[y0:y1+1,x0:x1+1]; o=(a0>=0)&(a1>=0)&(a2>=0)&(D>r+1e-3); r[o]=D[o]; I.reshape(H*PX,W*PX)[y0:y1+1,x0:x1+1][o]=i
        lev=np.ceil(np.log2(m+1)).astype(int); lev[big]=-1
        for lv in [q_ for q_ in np.unique(lev) if q_>=0]:
        #np.ceil(np.log2(m+1)).astype(int)):
            s=np.where(lev==lv)[0]; K=2**lv; g=np.array([(x,y) for x in range(K+1) for y in range(K+1-x)],np.float32)/K; st=max(1,int(3e6//len(g)))
            for c in range(0,len(s),st):
                j=s[c:c+st]; f=lambda A:(A[j,0,None]*(1-g[:,0]-g[:,1])+A[j,1,None]*g[:,0]+A[j,2,None]*g[:,1]).ravel()
                U,Y,D=f(u),f(v),f(w); ok=(U>=0)&(U<W*PX)&(Y>=0)&(Y<H*PX); k=Y[ok].astype(int)*W*PX+U[ok].astype(int); D=D[ok].astype(np.float32)
                o=np.argsort(D); k,D=k[o],D[o]; h=D>Z[k]+1e-3; k,D=k[h],D[h]; Z[k]=D; I[k]=i
    return names,Z.reshape(H*PX,W*PX),I.reshape(H*PX,W*PX)
def anchor(names,I,parts):
    m=np.isin(I,[names.index(p)+1 for p in parts]); ys,xs=np.where(m)
    if len(ys)<12: return None,len(ys)
    y0,x0=ys.min(),xs.min(); m=np.pad(m[y0:ys.max()+1,x0:xs.max()+1],1)
    c=int(m.sum())
    while True:
        e=m.copy(); e[1:]&=m[:-1]; e[:-1]&=m[1:]; e[:,1:]&=m[:,:-1]; e[:,:-1]&=m[:,1:]
        if not e.any(): break
        m=e
    y,x=np.argwhere(m)[len(np.argwhere(m))//2]; return np.array([(x0+x-.5)/PX,(y0+y-.5)/PX]),c

def cached(q,kt,no):
    import os
    f=f'tess/buf{no}.npz'; key=np.array([kt[0],*kt[1],*np.concatenate([q.off[n] for n in q.b]),*q.z])
    if os.path.exists(f):
        z=np.load(f)
        if z['key'].shape==key.shape and np.allclose(z['key'],key): return list(z['names']),z['Z'],z['I']
    n,Z,I=buffer(q,kt); np.savez(f,key=key,names=n,Z=Z,I=I); return n,Z,I
