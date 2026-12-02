#!/usr/bin/env python3
"""Native SQLite merge by key from the approved private Planner-tab database."""
import argparse,hashlib,importlib.util,json,sqlite3,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('deferral_locale_merge',ROOT/'prepare-deferral-localization.py');H=importlib.util.module_from_spec(s);s.loader.exec_module(H)
BASE=Path('/tmp/witcher-audit/planner-native-tab-v1/LocalEditorStringDataBaseW3_UTF8_mod.db')
PIN='7834c3b88a0a056741f28cb2ce10496391ec15ca37a4b07fb65ffcf986204941'

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--candidate',type=Path);a=parser.parse_args();assert H.sha256(BASE)==PIN
 catalog=json.loads((ROOT/'source/planner-deferral-locales.json').read_text());before=H.read_rows(BASE)
 with tempfile.TemporaryDirectory(prefix='traveler-tab-deferral-locale-')as directory:
  out=Path(directory)/'candidate.db';r=H.prepare(BASE,out,10000000,catalog);after=H.read_rows(out)
  assert r['existingRowsPreserved']=={'LANGUAGES':18,'STRING_INFO':87,'STRINGS':2108}
  assert len(after['STRING_INFO'])==98 and len(after['STRINGS'])==2295
  for name,rows in before.items():assert set(rows).issubset(set(after[name]))
  assert after['LANGUAGES']==before['LANGUAGES'];print('PASS actual tab DB87IDs2108versions/18language rows preserved exactly')
  with sqlite3.connect(out.as_uri()+'?mode=ro',uri=True)as db:
   ids=db.execute('SELECT STRING_ID FROM STRING_INFO WHERE STRING_KEY=?',('the_traveler_planner_planner_desc',)).fetchall();assert ids==[(10000086,)]
   new=list(r['keys'].values());assert len(set(new))==11 and set(new)==set(range(10000087,10000098));assert 10000086 not in new
   print('PASS planner_desc keeps86; regenerated deferral keys occupy distinct87..97')
   for lang in H.generator.LANGUAGES:
    for key in H.KEYS:
     value=db.execute('SELECT TEXT FROM STRINGS s JOIN STRING_INFO i ON i.STRING_ID=s.STRING_ID JOIN LANGUAGES l ON l.ID=s.LANG WHERE i.STRING_KEY=? AND l.LANG=? ORDER BY VERSION DESC LIMIT 1',(H.generator.PREFIX+key,lang)).fetchone();assert value==(catalog[lang][key],)
   assert len(r['languages'])==17 and r['newTextVersions']==187;print('PASS187new actual latest-text lookups match all17languages')
   assert db.execute('PRAGMA integrity_check').fetchone()==('ok',);assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
  assert H.sha256(BASE)==PIN;assert not r['nativeRenderingVerified'] and not r['remoteCloneInstalled'];print('PASS source unchanged/native rendering and installation remain false')
  if a.candidate:
   assert H.read_rows(a.candidate)==after;assert H.sha256(a.candidate)==H.sha256(out);print('PASS staged combined DB equals freshly generated native candidate byte-for-byte')
 print('Combined tab/deferral localization merge checks passed')
if __name__=='__main__':main()
