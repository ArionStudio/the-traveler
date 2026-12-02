"""Raw-source gate for observed native WCC wrapper/event constraints.

Preserves failed v19 and validates declarations/body shape BEFORE behavioral
lowering. It does not claim a complete REDengine parser or native compile pass.
"""
from pathlib import Path
import hashlib,importlib.util,json,re
HERE=Path(__file__).resolve().parent
V19=Path('/mnt/data/user/agent-state/the-traveler/checkpoint-integration-20261008-v19-native-tab-80c12fb10c164355a47119cd34b25bc0')
spec=importlib.util.spec_from_file_location('behavior',HERE/'test_native_tab.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)

def gate(source):
 for annotation in re.finditer(r'@wrapMethod\([^\n]+\)\s*function\s+(\w+)\s*\(',source):
  if len(re.findall(r'\bwrappedMethod\s*\(',t.body(source,annotation[1])))!=1:raise ValueError('Require one original call reference per owned wrapper')
 for event in re.finditer(r'@addMethod\([^\n]+\)\s*event\s+(\w+)\s*\(',source):
  if re.search(r'\breturn\s*;',t.body(source,event[1])):raise ValueError('Implicit Bool native event cannot bare return')

def main():
 old=(V19/'source/planner_native_tab.ws').read_text(encoding='utf-8-sig');current=(HERE/'planner_native_tab.ws').read_text()
 log=(V19/'compile-checkpoint-integration-v19-native-tab-stdout.txt').read_text(encoding='utf-8-sig')
 assert "[158]: Unable to convert from 'void' to 'Bool'" in log
 assert all(f"[{n}]: Could not find function 'wrappedMethod'" in log for n in [69,76,77,92,93])
 assert "[68]: Could not find function 'wrappedMethod'" not in log
 assert len(re.findall(r'\bwrappedMethod\s*\(',t.body(old,'OnRequestMenu')))==6
 for rejected in [old,current.replace('wrappedMethod(MenuName, forwardState);','wrappedMethod(MenuName, forwardState);\nwrappedMethod(MenuName, forwardState);'),current.replace('if (requestId > 0 && requestId > travelerPlannerTabReadRequest)','if (requestId <= 0) return;\nif (requestId > 0 && requestId > travelerPlannerTabReadRequest)')]:
  try:gate(rejected)
  except ValueError:pass
  else:raise AssertionError('Raw native-rejected shape survived')
 gate(current)
 assert t.body(old,'DefineMenuStructure')==t.body(current,'DefineMenuStructure')
 for name in t.NAMES:
  if name not in ['OnRequestMenu','OnPlannerReleaseDestination']:assert t.body(old,name)==t.body(current,name),name
 r={'checks':8,'capturedV19CompilerDiagnosticsVerified':True,'singleOriginalCallReference':True,'newEventBareReturnRemoved':True,'allOtherNativeMethodBodiesUnchanged':True,'nativeCompilationVerified':False,'sourceSHA256':hashlib.sha256(current.encode()).hexdigest()};(HERE/'wrapper-tests.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
if __name__=='__main__':main()
