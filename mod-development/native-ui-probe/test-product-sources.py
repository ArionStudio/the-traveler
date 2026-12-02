#!/usr/bin/env python3
"""Release source preservation and broken dependency checks, without Windows."""
from pathlib import Path
import hashlib, importlib.util, json, re, shutil, tempfile, unittest

ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('product_sources',ROOT/'prepare-product-sources.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
BASE=Path('/mnt/data/user/agent-state/the-traveler/completion-20261011/native71-authored-v1')


class ProductSourcesTests(unittest.TestCase):
    def test_comments_literals_and_nested_blocks_do_not_remove_product_code(self):
        before='''// exec function fake() { }
function keep() { var s : string; s="exec function pretend() { }"; }
exec function diagnostic() { if (true) { var s : string; s="}"; } /* } */ }
function after() { var n : name; n='brace{'; }
'''
        clean,removed=m.strip_exec(before)
        self.assertEqual(removed,['diagnostic'])
        self.assertIn('function keep()',clean)
        self.assertIn('function after()',clean)
        self.assertIn('s="exec function pretend() { }"',clean)
        self.assertNotIn('exec function diagnostic()',clean)

    def test_unterminated_duplicate_or_bodyless_declarations_rejected(self):
        for text in ('exec function bad() {', 'exec function bad(); function next() {}',
                     'exec function bad() {} exec function bad() {}'):
            with self.subTest(text=text), self.assertRaises(ValueError):m.strip_exec(text)

    def test_current_native_product_retains_all_49_untouched_files_exactly(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'product';report=m.prepare(BASE,out)
            self.assertEqual(report['sourceCount'],52)
            self.assertEqual(len(report['retainedFilesByteIdentical']),49)
            self.assertEqual(sum(map(len,report['removedCommands'].values())),4)
            for name in report['retainedFilesByteIdentical']:
                self.assertEqual((BASE/'source'/name).read_bytes(),(out/'source'/name).read_bytes(),name)
            for name in m.VERIFY_ONLY:self.assertFalse((out/'source'/name).exists())
            probe=(BASE/'source/traveler_manual_selection_probe.ws').read_text(encoding='utf-8-sig')
            a,b=m.body_span(probe,r'\bfunction\s+traveler_manual_selection_find_map\s*\(')
            self.assertIn(probe[a:b],(out/'source/planner_native_context.ws').read_text(encoding='utf-8-sig'))
            for name in report['removedCommands']:
                original=(BASE/'source'/name).read_text(encoding='utf-8-sig')
                clean,_=m.strip_exec(original)
                self.assertEqual((out/'source'/name).read_text(encoding='utf-8-sig'),clean)
            self.assertFalse(report['nativeCompiled'])
            self.assertFalse(report['releaseComplete'])
            with self.assertRaises(ValueError):m.prepare(BASE,out)

    def test_changed_pinned_sources_rejected_before_output_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)/'base';shutil.copytree(BASE,base)
            with (base/'source/planner_region_visits.ws').open('a') as f:f.write('\n// changed\n')
            out=Path(tmp)/'out'
            with self.assertRaisesRegex(ValueError,'Pinned integrated source changed'):m.prepare(base,out)
            self.assertFalse(out.exists())

    def test_reference_to_removed_mixed_diagnostic_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)/'base';shutil.copytree(BASE,base)
            path=base/'source/planner_choice_intents.ws'
            raw=path.read_bytes()+b'\nfunction product_bad_reference() { traveler_probe_map_scan(); }\n'
            path.write_bytes(raw)
            manifest=base/'native-staged-source-hashes.json';pins=json.loads(manifest.read_text())
            pins[path.name]=hashlib.sha256(raw).hexdigest();manifest.write_text(json.dumps(pins))
            out=Path(tmp)/'out'
            with self.assertRaisesRegex(ValueError,'Product depends on verification symbol'):m.prepare(base,out)
            self.assertFalse(out.exists())


if __name__=='__main__':unittest.main()
