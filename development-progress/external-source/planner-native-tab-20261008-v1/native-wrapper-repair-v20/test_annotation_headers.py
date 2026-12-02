"""Raw patch-declaration regression; never erases WS annotations/modifiers.

This guards the exact observed WCC grammar failures, not complete WS parsing or
native compilation. The captured v18 source/diagnostic remain immutable.
"""
from pathlib import Path
import hashlib,json,re
HERE=Path(__file__).resolve().parent
REPO=Path('/home/user/projects/private/the-traveler')
V18=Path('/mnt/data/user/agent-state/the-traveler/checkpoint-integration-20261008-v18-native-tab-10b0cf4f3bc8479e862189f004020cb5')
BASE=Path('/mnt/data/user/agent-state/the-traveler/checkpoint-integration-20261008-v15-persistence/compile-source-hashes.json')

def check_headers(source):
    headers=list(re.finditer(r'@wrapMethod\(\w+\)\s*([^\n]+)',source))
    for match in headers:
        if not re.match(r'function\s+[A-Za-z_]\w*\s*\(',match[1]):
            raise ValueError('Annotated wrapper requires function directly: '+match[1])
    return len(headers)

def rejects(source):
    try:check_headers(source)
    except ValueError:return True
    return False

def main():
    old=(V18/'source/planner_native_tab.ws').read_text(encoding='utf-8-sig')
    log=(V18/'compile-checkpoint-integration-v18-native-tab-stdout.txt').read_text(encoding='utf-8-sig')
    new=(HERE/'planner_native_tab.ws').read_text()
    assert "[18]: syntax error, unexpected TOKEN_PRIVATE, expecting TOKEN_FUNCTION, near 'private'" in log
    assert old.splitlines()[17]=='private function DefineMenuStructure() : void'
    assert rejects(old),'Captured actual WCC-rejected header must fail this raw gate'
    assert check_headers(new)==2,'Both annotation wrappers must be checked before lowering'
    assert rejects(new.replace('function DefineMenuStructure()','private function DefineMenuStructure()'))
    assert rejects(new.replace('function OnRequestMenu(','event OnRequestMenu('))
    header_repair=Path('/mnt/data/user/agent-state/the-traveler/checkpoint-integration-20261008-v19-native-tab-80c12fb10c164355a47119cd34b25bc0/source/planner_native_tab.ws').read_text(encoding='utf-8-sig')
    assert header_repair==old.replace('private function DefineMenuStructure()','function DefineMenuStructure()').replace('event OnRequestMenu(','function OnRequestMenu('),'Archived v19 header repair must change only two declaration headers'
    baseline=json.loads(BASE.read_text());total=0
    for path,expected in baseline.items():
        raw=(REPO/path).read_bytes();assert hashlib.sha256(raw).hexdigest()==expected,path
        total+=check_headers(raw.decode('utf-8-sig'))
    assert total>0,'Official v15 accepted annotation examples must be checked'
    native=Path('/tmp/witcher-feasibility-current/ground-route-full-imports/scripts/game/gui/menus/commonMenu.ws').read_text()
    assert re.search(r'private\s+function\s+DefineMenuStructure\s*\(',native)
    assert re.search(r'event\s+OnRequestMenu\s*\(',native)
    result={'checks':9,'capturedV18ParserFailureRejected':True,'all21NativeCompiledBaselineHashesPreserved':True,'acceptedBaselineWrapperHeadersChecked':total,'archivedV19OnlyTwoHeaderTokensChanged':True,'nativeCompilationVerified':False,'fullWitcherScriptGrammarVerified':False,'sourceSHA256':hashlib.sha256(new.encode()).hexdigest()}
    (HERE/'annotation-tests.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
