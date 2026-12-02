#!/usr/bin/env python3
"""Owned CR2W graph/CRC/scope checks; not a native resource-loader substitute."""
import argparse
import hashlib
import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('trail_assets', ROOT/'prepare-world-trail-assets.py')
a = importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
MIST = None


def properties(g, index):
    values, tail = g.fields(g.chunks[index][3])
    return {n:(t,v) for n,t,v in values}, tail


class AssetTests(unittest.TestCase):
    def graph(self, side='left'):
        return a.Graph.read(a.entity_graph(side, True).write())

    def test_fresh_template_classes_exact_no_quest_includes_or_interaction(self):
        g=self.graph()
        self.assertEqual([c[0] for c in g.chunks], ['CEntityTemplate','CEntity','CDecalComponent','CParticleComponent'])
        fields,tail=properties(g,0)
        self.assertEqual(set(fields), {'properOverrides','entityClass','entityObject','flatCompiledData'})
        self.assertFalse(tail)
        self.assertEqual(struct.unpack('<i',fields['entityObject'][1])[0],2)
        self.assertEqual(g.names[struct.unpack('<H',fields['entityClass'][1])[0]],'CEntity')
        self.assertFalse(any(x in g.names for x in ('W3MonsterClue','CFocusActionComponent','CInteractionComponent','tags','includes')))

    def test_parent_and_centity_component_buffers_are_native_one_based(self):
        g=self.graph();fields,tail=properties(g,1)
        self.assertEqual([c[2] for c in g.chunks],[0,1,2,2])
        self.assertEqual(tail,b'\2'+struct.pack('<ii',3,4)+b'\0\0')
        self.assertEqual(set(fields),{'name'})

    def test_embedded_flat_graph_is_independent_not_clue_buffer(self):
        g=self.graph();fields,_=properties(g,0);v=fields['flatCompiledData'][1]
        self.assertEqual(struct.unpack('<I',v[:4])[0],len(v)-4)
        flat=a.Graph.read(v[4:])
        self.assertEqual([c[0] for c in flat.chunks],['CEntity','CDecalComponent','CParticleComponent'])
        self.assertEqual([c[2] for c in flat.chunks],[0,1,1])
        self.assertEqual(properties(flat,0)[1],b'\2'+struct.pack('<ii',2,3)+b'\0\0')

    def test_left_right_texture_handles_and_particle_reference_only(self):
        for side in ('left','right'):
            g=self.graph(side)
            self.assertEqual(g.imports,[(a.TEXTURE_PATH.format(side).replace('/','\\'),'CBitmapTexture',0),(a.MIST_PATH.replace('/','\\'),'CParticleSystem',0)])
            self.assertEqual(struct.unpack('<i',properties(g,2)[0]['diffuseTexture'][1])[0],-1)
            self.assertEqual(struct.unpack('<i',properties(g,3)[0]['particleSystem'][1])[0],-2)

    def test_transform_has_native_struct_flags_and_bounded_scale(self):
        g=self.graph();fields,_=properties(g,2)
        self.assertEqual(fields['transform'][0],'EngineTransform')
        self.assertEqual(fields['transform'][1][0],4)
        for value,expected in zip(struct.unpack('<fff',fields['transform'][1][1:]),(.18,.30,.10)):
            self.assertAlmostEqual(value,expected,places=6)
        self.assertEqual(fields['name'][1],a.string('traveler_route_decal'))
        self.assertNotIn('isEnabled',fields) # Not fabricated as a native CComponent property.

    def test_header_table_and_body_corruption_are_rejected(self):
        raw=a.entity_graph('left',True).write()
        for pos in (4,32,45,165,len(raw)-1):
            b=bytearray(raw);b[pos]^=1
            with self.assertRaises(ValueError):a.Graph.read(b)

    def test_modern_native_baseline_roundtrip_preserves_every_byte(self):
        if MIST is None:self.skipTest('Pass explicit --mist-source for actual native resource check')
        raw=MIST.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),a.MIST_SHA)
        self.assertEqual(a.Graph.read(raw).write(),raw)

    def test_actual_visual_graph_bounded_edits_and_unrelated_chunks_retained(self):
        if MIST is None:self.skipTest('Pass explicit --mist-source for actual native resource check')
        before=a.Graph.read(MIST.read_bytes());after=a.Graph.read(a.owned_mist(MIST.read_bytes()))
        self.assertEqual(after.imports,before.imports)
        self.assertEqual(after.header[0],161)
        self.assertEqual(len(after.chunks),24)
        changed={0,1,3,5,8,12,23}
        for i in range(24):
            if i not in changed:self.assertEqual(after.chunks[i],before.chunks[i])
        for index,field,expected in ((1,'maxParticles',6),(3,'value',.5),(8,'value',.06),(12,'value',.08),(23,'value',3)):
            t,v=properties(after,index)[0][field]
            self.assertAlmostEqual(struct.unpack('<I' if t=='Uint32' else '<f',v)[0],expected,places=6)
        root=properties(after,0)[0]
        self.assertEqual(root['visibleThroughWalls'][1],b'\0')
        self.assertEqual(root['prewarmingTime'][1],struct.pack('<f',0))
        self.assertEqual(after.chunks[12][0],'CEvaluatorFloatConst')
        self.assertFalse(properties(after,12)[1])
        self.assertEqual(struct.unpack('<i',properties(after,11)[0]['alpha'][1])[0],13)

    def test_wrong_visual_baseline_rejected_before_output_directory(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'source';source.write_bytes(b'bad')
            out=Path(d)/'candidate'
            with self.assertRaises(ValueError):a.prepare(out,source)
            self.assertFalse(out.exists())

    def test_existing_directory_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            marker=Path(d)/'marker';marker.write_text('keep')
            with self.assertRaises(ValueError):a.prepare(d,Path(d)/'missing')
            self.assertEqual(marker.read_text(),'keep')

    def test_manifest_honestly_separates_native_parser_and_render_gates(self):
        if MIST is None:self.skipTest('Pass explicit --mist-source for actual native resource check')
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'candidate';m=a.prepare(out,MIST)
            self.assertEqual(len(m['files']),3)
            for row in m['files']:
                b=(out/row['path']).read_bytes()
                self.assertEqual(len(b),row['size']);self.assertEqual(hashlib.sha256(b).hexdigest(),row['sha256'])
            for key in ('nativeParserVerified','nativeDependencyResolutionVerified','nativeRenderVerified','questGraphCopied','automaticProductActivation','nextContentVerified'):
                self.assertIs(m[key],False)

    def test_exact_sides_and_bounded_native_strings(self):
        with self.assertRaises(ValueError):a.entity_graph('../left')
        with self.assertRaises(ValueError):a.string('x'*64)
        with self.assertRaises(UnicodeEncodeError):a.string('∞')

    def test_native_baked_invisible_drawable_flags_require_no_script_asset_class(self):
        g=self.graph()
        for i in (2,3):
            fields,_=properties(g,i)
            self.assertEqual(fields['drawableFlags'],('EDrawableFlags',b'\0\0'))
        ws=(ROOT/'source/planner_world_route_trail.ws').read_text()
        self.assertIn('visualDecal.IsVisible() || visualMist.IsVisible()',ws)
        self.assertIn('visualDecal.SetVisible(true);',ws)
        self.assertIn('visualMist.SetVisible(true);',ws)
        self.assertIn('class TravelerWorldRouteFootprint extends IScriptable',ws)
        self.assertNotIn('event OnSpawned',ws)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mist-source',type=Path);args=p.parse_args();MIST=args.mist_source
    unittest.main(argv=[__file__],verbosity=2)
