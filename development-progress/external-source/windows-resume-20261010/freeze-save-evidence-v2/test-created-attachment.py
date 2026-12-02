"""Actual v12 historical attachment/broker checks; fake OS boundaries only."""
import sys,json,copy,unittest
from pathlib import Path
V12=Path('/mnt/data/user/agent-state/the-traveler/created-save-success-v12')
REPO=Path('/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
sys.path[:0]=[str(V12),str(REPO)]
import bootstrap_chain
bootstrap_chain.load_private_modules(V12)
import isolated_persistence as p,isolated_relaunch as cold,created_save_load as created
import test_isolated_cold_persistence as prior
class CreatedAttachment(unittest.TestCase):
 def setUp(self):
  self.fixture=prior.ColdPersistence();self.fixture.setUp();self.addCleanup(self.fixture.doCleanups);self.addCleanup(self.fixture.tearDown)
 def bind_context(self):
  q=self.fixture
  # The test concerns hash/session compatibility, not a proof of prior Save IO.
  context=dict(schemaVersion=1,manifest=q.manifest,spec=q.spec,owner=q.owner,proof=q.cold_proof,profile=q.historical_profile,selection={'kind':'test-placeholder-not-used-for-load'})
  (q.life.directory/created.CONTEXT).write_text(json.dumps(context))
  q.life.session['createdSaveLoadSHA256']=p.digest(context);q.life.persist()
  created._context(q.life)
  return context
 def test_created_save_binding_survives_new_warm_broker_authority(self):
  self.bind_context();q=self.fixture
  broker=q.construct();broker._cold_authority()
  self.assertFalse(q.life.session['isolatedSaveTrialAuthorized'])
  self.assertEqual(q.inputs(),[])
 def test_changed_stored_created_hash_is_rejected_before_warm_input(self):
  self.bind_context();q=self.fixture;broker=q.construct()
  stored=copy.deepcopy(q.life.session);stored['createdSaveLoadSHA256']='e'*64
  (q.life.directory/'session.json').write_text(json.dumps(stored))
  with self.assertRaises(Exception):broker._cold_authority()
  self.assertEqual(q.inputs(),[])
 def test_changed_context_bytes_are_rejected_by_existing_binding_reader(self):
  context=self.bind_context();q=self.fixture;context['selection']['kind']='changed'
  (q.life.directory/created.CONTEXT).write_text(json.dumps(context))
  with self.assertRaises(ValueError):created._context(q.life)
  self.assertEqual(q.inputs(),[])
if __name__=='__main__':unittest.main()
