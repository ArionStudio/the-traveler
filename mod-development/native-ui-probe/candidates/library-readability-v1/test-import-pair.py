#!/usr/bin/env python3
"""Execute actual prepared importer preflight with a mocked remote transport."""
import datetime,hashlib,importlib.util,json,shutil,sys,tempfile,types,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;PAIR=Path('/tmp/witcher-audit/insertion61-library-readability-official-import-v2')
s=importlib.util.spec_from_file_location('import_pair_prepare',HERE/'prepare-import-pair.py');P=importlib.util.module_from_spec(s);s.loader.exec_module(P)
class ImportPair(unittest.TestCase):
 def test_exact_only_two_constant_changes_to_successful_native60_templates(self):
  rows=json.loads((PAIR/'plan.json').read_text())
  for row in rows:
   kind=row['kind'];path=PAIR/kind/'import-candidate.py';original=(P.TEMPLATES/kind/'import-candidate.py').read_text()
   self.assertEqual(path.read_text(),P.render(original,kind,row['operation'],row['candidateSHA256']))
   self.assertEqual(P.sha(path),row['helperSHA256']);self.assertEqual(P.sha(PAIR/kind/('panel_'+kind+'.candidate.swf')),row['candidateSHA256'])
   self.assertNotEqual(row['operation'],[x for x in original.splitlines()if x.startswith('NAME =')][0])
 def test_actual_helper_early_errors_never_mutate_remote_or_make_reservations(self):
  for kind in P.ASSETS:
   for mode in ['expired','asset_changed','wcc_busy','already_planned','wrong_baseline']:
    with self.subTest(kind=kind,mode=mode),tempfile.TemporaryDirectory(prefix='import-pair-preflight-')as d:
     calls=[];fake=types.ModuleType('remote');fake.ps=lambda text:calls.append(text)or'1';fake.read=lambda path:(_ for _ in ()).throw(AssertionError('Unexpected remote read'));fake.TARGET='mocked-no-network'
     old=sys.modules.get('remote');sys.modules['remote']=fake
     try:
      spec=importlib.util.spec_from_file_location('actual_importer_'+kind,PAIR/kind/'import-candidate.py');actual=importlib.util.module_from_spec(spec);spec.loader.exec_module(actual)
     finally:
      if old is None:del sys.modules['remote']
      else:sys.modules['remote']=old
     actual.BUILD=Path(d);candidate=actual.BUILD/('panel_'+kind+'.candidate.swf');shutil.copy2(PAIR/kind/candidate.name,candidate)
     baseline=actual.BUILD/'baseline.json';baseline.write_text(json.dumps({p:'a'*64 for p in actual.PROTECTED}))
     cutoff=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(minutes=10)).isoformat()
     if mode=='expired':cutoff='2000-01-01T00:00:00Z'
     elif mode=='asset_changed':candidate.write_bytes(b'changed')
     elif mode=='already_planned':(actual.BUILD/'native-import-plan.json').write_text('{}')
     elif mode=='wrong_baseline':baseline.write_text(json.dumps({'foreign':'a'*64}))
     with self.assertRaises(RuntimeError):actual.main(['--not-after',cutoff,'--protected-baseline',str(baseline)])
     self.assertEqual(calls,["@(Get-Process -Name wcc_lite -ErrorAction SilentlyContinue).Count"]if mode=='wcc_busy'else[])
     if mode!='already_planned':self.assertFalse((actual.BUILD/'native-import-plan.json').exists())
 def test_malformed_or_replayed_template_name_rejected(self):
  original=(P.TEMPLATES/'worldmap/import-candidate.py').read_text()
  with self.assertRaises(ValueError):P.render(original,'worldmap','old-root','a'*64)
  with self.assertRaises(ValueError):P.render(original+'\nNAME = \'again\'\n','worldmap','import-traveler-insertion61-worldmap-20261009-'+'a'*32,'a'*64)
if __name__=='__main__':unittest.main()
