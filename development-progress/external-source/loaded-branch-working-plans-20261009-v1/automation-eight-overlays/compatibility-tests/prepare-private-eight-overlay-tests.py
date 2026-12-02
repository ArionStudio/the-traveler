from pathlib import Path
import hashlib,json
R=Path('/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner');O=Path('/tmp/witcher-audit/branch-plans-eight-overlays-v1');UI=R.parent.parent/'native-ui-probe'
sourcePins={}
for name in ['test_isolated_relaunch.py','test_isolated_cold_prepare.py','test_library_runtime_overlays.py','test_preset_runtime_overlays.py']:
 raw=(R/name).read_bytes();sourcePins[name]=hashlib.sha256(raw).hexdigest();s=raw.decode()
 if name=='test_isolated_cold_prepare.py':s=s.replace("self.assertEqual(text.count('$rows+=ReadFile '),6)","self.assertEqual(text.count('$rows+=ReadFile '),8)")
 if name=='test_library_runtime_overlays.py':s=s.replace("source.count('$rows+=ReadFile '),6","source.count('$rows+=ReadFile '),8").replace('$rows.Count -notin @(0,2,4,6)','$rows.Count -notin @(0,2,4,6,8)')
 if name=='test_preset_runtime_overlays.py':
  s=s.replace('self.fixture.row(name) for name in r.ALL_OVERLAYS','self.fixture.row(name) for name in r.BASE_OVERLAYS').replace('set(r.ALL_OVERLAYS)]','set(r.BASE_OVERLAYS)]')
  s=s.replace("text.count('$rows+=ReadFile '),6","text.count('$rows+=ReadFile '),8").replace('$rows.Count -notin @(0,2,4,6)','$rows.Count -notin @(0,2,4,6,8)')
  s=s.replace("root=Path(__file__).resolve().parents[2]/'native-ui-probe/config/settings-presets'",'root=Path('+repr(str(UI/'config/settings-presets'))+')')
 target=O/name;assert not target.exists();target.write_text(s)
receipt={'scope':'private compatibility expectations only','sourceTestSHA256':sourcePins,'candidateTestSHA256':{name:hashlib.sha256((O/name).read_bytes()).hexdigest()for name in sourcePins},'sharedTestsEdited':False}
(O/'compatibility-tests.json').write_text(json.dumps(receipt,indent=2)+'\n')
