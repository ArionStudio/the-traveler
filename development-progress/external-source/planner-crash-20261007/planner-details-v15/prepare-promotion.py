from pathlib import Path
import hashlib,json
private=Path(__file__).resolve().parent
source=(private/'MapMenu.as').read_text()
start=source.index('        // Native UI verification slice.')
end=source.index('\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',start)
fragment=source[start:end].rstrip()+'\n'
p=private/'promotion';(p/'source').mkdir(parents=True,exist_ok=True)
(p/'source/PlannerMapSlice.as.inc').write_text(fragment)
repo=Path('/home/user/projects/private/the-traveler/mod-development/native-ui-probe')
(p/'source/PlannerMapLocalization.as.inc').write_text((repo/'source/PlannerMapLocalization.as.inc').read_text())
t=(private/'test-projection.py').read_text().replace("source = (Path(__file__).resolve().parent / 'MapMenu.as').read_text()", "source = (Path(__file__).resolve().parent / 'source/PlannerMapSlice.as.inc').read_text()")
t=t.replace('localization = source',"localization = (Path(__file__).resolve().parent / 'source/PlannerMapLocalization.as.inc').read_text()")
t=t.replace("'wpFocusResult','wpRequestData'", "'wpFocusResult','wpScrollDetails','wpRequestData'")
t=t.replace('function wpScrollDetails(){}\n','')
extra=r'''
test('uncreated panel ignores closed input focus wheel and close callbacks',()=>{
 uncreatePanel();wpReady=true;wpEntry=button();wpQuestTag=7;wpData=[objective(1)];wpQuest=snapshot(7,wpData);wpHasSnapshot=true;
 for(const key of [KeyCode.UP,KeyCode.DOWN,KeyCode.ENTER,KeyCode.ESCAPE,KeyCode.F,KeyCode.G])assert.equal(wpHandleInput(input(key)),false);
 wpFocusResult({plannerQuestTag:7,plannerObjectiveTag:1},true);wpScrollDetails({delta:1,stopImmediatePropagation(){throw new Error('Closed wheel consumed');}});wpClose();wpDrawPreservingScroll();
 assert.equal(wpPanel,null);assert.equal(wpInfo,null);assert.equal(wpDetails,false);assert.equal(wpFocusMessage,'');assert.equal(newRows,0);assert.equal(events.length,0);
});
test('uncreated panel follows native locale and device entry without constructing clips',()=>{
 uncreatePanel();wpInit();wpUpdatePlacement({});assert.equal(wpEntry.label,'PL:the_traveler_planner_planner');
 CoreComponent.gameLanguage='EN';wpUpdatePlacement({});assert.equal(wpEntry.label,'EN:the_traveler_planner_planner');assert.equal(wpInfo,null);assert.equal(newRows,0);
});
'''
t=t.replace('if(failures.length){',extra+'if(failures.length){').replace("'of 41'","'of 43'").replace("'41 checks passed'","'43 checks passed'")
(p/'test-projection.py').write_text(t)
manifest={str(file.relative_to(p)):hashlib.sha256(file.read_bytes()).hexdigest() for file in [p/'source/PlannerMapSlice.as.inc',p/'source/PlannerMapLocalization.as.inc',p/'test-projection.py']}
(p/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest))
