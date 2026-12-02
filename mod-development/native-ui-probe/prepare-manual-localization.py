#!/usr/bin/env python3
"""Stage native manual-selection labels in a new private SQLite copy.
Never installs a database; source is opened read-only and all existing rows/IDs
are preserved. Candidate requires a normal cold clone start after deployment.
"""
import argparse
import importlib.util
import json
import re
from pathlib import Path
import sqlite3

ROOT=Path(__file__).resolve().parent
KEYS={'manualKnown','manualSelected','manualAdd','manualRemove','manualMoveUp','manualMoveDown','manualNewList','manualDiscardConfirm','manualOrderUnverified','manualDependenciesUnknown','manualRouteUnavailable','manualEmptySelection','manualUnresolved','manualDiscard','manualPending','manualKnownSummary','manualListRange','manualStartHelp','manualAddHelp','manualSelectedHelp','manualKnownHelp','manualMove','manualMoveTarget'}
PLACEHOLDERS={'manualKnownSummary':{'{0}','{1}'},'manualListRange':{'{0}','{1}','{2}'},'manualMoveTarget':{'{0}','{1}'}}
spec=importlib.util.spec_from_file_location('native_browser_localization',ROOT/'prepare-browser-localization.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)


def prepare(source,output,id_space,catalog):
    source,output=Path(source).resolve(),Path(output).resolve()
    if not output.is_relative_to(Path('/tmp')):
        raise ValueError('Only a new private /tmp candidate is allowed')
    base.generator.render(catalog,KEYS)
    for language,row in catalog.items():
        for key,text in row.items():
            tokens=re.findall(r'\{[^{}]*\}',text)
            expected=PLACEHOLDERS.get(key,set())
            # Each marker is required exactly once; translations may reorder.
            # Reject malformed braces too, before any candidate is created.
            remainder=re.sub(r'\{[^{}]*\}','',text)
            if set(tokens)!=expected or len(tokens)!=len(expected) or '{' in remainder or '}' in remainder:
                raise ValueError('Invalid manual localization placeholders: '+language+':'+key)
    if any(len(text)>512 for row in catalog.values() for text in row.values()):
        raise ValueError('Manual UI translation exceeds bounded label length')
    before_hash,before=base.sha256(source),base.read_rows(source)
    output.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    base.generator.build_database(source,output,catalog,id_space,keys=KEYS)
    output.chmod(0o600)
    after=base.read_rows(output)
    if base.sha256(source)!=before_hash:
        raise ValueError('Source changed during candidate preparation')
    if before['LANGUAGES']!=after['LANGUAGES']:
        raise ValueError('Native language records changed')
    for table,rows in before.items():
        if not set(rows).issubset(set(after[table])):
            raise ValueError('Existing native rows changed: '+table)
    expected={base.generator.PREFIX+key for key in KEYS}
    new_info=set(after['STRING_INFO'])-set(before['STRING_INFO'])
    if any(row[4] not in expected for row in new_info):
        raise ValueError('Unexpected key added')
    if len(after['STRINGS'])-len(before['STRINGS'])!=len(KEYS)*17:
        raise ValueError('Unexpected text version count')
    mapping={}
    with sqlite3.connect(output.as_uri()+'?mode=ro',uri=True) as db:
        for key in sorted(KEYS):
            full_key=base.generator.PREFIX+key
            records=db.execute('SELECT STRING_ID FROM STRING_INFO WHERE STRING_KEY=?',(full_key,)).fetchall()
            if len(records)!=1:
                raise ValueError('Missing/duplicate key: '+full_key)
            mapping[full_key]=records[0][0]
            for lang in sorted(base.generator.LANGUAGES):
                text=db.execute('SELECT s.TEXT FROM STRINGS s JOIN LANGUAGES l ON l.ID=s.LANG WHERE s.STRING_ID=? AND l.LANG=? ORDER BY s.VERSION DESC LIMIT 1',(records[0][0],lang)).fetchone()
                if not text or text[0]!=catalog[lang][key]:
                    raise ValueError('Native latest-language lookup mismatch')
        integrity=db.execute('PRAGMA integrity_check').fetchone()[0]
        foreign=db.execute('PRAGMA foreign_key_check').fetchall()
        if integrity!='ok' or foreign:
            raise ValueError('Native DB integrity failure')
    return {'kind':'private-native-manual-selection-localization-v2','source':str(source),'sourceSHA256':before_hash,'sourceUnchanged':True,'candidate':str(output),'candidateSHA256':base.sha256(output),'keys':mapping,'languages':sorted(base.generator.LANGUAGES),'newTextVersions':len(KEYS)*17,'existingRowsPreserved':{t:len(r) for t,r in before.items()},'placeholderSets':{k:sorted(v) for k,v in PLACEHOLDERS.items()},'integrityCheck':integrity,'foreignKeyErrors':foreign,'idSpace':id_space,'nativeRenderingVerified':False,'remoteCloneInstalled':False,'originalProjectDatabaseChanged':False,'liveFilesChanged':False,'requiresColdCloneStart':True,'scope':'Manual same-session membership only; order unverified, dependencies unknown, route guidance unavailable.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--id-space',type=int,required=True);a=p.parse_args()
    receipt=a.out.resolve().with_suffix('.receipt.json')
    if receipt.exists() or receipt==a.source.resolve():
        raise ValueError('Receipt must be a new file')
    c=json.loads((ROOT/'source/planner-manual-locales.json').read_text())
    result=prepare(a.source,a.out,a.id_space,c)
    receipt.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');receipt.chmod(0o600)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
