"""Immutable manifest caching only; native freshness/authorization still checked."""
import copy
import unittest
from unittest.mock import patch

import isolated_profile as p
import test_isolated_profile as f
import test_isolated_lifecycle as b
import isolated_lifecycle as bridge


class ImmutableManifestTests(unittest.TestCase):
    def test_fingerprint_exact_and_owned_snapshot_independent_of_original(self):
        original=f.fixture();expected=p.fingerprint(original);ctx=p.validated_manifest(original)
        self.assertEqual(p.fingerprint(ctx),expected)
        original['saveRoot']='C:/foreign'
        original['files'][0]['destinationSHA256']='0'*64
        original['arguments'].append('-extra')
        self.assertEqual(p.fingerprint(ctx),expected)
        self.assertNotEqual(ctx['saveRoot'],original['saveRoot'])
        self.assertEqual(ctx['arguments'],('-forceshadercacheusage',))
        with self.assertRaises(ValueError):p.validate_manifest(original)

    def test_nested_and_top_level_mutation_is_impossible(self):
        ctx=p.validated_manifest(f.fixture())
        mutations=[lambda:ctx.__setitem__('runtimeRoot','C:/foreign'),
                   lambda:ctx['files'][0].__setitem__('destinationSHA256','0'*64),
                   lambda:ctx['arguments'].append('-extra'),
                   lambda:setattr(ctx,'_fingerprint','0'*64),
                   lambda:delattr(ctx,'_editor_hash')]
        for mutate in mutations:
            with self.subTest(mutate=mutate),self.assertRaises((TypeError,AttributeError)):mutate()

    def test_invalid_input_never_becomes_a_cached_context(self):
        for bad in ({**f.fixture(),'saveRoot':'C:/foreign'},
                    {**f.fixture(),'sourceInventoryComplete':False},
                    {**f.fixture(),'files':[]},None):
            with self.subTest(value=bad),self.assertRaises(ValueError):p.validated_manifest(bad)
        class ForeignContext(p.ValidatedManifest):pass
        other=ForeignContext(f.fixture())
        with self.assertRaises(ValueError):p.validate_manifest(other)

    def test_context_reuse_does_not_repeat_manifest_serialization_or_row_validation(self):
        ctx=p.validated_manifest(f.fixture())
        with patch.object(p.json,'dumps',side_effect=AssertionError('Manifest serialized twice')),\
             patch.object(p,'relative',side_effect=AssertionError('Inventory traversed twice')):
            for _ in range(25):
                self.assertIs(p.validated_manifest(ctx),ctx)
                self.assertIs(p.validate_manifest(ctx),ctx)
                self.assertEqual(p.fingerprint(ctx),ctx._fingerprint)

    def test_ordinary_dict_always_revalidates_changed_inventory(self):
        raw=f.fixture();p.validate_manifest(raw)
        raw['files'][2]['sourceSHA256']='0'*64
        with self.assertRaises(ValueError):p.validate_manifest(raw)
        self.assertNotEqual(p.fingerprint(raw),p.fingerprint(f.fixture()))

    def test_process_and_proof_checks_remain_live_after_cached_manifest(self):
        raw=f.fixture();ctx=p.validated_manifest(raw);proof=f.proof(raw);process=f.observed(raw)
        self.assertTrue(p.authorize_play(ctx,proof,process=process,now=f.NOW)['gameplayAuthorized'])
        for field,value in [('executable','C:/foreign/editor.exe'),('executableSHA256','0'*64),('pid',False)]:
            with self.assertRaises(ValueError):p.authorize_play(ctx,proof,process={**process,field:value},now=f.NOW)
        for field,value in [('manifestSHA256','0'*64),('nativePathsVerified',False),('observedAtUtc','2026-10-08T11:00:00Z')]:
            with self.assertRaises(ValueError):p.authorize_play(ctx,{**proof,field:value},process=process,now=f.NOW)
        log=copy.deepcopy(proof);log['logObservation']['path']='C:/foreign/editor.log'
        with self.assertRaises(ValueError):p.authorize_play(ctx,log,process=process,now=f.NOW)
        with self.assertRaises(ValueError):p.authorize_play(ctx,proof,process=process,now=p.utc('2026-10-08T14:00:00Z'))

    def test_actual_attach_pipeline_accepts_context_without_altering_receipt_checks(self):
        fixture=b.BridgeTests('test_attach_injects_copied_log_preserves_exact_project_fixture_and_cutoff')
        fixture.setUp()
        try:
            fixture.m=p.validated_manifest(fixture.m)
            life=fixture.attach()
            self.assertEqual(life.log.path,fixture.m['runtimeRoot']+'/bin/editor.log')
            bad={**fixture.receipt,'attemptId':'d'*32}
            with self.assertRaises(ValueError):bridge.validate_fixture(fixture.m,fixture.owner,fixture.proof,fixture.spec,bad,now=f.NOW)
        finally:fixture.doCleanups()


if __name__=='__main__':unittest.main()
