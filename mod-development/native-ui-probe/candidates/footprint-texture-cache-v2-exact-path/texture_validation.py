#!/usr/bin/env python3
"""Narrow offline CR2W/TGA readback, never engine-parser or render acceptance."""
import argparse
import hashlib
import json
import os
import struct
import zlib
from pathlib import Path

PREFIX = 'environment/textures_tileable/decals/human/'
SIDES = ('left', 'right')
MAX_BYTES = 4 * 1024 * 1024


def bounded(path):
    path = Path(path)
    for ancestor in (path, *path.parents):
        if ancestor.is_symlink():
            raise ValueError('Symlink readback rejected')
    before = path.stat()
    if not path.is_file() or not 1 <= before.st_size <= MAX_BYTES:
        raise ValueError('Bounded regular readback required')
    with path.open('rb') as stream:
        raw = stream.read(MAX_BYTES + 1)
    after = path.stat()
    if len(raw) != before.st_size or (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('Readback changed while reading')
    return raw


def crc(raw):
    return zlib.crc32(raw) & 0xffffffff


def texture(raw):
    if not 160 <= len(raw) <= MAX_BYTES or raw[:4] != b'CR2W':
        raise ValueError('Bounded CR2W required')
    version, _, _, _, size, buffers_end, digest, _ = struct.unpack_from('<IIQIIIII', raw, 4)
    if not 159 <= version <= 164 or size != len(raw) or buffers_end != len(raw):
        raise ValueError('Unsupported texture header/external buffers')
    header = bytearray(raw[:160])
    struct.pack_into('<I', header, 32, 0xdeadbeef)
    if crc(header) != digest:
        raise ValueError('Header CRC mismatch')
    tables = [struct.unpack_from('<III', raw, 40 + 12*i) for i in range(10)]
    ranges = []
    for i, (offset, count, digest) in enumerate(tables):
        if i >= 5 and count:
            raise ValueError('Unsupported texture table')
        if count:
            width = (1, 8, 8, 16, 24)[i]
            end = offset + count * width
            if offset < 160 or end > len(raw) or crc(raw[offset:end]) != digest:
                raise ValueError('Texture table CRC/bounds mismatch')
            ranges.append((offset, end))
    ranges.sort()
    if any(a[1] > b[0] for a, b in zip(ranges, ranges[1:])):
        raise ValueError('Overlapping texture tables')
    if tables[1][1] > 256 or tables[2][1] or tables[4][1] != 1:
        raise ValueError('Only one no-import CBitmapTexture supported')
    start, count, _ = tables[0]
    strings = raw[start:start+count]
    def string(offset):
        if offset >= len(strings):
            raise ValueError('Invalid string offset')
        end = strings.find(b'\0', offset)
        if end < 0 or end-offset > 256:
            raise ValueError('Bounded terminated string required')
        return strings[offset:end].decode('ascii')
    names = []
    for i in range(tables[1][1]):
        offset, digest = struct.unpack_from('<II', raw, tables[1][0]+8*i)
        text = string(offset)
        fnv = 0 if not text else 2166136261
        if text:
            for byte in text.encode()+b'\0':
                fnv = ((fnv ^ byte)*16777619) & 0xffffffff
        if fnv != digest:
            raise ValueError('Name hash mismatch')
        names.append(text)
    def name(index):
        if not 0 <= index < len(names):
            raise ValueError('Invalid name index')
        return names[index]
    index, flags, parent, length, start, template, digest = struct.unpack_from('<HHIIIII', raw, tables[4][0])
    if name(index) != 'CBitmapTexture' or parent or template or flags not in (0, 8192):
        raise ValueError('Unsupported texture export')
    if start != tables[4][0]+24 or start+length != len(raw) or any(end > start for _, end in ranges) or crc(raw[start:]) != digest:
        raise ValueError('Texture body CRC/bounds mismatch')
    body = raw[start:]
    if not body or body[0] != 0:
        raise ValueError('Expected CVariable')
    props = {}; at = 1
    while True:
        if at+2 > len(body):
            raise ValueError('Unterminated texture fields')
        index = struct.unpack_from('<H', body, at)[0]
        if not index:
            at += 2; break
        if at+8 > len(body):
            raise ValueError('Truncated property')
        index, kind, length = struct.unpack_from('<HHI', body, at)
        if length < 4 or at+4+length > len(body):
            raise ValueError('Invalid property bounds')
        key = name(index)
        if key in props:
            raise ValueError('Duplicate texture property')
        props[key] = (name(kind), body[at+8:at+4+length])
        at += 4+length
    def uint(key, kind, width):
        t, value = props.get(key, ('', b''))
        if t != kind or len(value) != width:
            raise ValueError('Exact typed texture property required: '+key)
        return int.from_bytes(value, 'little')
    width = uint('width', 'Uint32', 4); height = uint('height', 'Uint32', 4)
    if width != 256 or height != 256 or name(uint('compression', 'ETextureCompression', 2)) != 'TCM_DXTNoAlpha':
        raise ValueError('Expected 256x256 DXTNoAlpha footprint')
    if at+8 > len(body):
        raise ValueError('Missing mip buffer')
    unknown, mip_count = struct.unpack_from('<II', body, at); at += 8
    if mip_count != 9:
        raise ValueError('Expected complete nine-mip metadata')
    mips = []
    for i in range(mip_count):
        if at+12 > len(body):
            raise ValueError('Truncated mip metadata')
        w, h, pitch = struct.unpack_from('<III', body, at); at += 12
        expected = max(4, width >> i)
        if (w, h, pitch) != (expected, expected, expected*2):
            raise ValueError('Unexpected footprint mip dimensions/pitch')
        size = 0
        if flags == 0:
            if at+4 > len(body):
                raise ValueError('Missing uncooked mip bytes')
            size = struct.unpack_from('<I', body, at)[0]; at += 4
            if size != w*h//2 or at+size > len(body):
                raise ValueError('Incomplete uncooked mip pixels')
            at += size
        mips.append(dict(width=w, height=h, bytes=size))
    if at+8 > len(body):
        raise ValueError('Missing resident mip footer')
    resident, _, _ = struct.unpack_from('<IHH', body, at); at += 8
    if at+resident != len(body):
        raise ValueError('Resident bytes/trailing bytes mismatch')
    full = flags == 0
    if not full and (uint('residentMipIndex', 'Uint8', 1) != 3 or resident != 696):
        raise ValueError('Unexpected cooked resident mips')
    return dict(version=version, className='CBitmapTexture', exportFlags=flags, width=width, height=height,
                mipCount=mip_count, residentMipBytes=resident, mips=mips,
                headerTablesChunkCRCVerified=True, fullMipPayloadVerified=full,
                nativeResourceParserVerified=False)


def image(raw):
    if len(raw) < 18:
        raise ValueError('Truncated TGA')
    id_size, cmap, kind = raw[:3]
    width, height = struct.unpack_from('<HH', raw, 12)
    depth = raw[16]
    if cmap or kind not in (2, 10) or (width, height) != (256, 256) or depth not in (24, 32):
        raise ValueError('Expected complete 256x256 truecolor TGA')
    at = 18+id_size; pixel = depth//8; produced = 0
    if kind == 2:
        at += width*height*pixel; produced = width*height
        if at > len(raw):
            raise ValueError('Truncated TGA pixels')
    else:
        while produced < width*height:
            if at >= len(raw):
                raise ValueError('Truncated TGA packet')
            packet = raw[at]; at += 1; count = (packet & 127)+1
            if produced+count > width*height:
                raise ValueError('TGA pixel count overflow')
            at += pixel if packet & 128 else count*pixel
            if at > len(raw):
                raise ValueError('Truncated TGA pixels')
            produced += count
    # Extensions/footer remain outside this pixel-availability claim.
    return dict(format='TGA', width=width, height=height, bitsPerPixel=depth,
                pixelCount=produced, pixelBytesEnd=at, pixelPayloadVerified=True,
                nativeTextureContentVerified=False)


def inspect(directory, *, require_full=False):
    root = Path(directory)
    def membership():
        if not root.is_dir():
            raise ValueError('Readback root directory required')
        queue = [root]; files = []; visited = 0; total = 0
        while queue:
            folder = queue.pop(); visited += 1
            if folder.is_symlink():
                raise ValueError('Symlink directory rejected')
            with os.scandir(folder) as entries:
                for entry in entries:
                    if entry.is_symlink():
                        raise ValueError('Symlink output rejected')
                    path = Path(entry.path)
                    if entry.is_dir(follow_symlinks=False):
                        if visited+len(queue) >= 64:
                            raise ValueError('Output directory bound')
                        queue.append(path)
                    elif entry.is_file(follow_symlinks=False):
                        total += entry.stat(follow_symlinks=False).st_size
                        if len(files) >= 64 or total > 16*1024*1024:
                            raise ValueError('Output membership/byte bound')
                        files.append(path.relative_to(root).as_posix())
                    else:
                        raise ValueError('Regular output files required')
        return sorted(files)
    first = membership()
    allowed = {PREFIX+'human_footprint_shoe_'+s+'_mud'+e for s in SIDES for e in ('.xbm', '.tga')}
    if set(first)-allowed:
        raise ValueError('Unexpected output membership; retained for separate inspection')
    rows = []
    for side in SIDES:
        name = PREFIX+'human_footprint_shoe_'+side+'_mud'
        xbm = root/(name+'.xbm'); tga = root/(name+'.tga')
        raw = bounded(xbm); result = texture(raw)
        row = dict(side=side, path=name+'.xbm', bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), texture=result)
        if tga.exists():
            data = bounded(tga)
            row['image'] = dict(path=name+'.tga', bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), **image(data))
        if require_full and (not result['fullMipPayloadVerified'] or 'image' not in row):
            raise ValueError('Full uncooked mip payload AND image readback required')
        rows.append(row)
    if membership() != first:
        raise ValueError('Output membership changed')
    for row in rows:
        for record in (row, row.get('image')):
            if record and hashlib.sha256(bounded(root/record['path'])).hexdigest() != record['sha256']:
                raise ValueError('Output bytes changed during readback')
    return dict(schemaVersion=1, kind='footprint_offline_resource_readback', rows=rows,
                fullUncookedMipsAndImagesVerified=all(r['texture']['fullMipPayloadVerified'] and 'image' in r for r in rows),
                nativeResourceParserVerified=False, nativeCookVerified=False, nativeRenderVerified=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('directory', type=Path)
    parser.add_argument('--require-full', action='store_true'); args = parser.parse_args()
    print(json.dumps(inspect(args.directory, require_full=args.require_full), indent=2))
