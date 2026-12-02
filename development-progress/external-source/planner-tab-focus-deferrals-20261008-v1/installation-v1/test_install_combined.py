"""Actual wrapper+audited Installer, all SFTP/process effects mocked in memory."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
SPEC=importlib.util.spec_from_file_location('combined_install',Path(__file__).with_name('install-combined.py'));m=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(m)
import test_deploy as fake

class Runner(fake.Runner):
 def __enter__(self):return self
 def __exit__(self,*args):pass

class CombinedTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.runner=Runner()
  self.factory=self.enterContext(patch.object(m,'DesktopRunner',return_value=self.runner));self.enterContext(patch('builtins.print'))
  self.manifest=m.pinned_json('manifest.json',m.MANIFEST_SHA)
  self.deps=m.pinned_json('source-dependencies.json',m.DEPENDENCIES_SHA)['dependencies']
  stage=Path('/tmp/witcher-audit/checkpoint-integration-20261008-v24-deferral-bridge-9e7b070d0ebc42ef89f2ed635094b125/source')
  for row in self.deps:self.runner.sftp.files[m.deploy.CLONE_ROOT+'/'+row['path']]=(stage/Path(row['path']).name).read_bytes()
  arc=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008')
  self.runner.sftp.files[m.deploy.CLONE_ROOT+'/workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf']=(arc/'deploy-v9/00.installed-readback').read_bytes()
  self.runner.sftp.files[m.deploy.CLONE_ROOT+'/LocalEditorStringDataBaseW3_UTF8_mod.db']=(arc/'deploy-v5/03.installed-readback').read_bytes()
  self.args=['--not-after','2099-10-08T19:00:00Z','--evidence-dir',str(self.root/'attempt')]
 def test_actual_five_file_install_and21_dependency_before_after_with_exact_backups(self):
  before={r['path']:self.runner.sftp.files[m.deploy.CLONE_ROOT+'/'+r['path']] for r in self.deps}
  m.main(self.args)
  state=json.loads((self.root/'attempt/installation.json').read_text());self.assertTrue(state['complete'])
  self.assertEqual(len(state['dependencyBefore']),21);self.assertEqual(state['dependencyBefore'],state['dependencyAfter'])
  self.assertEqual(len(self.runner.sftp.swaps),5)
  receipt=json.loads((self.root/'attempt/deployment/receipt.json').read_text())
  self.assertTrue(receipt['complete']);self.assertEqual(sum(row['backup']is not None for row in receipt['files']),2)
  for row in self.manifest['files']:
   self.assertEqual(self.runner.sftp.files[m.deploy.CLONE_ROOT+'/'+row['path']],Path(row['source']).read_bytes())
  for path,data in before.items():self.assertEqual(self.runner.sftp.files[m.deploy.CLONE_ROOT+'/'+path],data)
 def test_changed_existing_dependency_blocks_all_uploads(self):
  self.runner.sftp.files[m.deploy.CLONE_ROOT+'/'+self.deps[0]['path']]=b'changed'
  with self.assertRaisesRegex(ValueError,'source dependency changed'):m.main(self.args)
  self.assertFalse(self.runner.sftp.uploads);self.assertFalse(self.runner.sftp.swaps)
 def test_changed_baseline_redswf_blocks_all_uploads_and_keeps_newfiles_absent(self):
  self.runner.sftp.files[m.deploy.CLONE_ROOT+'/workspace/gameplay/gui_new/swf/worldmap/panel_worldmap.redswf']=b'changed'
  with self.assertRaisesRegex(ValueError,'baseline SHA256'):m.main(self.args)
  self.assertFalse(self.runner.sftp.uploads)
 def test_live_editor_blocks_before_all_source_reads_and_uploads(self):
  self.runner.statuses=[[{'pid':13460}]]
  with self.assertRaisesRegex(RuntimeError,'closed'):m.main(self.args)
  self.assertFalse(self.runner.sftp.batches);self.assertFalse(self.runner.sftp.uploads)
 def test_expired_plan_rejects_before_connection_or_reservation(self):
  with self.assertRaisesRegex(ValueError,'expired'):m.main(['--not-after','2020-10-08T19:00:00Z','--evidence-dir',str(self.root/'expired')])
  self.factory.assert_not_called();self.assertFalse((self.root/'expired').exists())
 def test_pinned_manifest_rejects_tampering_before_connection(self):
  with patch.object(m,'MANIFEST_SHA','0'*64):
   with self.assertRaisesRegex(ValueError,'plan changed'):m.main(self.args)
  self.factory.assert_not_called();self.assertFalse((self.root/'attempt').exists())
 def test_uncertain_swap_retains_immutable_attempt_and_cannot_repeat(self):
  self.runner.sftp.fail_swap=m.deploy.CLONE_ROOT+'/'+self.manifest['files'][0]['path']
  with self.assertRaises(EOFError):m.main(self.args)
  n=len(self.runner.sftp.uploads);calls=self.factory.call_count
  state=json.loads((self.root/'attempt/installation.json').read_text());self.assertFalse(state['complete'])
  with self.assertRaises(FileExistsError):m.main(self.args)
  self.assertEqual(len(self.runner.sftp.uploads),n);self.assertEqual(self.factory.call_count,calls)

if __name__=='__main__':unittest.main()
