from pathlib import Path
import re, shutil, subprocess
p=Path(__file__).resolve().parent;prev=p.parent/'planner-details-v21'
s=(prev/'MapMenu.as').read_text()
s=re.sub(r'^\s*trace\("\[WP21\][^\n]*\);\n','',s,flags=re.M)
s=s.replace('        private var wpTraceFrames:int = 0;\n','').replace('            var diagnostic:Boolean = wpTraceFrames<2;\n','')
s=re.sub(r'^\s*if\(diagnostic\).*\n','',s,flags=re.M)
s=s.replace('trace("[WP21] matched Planner input code="+d.code);','')
assert '[WP21]' not in s and 'wpTraceFrames' not in s
(p/'MapMenu.as').write_text(s)
t=(prev/'test-projection.py').read_text().replace('function trace(){}\n','').replace('var wpTraceFrames=0;\n','').replace('wpTraceFrames=0;newRows=0;','newRows=0;')
(p/'test-projection.py').write_text(t)
(p/'build_private.py').write_text((prev/'build_private.py').read_text())
(p/'test-formatter-bytecode.py').write_text((prev/'test-formatter-bytecode.py').read_text())
# Verify the only functional source delta is diagnostic removal.
def remove_diagnostics(text):
 text=re.sub(r'^\s*trace\("\[WP21\][^\n]*\);\n','',text,flags=re.M)
 text=text.replace('        private var wpTraceFrames:int = 0;\n','').replace('            var diagnostic:Boolean = wpTraceFrames<2;\n','')
 text=re.sub(r'^\s*if\(diagnostic\).*\n','',text,flags=re.M)
 return text.replace('trace("[WP21] matched Planner input code="+d.code);','')
normalize=lambda text:'\n'.join(line.strip() for line in text.splitlines() if line.strip())
assert normalize(s)==normalize(remove_diagnostics((prev/'MapMenu.as').read_text()))
# Prepare only private promotion files, using existing unchanged local composition helpers.
q=p/'promotion';(q/'source').mkdir(parents=True,exist_ok=True)
start=s.index('        // Native UI verification slice.');end=s.index('\t\tprivate const GOTO_WORLD_HINT_HIDDEN_Y:Number = 946;',start)
(q/'source/PlannerMapSlice.as.inc').write_text(s[start:end].rstrip()+'\n')
repo=Path('/home/user/projects/private/the-traveler/mod-development/native-ui-probe')
for name in ['PlannerMapLocalization.as.inc','PlannerMapActionBar.as.inc']:shutil.copyfile(repo/'source'/name,q/'source'/name)
shutil.copyfile(repo/'compose.py',q/'compose.py')
t=t.replace("source = (Path(__file__).resolve().parent / 'MapMenu.as').read_text()", "source = (Path(__file__).resolve().parent / 'source/PlannerMapSlice.as.inc').read_text()")
t=t.replace('localization = source',"localization = (Path(__file__).resolve().parent / 'source/PlannerMapLocalization.as.inc').read_text()")
(q/'test-projection.py').write_text(t)
subprocess.run(['python3',str(q/'compose.py'),'--base','/tmp/witcher-redkit-isolated/MapMenu-probe-manager-types.as','--out',str(q/'MapMenu-recomposed.as')],check=True)
assert (q/'MapMenu-recomposed.as').read_bytes()==(p/'MapMenu.as').read_bytes()
print('Clean v22 prepared; diagnostic-only delta; private fragment recomposes byte-identically')
