"""Add planned-choice labels to a fresh private copy of the current64 DB."""
import argparse,collections,hashlib,importlib.util,json,re,sqlite3,unicodedata
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('save_labels',HERE.parents[1]/'generate-localization.py');G=importlib.util.module_from_spec(s);s.loader.exec_module(G);G.PREFIX='the_traveler_choice_ui_'
KEYS={'title','loading','failed','scope','unavailable','decision','option','partial','intentOnly','storyUnavailable','previous','next','apply','clear','story','back','planned','actual','actualWins','notPlanned'}
IDS={'PL':1,'EN':2,'DE':3,'IT':4,'FR':5,'CZ':6,'ES':7,'ZH':8,'RU':9,'HU':10,'JP':11,'TR':12,'KR':13,'BR':14,'ESMX':15,'CN':16,'AR':17}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(source,out):
 source=source.resolve();out=out.resolve();assert out.is_relative_to(Path('/tmp/witcher-audit')) and not out.exists()
 catalog=json.loads((HERE/'locales.json').read_text());G.render(catalog,KEYS)
 for language,row in catalog.items():
  for key,text in row.items():
   assert text==unicodedata.normalize('NFC',text) and len(text)<=512 and not re.search(r'[<>\r\t\x00]',text),(language,key)
   assert key=='controls' or '\n'not in text
  assert language=='EN' or row!=catalog['EN']
 before_hash=sha(source);G.build_database(source,out,catalog,10300000,keys=KEYS)
 with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)as before,sqlite3.connect(out.as_uri()+'?mode=ro',uri=True)as after:
  for table in ['LANGUAGES','STRING_INFO','STRINGS']:
   old=collections.Counter(before.execute('SELECT * FROM '+table));new=collections.Counter(after.execute('SELECT * FROM '+table));assert not old-new,table
  ids=dict((code,ident)for ident,code in after.execute('SELECT ID,LANG FROM LANGUAGES'));assert all(ids[k]==v for k,v in IDS.items())
  for language,row in catalog.items():
   for key,text in row.items():
    result=after.execute('SELECT s.TEXT FROM STRINGS s JOIN STRING_INFO i ON i.STRING_ID=s.STRING_ID WHERE i.STRING_KEY=? AND s.LANG=? ORDER BY s.VERSION DESC LIMIT 1',(G.PREFIX+key,IDS[language])).fetchone();assert result==(text,),(language,key)
  count=after.execute('SELECT COUNT(*) FROM STRINGS').fetchone()[0]-before.execute('SELECT COUNT(*) FROM STRINGS').fetchone()[0];assert count==340
  assert after.execute('PRAGMA integrity_check').fetchone()==('ok',) and not after.execute('PRAGMA foreign_key_check').fetchall()
 assert sha(source)==before_hash
 return dict(sourceSHA256=before_hash,databaseSHA256=sha(out),languages=IDS,keys=sorted(KEYS),newRows=340,allOldRowsAndMultiplicityPreserved=True,latestNativeTextVerified=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.source,a.out),indent=2))
