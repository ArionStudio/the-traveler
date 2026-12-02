#!/usr/bin/env python3
"""Execute actual exported Insert adapter/Map methods at declared boundaries."""
import argparse
import importlib.util
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('insert_emitted_ui',HERE/'test-ui.py')
U=importlib.util.module_from_spec(s);s.loader.exec_module(U)

def format_types(text):
    # FFDec inserts whitespace before return annotations. This only changes
    # formatting for the source-lowering tool, never instructions or behavior.
    return re.sub(r'\)\s*:\s*(Boolean|String|Number|int|Object|Array|void)',r'):\1',text)

def run(readback):
    root=Path(readback)/'scripts'
    adapter=format_types((root/'TravelerManualSelection.as').read_text())
    source=(root/'red/game/witcher3/menus/worldmap/MapMenu.as').read_text()
    assert re.search(r'private\s+var\s+piButton\s*:\s*MovieClip\s*;',source)
    methods=U.C.J.methods(source,r'\w+',None)
    selected=['wjCancelDetail','wmFrame','wmMemberClick','wmBeginClick','wmUpClick','wmDownClick','wmQueue',
              'piCancel','piCurrent','piOffer','piStart','piTarget','piCommit','piHandleInput','piInfo','piDraw','piClick']
    glue=format_types('var piPreview=null,piButton=null,piSerial=0;\n'+'\n'.join(methods[n]for n in selected))
    results=[U.T.run_as(adapter),U.T.execute(U.T.native_program()+U.T.A.BROWSER.transpile(U.T.A.BROWSER.SOURCE.read_text())+
             U.T.lower(adapter)+U.BOUNDARIES+U.U.lowered(glue)+U.CASES)]
    for result in results:
        print(result.stdout,end='');print(result.stderr,end='')
        if result.returncode:return result.returncode
    print('PASS emitted MovieClip type, 8 adapter + 10 actual composed/native pipelines')
    return 0

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--readback',type=Path,required=True)
    raise SystemExit(run(parser.parse_args().readback))
