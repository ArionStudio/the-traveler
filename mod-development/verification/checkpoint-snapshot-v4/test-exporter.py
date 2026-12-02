"""Run the composed WS exporter body with explicit native API fixtures.

Checks publication/fencing and receipt interoperability, not REDengine ABI,
annotation linkage, native codec implementation, or disk persistence.
"""
import argparse,importlib.util,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=Path('/tmp/witcher-audit/quest-focus64-linux-20261010-v4/source/traveler_checkpoint_snapshot.ws')
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
COMP=load('snapshot_export_compose',HERE/'compose-exporter.py')
P=load('snapshot_parse',HERE/'compare-snapshots.py')
LOWER=load('snapshot_lower',HERE.parents[1]/'native-ui-probe/test-journal-adapter.py')
def lower(source):
    source=source[:source.index('exec function')]
    source=re.sub(r'@(?:addField|addMethod)\(CR4Game\)','',source).replace('private var','var')
    source=re.sub(r'var (\w+) : Traveler\w+;', r'var \1 = Object.fromEntries([["loadSerial",0],["revision",0]]);' ,source)
    source=re.sub(r':\s*(Traveler\w+)(?=[\s,)])',': string',source)
    # Unread zero-initialized struct fields are only used on failed reads.
    source=LOWER.transpile(source).replace('this','game')
    source=re.sub(r':\s*bool(?=[\s,)\{])','',source)
    return source
FIXTURE=r'''
const assert=require('node:assert/strict');
class WSArray extends Array{Size(){return this.length;}PushBack(v){this.push(v);}}
const arr=a=>WSArray.from(a), cp={success:true,schema:1,loadSerial:1,revision:3,initialized:true,runKey:'Run',branchKey:'Branch',preferences:{},stops:arr([{questId:'quest:q',objectiveId:'journal:o'}])};
const journal={},gui={TravelerCheckpointProbeSelectionMatches(){return true;}},world={},game={},theGame=game;
let travelerCheckpointProbeSessionToken=7,travelerTestClosePrepared=false,travelerTestLockOwned=true,travelerTestPauseOwned=true,travelerTestLockHandle=1,travelerTestLockWorld=world,travelerTestPauseWorld=world,travelerPlannerDeferredRevision=2,travelerPlannerCheckpointLabelSchema=1,travelerPlannerCheckpointNewGamePlus=false;
let logs=[],readHook=null,publishHook=null,intentValid=true,intentRows=arr([{decisionId:'ciri-lodge',optionId:'alone'}]),safety='';
const IntToString=String,StrLen=s=>Buffer.byteLength(s,'utf8');
function TravelerBranchBool(x){return x?'1':'0';}
function TravelerCheckpointProbeSafety(){return safety;}
function TravelerPlannerCheckpointRead(){return {...cp};}
function TravelerPlannerCheckpointOverviewRead(){return {success:true,loadSerial:1,checkpointRevision:3,runName:'Run',branchName:'Branch',checkpointTitle:'Title',checkpointNote:'Polski żółć\r\n日本語'};}
function TravelerPlannerReadDeferrals(){return {success:true,loadSerial:1,checkpointRevision:3,deferralRevision:2,records:arr([]),visitHistory:arr([])};}
function TravelerPlannerLoadedBranchRead(){return {success:true,loadSerial:1,checkpointRevision:3,assigned:false,runId:'',branchId:'',witness:'',registryRevision:0,gui,world,journal};}
function TravelerBranchPreferencesPack(){return '1|5|0|0|0|1|1|1|0|0|0|1';}
function TravelerPlannerChoiceIntentsRead(){if(readHook)readHook();return 'fixture';}
function TravelerPlannerChoiceIntentsParse(x){assert.equal(x,'fixture');return {valid:intentValid,intents:intentRows};}
function TravelerPlannerCheckpointCurrent(l,r){return cp.loadSerial===l&&cp.revision===r;}
function TravelerPlannerLoadedBranchCurrent(l){return TravelerPlannerCheckpointCurrent(l.loadSerial,l.checkpointRevision);}
function TravelerPlannerLoadedBranchNativeCurrent(){return true;}
function GetJournalManager(){return journal;}function GetGuiManager(){return gui;}function GetWorld(){return world;}
function TravelerLibraryStorageSupported(s){return !/[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(s);}
function TravelerLibraryPack(s){return StrLen(s)+':'+s;}
function TravelerLibraryStorageEncode(s){s=s.replaceAll('%','%P');for(const [a,b] of [[' ','C32'],['\r','C13'],['\n','C10'],['\t','C09'],['\\','B'],['"','Q'],[';','S'],['=','E'],['[','L'],[']','R']])s=s.replaceAll(a,'%'+b);return 'v3:'+s;}
function LogChannel(channel,s){assert.equal(channel,'TheTravelerProbe');logs.push(s);if(publishHook)publishHook();}
'''
CASES=r'''
const results=[];
function run(name,configure){logs=[];readHook=publishHook=null;intentValid=true;intentRows=arr([{decisionId:'ciri-lodge',optionId:'alone'}]);safety='';cp.revision=3;travelerSnapshotLastRequest=travelerSnapshotBusyRequest=0;configure();TravelerCheckpointSnapshotExport(7,8);results.push({name,log:logs.join('\n')+'\n'});}
run('valid',()=>{});
run('empty',()=>{intentRows=arr([]);});
run('max',()=>{intentRows=arr(Array.from({length:32},(_,i)=>({decisionId:('d'+i).padEnd(128,'x'),optionId:'x'.repeat(128)})));});
run('invalid_intents',()=>{intentValid=false;});
run('read_revision_changed',()=>{readHook=()=>{cp.revision++;};});
run('publish_revision_changed',()=>{publishHook=()=>{cp.revision++;};});
run('final_publish_revision_changed',()=>{publishHook=()=>{if(logs.at(-1).includes('|index=25|'))cp.revision++;};});
run('safety_failed',()=>{safety='fixture_safety';});
run('replay',()=>{travelerSnapshotLastRequest=8;});
run('busy',()=>{travelerSnapshotBusyRequest=9;});
console.log(JSON.stringify(results));
'''
def run(source):
    with tempfile.TemporaryDirectory(prefix='traveler-snapshot-v4-')as d:
        p=Path(d)/'test.cjs';p.write_text(FIXTURE+lower(source)+CASES)
        r=subprocess.run(['node',str(p)],capture_output=True,text=True,timeout=30)
        if r.returncode:raise AssertionError(r.stderr)
        return json.loads(r.stdout)
