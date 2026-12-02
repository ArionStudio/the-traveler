#!/usr/bin/env python3
"""Execute actual privately composed wmDraw/rsDraw with native geometry mocked."""
import argparse
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T = load("click_layout_owned_runtime", ROOT / "test-run-preferences-ui.py")
R = load("click_layout_composer", ROOT / "refresh-input-actions.py")


def program(base):
    methods = R.R.methods(base)
    source = T.program(T.SOURCE.read_text()).split("let passed=0,failed=0;function test", 1)[0]
    source = source.replace("let wmMove=null,", 'let ndNextButton=Object.assign(hint(),{visible:false}),ndFollowButton=Object.assign(hint(),{visible:false});\n let wmTab="known",wpIndex=0,wpData=[],wmMemberButton=hint(),wmBeginButton=hint();\n let wmMove=null,')
    source = source.replace("const wmUpButton=null,wmDownButton=null;", "const wmUpButton=hint(),wmDownButton=hint();")
    source = source.replace("function clip(){return {visible:true,", "function clip(){return {y:0,visible:true,")
    source = source.replace("function driver(){", "function driver(nativeHintWidth=175){")
    source = source.replace("getViewWidth(){return 100;}", "getViewWidth(){return nativeHintWidth;}")
    source = source.replace("function wmLayout(buttons,row){row.buttons=buttons.filter(x=>x.visible);row.mcBackground.height=36;}", T.lower(methods["wmLayout"]))
    source = source.replace(" rsInit();", '''
 function wmEnsureControls(){}function ndEnsureControls(){}function wmSummaryText(){return 'summary';}function ndDrawControls(){}
 const wmAdapter={getView(){return {selectedFresh:false,known:{fresh:true},metadataFresh:false};}};
 function InputManager(){}InputManager.getInstance=()=>({isGamepad(){return false;}});
 function wmHideShortcut(){}function wmFitDetails(){}function wmDetailsAvailable(){return false;}function wmCanAdd(){return false;}
''' + T.lower(methods["wmDraw"]) + "\n rsInit();")
    source = source.replace("OpenTravelerRunPreferences,ApplyTravelerRunPreferences,", "wmDraw,OpenTravelerRunPreferences,ApplyTravelerRunPreferences,")
    source = source.replace("controls(){return {panel:", "controls(){return {tabs:wmTabs,summary:wmSummary,info:wpInfo,listFooter:wpFooter,panel:")
    return source + r'''
for(const width of [80,175,350]){
 const d=driver(width);d.wmDraw();const c=d.controls();
 assert.equal(c.summary.y,c.tabs.mcBackground.height+6,'summary must follow final three-control tab height');
 assert.ok(c.info.y>=c.summary.y+c.summary.mcBackground.height,'info must follow summary');
 assert.ok(c.listFooter.y>=c.summary.y+c.summary.mcBackground.height,'footer must follow summary');
 console.log('PASS actual composed tab/summary/footer geometry at native hint width '+width);
}
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--mutations", action="store_true")
    args = parser.parse_args()
    source = args.baseline.read_text(encoding="utf-8-sig")
    result = T.C.execute(program(source))
    print(result.stdout, end="")
    print(result.stderr, end="")
    assert result.returncode == 0
    if args.mutations:
        changed = R.R.J.once(source, "            rsLayoutTabs();\n            wmTabs.y=0;", "            wmLayout([wmKnownButton,wmSelectedButton],wmTabs);\n            wmTabs.y=0;")
        result = T.C.execute(program(changed))
        assert result.returncode != 0 and "summary must follow" in result.stderr
        print("PASS mutation detects final settings-tab layout performed after content shift")


if __name__ == "__main__":
    main()
