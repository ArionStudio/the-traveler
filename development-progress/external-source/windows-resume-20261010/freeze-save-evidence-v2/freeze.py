"""Root-invoked read-only SFTP archive. Import performs no device action."""
import hashlib,json,os,re,stat,subprocess,sys,time
from pathlib import Path
import isolated_persistence as persistence

LIFECYCLE=Path('/mnt/data/user/agent-state/the-traveler/windows-resume-20261010/cold67-intel-7b8794aee225465d984cfc1eb3d4b97d/lifecycle')
OPERATION='568ae3db125749a98cd6387147e5eaf9'
SOURCE_ROOT='C:/Users/user/Documents/TheTraveler-Verification-'+OPERATION+'/gamesaves'
MAX_JSON=128*1024*1024
VALIDATOR_SHA256='e46ab2172d9494b28918013139e83d2d1c34dbca30b5eec46b5a29f710465975'

def _read(path,limit=MAX_JSON):
 path=Path(path).absolute()
 if any(p.is_symlink()for p in (path,*path.parents))or not path.is_file():raise ValueError('Regular existing evidence required')
 size=path.stat().st_size
 if not 0<size<=limit:raise ValueError('Evidence size bound')
 raw=path.read_bytes()
 if len(raw)!=size:raise ValueError('Evidence changed during read')
 return raw

def _write(path,raw):
 with Path(path).open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())

def _state(broker):
 if Path(broker.life.directory).resolve()!=LIFECYCLE or Path(broker.path).resolve()!=LIFECYCLE/'isolated-persistence-state.json':raise ValueError('Exact current Intel lifecycle required')
 broker._cold_authority()
 raw=_read(broker.path);value=json.loads(raw)
 if value!=broker.state or value.get('operationId')!=OPERATION or value.get('schemaVersion')!=1 or value.get('sourceToken')!=persistence.SOURCE_TOKEN:raise ValueError('Accepted in-memory/on-disk broker state differs')
 return value,raw

def freeze_before_save(broker,output_path):
 """Call once after accepted Arm, before attempting Save. Local files only."""
 state,raw=_state(broker)
 if state.get('phase')!='armed' or state.get('receipt',{}).get('stage')!='armed':raise ValueError('Accepted Arm required before snapshot')
 if (LIFECYCLE/f'isolated-persistence-{state["token"]}-save.json').exists():raise ValueError('Save already reserved; cannot manufacture before-Save state')
 output=Path(output_path).absolute()
 if output.parent.resolve()!=LIFECYCLE.parent or output.is_symlink():raise ValueError('Fresh before-Save archive must be directly under current cycle')
 _write(output,raw)
 if _read(broker.path)!=raw:raise ValueError('Broker state changed while freezing Arm')
 return str(output)

def _events(kind,lower=None,upper=None):
 paths=list(LIFECYCLE.glob('*-'+kind+'.json'))
 if len(paths)>8192:raise ValueError('Event search bound')
 rows=[]
 for path in paths:
  match=re.fullmatch(r'([0-9]+)-([0-9]+)-'+re.escape(kind)+r'\.json',path.name)
  if match:
   key=(int(match[1]),int(match[2]))
   if lower is not None and key<=lower:continue
   if upper is not None and key>=upper:continue
   raw=_read(path);rows.append((*key,path,raw,json.loads(raw)))
 return sorted(rows,key=lambda r:(r[0],r[1]))

def _listing(life,rows):
 entries=life.remote_io(life.runner.sftp.listdir_attr,SOURCE_ROOT)
 if len(entries)!=len(rows):raise ValueError('Owned save membership changed')
 expected={r['name']:r['bytes']for r in rows};found={}
 for entry in entries:
  if entry.filename in found or entry.filename not in expected or not stat.S_ISREG(entry.st_mode) or entry.st_size!=expected[entry.filename]:raise ValueError('Owned save name/type/size changed')
  found[entry.filename]=(entry.st_size,entry.st_mtime,entry.st_mode)
 return found

