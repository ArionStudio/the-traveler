#!/usr/bin/env python3
"""Append seven grouping labels to a new native DB. No installation."""
from pathlib import Path
import argparse,importlib.util,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
KEYS={'rename_group','create_run','create_branch','move_group','all_saves','legacy_group','group_action'}
spec=importlib.util.spec_from_file_location('groups_native_locale',ROOT/'prepare-management-localization.py');N=importlib.util.module_from_spec(spec);spec.loader.exec_module(N);N.KEYS=KEYS;N.generator.PREFIX='the_traveler_groups_'
def prepare(source,output,id_space,catalog):
 result=N.prepare(source,output,id_space,catalog,keys=KEYS);result['kind']='private-native-run-branch-group-localization-v2';return result
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--id-space',type=int,required=True);a=p.parse_args()
 receipt=a.out.with_suffix('.receipt.json')
 if receipt.exists():raise ValueError('New receipt required')
 result=prepare(a.source,a.out,a.id_space,json.loads((HERE/'planner-group-locales.json').read_text()));receipt.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
