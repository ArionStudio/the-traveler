#!/usr/bin/env python3
"""Guard the TOKEN_QUEST regression without treating quoted text as source tokens."""
import re,sys
from pathlib import Path
TOKEN=re.compile(r'//[^\r\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_][A-Za-z_0-9]*')
def identifiers(source):
    return [m.group() for m in TOKEN.finditer(source) if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',m.group())]
def rename(source):
    return TOKEN.sub(lambda m:'nativeQuest' if m.group()=='quest' else m.group(),source)
def check(source):
    assert 'quest' not in identifiers(source),'Native reserved token quest used as an identifier'
def main():
    fixture='// quest\n/* quest */\nvar quest : CJournalQuest; quest = GetEntry("quest"); var x = \'quest\';'
    changed=rename(fixture)
    assert changed=='// quest\n/* quest */\nvar nativeQuest : CJournalQuest; nativeQuest = GetEntry("quest"); var x = \'quest\';'
    check(changed)
    for source in ['var quest : CJournalQuest;', 'function f(quest : CJournalQuest) {}']:
        try:check(source)
        except AssertionError:pass
        else:raise AssertionError('Reserved declaration mutant accepted')
    here=Path(__file__).resolve().parent
    paths=[Path(p)for p in sys.argv[1:]] or [here/'planner_decision_diagnostic.ws',here.parent/'source-citation-v1/planner_source_citation.ws']
    for path in paths:check(path.read_text(encoding='utf-8-sig'));print('PASS native identifier guard '+str(path))
    print('PASS literal/comment preservation; both TOKEN_QUEST declaration mutants rejected')
if __name__=='__main__':main()
