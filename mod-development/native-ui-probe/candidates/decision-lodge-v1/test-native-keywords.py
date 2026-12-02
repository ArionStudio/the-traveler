#!/usr/bin/env python3
"""Guard native reserved declaration regressions without treating quoted text as source tokens."""
import re,sys
from pathlib import Path
TOKEN=re.compile(r'//[^\r\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_][A-Za-z_0-9]*')
def identifiers(source):
    return [m.group() for m in TOKEN.finditer(source) if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',m.group())]
def rename(source):
    return TOKEN.sub(lambda m:{'quest':'nativeQuest','parent':'parentQuest'}.get(m.group(),m.group()),source)
# quest/parent: official patch compile errors; state: existing WCC regression;
# new and language control/declaration words: actual stock native syntax.
RESERVED=set('quest parent state new delete class struct enum function event var const import final public protected private saved optional out exec latent entry timer autobind editable abstract static extends default if else for while do switch case break continue return true false NULL this super'.split())
def declarations(source):
    code=TOKEN.sub(lambda m:' ' if m.group().startswith(('//','/*','"',"'")) else m.group(),source)
    names=[]
    for m in re.finditer(r'\bvar\s+([A-Za-z_][\w\s,]*)\s*:',code):names.extend(n.strip()for n in m[1].split(','))
    for m in re.finditer(r'\bfunction\s+\w+\s*\(([^)]*)\)',code):
        names.extend(re.findall(r'(?:^|,)\s*(?:(?:optional|out)\s+)*(\w+)\s*:',m[1]))
    return names
def check(source):
    for token in TOKEN.findall(source):
        if token.startswith("'"):
            # Empty CName is the stock sentinel used by compiled endpoint readers.
            assert re.fullmatch(r"'[A-Za-z0-9_]*'",token),'Invalid native name literal: '+token
    invalid=set(declarations(source))&RESERVED
    assert not invalid,'Native reserved identifiers: '+str(sorted(invalid))
def main():
    fixture='// quest\n/* quest */\nvar quest : CJournalQuest; quest = GetEntry("quest"); var x = \'quest\';'
    changed=rename(fixture)
    assert changed=='// quest\n/* quest */\nvar nativeQuest : CJournalQuest; nativeQuest = GetEntry("quest"); var x = \'quest\';'
    check(changed)
    check("var pin : name = ''; if (pin == '') return;")
    assert rename('var parent : CJournalQuest; var x = "parent"; // parent') == 'var parentQuest : CJournalQuest; var x = "parent"; // parent'
    for keyword in ['quest','parent','state','new']:
      for source in [f'var {keyword} : CJournalQuest;', f'function f({keyword} : CJournalQuest) {{}}']:
        try:check(source)
        except AssertionError:pass
        else:raise AssertionError('Reserved declaration mutant accepted')
    for bad in ["'STORY - Chapter 3'", "'Q310 Gather Lodge'", "'line\nname'"]:
        try:check('var tag : name = '+bad+';')
        except AssertionError:pass
        else:raise AssertionError('Invalid native name literal accepted')
    here=Path(__file__).resolve().parent
    paths=[Path(p)for p in sys.argv[1:]] or [here/'planner_decision_diagnostic.ws',here.parent/'source-citation-v1/planner_source_citation.ws']
    for path in paths:
        source=path.read_text(encoding='utf-8-sig');check(source);print('PASS native identifier guard '+str(path));print('AUDITED '+', '.join(sorted(set(declarations(source)))))
    print('PASS three invalid native name literal mutants rejected')
    print('PASS literal/comment preservation; eight quest/parent/state/new declaration mutants rejected')
if __name__=='__main__':main()
