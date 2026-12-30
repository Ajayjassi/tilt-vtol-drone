import re,json,collections,ast
src=open('src/blendcolour.py').read(); ns={}; exec(compile(ast.parse(src),'c','exec'),ns); COL=ns['COL']
srgb=lambda k:[min(1,q**(1/2.2)) for q in COL[k][0]]
masses=json.load(open('masses.json')); out={}; amb=collections.Counter()
for n in masses:
    s=re.sub(r"\s+","",open(f"parts/{n}.step",encoding="latin1").read()); m=re.search(r"COLOUR_RGB\('',([\d.E+-]+),([\d.E+-]+),([\d.E+-]+)\)",s)
    if m: c=[float(x) for x in m.groups()]
    else:
        p=re.search(r"DRAUGHTING_PRE_DEFINED_COLOUR\('(\w+)'\)",s).group(1); c={'white':[1]*3,'black':[0]*3,'red':[1,0,0]}[p]
    r=sorted(COL,key=lambda k:sum((a-b)**2 for a,b in zip(srgb(k),c))); d=sum((a-b)**2 for a,b in zip(srgb(r[0]),c))
    same=[k for k in r if COL[k][0]==COL[r[0]][0]]
    out[n]='prop' if 'propeller' in n else r[0]
    if len(same)>1 or d>1e-4: amb[(tuple(same),round(d,5))]+=1
json.dump(out,open('keys.json','w'),indent=0); g=collections.defaultdict(list)
for n,k in out.items(): g[k].append(n)
for k,v in g.items(): print(k,COL[k],len(v),v[:5],set(masses[n][1][:26] for n in v[:40]) if len(v)<60 else '')
print('ambiguous',amb)
