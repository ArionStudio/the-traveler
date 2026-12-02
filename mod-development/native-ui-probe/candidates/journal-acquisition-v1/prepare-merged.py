#!/usr/bin/env python3
"""Merge reviewed onboarding bytes into a new acquisition candidate."""
import argparse,hashlib,json,shutil
from pathlib import Path
SETUP_SHA='7cd4325c6a0ebf97ab4c6842a6afe020d6eb66e9224d6e2cb39826fbe2d8a4bf'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(base,setup,out):
 base,setup,out=(p.resolve() for p in [base,setup,out])
 if out.exists() or not out.is_relative_to(Path('/tmp')):raise ValueError('New private output required')
 if sha(setup)!=SETUP_SHA:raise ValueError('Reviewed onboarding bytes changed')
 pins=json.loads((base/'package-sha256.json').read_text())
 if not all(sha(base/n)==v for n,v in pins.items()):raise ValueError('Acquisition candidate changed')
 original=json.loads((base/'native-staged-source-hashes.json').read_text())
 if len(original)!=62 or 'planner_onboarding.ws' in original:raise ValueError('Expected acquisition62')
 shutil.copytree(base,out);shutil.copyfile(setup,out/'source/planner_onboarding.ws')
 hashes={p.name:sha(p) for p in sorted((out/'source').glob('*.ws'))}
 assert len(hashes)==63 and all(hashes[n]==v for n,v in original.items())
 (out/'native-staged-source-hashes.json').write_text(json.dumps(hashes,indent=2)+'\n')
 report=json.loads((base/'report.json').read_text());report.update(kind='merged_acquisition_onboarding_native63',sourceCount=63,addedNative=['planner_journal_acquisition.ws','planner_onboarding.ws'],onboardingSource=str(setup),onboardingSourceSHA256=sha(setup),onboardingMenuIncluded=False,unchangedScanner61Count=60)
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 (out/'package-sha256.json').write_text(json.dumps({p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file() and p.name!='package-sha256.json'},indent=2)+'\n')
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--onboarding',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.base,a.onboarding,a.out),indent=2))