def check(source):
    rows=run(source)
    for row in rows:
        name=row['name'];raw=row['log'].encode()
        if name in ('valid','empty','max'):
            value=P.parse(raw,7,8);intents=value['savedContent']['plannedChoiceIntents'];assert len(intents)=={'valid':1,'empty':0,'max':32}[name]
            assert value['savedContent']['preferences']['questFocusMode']==1
            assert value['savedContent']['checkpointNote']=='Polski żółć\r\n日本語'
            assert value['diskDurabilityVerified']is False
        else:
            try:P.parse(raw,7,8)
            except ValueError:pass
            else:raise AssertionError('accepted failed snapshot: '+name)
            if name not in ('publish_revision_changed','final_publish_revision_changed'):assert 'SNAPSHOT_CHUNK'not in row['log'],name
    return len(rows)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path);args=ap.parse_args()
    source=args.source.read_text(encoding='utf-8-sig')if args.source else COMP.compose(BASE.read_text(encoding='utf-8-sig'))
    count=check(source)
    mutants=[('schema', 'fields.PushBack("2"); fields.PushBack(IntToString(checkpoint.schema));','fields.PushBack("1"); fields.PushBack(IntToString(checkpoint.schema));'),('missing_tail','fields.PushBack(IntToString(intents.intents.Size()));',''),('invalid_guard','if (!intents.valid) reason = "invalid_choice_intents";',''),('final_fence','if (reason == "" && !TravelerCheckpointSnapshotCurrent(sessionToken, requestToken, checkpoint, deferred, loaded)) reason = "context_changed";','')]
    for name,old,new in mutants:
        assert old in source,name
        try:check(source.replace(old,new))
        except (AssertionError,ValueError,KeyError):pass
        else:raise AssertionError('surviving mutant: '+name)
    print(f'{count} actual exporter-body fixture cases and {len(mutants)} mutants passed; native runtime unverified')
