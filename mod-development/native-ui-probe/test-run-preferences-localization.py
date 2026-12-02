#!/usr/bin/env python3
"""Actual native SQLite staging; no native font/layout or installed DB proof."""
import importlib.util,json,sqlite3,tempfile,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('run_local',ROOT/'prepare-run-preferences-localization.py');H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
C=json.loads((ROOT/'source/planner-run-preferences-locales.json').read_text())
SOURCE=ROOT.parent.parent/'LocalEditorStringDataBaseW3_UTF8_mod.db'
def rejects(call):
    try:call()
    except ValueError:return
    raise AssertionError('Invalid candidate accepted')
def main():
    source_hash=H.sha256(SOURCE)
    with tempfile.TemporaryDirectory(prefix='traveler-run-locales-') as d:
        out=Path(d)/'run.db';before=H.read_rows(SOURCE);receipt=H.prepare(SOURCE,out,10000000,C);after=H.read_rows(out)
        assert receipt['newTextVersions']==612 and len(receipt['keys'])==36 and len(set(receipt['keys'].values()))==36
        assert receipt['sourceUnchanged'] and H.sha256(SOURCE)==source_hash
        for table,rows in before.items():assert set(rows).issubset(set(after[table]))
        assert before['LANGUAGES']==after['LANGUAGES']
        assert receipt['integrityCheck']=='ok' and not receipt['foreignKeyErrors']
        print('PASS actual native SQLite adds36keys612texts and preserves all source rows/languages')
        with sqlite3.connect(out.as_uri()+'?mode=ro',uri=True) as db:
            for lang in H.generator.LANGUAGES:
                for key in H.KEYS:
                    text=db.execute('SELECT TEXT FROM STRINGS s JOIN STRING_INFO i ON i.STRING_ID=s.STRING_ID JOIN LANGUAGES l ON l.ID=s.LANG WHERE i.STRING_KEY=? AND l.LANG=? ORDER BY VERSION DESC LIMIT 1',(H.generator.PREFIX+key,lang)).fetchone()
                    assert text==(C[lang][key],)
        assert C['ZH']['runSettingsTitle'] != C['CN']['runSettingsTitle']
        assert C['PL']['runSettingsTitle']=='Ustawienia rozgrywki' and C['EN']['runSettingsTitle']=='Run settings'
        assert C['EN']['runSettingsSaved']=='Changes applied to this playthrough.'
        assert 'not yet available' in C['EN']['runSettingsDormant']
        print('PASS all612 latest native lookups retain17languages and meaningful ZH/CN distinctions')
        revised={lang:dict(row) for lang,row in C.items()};revised['PL']['runSettingsTitle']='Ustawienia tej rozgrywki'
        r=H.prepare(out,Path(d)/'second.db',10000000,revised)
        assert r['keys']==receipt['keys'] and H.read_rows(out)['STRING_INFO']==H.read_rows(Path(d)/'second.db')['STRING_INFO']
        print('PASS text revisions preserve registered IDs and earlier translation history')
        for bad in [dict(C,EN={}),{lang:row for lang,row in C.items() if lang!='AR'},dict(C,EN=dict(C['EN'],runSettingsTitle='')),dict(C,EN=dict(C['EN'],runSettingsTitle='x'*513)),dict(C,EN=dict(C['EN'],runSettingsTitle='Follow {0}')),dict(C,EN=dict(C['EN'],foreign='Foreign'))]:
            p=Path(d)/'invalid.db';rejects(lambda:H.prepare(SOURCE,p,10000000,bad));assert not p.exists()
        print('PASS absent/foreign/empty/oversized/placeholder labels fail before database creation')
        rejects(lambda:H.prepare(SOURCE,out,10000000,C));rejects(lambda:H.prepare(SOURCE,SOURCE,10000000,C));rejects(lambda:H.prepare(SOURCE,ROOT/'forbidden.db',10000000,C));rejects(lambda:H.prepare(SOURCE,Path(d)/'bad-id.db',1,C));assert H.sha256(SOURCE)==source_hash
        print('PASS existing/live output and invalid IDspace cannot overwrite source')
        blocked=Path(d)/'blocked.db';blocked.with_suffix('.receipt.json').write_text('owned')
        r=subprocess.run([sys.executable,str(ROOT/'prepare-run-preferences-localization.py'),'--source',str(SOURCE),'--out',str(blocked),'--id-space','10000000'],capture_output=True,text=True,timeout=10)
        assert r.returncode and not blocked.exists() and blocked.with_suffix('.receipt.json').read_text()=='owned'
        assert not receipt['nativeRenderingVerified'] and not receipt['remoteCloneInstalled'] and receipt['requiresColdCloneStart']
        print('PASS existing receipt refused; native rendering/deployment remain explicitly unverified')
    print('6 run preferences localization checks passed');return 0
if __name__=='__main__':raise SystemExit(main())
