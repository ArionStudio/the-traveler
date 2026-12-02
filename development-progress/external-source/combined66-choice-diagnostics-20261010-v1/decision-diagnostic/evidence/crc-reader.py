#!/usr/bin/env python3
"""Narrow CR2W native-parser candidates; native load/cook/render are separate gates.

Serialization follows pinned WolvenKit-7 c3c1c202 CR2WFile/CVariable/CEntity,
CEntityTemplate, CDecalComponent, CParticleComponent and W3WriterExtensions.
No vanilla entity or quest graph is copied. Only the explicitly pinned visual
particle graph is copied, with bounded scalar edits and full table/chunk CRCs.
"""
import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path

MIST_SHA = 'eeaf96b0b50b1ab314ef0e79f29e0f9d43a450b749fde7410e85e3b79fc651f9'
MIST_PATH = 'fx/the_traveler/world_route/traveler_route_mist.w2p'
ENTITY_PATH = 'gameplay/the_traveler/world_route/traveler_route_{}.w2ent'
TEXTURE_PATH = 'environment/textures_tileable/decals/human/human_footprint_shoe_{}_mud.xbm'
PRIMARY = 'https://github.com/WolvenKit/WolvenKit-7/tree/c3c1c2028177de37c97a2706412b499a5c04cbf4'


def crc(b):
    return zlib.crc32(b) & 0xffffffff


def fnv(s):
    if not s:
        return 0  # Native/WolvenKit null name entry, not FNV of NUL.
    h = 2166136261
    for x in s.encode('latin1') + b'\0':
        h = ((h ^ x) * 16777619) & 0xffffffff
    return h


def string(s):
    b = s.encode('ascii')
    if len(b) >= 64:
        raise ValueError('Only bounded native ASCII component names are emitted')
    return bytes([len(b) | 0x80]) + b


