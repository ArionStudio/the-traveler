#!/usr/bin/env python3
"""Create a fresh local WCC bundle. Never execute or change a prior attempt."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil

ROOT_PATTERN = re.compile(r"(?m)^\$root='([^'\r\n]+)'$")
PREFIX = 'C:/WitcherMod/verification/'
G0 = PREFIX + 'g0-isolated'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def root_of(script):
    roots = ROOT_PATTERN.findall(script)
    if len(roots) != 1:
        raise ValueError('Exactly one literal operation root required')
    return roots[0]


def replace_root(script, root):
    old = root_of(script)
    return script.replace("$root='" + old + "'", "$root='" + root + "'", 1)


def validate_runtime_roots(script, expected):
    if root_of(script) != expected:
        raise ValueError('Stale operation root')
    # Source templates construct mutable paths from $root. The only external
    # absolute runtime dependency is the already approved g0 tool/depot.
    for path in re.findall(r'''['"](C:[^'"\r\n]+)['"]''', script):
        normal = path.replace('\\', '/').rstrip('/')
        if normal != expected and normal != G0 and not normal.startswith(G0 + '/'):
            raise ValueError('Foreign absolute runtime root: ' + path)


def prepare(prior, output, operation):
    prior, output = Path(prior), Path(output)
    if not re.fullmatch(r'[a-z0-9-]+-[0-9a-f]{32}', operation):
        raise ValueError('New UUID operation name required')
    root = PREFIX + operation
    compile_source = (prior / 'compile.ps1').read_text()
    runner_source = (prior / 'run-tool.ps1').read_text()
    if root in (root_of(compile_source), root_of(runner_source)):
        raise ValueError('Prior operation must not be reused')
    manifest_bytes = (prior / 'native-staged-source-hashes.json').read_bytes()
    manifest = json.loads(manifest_bytes)
    if not isinstance(manifest, dict) or not manifest or len(manifest) > 128:
        raise ValueError('Bounded nonempty source manifest required')
    actual = {p.name: p for p in (prior / 'source').iterdir()}
    if set(actual) != set(manifest):
        raise ValueError('Exact native source membership required')
    for name, wanted in manifest.items():
        path = actual[name]
        if not re.fullmatch(r'[a-zA-Z0-9_]+\.ws', name) or path.is_symlink() or not path.is_file() or not isinstance(wanted, str) or digest(path.read_bytes()) != wanted:
            raise ValueError('Pinned regular native source required: ' + name)
    old_runner_hash = digest((prior / 'run-tool.ps1').read_bytes())
    manifest_hash = digest(manifest_bytes)
    if compile_source.count(old_runner_hash) != 1 or compile_source.count(manifest_hash) != 1:
        raise ValueError('Compile template must pin actual runner and manifest once')
    if compile_source.count(' -ne ' + str(len(manifest))) != 2:
        raise ValueError('Compile template must check exact source count twice')
    runner = replace_root(runner_source, root)
    compile_script = replace_root(compile_source, root).replace(old_runner_hash, digest(runner.encode()), 1)
    validate_runtime_roots(runner, root)
    validate_runtime_roots(compile_script, root)
    if output.exists() or output.is_symlink():
        raise ValueError('New local output required')
    output.mkdir(parents=True)
    shutil.copytree(prior / 'source', output / 'source')
    (output / 'native-staged-source-hashes.json').write_bytes(manifest_bytes)
    (output / 'run-tool.ps1').write_text(runner)
    (output / 'compile.ps1').write_text(compile_script)
    result = dict(schemaVersion=1, operation=operation, windowsRoot=root,
                  sourceCount=len(manifest), sourceManifestSHA256=manifest_hash,
                  runnerSHA256=digest(runner.encode()),
                  compileScriptSHA256=digest(compile_script.encode()),
                  priorLocalBundle=str(prior),
                  priorCompileRoot=root_of(compile_source),
                  priorRunnerRoot=root_of(runner_source),
                  sourceBytesUnchanged=True, bothRuntimeRootsRebound=True,
                  nativeExecuted=False, remoteAttemptChanged=False)
    (output / 'preparation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--operation', required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.prior, args.output, args.operation), indent=2))
