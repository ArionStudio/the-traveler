#!/usr/bin/env python3
import copy
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
V = load('footprint_v', HERE/'validate-footprints.py')
P = load('footprint_p', HERE/'prepare.py')
A = load('footprint_assets', HERE.parents[1]/'prepare-world-trail-assets.py')

def uncooked():
    g = A.Graph()
    body = g.obj([('width','Uint32',struct.pack('<I',256)),('height','Uint32',struct.pack('<I',256)),
                  ('compression','ETextureCompression',struct.pack('<H',g.name('TCM_DXTNoAlpha')))])
    body += struct.pack('<II',0,9)
    for i in range(9):
        w = max(4,256 >> i); n = w*w//2
        body += struct.pack('<IIII',w,w,w*2,n)+bytes(n)
    body += struct.pack('<IHH',0,16,0)
    g.chunk('CBitmapTexture',0,body)
    return g.write()

class Tests(unittest.TestCase):
    def write(self, root, side, ext, data):
        p = root/(V.PREFIX+'human_footprint_shoe_'+side+'_mud'+ext)
        p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data); return p

    def test_actual_native_payloads_crc_and_resident_only(self):
        for side, digest in P.PINS.items():
            raw = V.bounded(P.RAW/('bob.bundle-human_footprint_shoe_'+side+'_mud.xbm'))
            self.assertEqual(P.sha(raw),digest); r = V.texture(raw)
            self.assertEqual((r['version'],r['residentMipBytes'],r['mipCount']),(164,696,9))
            self.assertFalse(r['fullMipPayloadVerified'])
            for change in [lambda b:b.__setitem__(32,b[32]^1), lambda b:b.__setitem__(-1,b[-1]^1)]:
                b = bytearray(raw); change(b)
                with self.assertRaises(ValueError): V.texture(b)

    def test_zero_exit_or_original_cooked_bytes_cannot_claim_full(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for side in V.SIDES:
                self.write(root,side,'.xbm',(P.RAW/('bob.bundle-human_footprint_shoe_'+side+'_mud.xbm')).read_bytes())
            self.assertFalse(V.inspect(root)['fullUncookedMipsAndImagesVerified'])
            with self.assertRaises(ValueError):V.inspect(root,require_full=True)

    def test_complete_uncooked_pixels_and_image_required(self):
        raw = uncooked(); self.assertTrue(V.texture(raw)['fullMipPayloadVerified'])
        tga = bytes([0,0,2])+bytes(9)+struct.pack('<HH',256,256)+bytes([32,8])+bytes(256*256*4)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for side in V.SIDES:
                self.write(root,side,'.xbm',raw);self.write(root,side,'.tga',tga)
            r=V.inspect(root,require_full=True);self.assertTrue(r['fullUncookedMipsAndImagesVerified'])
            self.assertFalse(r['nativeResourceParserVerified']);self.assertFalse(r['nativeRenderVerified'])
            self.write(root,'right','.tga',tga[:-1])
            with self.assertRaises(ValueError):V.inspect(root,require_full=True)

    def test_truncated_wrong_dimensions_and_full_bytearray_bound(self):
        for raw in (uncooked()[:-1],b'CR2W',bytes(V.MAX_BYTES+1)):
            with self.assertRaises(ValueError):V.texture(raw)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'large';p.write_bytes(bytes(V.MAX_BYTES+1))
            with self.assertRaises(ValueError):V.bounded(p)

    def test_tga_rle_checks_total_pixels_and_bounds(self):
        head=bytes([0,0,10])+bytes(9)+struct.pack('<HH',256,256)+bytes([24,0])
        raw=head+(bytes([255,1,2,3])*512)
        self.assertEqual(V.image(raw)['pixelCount'],65536)
        for bad in (raw[:-1],head+b'\xff',raw[:12]+struct.pack('<HH',32,32)+raw[16:]):
            with self.assertRaises(ValueError):V.image(bad)

    def test_membership_symlink_and_missing_side_reject(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for side in V.SIDES:self.write(root,side,'.xbm',uncooked())
            (root/'unexpected').write_bytes(b'x')
            with self.assertRaises(ValueError):V.inspect(root)
            (root/'unexpected').unlink();(root/'alias').symlink_to(root, target_is_directory=True)
            with self.assertRaises(ValueError):V.inspect(root)
            (root/'alias').unlink();(root/(V.PREFIX+'human_footprint_shoe_right_mud.xbm')).unlink()
            with self.assertRaises(FileNotFoundError):V.inspect(root)

    def test_prepare_help_only_pinned_and_no_replay(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'package';plan=P.prepare(root)
            self.assertTrue(plan['helpReady']);self.assertFalse(plan['trialReady']);self.assertFalse(plan['nativeFlagsApproved'])
            hashes=json.loads((root/'sha256-manifest.json').read_text())
            for n,h in hashes.items():self.assertEqual(P.sha((root/n).read_bytes()),h)
            self.assertEqual(len(list((root/'unbundled').rglob('*.xbm'))),2)
            text=(root/'discover-help.ps1').read_text()
            self.assertIn('uncook -help ',text)
            for forbidden in ('-uncookonly','-unbundleonly','Start-Process editor','Remove-Item','Copy-Item'):
                self.assertNotIn(forbidden,text)
            runner=(root/'run-tool.ps1').read_text()
            self.assertEqual(runner.replace(plan['root'],P.BASELINE).encode(),P.RUNNER.read_bytes())
            self.assertIn('[IO.FileMode]::CreateNew',text);self.assertIn('Deadline\n$result=',text)
            with self.assertRaises(ValueError):P.prepare(root)

    def test_final_publication_checks_deadline_after_flush_dispose(self):
        method=P.HELP[P.HELP.index('function NewJSON'):P.HELP.index('\nDeadline;NoReparse $root')]
        self.assertIn('$f.Flush()}finally{$f.Dispose()};Deadline}',method)
        old=method.replace(';Deadline}','}')
        self.assertNotIn('$f.Flush()}finally{$f.Dispose()};Deadline}',old)

if __name__ == '__main__':unittest.main()
