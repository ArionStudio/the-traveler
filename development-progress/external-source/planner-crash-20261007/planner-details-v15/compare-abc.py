from pathlib import Path
import re,json
p=Path(__file__).resolve().parent
v9=Path('/tmp/witcher-audit/planner-details-v11/abc-review-v9/scripts')
v15=p/'abc-review/scripts'
def clean(s):return '\n'.join(line.strip() for line in s.splitlines() if line.strip())
a={str(x.relative_to(v9)):clean(x.read_text()) for x in v9.rglob('*.pcode')}
b={str(x.relative_to(v15)):clean(x.read_text()) for x in v15.rglob('*.pcode')}
changed=[k for k in a.keys()&b.keys() if a[k]!=b[k]]
mapkey='red/game/witcher3/menus/worldmap/MapMenu.pcode'
def methods(s):
 result={}
 for m in re.finditer(r'(?:public|protected|private) (?:override )?function (?:(get|set) )?(\w+)\(',s):
  end=s.index('end ; method',m.end())+len('end ; method')
  result[(m.group(1)+' ' if m.group(1) else '')+m.group(2)]=s[m.start():end]
 return result
def normalize(s):
 labels={}
 s='\n'.join(line for line in s.splitlines() if not line.strip().startswith('debug'))
 return re.sub(r'ofs[0-9a-fA-F]+',lambda match:labels.setdefault(match.group(),f'label{len(labels)}'),s)
ma,mb=methods(a[mapkey]),methods(b[mapkey])
changes=[k for k in ma.keys()&mb.keys() if normalize(ma[k])!=normalize(mb[k])]
(p/'v9-v15-methods').mkdir(exist_ok=True)
for name in changes:
 (p/'v9-v15-methods'/('v9-'+name.replace(' ','_')+'.pcode')).write_text(normalize(ma[name]))
 (p/'v9-v15-methods'/('v15-'+name.replace(' ','_')+'.pcode')).write_text(normalize(mb[name]))
# Constructor's added flag initializer is own code; check native sequence after superclass construction.
ca=normalize(ma['MapMenu']);cb=normalize(mb['MapMenu'])
assert 'constructsuper 0' in ca
result={'v9ScriptCount':len(a),'v15ScriptCount':len(b),'addedScripts':sorted(b.keys()-a.keys()),'removedScripts':sorted(a.keys()-b.keys()),'changedScripts':changed,'unchangedScripts':len(a.keys()&b.keys())-len(changed),'v9MethodCount':len(ma),'v15MethodCount':len(mb),'addedMapMethods':sorted(mb.keys()-ma.keys()),'changedMapMethods':sorted(changes),'nativeMapConstructorAfterSuperIdentical':ca[ca.index('constructsuper 0'):]==cb[cb.index('constructsuper 0'):],'anonymousIndicesV9':re.findall(r'newfunction (\d+)',ma['tryShowingAPinFromList']),'anonymousIndicesV15':re.findall(r'newfunction (\d+)',mb['tryShowingAPinFromList']),'comparison':'Fully qualified script/trait identity; resolved symbolic property/method targets; ignore debug metadata and normalize branch offsets by first occurrence'}
(p/'abc-comparison-v9-v15.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
