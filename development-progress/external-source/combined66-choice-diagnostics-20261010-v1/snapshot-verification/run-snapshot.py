"""Opt-in snapshot runner for v4 parser. Import alone performs no device action.

Requires separately authorized Windows lifecycle. No Save/Load or input replay.
"""
import importlib.util,json,time
from pathlib import Path
from native_map import NativeMapDriver
from smoke import unsafe_transition
from console_state import cursor
PARSER=Path(__file__).resolve().with_name('compare-snapshots.py')
spec=importlib.util.spec_from_file_location('checkpoint_snapshot_parser',PARSER);parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
def export_checkpoint(life,proof,session_token,request_token,timeout=40):
 if type(session_token)is not int or type(request_token)is not int or not 0<session_token<2147483648 or not 0<request_token<2147483648:raise ValueError('Exact bounded tokens required')
 driver=NativeMapDriver(life);life.deadline=time.monotonic()+timeout
 health=driver._health()
 # Native snapshot independently validates the exact Begin token; Status has its own nonce.
 reservation=life.directory/('checkpoint-snapshot-'+str(request_token)+'.json')
 if reservation.exists():raise ValueError('No snapshot replay')
 target=driver._proof(proof)
 command=f'traveler_checkpoint_snapshot({session_token},{request_token})'
 with reservation.open('x')as f:json.dump(dict(command=command,session=session_token,request=request_token,proof=proof,phase='reserved'),f)
 life.remote_io(life.log.checkpoint);generation=life.log.generation
 if life.mutate('typekeys',target,text=command).get('inputDispatched')is not True:raise ValueError('Typing outcome unknown; no Enter')
 if life.mutate('key',target,key='ENTER').get('inputDispatched')is not True:raise ValueError('Enter outcome unknown; no replay')
 lines=[]
 end=f'TRAVELER_CHECKPOINT_SNAPSHOT_END|schema=1|source_token=checkpoint-snapshot-v2|session={session_token}|request={request_token}|'
 rawpath=life.directory/('checkpoint-snapshot-'+str(request_token)+'.log')
 while True:
  life.remaining();life.observe();fresh=life.remote_io(life.log.read)
  if life.log.generation!=generation:raise ValueError('Native log rotated; reconcile')
  if any(unsafe_transition(l)for l in fresh):raise ValueError('Unsafe native transition')
  if fresh:
   with rawpath.open('a')as f:f.write('\n'.join(fresh)+'\n')
   lines.extend(fresh)
  if any(end in l for l in fresh):
   result=parser.parse(rawpath.read_bytes(),session_token,request_token)
   with reservation.with_suffix('.snapshot.json').open('x')as f:json.dump(result,f,ensure_ascii=False,indent=2)
   life.record('checkpoint-snapshot-complete',dict(request=request_token,raw=str(rawpath),logCursor=cursor(life.log),savedContent=result['savedContent']))
   return result
  time.sleep(min(.05,life.remaining()))
