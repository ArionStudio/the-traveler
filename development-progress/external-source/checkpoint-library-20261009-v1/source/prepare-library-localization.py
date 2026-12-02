#!/usr/bin/env python3
"""Append only owned library labels to a new native localization DB candidate."""
from pathlib import Path
import argparse,importlib.util,json
ROOT=Path(__file__).resolve().parent
KEYS={'library','unassigned','detached','empty','explicit_grouping','history_unavailable','open_load','confirm_replace','forget','confirm_forget','confirm_unassign','editing'}
spec=importlib.util.spec_from_file_location('library_locale_native',ROOT/'prepare-management-localization.py');N=importlib.util.module_from_spec(spec);spec.loader.exec_module(N);N.KEYS=KEYS;N.generator.PREFIX='the_traveler_library_'
def prepare(source,output,id_space,catalog):
    result=N.prepare(source,output,id_space,catalog,keys=KEYS);result['kind']='private-native-checkpoint-library-localization-v1';return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--id-space',type=int,required=True);a=p.parse_args();receipt=a.out.with_suffix('.receipt.json')
    if receipt.exists():raise ValueError('New receipt required')
    result=prepare(a.source,a.out,a.id_space,json.loads((ROOT/'source/planner-library-locales.json').read_text()));receipt.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
