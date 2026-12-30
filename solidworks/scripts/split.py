"""Split the assembly STEP into one STEP per part, keeping each part in drone coordinates."""
import re,mmap,array,json,time,collections,sys
t=time.time()
f=open('step/assembly/vtol_assembly.step','rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
off=array.array('q',[0])*6000000; end=array.array('q',[0])*6000000; top=0
prev=None
for k in re.finditer(rb'(?m)^#(\d+) = ',m):
    i=int(k.group(1)); off[i]=k.start()
    if prev is not None: end[prev]=k.start()
    prev=i; top=max(top,i)
end[prev]=m.find(b'ENDSEC;',off[prev])
def e(i): return m[off[i]:end[i]]
ref=re.compile(rb'#(\d+)')
def refs(i): return [int(x) for x in ref.findall(e(i))[1:]]
print('entities',top,round(time.time()-t),'s',flush=True)
kind=collections.defaultdict(list)
for k in re.finditer(rb'(?m)^#(\d+) = (PRODUCT|PRODUCT_DEFINITION|PRODUCT_DEFINITION_FORMATION|SHAPE_DEFINITION_REPRESENTATION|PRODUCT_DEFINITION_SHAPE|STYLED_ITEM|ITEM_DEFINED_TRANSFORMATION|MANIFOLD_SOLID_BREP|MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION|APPLICATION_PROTOCOL_DEFINITION)\(',m): kind[k.group(2).decode()].append(int(k.group(1)))
print({k:len(v) for k,v in kind.items()},flush=True)
# placements must all be identity
P=lambda i: tuple(b''.join(e(i).split()).split(b"'',",1)[1].strip(b');(').split(b','))
bad=0
for i in kind['ITEM_DEFINED_TRANSFORMATION']:
    v=[[tuple(float(x) for x in P(q)) for q in refs(a)] for a in refs(i)]
    if v[0]!=v[1]: bad+=1
print('non-identity placements',bad,flush=True)
style={}
for i in kind['STYLED_ITEM']: style[refs(i)[-1]]=i
mdg={}
for i in kind['MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION']:
    for r in refs(i): mdg[r]=i
hdr=m[:m.find(b'DATA;')+5]+b'\n'
want=json.loads(sys.argv[1]) if len(sys.argv)>1 else None
idx={}
apd=kind['APPLICATION_PROTOCOL_DEFINITION'][0]
for s in kind['SHAPE_DEFINITION_REPRESENTATION']:
    seen=set(); st=[s]; brep=None
    a=refs(s); rep=a[1]
    rr=refs(rep); br=[r for r in rr if b'MANIFOLD_SOLID_BREP' in m[off[r]:off[r]+40]]
    if not br: continue
    pds=refs(a[0])[0]; prod=refs(refs(pds)[0])[0]
    name=re.search(rb"PRODUCT\('([^']*)'",e(prod)).group(1).decode()
    if want and name not in want: continue
    st.append(apd)
    if br[0] in style: st.append(style[br[0]])
    while st:
        i=st.pop()
        if i in seen: continue
        seen.add(i); st+=refs(i)
    n=max(seen)+1; extra=b''
    if br[0] in style:
        ctx=refs(rep)[-1]
        extra=b"#%d = MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(#%d),#%d);\n"%(n,style[br[0]],ctx)
    with open(f'parts/{name}.step','wb') as o:
        o.write(hdr); [o.write(e(i).rstrip()+b'\n') for i in sorted(seen)]; o.write(extra+b'ENDSEC;\nEND-ISO-10303-21;\n')
    idx[name]=len(br)
json.dump(idx,open('parts_index.json','w'))
print('written',len(idx),'multi',[k for k,v in idx.items() if v>1],round(time.time()-t),'s')
