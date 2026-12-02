"""Execute the actual planner WitcherScript against read-only native API fixtures.

Requires Python 3 and Node. This checks the adapter's observable snapshot/focus
contract, not REDkit compilation, CName hashing, engine loading, or rendering.
Optionally compare descriptions directly with a privately extracted native
journalQuestMenu.ws: --native-journal /path/to/journalQuestMenu.ws.
No game files, saves, or project resources are read or changed.
"""
from pathlib import Path
import argparse
import hashlib
import re
import subprocess
import tempfile


def transpile(source):
    """Translate only the WS syntax used here; leave logic and calls intact."""
    source = re.sub(r"//[^\n]*", "", source)
    source = re.sub(r"@addMethod\(CR4MapMenu\)", "", source)
    source = re.sub(r"\bevent\s+", "function ", source)

    def declare(match):
        names, kind = match.group(1), match.group(2)
        if match.group(3) is not None:
            return "var " + names.strip() + " = " + match.group(3).strip() + ";"
        defaults = {"string": '""', "name": '""', "bool": "false",
                    "int": "0", "EJournalStatus": "0",
                    "JournalDescriptionText": "{}"}
        default = "new WSArray()" if kind.startswith("array<") else defaults.get(kind, "null")
        return "var " + ", ".join(
            item.strip() if "=" in item else item.strip() + " = " + default
            for item in names.split(",")
        ) + ";"

    source = re.sub(r"\bvar\s+([^:;]+)\s*:\s*(array<\w+>|\w+)\s*(?:=\s*([^;]+))?;", declare, source)
    source = re.sub(r":\s*(?:void|string|name|int|CJournalQuest)(?=[\s,)\{])", "", source)
    # WS downcasts return null for another native journal entry type.
    source = re.sub(r"\((CJournal\w+)\)\s*\((\w+(?:\.\w+)*\([^()]*\))\)",
                    lambda m: f'cast("{m[1]}", {m[2]})', source)
    source = re.sub(r"\((CJournal\w+)\)\s*(\w+(?:\.\w+)*\([^()]*\))",
                    lambda m: f'cast("{m[1]}", {m[2]})', source)
    if re.search(r"@|\b(?:event|array<)\b|\bvar\s+[^;]+:\s*\w+", source):
        raise ValueError("Unsupported WitcherScript syntax; extend the harness explicitly")
    return source


def native_description(source):
    match = re.search(r"function GetDescription\s*\(", source)
    if not match:
        raise ValueError("Native GetDescription function not found")
    start = source.index("{", match.start())
    depth, end = 1, start + 1
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return transpile(source[match.start():end]).replace(
        "function GetDescription", "function nativeGetDescription")


