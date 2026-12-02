import copy,json,hashlib,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;REPO=Path('/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner')
sys.path.insert(0,str(REPO));sys.path.insert(0,str(HERE))
import bootstrap_chain
bootstrap_chain.load_private_modules(HERE)
import created_save_success as s,created_save_load as load,created_save_chain as chain
sha=lambda b:hashlib.sha256(b).hexdigest()
def row(name,data):return dict(name=name,bytes=len(data),sha256=sha(data),mtimeTicks=1)
class Success(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  self.m=dict(operationId='a'*32,saveRoot='C:/owned/gamesaves');self.identity=dict(pid=42,startedUtc='2026-10-10T12:00:00Z',hwnd=72)
  self.old=[row('baseline.sav',b'old')];self.created=row('ManualSave_new.sav',b'new checkpoint');self.rows=self.old+[self.created,row('ManualSave_new.json',b'{}')]
  self.before=dict(schemaVersion=1,sourceToken=load.p.SOURCE_TOKEN,token=123,sessionToken=99,operationId=self.m['operationId'],manifestSHA256=load.p.profile.fingerprint(self.m),identity=self.identity,personalBefore=load.p.signature([row('personal.sav',b'personal')]),ownedBefore=load.p.signature(self.old),ownedBeforeRows=self.old,authorizationSHA256='b'*64,slot=-1,phase='armed')
  def receipt(stage,phase,name='',lock='true'):
   return dict(schema='1',source_token=load.p.SOURCE_TOKEN,request='123',operation='a'*32,external_proof='b'*64,session='99',stage=stage,phase=str(phase),reason='',lock_owned=lock,pause_owned='true',native_filesystem_verified='false',created_filename=name,slot='7' if name else '-1')
  self.receipt=receipt;self.before['receipt']=receipt('armed',1)
  prefix=('header '+('x'*150)+'\n').encode();self.before['logCursor']=dict(generation=0,offset=len(prefix),partial='',head_length=128,head=sha(prefix[:128]))
  terminal=receipt('save_completed',4,'ManualSave_new')
  emit=lambda r:'TRAVELER_PERSISTENCE|'+'|'.join(k+'='+v for k,v in r.items())
  lines=[emit(receipt('save_submitted',2,lock='false')),emit(receipt('save_started',3,lock='false')),'[Script_Savegame] OnSaveStarted SGT_Manual',"[Session] Saving session dump to 'ManualSave_new'",emit(receipt('save_native_completed_waiting_list',7)),'[Script_Savegame] OnSaveCompleted SGT_Manual true',emit(terminal)]
  self.raw=prefix+('\n'.join(lines)+'\n').encode()
  self.state=dict(self.before,phase='save_completed',receipt=terminal,createdNativeName='ManualSave_new',createdNativeSlot=7,createdSave=self.created)
  self.reservation=dict(stage='save',token=123,command='traveler_isolated_persistence_save(123)',identity=self.identity,inputIds=['c'*32,'d'*32])
  self.result=dict(state='native_stage_observed',stage='save_completed',receipt=terminal,personalIntegrityVerified=True)
  self.inspection=dict(process=self.identity,nativeLog=self.raw.decode(),nativeLogPath='C:/owned/bin/editor.log',nativeLogSnapshot=self.snapshot(self.raw),personal=dict(source=load.p.save_snapshot.SOURCE,files=[row('personal.sav',b'personal')]),owned=dict(source=self.m['saveRoot'],files=self.rows))
  self.typed=dict(id='c'*32,ok=True,inputDispatched=True);self.entered=dict(id='d'*32,ok=True,inputDispatched=True)
  self.files=self.root/'files';self.files.mkdir();(self.files/'ManualSave_new.sav').write_bytes(b'new checkpoint');(self.files/'ManualSave_new.json').write_bytes(b'{}')
  self.process=dict(self.identity,executable='C:/owned/editor.exe');self.spec=dict(previousProcess=self.process,closedSession=dict(self.identity,state='closed'),normalClose=dict(state='closed',cleanCloseVerified=True,forcedTermination=False,editorAbsentObserved=True,previousProcess=self.process,operationId=self.m['operationId'],manifestSHA256=load.p.profile.fingerprint(self.m)),profileFiles=self.profile_rows())
  self.current=dict(files=self.profile_rows())
 def profile_rows(self):return [dict(path='gamesaves/'+r['name'],bytes=r['bytes'],sha256=r['sha256'],regular=True,reparsePoint=False)for r in self.rows]
 def snapshot(self,raw):return dict(sourcePath='C:/owned/bin/editor.log',sourceBytesBefore=len(raw),sourceBytesAfter=len(raw),capturedBytes=len(raw),capturedSHA256=sha(raw),headerSHA256=sha(raw[:128]),headerVerifiedAfterRead=True,completeAtReadStart=True,fullCurrentFileClaimed=True,filteredText=False,sourceAtomicityVerified=False)
 def prepare(self):
  names=['beforeSave','state','reservation','saveResult','inspection','nativeLog','typed','entered'];values=[self.before,self.state,self.reservation,self.result,self.inspection,self.raw,self.typed,self.entered];paths=[]
  for name,value in zip(names,values):
   path=self.root/(name+'.json');path.write_bytes(value if isinstance(value,bytes)else json.dumps(value).encode());paths.append(path)
  out=self.root/('out'+str(len(list(self.root.glob('out*'))))+'.json')
  return s.prepare_successful(*paths,self.files,out)
 def validate(self,value):return load.validate_selection(value,self.m,self.spec,self.current)
 def test_phase4_routes_real_dispatch_to_exact_created_file(self):
  value=self.prepare();self.assertEqual(self.validate(value),'C:/owned/gamesaves/ManualSave_new.sav');self.assertFalse(value['diskDurabilityVerified'])
 def test_phase6_retains_save_evidence_without_claiming_cold_restoration(self):
  self.state.update(phase='restoration_matched',receipt=self.receipt('restoration_matched',6,'ManualSave_new'));value=self.prepare();self.assertEqual(value['nativeMemoPhase'],6);self.validate(value);self.assertFalse(value['checkpointRestorationVerified'])
 def test_unknown_phase_is_never_promoted(self):
  self.state['phase']='unknown'
  with self.assertRaises(ValueError):self.prepare()
 def test_original_failed_semantics_dispatch_unchanged(self):
  with patch.object(load,'_original_validate_selection',return_value='old')as old:self.assertEqual(load.validate_selection({'kind':'observed_created_save'},{},{},{}),'old');old.assert_called_once()
 def test_foreign_token_or_save_identity_rejected(self):
  for key,value in [('token',124),('createdNativeName','other'),('createdNativeSlot',8),('authorizationSHA256','f'*64)]:
   original=copy.deepcopy(self.state);self.state[key]=value
   with self.subTest(key=key),self.assertRaises(ValueError):self.prepare()
   self.state=original
 def test_no_input_dispatch_or_duplicate_ids_rejected(self):
  self.entered['inputDispatched']=False
  with self.assertRaises(ValueError):self.prepare()
  self.entered['inputDispatched']=True;self.reservation['inputIds'][1]=self.reservation['inputIds'][0]
  with self.assertRaises(ValueError):self.prepare()
 def test_changed_created_or_prior_file_rejected(self):
  self.inspection['owned']['files'][0]['sha256']='f'*64
  with self.assertRaises(Exception):self.prepare()
 def test_missing_sidecar_archive_rejected(self):
  (self.files/'ManualSave_new.json').unlink()
  with self.assertRaises(ValueError):self.prepare()
 def test_pinned_evidence_tampering_rejected_on_use(self):
  value=self.prepare();(self.root/'saveResult.json').write_text('{}')
  with self.assertRaises(ValueError):self.validate(value)
 def test_created_archive_tampering_rejected_on_use(self):
  value=self.prepare();(self.files/'ManualSave_new.sav').write_bytes(b'other')
  with self.assertRaises(ValueError):self.validate(value)
 def test_descriptor_claim_tampering_rejected(self):
  value=self.prepare();value['diskDurabilityVerified']=True
  with self.assertRaises(ValueError):self.validate(value)
 def test_close_or_current_inventory_mismatch_rejected(self):
  value=self.prepare();self.spec['normalClose']['forcedTermination']=True
  with self.assertRaises(ValueError):self.validate(value)
  self.spec['normalClose']['forcedTermination']=False;self.current['files'][1]['sha256']='e'*64
  with self.assertRaises(ValueError):self.validate(value)
 def test_late_session_or_second_save_rejected(self):
  self.raw+=b'[Script_Savegame] OnSaveStarted SGT_Manual\n';self.inspection['nativeLog']=self.raw.decode();self.inspection['nativeLogSnapshot']=self.snapshot(self.raw)
  with self.assertRaises(ValueError):self.prepare()
 def test_foreign_callback_or_missing_completion_rejected(self):
  self.raw=self.raw.replace(b'OnSaveCompleted SGT_Manual true',b'OnSaveCompleted SGT_Manual false');self.inspection['nativeLog']=self.raw.decode();self.inspection['nativeLogSnapshot']=self.snapshot(self.raw)
  with self.assertRaises(ValueError):self.prepare()
 def test_stale_cursor_and_personal_change_rejected(self):
  saved=copy.deepcopy(self.before);self.before['logCursor']['offset']-=1
  with self.assertRaises(ValueError):self.prepare()
  self.before=saved;self.inspection['personal']['files'][0]['sha256']='f'*64
  with self.assertRaises(ValueError):self.prepare()
 def test_foreign_closed_process_rejected(self):
  value=self.prepare();self.spec['closedSession']['pid']=99
  with self.assertRaises(ValueError):self.validate(value)
 def test_changed_scope_rejected(self):
  value=self.prepare();self.m['operationId']='e'*32
  with self.assertRaises(ValueError):self.validate(value)
 def test_phase5_and_wrong_phase6_receipt_rejected(self):
  self.state['phase']='load_submitted'
  with self.assertRaises(ValueError):self.prepare()
  self.state['phase']='restoration_matched'
  with self.assertRaises(ValueError):self.prepare()
if __name__=='__main__':unittest.main()
