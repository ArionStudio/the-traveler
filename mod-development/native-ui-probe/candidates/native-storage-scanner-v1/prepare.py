#!/usr/bin/env python3
"""Bounded v3 codec; immutable old v1/v2 algorithms remain read-only compatibility."""
from pathlib import Path
import hashlib,json,argparse
HERE=Path(__file__).resolve().parent
BASE=Path('/tmp/witcher-audit/native-storage-controls-20261009-v3')
PINS={'planner_checkpoint_library.ws':'ea61fa000030e4298e0156e9282c5e32e528b8739f69ab59e9eeacfeb9fa3fb4','traveler_registry_status.ws':'a4d7b9e1cd626a5d8994a400a53a7708c30e19a95ba84aeda4b0c6ba3f238b71'}
def sha(b):return hashlib.sha256(b).hexdigest()
def library(source):
    start=source.index('function TravelerLibraryStorageEncode(');end=source.index('function TravelerLibraryHead(',start)
    old=source[start:end].replace('TravelerLibraryStorageEncode(', 'TravelerLibraryStorageOldEncode(').replace('TravelerLibraryStorageDecode(', 'TravelerLibraryStorageOldDecode(')
    return source[:start]+old+(HERE/'scanner.ws.inc').read_text()+source[end:]
def probe(source):return source+'\n'+(HERE/'scanner-probe.ws.inc').read_text()
def prepare(out):
    out.mkdir(parents=True,exist_ok=False);rows={}
    for n,f in [('planner_checkpoint_library.ws',library),('traveler_registry_status.ws',probe)]:
        b=(BASE/n).read_bytes();assert sha(b)==PINS[n]
        new=f(b.decode('utf-8')).encode();(out/n).write_bytes(new)
        rows[n]={'beforeSHA256':sha(b),'afterSHA256':sha(new),'bytes':len(new)}
    report={'schemaVersion':1,'sourceToken':'native-storage-scanner-v3','sources':rows,'storageVersion':'v3','legacyRead':'exact existing v1/v2 decode and canonical old re-encode; no salvage or automatic writes','nativeCompiled':False,'nativeRuntimeVerified':False,'UTF8ByteTraversalVerified':False}
    (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n');return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);print(json.dumps(prepare(p.parse_args().output),indent=2))