PREAMBLE = r'''
"use strict";
const assert = require("node:assert/strict");
const JS_Inactive=0, JS_Active=1, JS_Success=2, JS_Failed=3;
class WSArray extends Array {
    Size(){return this.length;}
    // Native structs have value semantics, journal handles retain identity.
    PushBack(value){this.push(value && value.constructor===Object ? {...value}:value);}
    Insert(index,value){this.splice(index,0,value && value.constructor===Object ? {...value}:value);}
}
class Entry {
    constructor(kind,fields={}){this.kind=kind;this.children=[];Object.assign(this,fields);}
    GetNumChildren(){return this.children.length;}
    GetChild(index){return this.children[index]??null;}
    GetUniqueScriptTag(){return this.tag;}
    GetTitleStringId(){return this.title;}
    GetDescriptionStringId(){return this.text;}
    GetOrder(){return this.order;}
    GetParentQuest(){return this.parent??null;}
    GetMapPinID(){return this.pin??"";}
}
function cast(kind,value){return value?.kind===kind ? value:null;}
class FlashObject {
    constructor(){this.value={};}
    SetMemberFlashUInt(key,value){this.value[key]=value>>>0;}
    SetMemberFlashInt(key,value){this.value[key]=value|0;}
    SetMemberFlashString(key,value){assert.equal(typeof value,"string");this.value[key]=value;}
    SetMemberFlashBool(key,value){assert.equal(typeof value,"boolean");this.value[key]=value;}
    SetMemberFlashArray(key,value){this.value[key]=value.value;}
    SetMemberFlashObject(key,value){this.value[key]=value.value;}
}
class FlashArray {
    constructor(){this.value=[];}
    PushBackFlashObject(value){this.value.push(value.value);}
    PushBackFlashInt(value){this.value.push(value|0);}
}
let tracked, statuses, counts, entries, publications, calls, locale;
const nativeReads = {
    GetTrackedQuest(){calls.push("GetTrackedQuest");return tracked;},
    GetEntryStatus(entry){assert.ok(entry instanceof Entry);return statuses.get(entry)??JS_Inactive;},
    GetEntryByTag(tag){return entries.get(tag)??null;}
};
const journal=new Proxy(nativeReads,{get(target,key){
    assert.ok(Object.hasOwn(target,key),"Forbidden or unstubbed journal API: "+String(key));
    return target[key];
}});
const m_journalManager=journal;
const theGame=Object.freeze({GetJournalManager(){return journal;}});
const storage=Object.freeze({
    CreateTempFlashObject(){return new FlashObject();},
    CreateTempFlashArray(){return new FlashArray();},
    SetFlashObject(event,value){publications.push({event,data:structuredClone(value.value)});}
});
function GetMenuFlashValueStorage(){return storage;}
function NameToFlashUInt(tag){
    assert.equal(typeof tag,"string");
    const numeric=Number(tag.replace(/^[qo]/,""));
    if(Number.isFinite(numeric))return numeric>>>0;
    if(tag==="pin-high")return 0xffffffff;
    if(tag==="pin-low")return 17;
    throw new Error("Missing deterministic native CName fixture: "+tag);
}
function GetLocStringById(id){return id==="empty" ? "" : locale+":"+id;}
function GetLocStringByKeyExt(key){return locale+":"+key;}
// The adapter delegates counter formatting to this native map-menu helper.
function GetQuestObjectiveCounterText(objective){
    calls.push("counter:"+objective.tag);
    return counts.get(objective)??"";
}
const Max=Math.max;
function node(kind,fields={}){return new Entry(kind,fields);}
function description(text,order=0,status=JS_Active){
    const result=node("CJournalQuestDescriptionEntry",{text,order});statuses.set(result,status);return result;
}
function group(children,order=0){return node("CJournalQuestDescriptionGroup",{children,order});}
function pin(name){return node("CJournalQuestMapPin",{pin:name});}
function goal(tag,status=JS_Active,children=[]){
    const result=node("CJournalQuestObjective",{tag,title:"title-"+tag,children});
    statuses.set(result,status);entries.set(tag,result);return result;
}
function phase(children){return node("CJournalQuestPhase",{children});}
function quest(tag,children,guid="guid-"+tag){
    const result=node("CJournalQuest",{tag,title:"title-"+tag,children,guid});
    for(const child of children)for(const objective of child?.children??[])
        if(objective?.kind==="CJournalQuestObjective")objective.parent=result;
    return result;
}
function lockGraph(entry){
    if(!entry || Object.isFrozen(entry))return;
    entry.children.forEach(lockGraph);Object.freeze(entry.children);Object.freeze(entry);
}
function reset(){tracked=null;statuses=new Map();counts=new Map();entries=new Map();publications=[];calls=[];locale="EN";}
function request(id=71){OnPlannerRequestData(id);return publications.at(-1).data;}
function focus(questTag,goalTag,id=72){OnPlannerFocusObjective(questTag,goalTag,id);}
function snapshotData(){return publications.at(-1).data;}
function cleanSnapshot(data){const result={...data};delete result.requestId;return result;}
let passed=0, failed=0;
function test(name,fn){
    reset();try{fn();passed++;console.log("PASS "+name);}
    catch(error){failed++;console.error("FAIL "+name+": "+error.stack);}
}
'''


