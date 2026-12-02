#!/usr/bin/env python3
"""Prepare a separate v3 packet parser; original v1/v2 parser stays unchanged."""
from pathlib import Path
import hashlib,argparse
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'checkpoint-snapshot-export-v1/compare-snapshots.py'
def build(source):
 source=source.replace("LITERAL_CODEC='literal_space_cr_lf_tab_v2'","LITERAL_CODEC='literal_space_cr_lf_tab_v2'\nSCANNER_CODEC='native_byte_scanner_v3'\ndef prefix(codec):return 'v1:'if codec==STORAGE_CODEC else 'v3:'if codec==SCANNER_CODEC else 'v2:'\ndef native_units(s,codec):return len(s.encode('utf-8'))if codec==SCANNER_CODEC else units(s)")
 source=source.replace('codec not in SOURCE_CODECS.values()','codec not in (*SOURCE_CODECS.values(),SCANNER_CODEC)').replace('codec==LITERAL_CODEC:', 'codec in (LITERAL_CODEC,SCANNER_CODEC):')
 source=source.replace("return ('v1:'if codec==STORAGE_CODEC else 'v2:')+s",'return prefix(codec)+s')
 source=source.replace("prefix='v1:'if codec==STORAGE_CODEC else 'v2:'",'marker=prefix(codec)').replace('startswith(prefix)','startswith(marker)').replace('re.escape(prefix)','re.escape(marker)')
 source=source.replace('unsigned(n,4096)!=units(value)','unsigned(n,4096)!=native_units(value,codec)').replace('observed+=units(char)','observed+=native_units(char,codec)')
 source=source.replace('ended=False;codec=None','ended=False;codec=None;source_token=None')
 old='''  current_codec=SOURCE_CODECS[token]
  if codec is not None and current_codec!=codec:raise ValueError('Mixed snapshot source codecs')
  codec=current_codec'''
 new='''  if source_token is not None and token!=source_token:raise ValueError('Mixed snapshot source codecs')
  source_token=token'''
 assert old in source;source=source.replace(old,new)
 old="   encoded_start=line_start+marker+receipt.index('|data=')+6\n   fields[index],pos=whole_field(text,encoded_start,codec)"
 new="""   encoded_start=line_start+marker+receipt.index('|data=')+6
   current_codec=SCANNER_CODEC if token=='checkpoint-snapshot-v2' and text.startswith('v3:',encoded_start) else SOURCE_CODECS[token]
   if codec is not None and codec!=current_codec:raise ValueError('Mixed storage formats')
   codec=current_codec
   fields[index],pos=whole_field(text,encoded_start,codec)"""
 assert old in source;source=source.replace(old,new).replace('sum(map(units,ordered))!=total','sum(native_units(s,codec)for s in ordered)!=total')
 source=source.replace("obj.get('storageCodec')not in SOURCE_CODECS.values()", "obj.get('storageCodec')not in (*SOURCE_CODECS.values(),SCANNER_CODEC)")
 return source
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();b=build(BASE.read_text());a.output.parent.mkdir(parents=True,exist_ok=True);a.output.open('x').write(b);print(hashlib.sha256(b.encode()).hexdigest())
