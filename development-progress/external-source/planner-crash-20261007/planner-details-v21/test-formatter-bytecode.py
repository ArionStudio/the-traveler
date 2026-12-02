"""Verify the compiled height-argument join implicated by the native crash is absent."""
from pathlib import Path
import re, json
p=Path(__file__).resolve().parent
lines=(p/'formatter-offsets.txt').read_text().splitlines()
ops=[line.split(' ',1)[1] for line in lines]
call=next(i for i,s in enumerate(ops) if s=='callproperty QName(PackageNamespace(""),"min"), 2')
math=max(i for i,s in enumerate(ops[:call]) if s=='getlex QName(PackageNamespace(""),"Math")')
sequence=ops[math:call+1]
assert not any(re.match(r'(if\w+|jump) ',s) for s in sequence),sequence
assert re.match(r'getlocal(?: \d+|\d)$',ops[call-1]),sequence
address=lines[call].split(' ')[0][2:]
assert not [s for s in ops if re.search(r'ofs'+address+r'\b',s)]
# Symbolic signature/default encoding must remain exactly that of the existing 8-argument method.
old=(p.parent/'planner-details-v18/defaults-v15.txt').read_text().splitlines()[1:]
new=(p/'formatter-defaults.txt').read_text().splitlines()[1:]
assert old==new,(old,new)
print('Compiled height argument is a resolved local with no branch merge at Math.min; signature/defaults unchanged')