TESTS = r'''
test("bridge requires numbered snapshot and focus requests",()=>{
    assert.ok(HAS_REQUEST_IDS,"Both native events must accept a requestId");
});
test("no tracked quest publishes an empty snapshot",()=>{
    assert.deepEqual(cleanSnapshot(request()),{questTag:0,questName:"",description:"",objectives:[]});
    assert.deepEqual(publications.map(item=>item.event),["map.planner.snapshot"]);
});
test("description retains completed/failed entries in stable native order",()=>{
    const children=[description("last",8),description("hidden",-1,JS_Inactive),
        description("completed",2,JS_Success),description("tie",2),description("failed",1,JS_Failed)];
    tracked=quest("q1",[group(children),group([description("ignored-group",-9)],-10)]);lockGraph(tracked);
    assert.equal(request().description,"EN:failed<br>EN:completed<br>EN:tie<br>EN:last<br>");
    if(HAS_NATIVE)assert.equal(snapshotData().description,nativeGetDescription(tracked));
});
test("native empty-description key handles empty and inactive first group",()=>{
    for(const children of [[],[description("hidden",0,JS_Inactive)],[description("empty")]]){
        tracked=quest("q1",[group(children),group([description("not-first")])]);
        const data=request();assert.equal(data.description,"EN:panel_journal_quest_empty_description");
        if(HAS_NATIVE)assert.equal(data.description,nativeGetDescription(tracked));
    }
});
if(HAS_NATIVE)test("64 shuffled description histories agree with native GetDescription",()=>{
    let seed=2317;
    function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed;}
    for(let iteration=0;iteration<64;iteration++){
        const children=Array.from({length:1+(random()>>>16)%12},(_,index)=>
            description("paragraph-"+index,((random()>>>16)%7)-3,(random()>>>16)%4));
        // Shuffle after constructing status/order fields to cover arbitrary child order.
        for(let index=children.length-1;index>0;index--){
            const other=(random()>>>16)%(index+1);[children[index],children[other]]=[children[other],children[index]];
        }
        tracked=quest("q1",[phase([]),group(children),group([description("ignored")])]);lockGraph(tracked);
        locale=iteration%2 ? "PL":"EN";
        assert.equal(request().description,nativeGetDescription(tracked),"history "+iteration);
    }
});
test("non-description and null children cannot become quest prose",()=>{
    tracked=quest("q1",[null,phase([]),node("CJournalQuestObjective"),
        group([null,pin("pin-low"),description("real")])]);lockGraph(tracked);
    assert.equal(request().description,"EN:real<br>");
});
test("revealed objectives preserve hierarchy order and native status",()=>{
    const completed=goal("o20",JS_Success),active=goal("o30"),hidden=goal("o40",JS_Inactive),
        failedGoal=goal("o50",JS_Failed),unsupported=goal("o60",9),later=goal("o10");
    tracked=quest("q1",[completed,phase([completed,null,pin("pin-low"),active,hidden]),
        group([description("prose")]),phase([failedGoal,unsupported,later])]);lockGraph(tracked);
    assert.deepEqual(request().objectives.map(row=>[row.tag,row.state]),
        [[20,"completed"],[30,"active"],[50,"failed"],[10,"active"]]);
});
test("titles/counters use native localization and counter helper",()=>{
    const objective=goal("o4294967295");counts.set(objective," 2/7");
    tracked=quest("q4294967294",[group([description("prose")]),phase([objective])]);lockGraph(tracked);
    const data=request();assert.equal(data.questTag,4294967294);assert.equal(data.objectives[0].tag,4294967295);
    assert.equal(data.questName,"EN:title-q4294967294");assert.equal(data.objectives[0].title,"EN:title-o4294967295 2/7");
    assert.ok(calls.includes("counter:o4294967295"));
    locale="PL";counts.set(objective," 3/7");const next=request();
    assert.equal(next.objectives[0].title,"PL:title-o4294967295 3/7");assert.equal(next.description,"PL:prose<br>");
});
test("only nonempty native pin children enable map focus",()=>{
    tracked=quest("q1",[phase([goal("o1",JS_Active,[null,pin(""),description("not-pin")]),
        goal("o2",JS_Active,[pin("pin-high")]),goal("o3")])]);lockGraph(tracked);
    assert.deepEqual(request().objectives.map(row=>row.hasPin),[false,true,false]);
});
test("completion and newly revealed goals refresh without tracking writes",()=>{
    const done=goal("o1"),next=goal("o2",JS_Inactive);
    tracked=quest("q1",[phase([done,next])]);lockGraph(tracked);
    const before=request();assert.deepEqual(before.objectives.map(row=>row.tag),[1]);
    statuses.set(done,JS_Success);statuses.set(next,JS_Active);
    const after=request();assert.deepEqual(after.objectives.map(row=>[row.tag,row.state]),[[1,"completed"],[2,"active"]]);
    assert.equal(before.objectives[0].state,"active");assert.equal(tracked.children[0].children[0],done);
});
test("loaded journal object replacement uses fresh handles even with same tags",()=>{
    const old=goal("o1",JS_Success);tracked=quest("q1",[phase([old])],"old-save-guid");request();
    const loaded=goal("o1");counts.set(loaded," 1/4");
    tracked=quest("q1",[group([description("loaded-save-prose")]),phase([loaded])],"loaded-save-guid");lockGraph(tracked);
    const data=request();assert.equal(data.description,"EN:loaded-save-prose<br>");
    assert.equal(data.objectives[0].state,"active");assert.equal(data.objectives[0].title,"EN:title-o1 1/4");
    tracked=null;assert.equal(request().questTag,0);
});
test("valid focus publishes native pin IDs/fallback and then refreshes",()=>{
    const objective=goal("o2",JS_Active,[pin(""),pin("pin-high"),description("not-pin"),pin("pin-low")]);
    tracked=quest("q1",[phase([objective])]);counts.set(objective," 2/5");lockGraph(tracked);
    focus("q1","o2");assert.deepEqual(publications.map(item=>item.event),["map.show.pin.from.list","map.planner.snapshot"]);
    const data=publications[0].data;const expected={array:[-1,17],
        fallbackData:{tracked:true,label:"EN:title-q1",description:"EN:title-o2 2/5"},plannerQuestTag:1,plannerObjectiveTag:2};
    if(HAS_REQUEST_IDS)expected.plannerRequestId=72;
    assert.deepEqual(data,expected);assert.equal(snapshotData().objectives[0].state,"active");
});
test("pinless active objective returns native fallback without inventing a pin",()=>{
    tracked=quest("q1",[phase([goal("o2")])]);focus("q1","o2");
    assert.deepEqual(publications[0].data.array,[]);assert.equal(snapshotData().objectives[0].hasPin,false);
});
test("quest changed after snapshot rejects stale focus and refreshes new quest",()=>{
    const oldGoal=goal("o2");tracked=quest("q1",[phase([oldGoal])]);request();
    tracked=quest("q3",[phase([goal("o4")])]);lockGraph(tracked);publications=[];
    focus("q1","o2");assert.deepEqual(publications.map(item=>item.event),["map.planner.snapshot"]);
    assert.equal(snapshotData().questTag,3);
});
test("absent quest/objective, foreign parent and nonobjective tags reject focus",()=>{
    for(const variant of ["no-quest","missing","wrong-type","no-parent","foreign-parent","same-tag-old-guid"]){
        reset();const objective=goal("o2");tracked=quest("q1",[phase([objective])]);
        if(variant==="no-quest")tracked=null;
        if(variant==="missing")entries.delete("o2");
        if(variant==="wrong-type")entries.set("o2",pin("pin-low"));
        if(variant==="no-parent")objective.parent=null;
        if(variant==="foreign-parent")objective.parent=quest("q9",[]);
        if(variant==="same-tag-old-guid")objective.parent=quest("q1",[],"old-save-guid");
        lockGraph(tracked);focus("q1","o2");
        assert.deepEqual(publications.map(item=>item.event),["map.planner.snapshot"],variant);
    }
});
test("objective completion/failure/deactivation after snapshot rejects focus",()=>{
    for(const status of [JS_Success,JS_Failed,JS_Inactive,9]){
        reset();const objective=goal("o2");tracked=quest("q1",[phase([objective])]);lockGraph(tracked);request();
        statuses.set(objective,status);publications=[];focus("q1","o2");
        assert.deepEqual(publications.map(item=>item.event),["map.planner.snapshot"],"status "+status);
        assert.equal(snapshotData().objectives.length,[JS_Inactive,9].includes(status)?0:1);
    }
});
test("equal quest GUID permits a different native parent handle",()=>{
    const objective=goal("o2");tracked=quest("q1",[phase([objective])],"shared-guid");
    objective.parent=quest("q1",[],"shared-guid");lockGraph(tracked);focus("q1","o2");
    assert.equal(publications[0].event,"map.show.pin.from.list");
});
if(HAS_REQUEST_IDS){
    test("snapshot and focus response echo caller request identity",()=>{
        tracked=quest("q1",[phase([goal("o2")])]);assert.equal(request(123).requestId,123);
        publications=[];focus("q1","o2",456);assert.equal(publications[0].data.plannerRequestId,456);
        assert.equal(snapshotData().requestId,456);
    });
    test("nonpositive focus request IDs cannot move the camera",()=>{
        for(const id of [0,-1]){
            reset();tracked=quest("q1",[phase([goal("o2")])]);focus("q1","o2",id);
            assert.ok(publications.every(item=>item.event!=="map.show.pin.from.list"));
        }
    });
    test("nonpositive snapshot request IDs produce no reads or response",()=>{
        OnPlannerRequestData(0);OnPlannerRequestData(-1);
        assert.deepEqual(publications,[]);assert.deepEqual(calls,[]);
    });
}
console.log(`${passed} journal adapter checks passed; ${failed} failed; native-description comparison ${HAS_NATIVE?"enabled":"not requested"}.`);
if(failed)process.exitCode=1;
'''


