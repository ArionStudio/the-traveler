#!/usr/bin/env python3
"""Execute decompiled, emitted quest-focus methods with existing native/UI boundaries."""
import argparse,importlib.util,re,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent.parent/"quest-focus-v1"
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def normalized(p):
 s=p.read_text();s=re.sub(r'\)\s*:\s*(Boolean|String|Number|int|uint|Object|Array|void)',r'):\1',s)
 return s
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--artifact',type=Path,required=True);a.add_argument('--combined',action='store_true',default=True);a.add_argument('--map-source',type=Path);args=a.parse_args();o=args.artifact
 F=load('emitted_focus',HERE/'test-focus.py');P=load('emitted_preferences',HERE/'test-preferences.py');I=load('emitted_integration',HERE/'test-integration.py')
 with tempfile.TemporaryDirectory(prefix='focus-emitted-') as directory:
  d=Path(directory)
  for name,p in [('TravelerJourneyPlanner.as',o/'readback/scripts/TravelerJourneyPlanner.as'),('MapMenu.as',args.map_source or o/'readback/scripts/red/game/witcher3/menus/worldmap/MapMenu.as'),('IngameMenu.as',o/'menu-readback/scripts/red/game/witcher3/menus/mainmenu/IngameMenu.as')]: (d/name).write_text(normalized(p))
  F.SOURCE=d/'TravelerJourneyPlanner.as';P.HERE=d;I.HERE=d;I.F.SOURCE=F.SOURCE;I.source=F.SOURCE.read_text()
  if args.combined:
   original_fragment=I.G.fragment;methods=I.C.J.methods((d/'MapMenu.as').read_text(),r'\w+',None)
   def combined_fragment(source=None):
    fragment=original_fragment(source);before=I.C.J.methods(fragment,r'\w+',None)
    for name in ['rpReceive','rpCancel']:fragment=fragment.replace(before[name],methods[name])
    # Exception-plan cancellation is an unrelated boundary; choice and journey
    # ownership methods below are the actual emitted methods.
    fragment+='\nprivate function epCancel():void {}\nprivate var ccSerial:int=0;private var ccState:Object=null;private var ccRemember:Object=null;\n'
    fragment+='\n'.join(value for key,value in methods.items() if key.startswith('cc') or key in ['cpParse','cpRestore'])
    return fragment
   I.G.fragment=combined_fragment

  for r in [F.run(),P.ui(),P.menu(),P.onboarding(),I.regression(),I.F.J.pipeline(I.source),I.glue()]:
   print(r.stdout,end='');print(r.stderr,end='');assert r.returncode==0
