"""Prepared failure provenance and complete-copy adoption for partial reuse."""
import json
from pathlib import Path
from datetime import timedelta
import tempfile
import unittest
import isolated_bootstrap as b
import isolated_profile as p
from test_isolated_profile import NOW
import test_isolated_bootstrap as coordinator

class PartialReuse(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.old=self.root/'old';self.new=self.root/'new'
        self.arguments=dict(fixture_path=p.BASE+'/baseline/explicit.sav',fixture_sha256=p.sha(b'save'),fixture_bytes=4,not_after=NOW+timedelta(hours=2),now=NOW)
        b.prepare_copy(self.old,operation_id='b'*32,**self.arguments)
        self.failed=dict(schemaVersion=1,operationId='b'*32,pid=123,phase='failed',failedStage='copying',complete=False,filesCopied=2,editorLaunched=False,fixtureCopied=False,personalProfileCopied=False)
        self.write_failure()
    def write_failure(self):
        (self.old/'copy.receipt.json').write_text(json.dumps(self.failed))
    def prepare(self):
        return b.prepare_copy(self.new,operation_id='a'*32,reuse_failed_directory=self.old,**self.arguments)
    def test_pins_exact_prior_failed_bytes_and_new_owned_destination(self):
        plan=self.prepare();spec=json.loads((self.new/'spec.json').read_text())
        self.assertEqual(spec['reuse'],dict(operationId='b'*32,failedReceiptSHA256=p.sha((self.old/'copy.receipt.json').read_bytes()),filesCopied=2))
        self.assertEqual(spec['runtimeRoot'],p.BASE+'/runtime/'+'a'*32)
        self.assertFalse(plan['partialCopyLaunchAuthorized']);self.assertFalse(plan['editorLaunched'])
    def test_rejects_success_active_unknown_or_launched_partial(self):
        for field,value in [('complete',True),('phase','started'),('failedStage','source_after'),('filesCopied',0),('filesCopied',True),('pid',0),('editorLaunched',True),('personalProfileCopied',True),('fixtureCopied',True)]:
            original=self.failed[field];self.failed[field]=value;self.write_failure()
            with self.assertRaises(ValueError):self.prepare()
            self.assertFalse(self.new.exists());self.failed[field]=original
    def test_rejects_replaying_same_operation(self):
        with self.assertRaises(ValueError):b.prepare_copy(self.new,operation_id='b'*32,reuse_failed_directory=self.old,**self.arguments)
    def test_rejects_prior_preparation_binding_drift(self):
        s=json.loads((self.old/'spec.json').read_text());s['fixtureBytes']=9;(self.old/'spec.json').write_text(json.dumps(s))
        with self.assertRaises(ValueError):self.prepare()
    def native_outputs(self):
        self.prepare();helper=coordinator.Coordinator();helper.directory=self.new
        _,_,receipt=helper.native_outputs();spec=json.loads((self.new/'spec.json').read_text())
        receipt.update(filesReused=1,filesCopiedFresh=receipt['filesCopied']-1,reuseRoot=p.BASE+'/runtime/'+'b'*32,reuseReceiptHash=spec['reuse']['failedReceiptSHA256'],reuseExpectedFiles=2,reusedBytes=1)
        (self.new/'copy.receipt.json').write_text(json.dumps(receipt));return receipt
    def test_complete_full_hash_evidence_can_adopt_declared_reuse(self):
        self.native_outputs();result=b.adopt_copy(self.new,now=NOW)
        self.assertEqual(result['phase'],'copy_verified');self.assertFalse(result['gameplayAuthorized'])
    def test_mismatched_reuse_counts_or_receipt_cannot_adopt(self):
        receipt=self.native_outputs()
        for field,value in [('filesReused',3),('filesCopiedFresh',99),('filesCopiedFresh',-1),('reuseRoot',p.OFFICIAL_ROOT),('reuseReceiptHash','0'*64),('reuseExpectedFiles',1),('reusedBytes',-1)]:
            changed=dict(receipt);changed[field]=value;(self.new/'copy.receipt.json').write_text(json.dumps(changed))
            with self.assertRaises(ValueError):b.adopt_copy(self.new,now=NOW)
            self.assertFalse((self.new/'adopted.json').exists())
    def test_partial_receipt_never_adopts(self):
        receipt=self.native_outputs();receipt['complete']=False;(self.new/'copy.receipt.json').write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError,'incomplete'):b.adopt_copy(self.new,now=NOW)

if __name__=='__main__':unittest.main()
