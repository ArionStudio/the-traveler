#!/usr/bin/env python3
"""Narrow raw-source regression for WCC patch declarations, not a WS compiler."""
import importlib.util
from pathlib import Path
import unittest
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('window_native_preparation',HERE/'prepare-native.py');P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
class DeclarationPreparation(unittest.TestCase):
    def test_all_three_new_raw_scripts_pass_before_staging(self):
        for path in [*P.REPAIRS.values(),P.PROBE/'candidates/ground-lookahead-v1/planner_ground_lookahead_search.ws']:
            P.audit_added_fields(path.read_text(),str(path))
    def test_grouped_annotated_fields_fail_including_original_error_lines(self):
        for line in (18,53):
            source='\n'*(line-2)+'@addField(CR4Game)\nprivate var first, second : int;'
            with self.assertRaisesRegex(ValueError,':'+str(line)+':'):P.audit_added_fields(source,'original')
    def test_repeat_annotation_preserves_each_field_and_leaves_function_body_exact(self):
        body='\n@addMethod(CR4Game)\nfunction Example() { var x, y : int; x = y; }'
        original='@addField(CR4Game)\nprivate var a, b, c : int;'+body
        repaired=P.split_added_fields(original)
        self.assertEqual(P.audit_added_fields(repaired),3);self.assertTrue(repaired.endswith(body))
        self.assertEqual(repaired.split(body)[0],'\n'.join('@addField(CR4Game)\nprivate var '+x+' : int;' for x in 'abc'))
    def test_single_field_and_grouped_local_or_struct_syntax_are_untouched(self):
        source='@addField(CR4Game)\nprivate saved var okay : int;\nstruct Example { var a, b : int; }\nfunction Example() { var x, y : int; }'
        self.assertEqual(P.split_added_fields(source),source);self.assertEqual(P.audit_added_fields(source),1)
if __name__=='__main__':unittest.main()