def run(source, native=""):
    translated = transpile(source)
    ids = all(re.search(name + r"\s*\([^)]*\brequestId\s*:\s*int", source)
              for name in ("OnPlannerRequestData", "OnPlannerFocusObjective"))
    program = PREAMBLE + f"\nconst HAS_NATIVE={str(bool(native)).lower()}, HAS_REQUEST_IDS={str(ids).lower()};\n"
    program += translated + "\n" + native + "\n" + TESTS
    with tempfile.TemporaryDirectory(prefix="traveler-journal-tests-") as directory:
        path = Path(directory) / "adapter-contract.cjs"
        path.write_text(program)
        return subprocess.run(["node", str(path)], capture_output=True, text=True, timeout=30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-journal", type=Path)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parent / "source/planner_map_focus.ws")
    parser.add_argument("--verify-mutations", action="store_true", help="Also prove the suite rejects two historical regressions in temporary source copies")
    args = parser.parse_args()
    source = args.source.read_text()
    native = native_description(args.native_journal.read_text()) if args.native_journal else ""
    print("Adapter SHA256 " + hashlib.sha256(source.encode()).hexdigest(), flush=True)
    result = run(source, native)
    print(result.stdout, end="")
    print(result.stderr, end="")
    if result.returncode:
        raise SystemExit(result.returncode)
    if args.verify_mutations:
        mutations = {
            "completed description hidden": ("journal.GetEntryStatus(descriptionEntry) != JS_Inactive", "journal.GetEntryStatus(descriptionEntry) == JS_Active", "description retains completed/failed entries"),
            "stale foreign parent accepted": ("parentQuest.guid == trackedQuest.guid", "true", "absent quest/objective, foreign parent"),
            "journal tracking write attempted": ("currentQuest = journal.GetTrackedQuest();", "currentQuest = journal.GetTrackedQuest(); journal.SetTrackedQuest(currentQuest);", "no tracked quest publishes an empty snapshot"),
        }
        for name, (before, after, expected_failure) in mutations.items():
            if source.count(before) != 1:
                raise SystemExit("Mutation target changed: " + name)
            mutated = run(source.replace(before, after), native)
            if mutated.returncode == 0 or "FAIL " + expected_failure not in mutated.stderr:
                raise SystemExit("Mutation was not rejected for the intended contract: " + name)
            print("PASS regression control: " + name)


if __name__ == "__main__":
    main()
