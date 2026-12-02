import copy,hashlib,importlib.util,json,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('snapshot4',HERE/'compare-snapshots.py');C=importlib.util.module_from_spec(s);s.loader.exec_module(C)

def fields(prefs=12,assigned=False,schema=1):
    f=['1','1','1','3','1','Run','Branch','Title','Note','1|5|0|0|0|1|1|1|0|0|0','1','0','0','','','','0','1','quest:q','journal:o','2','0','0']
    if prefs==12:f[9]+='|1'
    if assigned:f[12:17]=['1','planner-run:1','planner-branch:2','witness','2']
    f[0]=str(schema)
    if schema==2:f+=['1','decision:lodge','option:alone']
    return f

def log(f,codec=C.SCANNER_CODEC):
    lines=[]
    for i,v in enumerate(f):
        data=C.encode(str(C.native_units(v,codec))+':'+v,codec)
        lines.append(f'TRAVELER_CHECKPOINT_SNAPSHOT_CHUNK|schema=1|source_token=checkpoint-snapshot-v2|session=7|request=8|index={i}|data={data}\n')
    lines.append(f'TRAVELER_CHECKPOINT_SNAPSHOT_END|schema=1|source_token=checkpoint-snapshot-v2|session=7|request=8|result=ok|chunks={len(f)}|units={sum(C.native_units(v,codec)for v in f)}|load=1|revision=3|fresh_registry_match=false|disk_durability=unverified\n')
    return ''.join(lines).encode()

def parse(f):return C.parse(log(f),7,8)
class SnapshotTests(unittest.TestCase):
    def test_legacy11_remains_exact_without_inventing_saved_default(self):
        value=parse(fields(11));self.assertNotIn('questFocusMode',value['savedContent']['preferences']);self.assertTrue(C.compare(value,value)['savedContentEqual'])
    def test_current12_reports_and_compares_focus(self):
        a=parse(fields());f=fields();f[9]=f[9][:-1]+'0';b=parse(f)
        self.assertEqual(a['savedContent']['preferences']['questFocusMode'],1);self.assertEqual(C.compare(a,b)['changedFields'],['preferences'])
    def test_legacy_to_current_is_not_silently_exact(self):
        self.assertFalse(C.compare(parse(fields(11)),parse(fields()))['savedContentEqual'])
    def test_preference_count_and_range_rejected(self):
        for payload in ['1|5|0|0|0|1|1|1|0|0','1|5|0|0|0|1|1|1|0|0|0|0|0','1|5|0|0|0|1|1|1|0|0|0|2']:
            f=fields();f[9]=payload
            with self.assertRaises(ValueError):parse(f)
    def test_assigned_identity_uses_each_exact_prefix(self):
        self.assertTrue(parse(fields(assigned=True))['savedContent']['loadedIdentity']['assigned'])
        for at,text in [(13,'wrong:1'),(14,'planner-run:2'),(14,'planner-branch:3'),(13,'planner-run:0'),(13,'planner-run:01')]:
            f=fields(assigned=True);f[at]=text
            with self.assertRaises(ValueError):parse(f)
    def test_schema2_intents_are_visible_and_change_comparison(self):
        a=parse(fields(schema=2));f=fields(schema=2);f[-1]='option:together';b=parse(f)
        self.assertEqual(C.compare(a,b)['changedFields'],['plannedChoiceIntents'])
        self.assertEqual(C.compare(parse(fields()),a)['changedFields'],['plannedChoiceIntents'])
    def test_schema2_requires_complete_bounded_unique_intents(self):
        cases=[fields(schema=2)[:-1],fields(schema=2)+['trailing']]
        f=fields(schema=2);f[-3]='2';f+=['decision:lodge','other'];cases.append(f)
        f=fields(schema=2);f[-3]='33';cases.append(f)
        for bad in cases:
            with self.assertRaises(ValueError):parse(bad)
    def test_intent_ascii_contract_and_bounds(self):
        for decision in ['', 'é', 'a\n', 'a|b', 'a b', 'x'*129]:
            f=fields(schema=2);f[-2]=decision
            with self.assertRaises(ValueError):parse(f)
        for decision in ['ciri-lodge:alone_1.2', 'x'*128]:
            f=fields(schema=2);f[-2]=decision
            self.assertEqual(parse(f)['savedContent']['plannedChoiceIntents'][0]['decisionId'],decision)
    def test_artifact_tampering_rejected(self):
        a=parse(fields(schema=2));b=copy.deepcopy(a);b['savedContent']['plannedChoiceIntents'][0]['optionId']='forged'
        with self.assertRaises(ValueError):C.compare(a,b)
    def test_codec_and_receipt_fences_retained(self):
        raw=log(fields())
        for bad in [raw.replace(b'|index=1|',b'|index=0|'),raw.replace(b'|chunks=23|',b'|chunks=24|'),raw[:-1].replace(b'|revision=3|',b'|revision=4|')]:
            with self.assertRaises(ValueError):C.parse(bad,7,8)
    def test_reserved_receipt_text_inside_note_is_data(self):
        f=fields();f[8]='line\r\nTRAVELER_CHECKPOINT_SNAPSHOT_END|schema=1|source_token=nope\téé'
        self.assertEqual(parse(f)['savedContent']['checkpointNote'],f[8])
    def test_comparison_never_claims_disk_durability(self):
        a=parse(fields(schema=2));self.assertFalse(C.compare(a,a)['diskDurabilityVerified'])
if __name__=='__main__':unittest.main()
