"""Inspect raw annotations before JS erasure, against captured stock/accepted wrappers."""
from pathlib import Path
import re,unittest
HERE=Path(__file__).resolve().parent
STOCK=Path('/tmp/witcher-feasibility-current/ground-route-full-imports/scripts')
class NativeDeclarations(unittest.TestCase):
 def test_stock_wrapper_headers_and_one_stock_call(self):
  raw=(HERE/'planner_onboarding.ws').read_text();stock=(STOCK/'game/r4Game.ws').read_text();accepted=Path('/tmp/witcher-audit/native-storage-scanner-insertion61-20261009-v1/source/planner_checkpoint_state.ws').read_text(encoding='utf-8-sig')
  self.assertIn('event OnAfterLoadingScreenGameStart()',stock);self.assertRegex(raw,r'@wrapMethod\(CR4Game\)\s*function OnAfterLoadingScreenGameStart\(\)\s*\{')
  self.assertIn('function OnGameStarting(restored : bool) : void',accepted)
  for name in ['OnGameStarting','OnAfterLoadingScreenGameStart','OnTick']:
   header=re.search(r'@wrapMethod\(CR4Game\)\s*function '+name+r'[^\{]+\{',raw);self.assertIsNotNone(header)
   start=header.end();level=1;i=start
   while level:level+=(raw[i]=='{')-(raw[i]=='}');i+=1
   self.assertEqual(raw[start:i].count('wrappedMethod('),1)
 def test_added_events_return_implicit_bool_and_actual_popup_api(self):
  raw=(HERE/'planner_onboarding.ws').read_text()
  for match in re.finditer(r'@addMethod\(CR4IngameMenu\)\s*event \w+[^\{]+\{',raw):
   i=match.end();level=1;start=i
   while level:level+=(raw[i]=='{')-(raw[i]=='}');i+=1
   self.assertNotRegex(raw[start:i],r'\breturn\s*;')
  gui=(STOCK/'game/gui/r4guimanager.ws').read_text();self.assertRegex(gui,r'GetPopupList\(\s*out popupNames\s*:\s*array<\s*name\s*>')
  self.assertNotRegex(raw,r'@(add|wrap)Method\([^\n]+\)\s*private (?:function|event)')
if __name__=='__main__':unittest.main()
