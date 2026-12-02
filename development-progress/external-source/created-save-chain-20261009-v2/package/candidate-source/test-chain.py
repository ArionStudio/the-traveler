"""Offline actual cold24 history plus focused chained selection fences; no Windows."""
import copy,json,sys,tempfile,unittest,hashlib,ast
from pathlib import Path
from datetime import datetime,timezone
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
RUNNER=HERE.parents[1]
PACKAGE=Path(sys.argv[1]) if len(sys.argv)>1 and not sys.argv[1].startswith('-') else Path('/tmp/witcher-audit/created-save-chain-20261009-v3')
if len(sys.argv)>1 and not sys.argv[1].startswith('-'):del sys.argv[1]
sys.path[:0]=[str(PACKAGE),str(RUNNER)]
import created_save_chain as chain
import created_save_load as load
import isolated_relaunch as cold
D=Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/cold-created-save-3d3cded1d1be4a67878d2053f8c25f07')
class Chain(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.out=Path(cls.temp.name)/'selection.json'
  cls.value=chain.prepare_chain(D/'lifecycle',D/'lifecycle/1791556266097486269-0123-isolated-start-complete.json',D/'cold-restart-inputs.json',cls.out)
  ctx=json.loads((D/'lifecycle'/load.CONTEXT).read_text());cls.m=load.p.profile.validated_manifest(ctx['manifest']);cls.context=ctx
  restart=json.loads((D/'cold-restart-inputs.json').read_text());closed=restart['closedSession'];prior=ctx['selection'];target=cls.m['saveRoot']+'/'+prior['createdSave']['name']
  cls.history=(prior,closed,restart['closeResult'],target,ctx['spec'])
  process={k:ctx['owner'][k]for k in ('pid','startedUtc','executable','executableSHA256')}
  close=cold.close_evidence(cls.m,closed,restart['closeResult'],dict(ok=True,editorProcesses=[]),observed_at=datetime.now(timezone.utc))
  cls.spec=dict(previousProcess=process,closedSession=closed,normalClose=close,profileFiles=ctx['spec']['profileFiles'])
  cls.current=ctx['profile']
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def test_actual_history_is_preserved_and_new_process_can_load_exact_same_file(self):
  self.assertEqual(self.value['originalSelection'],self.context['selection']);self.assertEqual(self.value['previousIdentity']['pid'],24264)
  self.assertEqual(self.spec['previousProcess']['pid'],12368)
  self.assertEqual(load.validate_selection(self.value,self.m,self.spec,self.current),self.history[3])
  self.assertFalse(self.value['nativeAcceptedPhase4']);self.assertFalse(self.value['diskDurabilityVerified'])
 def test_original_selection_cannot_be_rebound_to_new_pid(self):
  with self.assertRaises(ValueError):load.validate_selection(self.value['originalSelection'],self.m,self.spec,self.current)
 def test_new_close_identity_state_and_result_are_exact(self):
  with patch.object(chain,'_history',return_value=self.history):
   for field in ('pid','state','result','forced','absence'):
    spec=copy.deepcopy(self.spec)
    if field=='pid':spec['previousProcess']['pid']+=1
    elif field=='state':spec['closedSession']['state']='project_open'
    elif field=='result':spec['normalClose']['resultSHA256']='f'*64
    elif field=='forced':spec['normalClose']['forcedTermination']=True
    else:spec['normalClose']['editorAbsentObserved']=False
    with self.subTest(field=field),self.assertRaises(ValueError):load.validate_selection(self.value,self.m,spec,self.current)
 def test_same_inventory_exact_hash_and_membership_required(self):
  with patch.object(chain,'_history',return_value=self.history):
   for kind in ('hash','missing','extra'):
    current=copy.deepcopy(self.current)
    if kind=='hash':next(r for r in current['files'] if r['path'].endswith(self.value['createdSave']['name']))['sha256']='f'*64
    elif kind=='missing':current['files']=[r for r in current['files']if not r['path'].endswith(self.value['createdSave']['name'])]
    else:current['files'].append(dict(path='gamesaves/foreign.sav',sha256='f'*64,bytes=1,regular=True,reparsePoint=False))
    with self.subTest(kind=kind),self.assertRaises(ValueError):load.validate_selection(self.value,self.m,self.spec,current)
 def test_original_fields_cannot_be_changed_or_added(self):
  with patch.object(chain,'_history',return_value=self.history):
   for key in ('previousIdentity','nativeAcceptedPhase4','createdSave','extra'):
    value=copy.deepcopy(self.value)
    if key=='previousIdentity':value[key]['pid']=12368
    elif key=='createdSave':value[key]['sha256']='f'*64
    else:value[key]=True
    with self.subTest(key=key),self.assertRaises(ValueError):load.validate_selection(value,self.m,self.spec,self.current)
 def test_context_or_loaded_or_restart_or_attachment_pin_changed_rejects(self):
  for key in self.value['priorEvidence']:
   value=copy.deepcopy(self.value);value['priorEvidence'][key]['sha256']='f'*64
   with self.subTest(key=key),self.assertRaises(ValueError):chain._history(value,self.m)
 def test_historical_loaded_result_requires_native_success_and_exact_name(self):
  actual=chain._read_pin
  for patch_loaded in ({'nativeLoadVerified':False},{'state':'fixture_load_started'},{'loadedSavePath':'C:/foreign.sav'}):
   def read(pin):
    value,raw=actual(pin)
    if pin==self.value['priorEvidence']['loaded']:value.update(patch_loaded)
    return value,raw
   with patch.object(chain,'_read_pin',side_effect=read),self.subTest(patch=patch_loaded),self.assertRaises(ValueError):chain._history(self.value,self.m)
 def test_chain_publication_is_create_new_no_replay(self):
  with self.assertRaises(FileExistsError):chain.prepare_chain(D/'lifecycle',D/'lifecycle/1791556266097486269-0123-isolated-start-complete.json',D/'cold-restart-inputs.json',self.out)
 def test_composition_preserves_exact_v3_loader_and_eight_overlay_remainder(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('chain_composer',HERE/'compose.py');composer=importlib.util.module_from_spec(spec);spec.loader.exec_module(composer)
  for name in ('lifecycle.py','created_save_loader.py','isolated_cold_prepare.py'):
   self.assertEqual((PACKAGE/name).read_bytes(),(composer.V3/name).read_bytes())
  source=(PACKAGE/'isolated_relaunch.py').read_text();tree=ast.parse(source)
  fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='validate_recorded_relaunch_attachment')
  lines=source.splitlines(keepends=True);helper=''.join(lines[fn.lineno-1:fn.end_lineno])
  baseline=composer.EIGHT.read_text();base_tree=ast.parse(baseline)
  old=next(n for n in base_tree.body if isinstance(n,ast.FunctionDef)and n.name=='_relaunch_attachment')
  body=''.join(baseline.splitlines(keepends=True)[old.lineno-1:old.end_lineno])
  restored=helper.replace('def validate_recorded_relaunch_attachment(m,spec,owner,proof,profile_observation,binding,stored):','def _relaunch_attachment(evidence_dir,m,spec,owner,proof,profile_observation):')
  restored=restored.replace('    from lifecycle import PROJECT,FIXTURE,validate_session\n','    from lifecycle import PROJECT,FIXTURE,validate_session\n    directory=Path(evidence_dir)\n    binding,_=bootstrap.bounded_json(directory/\'isolated-relaunch-attachment.json\')\n    stored,_=bootstrap.bounded_json(directory/\'session.json\')\n')
  restored=restored.replace('    return stored,binding','    return directory,stored,binding')
  self.assertEqual(restored,body)
  before='    if c.session.get("createdSaveLoadSHA256"):\n        from created_save_load import adopt_bound\n        return adopt_bound(c)\n    return c'
  remainder=source[:source.index('\n\ndef validate_recorded_relaunch_attachment')]
  self.assertEqual(remainder.replace(before,'    return c'),baseline)
 def test_regular_evidence_and_bounded_reads_required(self):
  p=Path(self.temp.name)/'tiny';p.write_bytes(b'123')
  with self.assertRaises(ValueError):chain._raw(p,2)
  link=Path(self.temp.name)/'link';link.symlink_to(p)
  with self.assertRaises(ValueError):chain._pin(link)
if __name__=='__main__':unittest.main()
