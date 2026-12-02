"""Run focus settings, preset parsing and all23 onboarding cases on the merge."""
import argparse,importlib.util,re,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def normalized(p):return re.sub(r'\)\s*:\s*(Boolean|String|Number|int|uint|Object|Array|void)',r'):\1',p.read_text())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--menu',type=Path,required=True);p.add_argument('--focus-base',type=Path,required=True);a=p.parse_args()
 P=load('merged_menu_preferences',HERE.parent/'quest-focus-v1/test-preferences.py')
 with tempfile.TemporaryDirectory(prefix='native-save-focus-')as directory:
  d=Path(directory);(d/'IngameMenu.as').write_text(normalized(a.menu));(d/'MapMenu.as').write_text(normalized(a.focus_base/'readback/scripts/red/game/witcher3/menus/worldmap/MapMenu.as'));P.HERE=d
  for result in [P.ui(),P.menu(),P.onboarding()]:print(result.stdout,end='');print(result.stderr,end='');assert result.returncode==0
