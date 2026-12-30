import openpyxl,json,re
w=openpyxl.load_workbook('src/parts_list.xlsx',data_only=True); names=list(json.load(open('parts_index.json')))
strip=lambda n:re.sub(r'_[RL]$','',n); info={}
for r in list(w['Made parts'].iter_rows(values_only=True))[1:]:
    if r[0]: info[r[0]]=(r[6],r[3])
for r in list(w['Bought parts'].iter_rows(values_only=True))[1:]:
    if r[0]: info[r[0]]=(r[4],r[2] or 'bought')
for r in list(w['Hardware'].iter_rows(values_only=True))[1:]:
    if r[0] and r[3]:
        for n in r[3].split(', '): info[n]=(r[4]/r[1],f'{r[0]} {r[2]}')
out={n:info.get(n) or info.get(strip(n)) for n in names}
miss=[n for n,v in out.items() if not v or not v[0]]
print('missing',len(miss),miss[:30]); print('sum g',round(sum(v[0] for v in out.values() if v and v[0]),1))
json.dump(out,open('masses.json','w'),indent=0)
