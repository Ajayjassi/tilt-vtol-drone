from sheet import *; from PIL import Image,ImageDraw
import re,inspect
src=inspect.getsource(make); a=src.index("    names,Zb,I="); b=src.index("; ok=[i for i"); body=re.sub(r'^    ','',src[a:b],flags=re.M)
for n in map(int,sys.argv[1:]):
    sp=[s for s in ALL if s['no']==n][0]; q=Sheet(sp); kt=q.fit(True,MAIN); g=dict(globals(),sp=sp,q=q,kt=kt); exec(body,g); I=g['I']; k=4
    im=Image.fromarray(np.where(I>0,(140+(I*37)%90),255).astype('uint8')).resize((W*k,int(I.shape[0]/I.shape[1]*W*k)) if I.shape[1]==W*vis.PX else (int(I.shape[1]/vis.PX*k),int(I.shape[0]/vis.PX*k))).convert('RGB'); D=ImageDraw.Draw(im); P=lambda p:(p[0]*k,p[1]*k)
    for u,z in g['path']: D.line([P(q.pt(u,kt)),P(q.pt(z,kt))],fill='green')
    for l in g['red']: D.line([P(p) for p in l],fill='red',width=2)
    im=im.transpose(1); D=ImageDraw.Draw(im); hh=im.height; F=lambda p:(p[0]*k,hh-p[1]*k)
    for i,r in enumerate(g['res'],1):
        a_,b_=r; D.line([F(a_),F(b_)],fill='black'); x,y=F(b_); D.ellipse([x-14,y-14,x+14,y+14],outline='black',fill='white'); D.text((x-5,y-5),str(i),fill='black')
    im.save(f'look/plan{n}.png'); print(n,im.size)
