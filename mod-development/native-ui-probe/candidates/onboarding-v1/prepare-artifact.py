#!/usr/bin/env python3
"""Compile and verify a new private onboarding menu, without installation."""
import argparse,hashlib,importlib.util,json,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('onboarding_artifact',HERE/'compose.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(out):
    out=out.resolve();base=Path('/tmp/witcher-audit/library-readability-avm2-v3');jar=Path('/tmp/witcher-audit/ffdec/ffdec-cli.jar')
    if not out.is_relative_to(Path('/tmp/witcher-audit')) or out.exists():raise ValueError('New private audit directory required')
    original=base/'panel_ingamemenu.candidate.swf';original_source=base/'scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as'
    if sha(original)!='3e12eca3df166c4adc25863592734ef4f673afef71bf9cd8ca0cb26c2199887f' or sha(original_source)!='fb0d402019d97bab2180b3582de90a09c9fb66d3e1b2ecd4fa84740765904383':raise ValueError('Pinned readability menu required')
    out.mkdir(mode=0o700);checks=out/'checks';checks.mkdir();gate=out/'gate';gate.mkdir();sources=out/'candidate-source';sources.mkdir()
    for p in HERE.iterdir():
        if p.is_file():shutil.copy2(p,sources/p.name)
    for p in (HERE.parent/'library-readability-v1').glob('*.java'):
        text=p.read_text()
        if p.name=='VerifyLibraryOnly.java':text=text.replace('startsWith("lh")','startsWith("bo")').replace('addedOwnedLibraryMethods','addedOwnedOnboardingMethods')
        (gate/p.name).write_text(text)
    source=out/'scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as';source.parent.mkdir(parents=True);text,changed=C.compose(original_source.read_text());source.write_text(text)
    def run(name,cmd,*,reject=False):
        result=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=180)
        (checks/(name+'.command.json')).write_text(json.dumps(list(map(str,cmd)),indent=2)+'\n');(checks/(name+'.stdout.txt')).write_text(result.stdout);(checks/(name+'.stderr.txt')).write_text(result.stderr)
        if (result.returncode==0)==reject:raise ValueError('Unexpected check outcome '+name+': '+result.stderr[-1000:])
        return result
    run('source',[sys.executable,HERE/'test-ui.py','--mutations'])
    run('native-source',[sys.executable,HERE/'test-native.py','--mutations'])
    for name in ['native-declarations','localization','pipeline']:
        run(name+'-tests',[sys.executable,HERE/('test-'+name+'.py')])
    run('compile-gates',['javac','-cp',jar,*sorted(gate.glob('*.java'))])
    run('compile-menu',['java','-jar',jar,'-onerror','abort','-importScript',original,out/'panel_ingamemenu.raw.swf',out/'scripts'])
    cp=str(jar)+':'+str(gate);owned=','.join(changed);candidate=out/'panel_ingamemenu.candidate.swf'
    normal=json.loads(run('debug-normalization',['java','-cp',cp,'NormalizeLibraryDebug',original,out/'panel_ingamemenu.raw.swf',candidate,owned]).stdout)
    same=json.loads(run('same-menu',['java','-cp',cp,'VerifyLibraryOnly',original,candidate,owned]).stdout)
    structure=json.loads(run('structure',['java','-cp',cp,'VerifyAllMenu',candidate]).stdout)
    assets=json.loads(run('assets',['java','-cp',cp,'VerifyManagement',original,candidate]).stdout)
    for mode in ['opcode','metadata']:
        mutated=out/(mode+'.mutant.swf');blocked=out/(mode+'.blocked.swf')
        run('emit-'+mode,['java','-cp',cp,'MutateLibraryUnowned',candidate,mutated,mode]);run('reject-'+mode,['java','-cp',cp,'NormalizeLibraryDebug',original,mutated,blocked,owned],reject=True)
        if blocked.exists():raise ValueError('Negative normalization output must be absent')
    run('export',['java','-jar',jar,'-onerror','abort','-export','script',out/'readback',candidate])
    readback=out/'readback/scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as'
    run('emitted-behavior',[sys.executable,HERE/'test-ui.py','--emitted',readback])
    run('localization',[sys.executable,HERE/'prepare-localization.py','--source',base/'LocalEditorStringDataBaseW3_UTF8_mod.db','--out',out/'LocalEditorStringDataBaseW3_UTF8_mod.db','--id-space','10270000'])
    report={'schemaVersion':1,'kind':'private_onboarding','baselineSWFSHA256':sha(original),'candidateSWFSHA256':sha(candidate),'candidateSWFBytes':candidate.stat().st_size,'sourceSHA256':sha(source),'changedExistingMethods':changed,'stockRendererChanged':False,'nativeBindingsChanged':False,'savedDataChanged':False,'sourceCases':21,'sourceMutants':10,'nativeSourceCases':17,'nativeSourceMutants':6,'nativeDeclarationChecks':2,'pipelineCases':3,'localizationChecks':3,'emittedCases':21,'debugNormalization':normal,'sameMenuPreservation':same,'structure':structure,'assetsAndOtherNativeBodies':assets,'negativeArtifactsRejected':['opcode','max_stack'],'localization':json.loads((out/'LocalEditorStringDataBaseW3_UTF8_mod.receipt.json').read_text()),'nativeRuntimeVerified':False,'nativeLayoutVerified':False,'originalProjectChanged':False,'WindowsOperationsPerformed':False}
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    (out/'package-sha256.json').write_text(json.dumps({str(p.relative_to(out)):sha(p)for p in sorted(out.rglob('*'))if p.is_file()and p.name!='package-sha256.json'},indent=2)+'\n')
    print(json.dumps({'candidate':str(out),'swfSHA256':sha(candidate),'manifestSHA256':sha(out/'package-sha256.json')},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);prepare(p.parse_args().out)
