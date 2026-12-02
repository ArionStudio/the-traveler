#!/usr/bin/env python3
"""Execute this probe's actual WS control flow against an isolated native API model.

This is not a WitcherScript compiler or persistence test. Optional private source
audit verifies declarations/registration evidence without publishing stock code.
"""
import argparse
import configparser
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--native-source-root", type=Path)
args = parser.parse_args()
source_path = HERE / "traveler_profile_preferences.ws"
source = source_path.read_text(encoding="utf-8")
assert not re.search(r"\bevent\b|\bWriteIniFile\b|\bResetGroupToDefaults\b|\bNULL\b", source)
# Translate declarations/casts only; preserve the actual branches and API calls.
js = re.sub(r"//[^\n]*", "", source)
js = re.sub(r"\bexec function\s+(\w+)\(([^)]*)\)",
            lambda m: "function " + m[1] + "(" + re.sub(r"\s*:\s*\w+", "", m[2]) + ")", js)
js = re.sub(r"var ([\w, ]+)\s*:\s*\w+;", r"var \1;", js)
js = js.replace("(CR4CommonMainMenuBase)gui.GetRootMenu()", "asMainMenu(gui.GetRootMenu())")
js = js.replace("(CInGameConfigWrapper)", "").replace("NULL", "null")
assert not re.search(r"\bexec\b|\bvar \w+\s*:", js)
model = r'''
const assert = require('node:assert/strict');
let checks = 0, theGame, thePlayer, calls, logs, values, registered, root;
const unicode = "Zażółć gęślą jaźń · Łódź · 日本語 · العربية";
function StrLen(s) { return s.length; }
function LogChannel(c, s) { assert.equal(c, 'TheTravelerProbe'); logs.push(s); }
function asMainMenu(r) { return r && r.kind === 'main' ? r : null; }
function check(predicate, message) { assert.ok(predicate, message); checks++; }
function reset(options = {}) {
  calls = []; logs = []; values = new Map(); registered = options.registered !== false;
  root = options.root || {kind:'main'};
  thePlayer = options.player || null;
  const config = {
    SetRawConfigValueByStr(g,k,v) { calls.push(['write',g,k,v]); values.set(g+'/'+k,v); },
    GetRawConfigValueByStr(g,k) { calls.push(['read',g,k]); return values.get(g+'/'+k) || ''; },
    GetGroupIdx(g) { calls.push(['group',g]); return registered ? 3 : -1; },
    GetGroupsNum() { return 4; },
    IsGroupVisible(g) { calls.push(['visible',g]); return true; },
    DoGroupHasTag(g,t) { calls.push(['tag',g,t]); return t==='customDisplayName'; },
    GetVarsNumByGroupName(g) { calls.push(['vars',g]); return 1; }
  };
  theGame = options.noGame ? null : {
    GetInGameConfigWrapper() { return options.noWrapper ? null : config; },
    SaveUserSettings() { calls.push(['flush']); },
    GetGuiManager() { return options.noGui ? null : {GetRootMenu() {return root;}}; }
  };
}
'''
cases = r'''
for (const [confirmation,epoch] of [['wrong','a'],['write-the_traveler-probe',''],
      ['write-the_traveler-probe','x'.repeat(129)]]) {
  reset(); traveler_probe_profile_write(confirmation,epoch);
  check(calls.length===0 && logs[0].includes('rejected'), 'Rejected input has no native effects');
}
for (const epoch of ['a','x'.repeat(128)]) {
  reset(); traveler_probe_profile_write('write-the_traveler-probe',epoch);
  check(calls.length===3 && calls.every(c=>c[0]==='write' && c[1]==='the_traveler'), 'Exactly three own-namespace setters');
  check(values.get('the_traveler/probe_g3_epoch')===epoch, 'Exact bounded epoch');
  check(values.get('the_traveler/probe_g3_unicode')===unicode, 'Exact Unicode fixture');
  check(values.get('the_traveler/probe_g3_enabled')==='true', 'Boolean stored as native string');
  check(logs[0].includes('durability=unverified') && !calls.some(c=>c[0]==='flush'), 'Writing cannot claim persistence or implicitly flush');
  calls=[]; logs=[]; traveler_probe_profile_read();
  check(calls.length===3 && calls.every(c=>c[0]==='read' && c[1]==='the_traveler'), 'Read touches only own keys');
  check(logs.some(s=>s==='PROFILE_READ|epoch='+epoch) && logs.some(s=>s==='PROFILE_READ|unicode='+unicode), 'Immediate read exposes exact returned values');
}
reset(); traveler_probe_profile_read();
check(logs.length===3 && logs.every(s=>s.endsWith('=')), 'Empty values are retained, not invented');
for (const option of [{noGame:true},{noWrapper:true}]) {
  reset(option); traveler_probe_profile_write('write-the_traveler-probe','a'); traveler_probe_profile_read(); traveler_probe_profile_context();
  check(calls.length===0 && logs.length===3, 'Unavailable native game/wrapper has no effects');
}
reset(); traveler_probe_profile_flush('wrong');
check(calls.length===0 && logs[0].includes('rejected'), 'Flush requires its own confirmation');
reset({noGame:true}); traveler_probe_profile_flush('flush-the_traveler-probe');
check(calls.length===0, 'Missing game cannot flush');
reset(); traveler_probe_profile_flush('flush-the_traveler-probe');
check(calls.length===1 && calls[0][0]==='flush' && logs[0].includes('durability=unverified'), 'Exactly one native flush, no setter and no saved claim');
reset(); traveler_probe_profile_context();
check(logs.some(s=>s.includes('main_menu_root=true|player_present=false')), 'Read-only main-menu context before player');
check(calls.every(c=>!['write','flush'].includes(c[0])), 'Context has no setters/flush');
check(logs.some(s=>s.includes('custom_display_name=true|vars=1')), 'Registered own group reports exact native metadata');
reset({registered:false}); traveler_probe_profile_context();
check(calls.length===1 && calls[0][0]==='group' && logs.length===2, 'Missing group avoids visibility/tag/var queries');
reset({root:{kind:'game'},player:{}}); traveler_probe_profile_context();
check(logs[0].includes('main_menu_root=false|player_present=true'), 'Loaded gameplay cannot masquerade as pre-load root');
reset({noGui:true}); traveler_probe_profile_context();
check(logs[0].includes('main_menu_root=false'), 'Missing GUI is safe');
console.log(JSON.stringify({behavior_checks:checks, native_execution:false, durability:'unverified'}));
'''
run = subprocess.run(["node", "-e", model + js + cases], capture_output=True, text=True)
if run.returncode:
    raise SystemExit(run.stderr)