def freeze_after_save(life,broker,save_result,*,before_save_path,output_dir,archive_id,timeout=120):
 """No console/process/worker requests; only SFTP read/list and local writes."""
 if life is not broker.life or not isinstance(archive_id,str)or not re.fullmatch('[0-9a-f]{32}',archive_id):raise ValueError('Exact lifecycle and fresh archive UUID required')
 if type(timeout)not in (int,float)or not 1<=timeout<=180:raise ValueError('Bounded archive timeout required')
 validator=Path(__file__).with_name('validate-archive.py')
 if hashlib.sha256(_read(validator,1024*1024)).hexdigest()!=VALIDATOR_SHA256:raise ValueError('Reviewed local validator changed')
 state,state_raw=_state(broker);token=state.get('token')
 if type(token)is not int or state.get('phase')!='save_completed' or state.get('receipt')!=save_result.get('receipt') or save_result.get('stage')!='save_completed' or save_result.get('state')!='native_stage_observed':raise ValueError('Exact accepted Save result/state required')
 if any((LIFECYCLE/f'isolated-persistence-{token}-{stage}.json').exists()for stage in ('load','verify')):raise ValueError('Freeze Save evidence before any Load or Verify reservation')
 before_raw=_read(before_save_path);before=json.loads(before_raw)
 if before.get('phase')!='armed' or before.get('token')!=token or before.get('identity')!=state['identity']:raise ValueError('Previously frozen actual Arm state required')
 reservation_path=LIFECYCLE/f'isolated-persistence-{token}-save.json';reservation_raw=_read(reservation_path);reservation=json.loads(reservation_raw);ids=reservation.get('inputIds')
 if not isinstance(ids,list)or len(ids)!=2 or len(set(ids))!=2:raise ValueError('Two distinct Save input IDs required')
 chosen={}
 for index,kind in enumerate(('typekeys','key')):
  matches=[r for r in _events(kind)if r[4].get('id')==ids[index]]
  if len(matches)!=1 or matches[0][4].get('inputDispatched')is not True or matches[0][4].get('ok')is not True:raise ValueError('Unique successful dispatched Save request receipt required')
  chosen['typed' if index==0 else 'entered']=matches[0]
 results=[r for r in _events('isolated-persistence-result')if r[4]==save_result]
 if len(results)!=1:raise ValueError('Unique recorded accepted Save result required')
 result_row=results[0];observations=_events('isolated-persistence-observation',chosen['entered'][:2],result_row[:2])
 if not observations:raise ValueError('Save post-inspection not found before accepted result')
 observation=observations[-1];ins=observation[4]
 persistence.validate_log_snapshot(ins['nativeLog'],ins['nativeLogSnapshot'],ins['nativeLogPath'])
 if ins['owned'].get('source')!=SOURCE_ROOT or ins['process'].get('pid')!=state['identity']['pid'] or ins['process'].get('startedUtc')!=state['identity']['startedUtc']:raise ValueError('Exact owned Save inspection required')
 rows=persistence.save_snapshot.validate_files(ins['owned'])
 rawlog=ins['nativeLog'].encode('utf-8')
 if ins['nativeLogSnapshot']['capturedBytes']==len(rawlog)+3:rawlog=b'\xef\xbb\xbf'+rawlog
 if hashlib.sha256(rawlog).hexdigest()!=ins['nativeLogSnapshot']['capturedSHA256']:raise ValueError('Exact native log reconstruction failed')
 output=Path(output_dir).absolute()
 if output.parent.resolve()!=LIFECYCLE.parent or output.name!='successful-save-'+archive_id or any(p.is_symlink()for p in (output,*output.parents)):raise ValueError('Fresh UUID output directly under current cycle required')
 output.mkdir(exist_ok=False);(output/'files').mkdir()
 attempt={'schemaVersion':1,'archiveId':archive_id,'token':token,'complete':False,'inputDispatched':False,'windowsWritesPerformed':False,'sourceAtomicityVerified':False,'downloadedBytes':0}
 _write(output/'attempt.json',json.dumps(attempt,indent=2).encode())
 sources={'before-save.json':(Path(before_save_path),before_raw),'state.json':(Path(broker.path),state_raw),'reservation.json':(reservation_path,reservation_raw),'save-result.json':(result_row[2],result_row[3]),'inspection.json':(observation[2],observation[3]),'typed.json':(chosen['typed'][2],chosen['typed'][3]),'entered.json':(chosen['entered'][2],chosen['entered'][3])}
 old_deadline=life.deadline;life.deadline=time.monotonic()+timeout
 try:
  for name,(_,raw)in sources.items():_write(output/name,raw)
  _write(output/'native.log',rawlog)
  initial=_listing(life,rows)
  for row in rows:
   remote_path=SOURCE_ROOT+'/'+row['name'];before_stat=life.remote_io(life.runner.sftp.lstat,remote_path)
   if (before_stat.st_size,before_stat.st_mtime,before_stat.st_mode)!=initial[row['name']]:raise ValueError('Save changed before download')
   digest=hashlib.sha256();count=0
   remote=life.remote_io(life.runner.sftp.open,remote_path,'rb')
   try:
    with (output/'files'/row['name']).open('xb')as local:
     while count<row['bytes']:
      chunk=life.remote_io(remote.read,min(1024*1024,row['bytes']-count))
      if not chunk:raise ValueError('Incomplete owned Save download')
      count+=len(chunk)
      if count>row['bytes']:raise ValueError('Save grew during download')
      digest.update(chunk);local.write(chunk)
     if life.remote_io(remote.read,1):raise ValueError('Save grew during download')
     local.flush();os.fsync(local.fileno())
   finally:remote.close()
   after=life.remote_io(life.runner.sftp.lstat,remote_path)
   if (after.st_size,after.st_mtime,after.st_mode)!=initial[row['name']]or digest.hexdigest()!=row['sha256']:raise ValueError('Downloaded owned Save changed or differs from accepted inspection')
   attempt['downloadedBytes']+=count
  if _listing(life,rows)!=initial:raise ValueError('Owned membership changed during archive')
  _state(broker)
  for _,(source,raw)in sources.items():
   if _read(source)!=raw:raise ValueError('Local evidence changed during download')
  if hashlib.sha256(_read(validator,1024*1024)).hexdigest()!=VALIDATOR_SHA256:raise ValueError('Local validator changed during archive')
  checked=subprocess.run([sys.executable,'-B',str(validator),str(output)],capture_output=True,text=True,timeout=max(1,min(30,life.remaining())))
  _write(output/'validation.stdout',checked.stdout.encode());_write(output/'validation.stderr',checked.stderr.encode())
  if checked.returncode!=0:raise ValueError('Local v12 archive validation rejected; preserve failed attempt')
  for name,(_,raw)in sources.items():
   if _read(output/name)!=raw:raise ValueError('Frozen local evidence changed')
  files={str(path.relative_to(output)):dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())for path in output.rglob('*')if path.is_file()and path.name!='attempt.json'}
  receipt=dict(attempt,complete=True,ownedFiles=rows,source=SOURCE_ROOT,files=files,selectionPath=str(output/'selection.json'))
  _write(output/'receipt.json',json.dumps(receipt,indent=2).encode());return receipt
 except Exception as error:
  _write(output/'failure.json',json.dumps(dict(error=str(error),complete=False,inputDispatched=False,windowsWritesPerformed=False),indent=2).encode());raise
 finally:life.deadline=old_deadline
