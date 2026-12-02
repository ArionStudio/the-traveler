#!/usr/bin/env python3
"""Prepare a pinned native bundle including region visits and authored browsing."""
from pathlib import Path
import argparse, hashlib, importlib.util, json, shutil, uuid

ROOT = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


C = load('authored_compose', ROOT / 'compose-authored-catalogue.py')
G = load('authored_generate', ROOT / 'generate-authored-catalogue.py')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def prepare(native_base, map_base, index_path, output):
    if output.exists():
        raise ValueError('Fresh authored native bundle required')
    native_pins = json.loads((native_base / 'bundle-sha256.json').read_text())
    map_pins = json.loads((map_base / 'package-sha256.json').read_text())
    for base, pins in [(native_base, native_pins), (map_base, map_pins)]:
        if any(sha(base / name) != digest for name, digest in pins.items()):
            raise ValueError('Pinned integrated baseline changed')
    prior = json.loads((native_base / 'preparation.json').read_text())
    old = json.loads((native_base / 'native-staged-source-hashes.json').read_text())
    if len(old) != 68 or any(sha(native_base / 'source' / name) != digest for name, digest in old.items()):
        raise ValueError('Exact region-inclusive native baseline required')
    index = json.loads(index_path.read_text())
    fragment = ROOT / 'source/PlannerAuthoredCatalogue.as.inc'
    text, changes, added = C.compose((map_base / 'MapMenu.as').read_text(), fragment.read_text())
    output.mkdir(parents=True, mode=0o700)
    shutil.copytree(native_base / 'source', output / 'source')
    generated = output / 'source/planner_authored_catalogue.ws'
    generated.write_text(G.generate(index), encoding='utf-8-sig')
    current = {p.name: sha(p) for p in sorted((output / 'source').glob('*.ws'))}
    if set(current) - set(old) != {'planner_authored_catalogue.ws'} or any(current[n] != d for n, d in old.items()):
        raise ValueError('Authored bundle must preserve every existing native source')
    write(output / 'native-staged-source-hashes.json', current)
    operation = 'combined71-authored-' + uuid.uuid4().hex
    remote = 'C:/WitcherMod/verification/' + operation
    runner = (native_base / 'run-tool.ps1').read_bytes().replace(prior['windowsRoot'].encode(), remote.encode())
    (output / 'run-tool.ps1').write_bytes(runner)
    script = (native_base / 'compile.ps1').read_bytes()
    for before, after in [(prior['windowsRoot'], remote), (prior['runnerSHA256'], sha(output / 'run-tool.ps1')),
                          (prior['sourceManifestSHA256'], sha(output / 'native-staged-source-hashes.json')),
                          ("-Name 'compile-combined70'", "-Name 'compile-combined71'"), ('-ne 68', '-ne 69')]:
        if before.encode() not in script:
            raise ValueError('Exact compiler-plan seam missing: ' + before)
        script = script.replace(before.encode(), after.encode())
    (output / 'compile.ps1').write_bytes(script)
    (output / 'MapMenu.as').write_text(text)
    target = output / 'scripts/red/game/witcher3/menus/worldmap/MapMenu.as'
    target.parent.mkdir(parents=True)
    target.write_text(text)
    report = dict(schemaVersion=1, operation=operation, windowsRoot=remote, base=str(native_base), mapBase=str(map_base),
                  candidateVersion=71, sourceCount=len(current), sourceManifestSHA256=sha(output / 'native-staged-source-hashes.json'),
                  runnerSHA256=sha(output / 'run-tool.ps1'), compileScriptSHA256=sha(output / 'compile.ps1'),
                  wccPath=prior['wccPath'], wccSHA256=prior['wccSHA256'], changedSource=['planner_authored_catalogue.ws'],
                  preservedSourceFiles=68, changedMapMethods=changes, addedMapMethods=added,
                  indexSHA256=sha(index_path), generatorSHA256=sha(ROOT / 'generate-authored-catalogue.py'),
                  fragmentSHA256=sha(fragment), authoredQuestRecords=452, authoredObjectiveRecords=2946,
                  regionVisitFeatureIncluded=True, nativeExecuted=False)
    write(output / 'preparation.json', report)
    write(output / 'invocation.json', dict(command='powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File ' + remote + '/compile.ps1',
                                          preparation=report, desktopInput=False))
    write(output / 'bundle-sha256.json', {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob('*')) if p.is_file()})
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--native-base', type=Path, required=True)
    p.add_argument('--map-base', type=Path, required=True)
    p.add_argument('--index', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(prepare(a.native_base, a.map_base, a.index, a.out), indent=2))
