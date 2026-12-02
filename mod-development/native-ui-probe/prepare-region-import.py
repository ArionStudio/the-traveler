#!/usr/bin/env python3
"""Prepare an offline official-import plan from verified artifact receipts."""
from pathlib import Path
import argparse, ast, hashlib, importlib.util, json, shutil, uuid


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(package, prior, installation, output):
    package, prior, installation, output = map(Path, (package, prior, installation, output))
    if output.exists():
        raise ValueError('Fresh import directory required')
    pins = json.loads((package / 'package-sha256.json').read_text())
    if any(sha(package / name) != digest for name, digest in pins.items()):
        raise ValueError('Compiled Map package changed')
    report = json.loads((package / 'report.json').read_text())
    swf = package / 'panel_worldmap.candidate.swf'
    if report['candidateSHA256'] != sha(swf) or report['structure']['valid'] is not True:
        raise ValueError('Verified region artifact required')
    source = (prior / 'import-candidate.py').read_text()
    spec = importlib.util.spec_from_file_location('region_prior_import', prior / 'import-candidate.py')
    importer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(importer)  # Transport binds only inside main().
    before = importer.protected_baseline(prior / 'protected-after.json')
    receipt = json.loads(installation.read_text())
    if receipt['complete'] is not True or receipt['outcomeUncertain'] is not False or receipt['editorAbsentVerified'] is not True:
        raise ValueError('Completed, verified installation receipt required')
    updated = []
    for row in receipt['files']:
        if row['state'] != 'verified' or row['installedSHA256'] != row['sourceSHA256']:
            raise ValueError('Installation includes an unverified payload')
        if row['destination'] in before:
            if before[row['destination']] != row['beforeSHA256']:
                raise ValueError('Protected installation baseline does not match')
            before[row['destination']] = row['installedSHA256']
            updated.append(row['destination'])
    if updated != [importer.CLONE_RESOURCE]:
        raise ValueError('Exactly the prior Map installation must update protection')
    name = 'import-traveler70-region-' + uuid.uuid4().hex
    values = {'NAME': name, 'EXPECTED_SOURCE_SHA256': sha(swf)}
    tree = ast.parse(source)
    for key, value in values.items():
        assignments = [n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == key for t in n.targets)]
        if len(assignments) != 1:
            raise ValueError('Exact import constant required: ' + key)
        old = ast.get_source_segment(source, assignments[0])
        if source.count(old) != 1:
            raise ValueError('Ambiguous import constant: ' + key)
        source = source.replace(old, key + ' = ' + repr(value))
    output.mkdir(mode=0o700)
    shutil.copyfile(swf, output / swf.name)
    shutil.copyfile(prior / 'VerifyImportedABC.java', output / 'VerifyImportedABC.java')
    (output / 'import-candidate.py').write_text(source)
    (output / 'expected-protected-before.json').write_text(json.dumps(before, indent=2) + '\n')
    preparation = dict(schemaVersion=1, operation=name, compiledPackage=str(package), compiledArtifactSHA256=sha(swf),
                       priorImport=str(prior), priorImportScriptSHA256=sha(prior / 'import-candidate.py'),
                       priorInstallationReceipt=str(installation), priorInstallationReceiptSHA256=sha(installation),
                       updatedProtectedPaths=updated, GUIInputRequested=False, nativeExecuted=False,
                       command=['python3', str(output / 'import-candidate.py'), '--protected-baseline',
                                str(output / 'expected-protected-before.json'), '--not-after', '<renewed UTC cutoff>'])
    (output / 'preparation.json').write_text(json.dumps(preparation, indent=2) + '\n')
    (output / 'bundle-sha256.json').write_text(json.dumps({p.name: sha(p) for p in sorted(output.iterdir())}, indent=2) + '\n')
    return preparation


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--map-package', type=Path, required=True)
    parser.add_argument('--prior-import', type=Path, required=True)
    parser.add_argument('--installation-receipt', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.map_package, args.prior_import, args.installation_receipt, args.out), indent=2))
