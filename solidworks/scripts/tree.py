import re,json,sys,collections
s=open('step/assembly/vtol_assembly.step',encoding='latin1').read()
# product definitions
pdf={a:b for a,b in re.findall(r"#(\d+) = PRODUCT_DEFINITION\('design',''?,#(\d+),",s)}
form={a:b for a,b in re.findall(r"#(\d+) = PRODUCT_DEFINITION_FORMATION(?:_WITH_SPECIFIED_SOURCE)?\('[^']*','[^']*',#(\d+)",s)}
prod={a:b for a,b in re.findall(r"#(\d+) = PRODUCT\('([^']*)'",s)}
n=lambda d:prod[form[pdf[d]]]
kids=collections.OrderedDict()
for nm,p,c in re.findall(r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\(\s*'[^']*'\s*,\s*'([^']*)'\s*,\s*'[^']*'\s*,\s*#(\d+)\s*,\s*#(\d+)",s): kids.setdefault(n(p),[]).append(n(c))
json.dump(kids,open('tree.json','w'),indent=0)
for k,v in kids.items(): print(k,len(v),v[:7])
