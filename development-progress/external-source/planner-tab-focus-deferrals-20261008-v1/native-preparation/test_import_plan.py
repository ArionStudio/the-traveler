"""Real private import entry with mocked SSH/SCP boundaries; no native action."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
SPEC=importlib.util.spec_from_file_location('private_import',Path(__file__).with_name('import-candidate.py'))
m=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(m)

class ImportPlanTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name);self.original=m.BUILD
  self.addCleanup(setattr,m,'BUILD',self.original);m.BUILD=self.root
  self.baseline=self.root/'baseline.json';self.expected={p:'a'*64 for p in m.PROTECTED}
  self.baseline.write_text(json.dumps(self.expected))
  self.argv=['--not-after','2099-10-08T18:00:00Z','--protected-baseline',str(self.baseline)]
  self.ps=self.enterContext(patch.object(m,'ps',side_effect=AssertionError('unexpected native boundary')))
 def test_invalid_or_missing_scope_rejects_without_transport(self):
  for value in ({},dict(self.expected,foreign='a'*64),dict(self.expected,**{m.PROTECTED[0]:True})):
   self.baseline.write_text(json.dumps(value))
   with self.assertRaises(RuntimeError):m.main(self.argv)
  self.ps.assert_not_called()
 def test_expired_or_nonUTC_cutoff_rejects_without_transport(self):
  for value in ('2020-10-08T18:00:00Z','2099-10-08T18:00:00','2099-10-08T18:00:00+02:00'):
   with self.assertRaises(RuntimeError):m.main(['--not-after',value,'--protected-baseline',str(self.baseline)])
  self.ps.assert_not_called()
 def test_changed_candidate_rejects_without_transport(self):
  (self.root/'panel_worldmap.candidate.swf').write_bytes(b'changed')
  with self.assertRaisesRegex(RuntimeError,'source hash changed'):m.main(self.argv)
  self.ps.assert_not_called()
 def test_existing_plan_cannot_replay(self):
  (self.root/'native-import-plan.json').write_text('{}')
  with self.assertRaisesRegex(RuntimeError,'already planned'):m.main(self.argv)
  self.ps.assert_not_called()
 def test_guarded_one_shot_actual_flow_protects_files_and_fetches_g0_output(self):
  (self.root/'panel_worldmap.candidate.swf').write_bytes((self.original/'panel_worldmap.candidate.swf').read_bytes())
  calls=[]
  def ps(command):
   calls.append(command)
   if 'Get-Process' in command:return '0'
   if '$rows=' in command:return json.dumps(self.expected)
   if 'New-Item' in command:return ''
   if command.startswith('(Get-FileHash'):return m.EXPECTED_SOURCE_SHA256
   if command.startswith('& '):return '{}'
   raise AssertionError(command)
  gfx='C:\\WitcherMod\\verification\\g0-isolated\\tool-temp\\gfximport{FC011B3C-45CC786E-5B496086-4028C7B3}\\panel_worldmap\\panel_worldmap.gfx'
  def read(path):
   if path==m.OUTPUT:return b'CR2W-owned'
   if path==gfx:return b'CWS-owned'
   if path.endswith('receipt.json'):return b'{"Status":"exited","ExitCode":0}'
   if path.endswith('stdout.txt'):return ("Saving stripped SWF file as '"+gfx+"'").encode()
   if path.endswith('stderr.txt'):return b''
   raise AssertionError(path)
  self.ps.side_effect=ps
  with patch.object(m,'read',side_effect=read),patch.object(m.subprocess,'run') as scp,patch('builtins.print'):
   m.main(self.argv)
  self.assertEqual(scp.call_count,1)
  evidence=json.loads((self.root/'native-import-evidence.json').read_text())
  self.assertTrue(evidence['protectedOriginalFilesUnchanged']);self.assertFalse(evidence['cloneInstalled'])
  self.assertEqual(evidence['sourceSHA256'],m.EXPECTED_SOURCE_SHA256)
  before=len(calls)
  with self.assertRaisesRegex(RuntimeError,'already planned'):m.main(self.argv)
  self.assertEqual(len(calls),before)

if __name__=='__main__':unittest.main()
