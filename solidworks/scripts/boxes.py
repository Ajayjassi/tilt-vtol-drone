import re,json,numpy as np
o={}
for n in json.load(open('masses.json')):
    s=open(f'parts/{n}.step',encoding='latin1').read()
    P={a:b for a,b in re.findall(r"#(\d+) = CARTESIAN_POINT\('',\(([^)]*)\)",s)}
    ids=re.findall(r"VERTEX_POINT\('',#(\d+)\)",s); ids=ids if len(ids)>7 else list(P)
    q=np.array([[float(v) for v in P[i].replace('\n','').split(',')] for i in ids if P[i].count(',')==2]); o[n]=[round(float(v),1) for v in (*q.min(0),*q.max(0))]
json.dump(o,open('boxes.json','w'))
