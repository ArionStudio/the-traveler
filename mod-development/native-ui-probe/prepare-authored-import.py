#!/usr/bin/env python3
"""Prepare official import of the compiled authored pane without remote actions."""
from pathlib import Path
import argparse, ast, importlib.util, json, uuid

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('region_import_prepare', ROOT / 'prepare-region-import.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def prepare(package, prior, installation, output):
    report = R.prepare(package, prior, installation, output)
    script = output / 'import-candidate.py'
    source = script.read_text()
    assignment = next(n for n in ast.parse(source).body if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == 'NAME' for t in n.targets))
    segment = ast.get_source_segment(source, assignment)
    operation = 'import-traveler71-authored-' + uuid.uuid4().hex
    source = source.replace(segment, 'NAME = ' + repr(operation), 1)
    script.write_text(source)
    report['operation'] = operation
    report['feature'] = 'Authored catalogue and region-return deferrals'
    report['command'][-1] = '<fresh operational UTC deadline within continuing authorization>'
    (output / 'preparation.json').write_text(json.dumps(report, indent=2) + '\n')
    (output / 'bundle-sha256.json').write_text(json.dumps({p.name: R.sha(p) for p in sorted(output.iterdir())
                                                        if p.is_file() and p.name != 'bundle-sha256.json'}, indent=2) + '\n')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--map-package', type=Path, required=True)
    p.add_argument('--prior-import', type=Path, required=True)
    p.add_argument('--installation-receipt', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(prepare(a.map_package, a.prior_import, a.installation_receipt, a.out), indent=2))
