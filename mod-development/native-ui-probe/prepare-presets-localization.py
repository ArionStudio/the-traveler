#!/usr/bin/env python3
"""Append preset keys to a new private native localization DB; no installation."""
from pathlib import Path
import argparse, importlib.util, json
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('presets_localization_base',ROOT/'prepare-management-localization.py')
H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
CATALOG=json.loads((ROOT/'source/planner-presets-locales.json').read_text())
KEYS=set(CATALOG['EN'])
H.KEYS=KEYS
H.generator.PREFIX='the_traveler_presets_'

def prepare(source,output,id_space):
    receipt=H.prepare(source,output,id_space,CATALOG,keys=KEYS)
    receipt['kind']='private-native-presets-localization-v1'
    receipt.update(json.loads((ROOT/'source/planner-presets-localization-status.json').read_text()))
    return receipt

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--id-space',type=int,required=True);a=p.parse_args()
    receipt=prepare(a.source,a.out,a.id_space);print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
