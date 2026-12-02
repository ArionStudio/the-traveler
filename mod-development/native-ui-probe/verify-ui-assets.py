"""Compare private UI build inputs. Never copies game resources into the project."""
import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path


def parse(path):
    data = Path(path).read_bytes()
    if data[:3] in (b'CWS', b'CFX'):
        data = data[:8] + zlib.decompress(data[8:])
    assert data[:3] in (b'FWS', b'CWS', b'GFX', b'CFX'), 'Not a SWF/GFX'
    rect_size = (5 + (data[8] >> 3) * 4 + 7) // 8
    start = 8 + rect_size + 4
    header = data[8:start]
    tags = []
    while start < len(data):
        packed = struct.unpack_from('<H', data, start)[0]
        start += 2
        code, size = packed >> 6, packed & 63
        if size == 63:
            size = struct.unpack_from('<I', data, start)[0]
            start += 4
        payload = data[start:start + size]
        assert len(payload) == size, 'Truncated tag'
        tags.append((code, payload))
        start += size
        if code == 0:
            break
    return header, tags


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--original', required=True)
    p.add_argument('--modified', required=True)
    p.add_argument('--cooked-gfx', required=True)
    p.add_argument('--out', required=True)
    a = p.parse_args()
    oh, ot = parse(a.original)
    mh, mt = parse(a.modified)
    ch, ct = parse(a.cooked_gfx)
    assert oh == mh == ch, 'Native frame header changed'
    assert len(ot) == len(mt), 'Source tag count changed'
    changes = [{'index': i, 'tag': new[0]} for i, (old, new) in enumerate(zip(ot, mt)) if old != new]
    assert changes and all(x['tag'] == 82 for x in changes), 'Non-code source assets changed'
    abc = [payload for code, payload in mt if code == 82]
    assert abc == [payload for code, payload in ct if code == 82], 'Cooked bytecode differs from modified source'
    result = {
        'frameHeaderUnchanged': True,
        'tagCount': len(mt),
        'changedTags': changes,
        'nonCodeAssetsUnchanged': True,
        'cookedDoABCMatchesModifiedSource': True,
        'sha256': {name: digest(path) for name, path in [('original', a.original), ('modified', a.modified), ('cookedGfx', a.cooked_gfx)]},
        'nativeRenderingVerified': False,
        'claimLimit': 'Binary asset and bytecode preservation only. Runtime layout/input remain untested.'
    }
    Path(a.out).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