result = json.loads(run.stdout)
xml_path = HERE / "profile-config/bin/config/r4game/user_config_matrix/pc/the_traveler_probe.xml"
group = ET.parse(xml_path).getroot().find("Group")
assert group is not None and group.attrib == {
    "id": "the_traveler", "displayName": "the_traveler_planner_planner", "tags": "customDisplayName"}
variables = group.findall("./VisibleVars/Var")
assert len(variables) == 1 and variables[0].attrib == {
    "id": "probe_g3_enabled", "displayName": "the_traveler_planner_active", "displayType": "TOGGLE"}
ini = configparser.ConfigParser()
ini.read(HERE / "profile-config/bin/config/base/the_traveler_probe.ini")
assert ini.sections() == ["the_traveler"]
assert dict(ini["the_traveler"]) == {"probe_g3_epoch": "", "probe_g3_unicode": "", "probe_g3_enabled": "false"}
result["config_checks"] = 4
result["source_sha256"] = hashlib.sha256(source.encode()).hexdigest()
result["native_evidence"] = []
if args.native_source_root:
    patterns = {
        "scripts/game/inGameConfigWrapper.ws": [
            r"import final function GetRawConfigValueByStr\(\s*groupName\s*:\s*string,\s*varName\s*:\s*string\s*\)\s*:\s*string;",
            r"import final function SetRawConfigValueByStr\(\s*groupName\s*:\s*string,\s*varName\s*:\s*string,\s*varValue\s*:\s*string\s*\);",
            r"import final function GetGroupIdx\(\s*groupName\s*:\s*string\s*\)\s*:\s*int;"],
        "scripts/game/r4Game.ws": [r"import final function SaveUserSettings\(\);"],
        "profile-storage/content/content0/scripts/game/gui/r4guimanager.ws": [r"import final function GetRootMenu\(\)\s*:\s*CR4Menu;"],
        "scripts/game/gui/main_menu/ingamemenu/igmOptions.ws": [r"DoGroupHasTag\(\s*groupName,\s*'customDisplayName'\s*\)", r"IngameMenu_FillArrayFromConfigGroup\(.*?isMainMenu\s*\)"],
        "profile-storage/bin/config/r4game/ingameconfig.ini": [r'MatrixPath="r4game\\user_config_matrix\\"'],
    }
    for relative, expressions in patterns.items():
        path = args.native_source_root / relative
        data = path.read_bytes()
        text = data.decode("utf-8-sig")
        lines = []
        for expression in expressions:
            match = re.search(expression, text)
            assert match, f"Missing native evidence: {relative}: {expression}"
            lines.append(text.count("\n", 0, match.start()) + 1)
        result["native_evidence"].append({"path": str(path), "lines": lines, "sha256": hashlib.sha256(data).hexdigest()})
print(json.dumps(result, ensure_ascii=False, indent=2))
