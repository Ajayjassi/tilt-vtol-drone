import re,collections
s=open('step/assembly/vtol_assembly.step',encoding='latin1').read()
i=s.find("NEXT_ASSEMBLY_USAGE_OCCURRENCE")
print(s[i-1500:i+700])
print('ITEM_DEFINED',s.count('ITEM_DEFINED_TRANSFORMATION'))
pts=set(re.findall(r"#\d+ = CARTESIAN_POINT\('',\((0\.,0\.,0\.)\)\)",s)); print(len(pts))
print('STYLED',s.count('STYLED_ITEM('), 'len',len(s)/1e6)
