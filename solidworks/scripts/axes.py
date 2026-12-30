import re,sys
def cyls(n):
    s=open(f'parts/{n}.step',encoding='latin1').read(); E=dict(re.findall(r'(?m)^#(\d+) = ((?:.|\n)*?);\n',s)); out=set()
    num=lambda i:tuple(round(float(x),3) for x in re.search(r"\(([-\d.E+, \n]+)\)\)",E[i]).group(1).replace('\n','').split(','))
    for i,e in E.items():
        k=re.match(r"(CYLINDRICAL|SPHERICAL)_SURFACE\('',#(\d+),([\d.E+-]+)\)",e)
        if k:
            a=re.findall(r'#(\d+)',E[k.group(2)]); out.add((k.group(1)[:3],round(float(k.group(3)),3),num(a[0]),num(a[1])))
    return sorted(out)
for n in sys.argv[1:]:
    c=cyls(n); print(n,len(c)); [print('   ',x) for x in c[:9]]