class Graph:
    """Only no-external-buffer CR2W159..163 graphs used by this recipe."""
    def __init__(self):
        self.names = ['']
        self.imports = []
        self.chunks = []
        self.properties = bytes(16)
        self.header = [162, 0, 0, 0, 0, 0, 0, 0]

    def name(self, s):
        if s not in self.names:
            self.names.append(s)
        return self.names.index(s)

    def prop(self, n, t, value):
        return struct.pack('<HHI', self.name(n), self.name(t), 4 + len(value)) + value

    def obj(self, props):
        return b'\0' + b''.join(self.prop(*p) for p in props) + b'\0\0'

    def chunk(self, cls, parent, body, flags=0, template=0):
        self.name(cls)
        self.chunks.append([cls, flags, parent, body, template])

    def handle(self, cls, path):
        self.name(cls)
        self.imports.append((path, cls, 0))
        return struct.pack('<i', -len(self.imports))

    def write(self):
        if len(self.names) >= 65536 or any(c[2] > len(self.chunks) for c in self.chunks):
            raise ValueError('Invalid bounded graph')
        strings = bytearray()
        offsets = {}
        for s in self.names + [i[0] for i in self.imports]:
            if s not in offsets:
                offsets[s] = len(strings)
                strings += s.encode('latin1') + b'\0'
        names = b''.join(struct.pack('<II', offsets[s], fnv(s)) for s in self.names)
        imports = b''.join(struct.pack('<IHH', offsets[p], self.name(c), f) for p, c, f in self.imports)
        tables = [[0, 0, 0] for _ in range(10)]
        blocks = [bytes(strings), names, imports, self.properties]
        counts = [len(strings), len(self.names), len(self.imports), len(self.properties)//16]
        at = 160
        for i, b in enumerate(blocks):
            if b:
                tables[i] = [at, counts[i], crc(b)]
            at += len(b)
        export_at = at
        at += len(self.chunks) * 24
        exports = bytearray()
        bodies = bytearray()
        for cls, flags, parent, body, template in self.chunks:
            exports += struct.pack('<HHIIIII', self.name(cls), flags, parent, len(body), at, template, crc(body))
            at += len(body)
            bodies += body
        tables[4] = [export_at, len(self.chunks), crc(exports)]
        h = self.header.copy()
        h[4] = h[5] = at
        h[6] = 0xdeadbeef
        header = b'CR2W' + struct.pack('<IIQIIIII', *h) + b''.join(struct.pack('<III', *t) for t in tables)
        h[6] = crc(header)
        return b'CR2W' + struct.pack('<IIQIIIII', *h) + header[40:] + b''.join(blocks) + exports + bodies

    @classmethod
    def read(cls, raw):
        if len(raw) < 160 or raw[:4] != b'CR2W':
            raise ValueError('Not CR2W')
        g = cls()
        g.header = list(struct.unpack_from('<IIQIIIII', raw, 4))
        if g.header[0] not in range(159, 164) or g.header[4] != len(raw) or g.header[5] != len(raw):
            raise ValueError('Unsupported version/external buffer/trailing bytes')
        check = bytearray(raw[:160]);struct.pack_into('<I', check, 32, 0xdeadbeef)
        if crc(check) != g.header[6]:
            raise ValueError('Header CRC mismatch')
        ts = [struct.unpack_from('<III', raw, 40 + 12*i) for i in range(10)]
        widths = [1, 8, 8, 16, 24]
        for i, (at, count, digest) in enumerate(ts):
            if i >= 5 and count:
                raise ValueError('External/embedded/unknown tables are outside recipe')
            if count and (at < 160 or at + count*widths[i] > len(raw) or crc(raw[at:at+count*widths[i]]) != digest):
                raise ValueError('Table CRC/bound mismatch')
        s_at, s_count, _ = ts[0]
        sb = raw[s_at:s_at+s_count]
        def get_string(off):
            if off >= len(sb):
                raise ValueError('String offset out of bounds')
            return sb[off:sb.index(0, off)].decode('latin1')
        g.names = []
        for i in range(ts[1][1]):
            off, digest = struct.unpack_from('<II', raw, ts[1][0]+8*i)
            value = get_string(off)
            if fnv(value) != digest:
                raise ValueError('Name FNV mismatch')
            g.names.append(value)
        g.imports = []
        for i in range(ts[2][1]):
            off, name, flags = struct.unpack_from('<IHH', raw, ts[2][0]+8*i)
            g.imports.append((get_string(off), g.names[name], flags))
        g.properties = raw[ts[3][0]:ts[3][0]+16*ts[3][1]]
        g.chunks = []
        end = ts[4][0]+24*ts[4][1]
        for i in range(ts[4][1]):
            name, flags, parent, size, off, template, digest = struct.unpack_from('<HHIIIII', raw, ts[4][0]+24*i)
            if off != end or off+size > len(raw) or parent > ts[4][1] or crc(raw[off:off+size]) != digest:
                raise ValueError('Chunk CRC/parent/bound mismatch')
            body = raw[off:off+size];end += size
            g.chunks.append([g.names[name], flags, parent, body, template])
        if end != len(raw):
            raise ValueError('Unaccounted trailing bytes')
        return g

    def fields(self, body):
        if not body or body[0] != 0:
            raise ValueError('Expected modern CVariable leading NUL')
        out = [];at = 1
        while True:
            if at+2 > len(body):
                raise ValueError('Unterminated CVariable')
            name = struct.unpack_from('<H', body, at)[0]
            if not name:
                return out, body[at+2:]
            n, t, size = struct.unpack_from('<HHI', body, at)
            if size < 4 or at+4+size > len(body):
                raise ValueError('Property bound mismatch')
            out.append((self.names[n], self.names[t], body[at+8:at+4+size]))
            at += 4+size


def vector(g, value):
    return g.obj([(axis, 'Float', struct.pack('<f', v)) for axis, v in zip('XYZW', value)])


def entity_graph(side, template=False):
    if side not in ('left', 'right'):
        raise ValueError('Exact left/right only')
    g = Graph();root = 2 if template else 1
    decal_handle = g.handle('CBitmapTexture', TEXTURE_PATH.format(side).replace('/', '\\'))
    mist_handle = g.handle('CParticleSystem', MIST_PATH.replace('/', '\\'))
    if template:
        flat = entity_graph(side).write()
        g.chunk('CEntityTemplate', 0, g.obj([
            ('properOverrides', 'Bool', b'\1'),
            ('entityClass', 'CName', struct.pack('<H', g.name('CEntity'))),
            ('entityObject', 'ptr:CEntity', struct.pack('<i', root)),
            ('flatCompiledData', 'array:2,0,Uint8', struct.pack('<I', len(flat))+flat)]))
    # CEntity base properties + native bit6 component array + empty BufferV1.
    body = g.obj([('name', 'String', string('traveler_route_'+side))])
    body += b'\2' + struct.pack('<ii', root+1, root+2) + b'\0\0'
    g.chunk('CEntity', 1 if template else 0, body)
    transform = b'\4' + struct.pack('<fff', .18, .30, .10)
    g.chunk('CDecalComponent', root, g.obj([
        ('transform', 'EngineTransform', transform),
        ('name', 'String', string('traveler_route_decal')),
        ('drawableFlags', 'EDrawableFlags', b'\0\0'),
        ('diffuseTexture', 'handle:CBitmapTexture', decal_handle),
        ('specularity', 'Float', struct.pack('<f', 0)),
        ('autoHideDistance', 'Float', struct.pack('<f', 12)),
        ('fadeTime', 'Float', struct.pack('<f', .15))]))
    g.chunk('CParticleComponent', root, g.obj([
        ('name', 'String', string('traveler_route_mist')),
        ('drawableFlags', 'EDrawableFlags', b'\0\0'),
        ('particleSystem', 'handle:CParticleSystem', mist_handle)]))
    return g


def owned_mist(raw):
    if hashlib.sha256(raw).hexdigest() != MIST_SHA:
        raise ValueError('Exact visual particle baseline required')
    g = Graph.read(raw)
    if len(g.chunks) != 24 or g.chunks[0][0] != 'CParticleSystem':
        raise ValueError('Pinned particle shape differs')
    def replace(index, values, cls=None):
        row = g.chunks[index];fields, tail = g.fields(row[3])
        fields = [p for p in fields if p[0] not in {v[0] for v in values}]+values
        row[3] = g.obj(fields)+tail
        if cls:
            row[0] = cls;g.name(cls)
    replace(0, [('visibleThroughWalls', 'Bool', b'\0'), ('prewarmingTime', 'Float', struct.pack('<f', 0)), ('autoHideDistance', 'Float', struct.pack('<f', 12))])
    replace(1, [('maxParticles', 'Uint32', struct.pack('<I', 6)), ('windInfluence', 'Float', struct.pack('<f', 0)), ('editorName', 'String', string('Traveler route mist'))])
    replace(3, [('value', 'Float', struct.pack('<f', .5))])
    replace(5, [('min', 'Vector', vector(g, (.08,.08,.08,0))), ('max', 'Vector', vector(g, (.12,.12,.12,0)))])
    replace(8, [('value', 'Float', struct.pack('<f', .06))])
    # AlphaOverLife already points to chunk13; replace that evaluator only.
    # Its former CCurve remains an unreachable visual chunk, not a quest object.
    g.chunks[12][0] = 'CEvaluatorFloatConst'
    g.chunks[12][3] = g.obj([('value', 'Float', struct.pack('<f', .08))])
    replace(23, [('value', 'Float', struct.pack('<f', 3))])
    return g.write()


def prepare(out, mist_source):
    out = Path(out)
    if out.exists():
        raise ValueError('New candidate directory required; no overwrite')
    mist = owned_mist(Path(mist_source).read_bytes())
    payloads = {ENTITY_PATH.format(side): entity_graph(side, True).write() for side in ('left', 'right')}
    payloads[MIST_PATH] = mist
    out.mkdir(parents=True)
    rows = []
    for relative, raw in payloads.items():
        Graph.read(raw)  # Every output has validated header, tables and chunks.
        dest = out/relative;dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as f:
            f.write(raw)
        rows.append({'path':relative,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
    report = {'schemaVersion':1,'kind':'world_route_native_parser_candidates','primarySchema':PRIMARY,
              'files':rows,'stockParticleSHA256':MIST_SHA,'nativeParserVerified':False,
              'nativeDependencyResolutionVerified':False,'nativeRenderVerified':False,
              'questGraphCopied':False,'nativeOnlyEntityClasses':True,'initialVisibilityFlags':[],
              'initiallyEnabledVerified':False,'initialVisibilityVerified':False,
              'automaticProductActivation':False,'nextContentVerified':False}
    (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True);p.add_argument('--mist-source',required=True)
    args=p.parse_args();print(json.dumps(prepare(args.out,args.mist_source),indent=2))
