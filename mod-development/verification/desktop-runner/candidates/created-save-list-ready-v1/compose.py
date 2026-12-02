"""Extend only the observed native callback grammar; never repair phase9 memo."""
from pathlib import Path
import hashlib,json,argparse
BASE=Path('/tmp/witcher-audit/created-save-operation-cache-20261009-v1')
HERE=Path(__file__).resolve().parent
def sha(raw):return hashlib.sha256(raw).hexdigest()
def repair(source):
 old='''    if ([(v.get('stage'),v.get('phase'),v.get('reason'))for _,v in receipts]!=
        [('save_submitted','2',''),('save_started','3',''),('uncertain','9','created_save_delta')] or
        len(starts)!=1 or starts[0][1]!='SGT_Manual' or len(completions)!=1 or completions[0][1]!='SGT_Manual true' or len(names)!=1):
        raise ValueError('Unique one-shot native success with only catalogue timing failure required')
    if not receipts[0][0]<receipts[1][0]<starts[0][0]<names[0][0]<receipts[2][0]<completions[0][0]:
        raise ValueError('Native save callback and filename order changed')
    if receipts[2][1].get('lock_owned')!='true' or receipts[2][1].get('pause_owned')!='true':
        raise ValueError('Owned pause/lock must remain held after observed Save')
    return names[0][1],receipts[2][1]
'''
 new='''    if len(starts)!=1 or starts[0][1]!='SGT_Manual' or len(completions)!=1 or completions[0][1]!='SGT_Manual true' or len(names)!=1:
        raise ValueError('Unique one-shot native manual success and filename required')
    shape=[(v.get('stage'),v.get('phase'),v.get('reason'))for _,v in receipts]
    legacy=[('save_submitted','2',''),('save_started','3',''),('uncertain','9','created_save_delta')]
    refreshed=[('save_submitted','2',''),('save_started','3',''),('save_native_completed_waiting_list','7',''),('uncertain','9','created_save_delta')]
    if shape==legacy:
        ordered=receipts[0][0]<receipts[1][0]<starts[0][0]<names[0][0]<receipts[2][0]<completions[0][0]
    elif shape==refreshed:
        ordered=receipts[0][0]<receipts[1][0]<starts[0][0]<names[0][0]<receipts[2][0]<completions[0][0]<receipts[3][0]
        if receipts[2][1].get('lock_owned')!='true' or receipts[2][1].get('pause_owned')!='true':
            raise ValueError('Owned pause/lock required while awaiting catalogue')
    else:raise ValueError('Exact retained catalogue-delta failure sequence required')
    if not ordered:raise ValueError('Native save callback and filename order changed')
    terminal=receipts[-1][1]
    if terminal.get('lock_owned')!='true' or terminal.get('pause_owned')!='true':
        raise ValueError('Owned pause/lock must remain held after observed Save')
    return names[0][1],terminal
'''
 assert source.count(old)==1
 return source.replace(old,new)
def compose(output):
 old=json.loads((BASE/'manifest.json').read_text());inputs={n:(BASE/n).read_bytes() for n in old['files']}
 for name,raw in inputs.items():
  if sha(raw)!=old['files'][name]:raise ValueError('Pinned existing cache source changed')
 output=Path(output);output.mkdir(parents=True,exist_ok=False)
 for n,raw in inputs.items():
  source=raw.decode()
  if n=='created_save_load.py':source=repair(source)
  elif n=='bootstrap_chain.py':
   assert source.count("'created_save_chain','created_save_loader'")==1
   source=source.replace("'created_save_chain','created_save_loader'","'created_save_chain','created_save_intermediary','created_save_loader'")
  elif n=='created_save_chain.py':
   needle='    if value.get(\'kind\')!=\'previously_loaded_created_save\':return original._original_validate_selection(value,m,spec,current)'
   assert source.count(needle)==1
   source=source.replace(needle,"    if value.get('kind')=='intermediary_normal_close':\n        from created_save_intermediary import validate_selection as intermediary\n        return intermediary(value,m,spec,current,operation=operation)\n"+needle)
  elif n=='created_save_operation.py':
   needle='        history=chain._history(selection,manifest)'
   assert source.count(needle)==1
   source=source.replace(needle,"        if selection.get('kind')=='intermediary_normal_close':\n            from created_save_intermediary import _history,_read_pin\n            history=_history(selection,manifest)\n        else:\n            history=chain._history(selection,manifest)\n            _read_pin=chain._read_pin")
   assert source.count("attachment,_=chain._read_pin(selection['priorEvidence']['attachment'])")==1
   source=source.replace("attachment,_=chain._read_pin(selection['priorEvidence']['attachment'])","attachment,_=_read_pin(selection['priorEvidence']['attachment'])")
   assert source.count("context['selection'].get('kind')=='previously_loaded_created_save'")==1
   assert source.count("value.get('kind')=='previously_loaded_created_save'")==1
   assert source.count("raw=chain._raw(pin['path'],256*1024*1024)")==1
   source=source.replace("context['selection'].get('kind')=='previously_loaded_created_save'","context['selection'].get('kind') in ('previously_loaded_created_save','intermediary_normal_close')")
   source=source.replace("value.get('kind')=='previously_loaded_created_save'","value.get('kind') in ('previously_loaded_created_save','intermediary_normal_close')")
   source=source.replace("raw=chain._raw(pin['path'],256*1024*1024)","raw=chain._raw(pin['path'],pin['bytes'])")
  (output/n).write_text(source)
 (output/'created_save_intermediary.py').write_bytes((HERE/'created_save_intermediary.py').read_bytes())
 result={**old,'sourceBaseline':old['files'],'sourceManifestSHA256':sha((BASE/'manifest.json').read_bytes()),'files':{n:sha((output/n).read_bytes())for n in (*inputs,'created_save_intermediary.py')},'changedFunctions':['created_save_load.observed_receipts','created_save_chain.validate_selection','created_save_operation.HistorySnapshot.__init__','created_save_operation.ContextSnapshot.__init__','created_save_operation._selection','bootstrap_chain.MODULES'],'nativeMemoRewritten':False,'phase4Fabricated':False,'nativeExecuted':False,'runningPackageChanged':False}
 (output/'manifest.json').write_text(json.dumps(result,indent=2)+'\n');return output
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(compose(p.parse_args().output))
