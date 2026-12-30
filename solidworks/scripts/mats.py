"""SolidWorks appearance files (.p2m) from the Blender material table, plus a 2x2 twill weave for bare carbon."""
import numpy as np, ast, os
from PIL import Image
ns={}; exec(compile(ast.parse(open('src/blendcolour.py').read()),'c','exec'),ns); COL=ns['COL']
srgb=lambda c:[round(min(1,(12.92*q if q<.0031308 else 1.055*q**(1/2.4)-.055)),4) for q in c]
M=os.path.abspath('sw/materials')
def twill(name,rgb,contrast):
    n,t=1024,128                     # 8 x 8 tows of 2 mm = 16 mm tile
    y,x=np.mgrid[0:n,0:n]; i,j=x//t,y//t
    warp=((i+j)%4)<2                  # 2/2 twill: diagonal steps
    u=np.where(warp,(x%t)/t,(y%t)/t)  # across the tow
    v=np.where(warp,(y%t)/t,(x%t)/t)
    rnd=np.random.default_rng(3); f=rnd.normal(0,1,(n,)); f=np.convolve(np.r_[f,f,f],np.ones(3)/3,'same')[n:2*n]
    fib=np.where(warp,f[x],f[y])      # fibre streaks along the tow
    lum=np.where(warp,1.28,0.74)*(0.72+0.4*np.sin(np.pi*u)**.6)*(1+.07*fib)
    lum=1+(lum/lum.mean()-1)*contrast
    a=np.clip(lum[...,None]*np.array(rgb)*255,0,255).astype('uint8'); p=f'{M}\\{name}.png'; Image.fromarray(a).save(p); return p
# painted skins as they look lit in the Blender pictures: SolidWorks' own lights show the raw value too dark
LIT={'paint':[.60,.65,.715],'surface':[.53,.58,.645]}
WEAVE={'carbon':1.0,'tip':.8,'prop':.55}
def write(k):
    c,met,ro,coat=COL[k]; col=LIT.get(k) or srgb(c); tex=''
    if k in WEAVE: tex=twill(k+'_twill',col,WEAVE[k]).replace('/','\\')
    refl={'glass':.35,'steel':.35,'brass':.3,'copper':.3,'alu':.16,'red':.22,'bell':.2,'alublack':.16,'dome':.12}.get(k,round(.03+.12*coat+.05*met,3))
    spec=[round(.35+.65*q,3) for q in col] if met>.6 else [1,1,1]
    if k in LIT: t_spec=1
    if k=='red': spec=[1,.45,.45]
    t=['"SurfaceFinishShaderType" 0','"blurryReflections" '+('on' if ro>.28 else 'off'),'"bumpStrength" 0.001','"bumpTexture" ""',
     '"col1" '+' '.join(map(str,[1,1,1] if tex else col))]
    if tex: t.append(f'color texture "color_texname" "{tex}" ')
    t+=['"diffuse_factor" 1','"displacementDistance" 0.001','"doubleSided" on',f'"initTextureHeight" {.016 if tex else 1}',f'"initTextureWidth" {.016 if tex else 1}',
     '"luminousIntensity" 0','"mtl_ior" 1','"num_cols" '+('0' if tex else '1'),f'"reflectivity" {refl}','"refractionRoughness" 0',f'"roughness" {round(ro,3)}',
     '"specular_color" '+' '.join(map(str,spec)),f'"specular_factor" {(.36 if k in LIT else round(min(1,.25+.45*met+.5*coat),3))}','"swP2M" on','"sw_shader" '+('carbonfiberepoxy' if tex else 'color'),'"transparency" 0','']
    open(f'{M}/drone {k}.p2m','w').write('\n'.join(t))
for k in COL: write(k)
print({k:srgb(v[0]) for k,v in COL.items()})
w=Image.new('RGB',(1536,512))
for i,k in enumerate(WEAVE): w.paste(Image.open(f'{M}/{k}_twill.png').resize((512,512)),(512*i,0))
w.save('look/weave.png')
