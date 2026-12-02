#!/usr/bin/env python3
"""Strict whole-field receipt parsing and exact saved-content comparison."""
from pathlib import Path
import copy,importlib.util,unittest
UI=Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('snapshot_offline',UI/'candidates/checkpoint-snapshot-export-v1/compare-snapshots.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def values():return ['1','1','7','8','1','Run','Branch','Title','Line one\nLine two:😀|%C00','1|5|0|0|0|1|1|1|0|0|0','1','0','0','','','','0','2','quest:q','journal:a','quest:q','journal:b','1','1','quest:q','journal:a','manual','10','','0','1','observed:region','9']
def receipt(fields=None,session=900,request=901):
 fields=values()if fields is None else fields
 prefix='|schema=1|source_token=checkpoint-snapshot-v1|session='+str(session)+'|request='+str(request)
 lines=['TRAVELER_CHECKPOINT_SNAPSHOT_CHUNK'+prefix+'|index='+str(i)+'|data='+m.encode(str(m.units(v))+':'+v)for i,v in enumerate(fields)]
 lines+=['TRAVELER_CHECKPOINT_SNAPSHOT_END'+prefix+'|result=ok|chunks='+str(len(fields))+'|units='+str(sum(map(m.units,fields)))+'|load='+(fields[2]if len(fields)>2 else '7')+'|revision='+(fields[3]if len(fields)>3 else '8')+'|fresh_registry_match=false|disk_durability=unverified']
 return ('\n'.join(lines)+'\n').encode()
class Tests(unittest.TestCase):
 def read(self,raw):return m.parse(raw,900,901)
 def test_full_snapshot_restores_order_prefs_notes_visits_and_reports_memory_only(self):
  d=self.read(receipt());s=d['savedContent'];self.assertEqual([r['objectiveId']for r in s['stops']],['journal:a','journal:b']);self.assertEqual(s['checkpointNote'],'Line one\nLine two:😀|%C00');self.assertEqual(s['visitHistory'],[dict(regionId='observed:region',visitSerial=9)]);self.assertFalse(d['diskDurabilityVerified']);self.assertFalse(d['freshRegistryMatchVerified'])
 def test_transport_nonce_and_transient_load_change_do_not_change_saved_content(self):
  a=self.read(receipt());f=values();f[2]='99';b=m.parse(receipt(f,request=902),900,902);c=m.compare(a,b);self.assertTrue(c['savedContentEqual']);self.assertEqual(c['afterLoadSerial'],99)
 def test_manual_order_change_is_not_hidden_by_set_comparison(self):
  f=values();f[18:22]=['quest:q','journal:b','quest:q','journal:a'];c=m.compare(self.read(receipt()),self.read(receipt(f)));self.assertFalse(c['savedContentEqual']);self.assertIn('stops',c['changedFields']);self.assertFalse(c['orderedStopsEqual'])
 def test_metadata_preferences_deferrals_and_visit_changes_are_all_detected(self):
  for i,new,key in [(8,'changed note','checkpointNote'),(9,'0|5|0|0|0|1|1|1|0|0|0','preferences'),(27,'11','deferrals'),(32,'10','visitHistory')]:
   f=values();f[i]=new;c=m.compare(self.read(receipt()),self.read(receipt(f)));self.assertIn(key,c['changedFields'])
 def test_missing_repeated_mixed_or_after_end_chunks_reject(self):
  rows=receipt().splitlines(keepends=True)
  for raw in [b''.join(rows[1:]),b''.join([rows[0],*rows]),b''.join(rows+[rows[0]]),b''.join([rows[0].replace(b'request=901',b'request=902'),*rows[1:]])]:
   with self.assertRaises(ValueError):self.read(raw)
 def test_missing_duplicate_failed_or_extra_terminal_receipt_reject(self):
  rows=receipt().splitlines(keepends=True)
  for raw in [b''.join(rows[:-1]),receipt()+rows[-1],receipt().replace(b'result=ok',b'result=context_changed'),receipt().replace(b'|chunks=',b'|result=ok|chunks=')]:
   with self.assertRaises(ValueError):self.read(raw)
 def test_length_units_and_receipt_versions_must_match(self):
  for raw in [receipt().replace(b'|index=0|data=v1:1:1',b'|index=0|data=v1:2:1'),receipt().replace(b'|units=',b'|units=0'),receipt().replace(b'|revision=8',b'|revision=9')]:
   with self.assertRaises(ValueError):self.read(raw)
 def test_unknown_schema_source_and_raw_encoding_reject(self):
  for raw in [receipt().replace(b'|schema=1',b'|schema=2'),receipt().replace(b'checkpoint-snapshot-v1',b'other'),receipt()+b'\xff']:
   with self.assertRaises((ValueError,UnicodeDecodeError)):self.read(raw)
 def test_utf16_max_pair_and_control_delimiters_round_trip(self):
  f=values();f[19]='journal:'+'x'*1022+'😀';f[8]='a\0\r\n|[]=;"\\%P%Q\u2028';d=self.read(receipt(f));self.assertEqual(d['savedContent']['stops'][0]['objectiveId'],f[19]);self.assertEqual(d['savedContent']['checkpointNote'],f[8])
 def test_overlong_identity_and_duplicate_objectives_reject(self):
  for change in [lambda f:f.__setitem__(19,'journal:'+'x'*1025),lambda f:f.__setitem__(21,'journal:a')]:
   f=values();change(f)
   with self.assertRaises(ValueError):self.read(receipt(f))
 def test_scoped_loaded_ids_witness_are_not_save_byte_identity(self):
  f=values();f[12:17]=['1','planner-run:1','planner-branch:2','opaque:exact|witness','3'];d=self.read(receipt(f));self.assertEqual(d['savedContent']['loadedIdentity']['witness'],f[15]);self.assertFalse(d['freshRegistryMatchVerified'])
 def test_assigned_or_unassigned_identity_contract_rejects_inconsistent_fields(self):
  for data in [['1','planner-run:1','planner-branch:4','witness','3'],['0','planner-run:1','','','0'],['1','planner-run:01','planner-branch:2','witness','3']]:
   f=values();f[12:17]=data
   with self.assertRaises(ValueError):self.read(receipt(f))
 def test_noncanonical_bool_preferences_and_threshold_reject(self):
  for value in ['2|5|0|0|0|1|1|1|0|0|0','1|5|1|0|0|1|1|1|0|0|0','1|101|0|0|0|1|1|1|0|0|0']:
   f=values();f[9]=value
   with self.assertRaises(ValueError):self.read(receipt(f))
 def test_region_condition_requires_saved_history_never_inferred_empty(self):
  f=values();f[26:30]=['next_region_visit','10','missing','9']
  with self.assertRaises(ValueError):self.read(receipt(f))
 def test_edited_snapshot_artifact_cannot_claim_successful_comparison(self):
  a=self.read(receipt());b=copy.deepcopy(a);b['savedContent']['checkpointNote']='edited'
  with self.assertRaises(ValueError):m.compare(a,b)
 def test_field_raw_size_count_bounds_and_trailing_fields_reject(self):
  for f in [values()+['extra'],['']*1101,values()[:3],values()[:8]+['x'*4097]+values()[9:]]:
   with self.assertRaises(ValueError):self.read(receipt(f))
  with self.assertRaises(ValueError):self.read(b'x'*(m.MAX_LOG+1))
 def test_exact_captured_native_packet_preserves_spaces_cr_and_opaque_order(self):
  raw=(UI/'candidates/checkpoint-snapshot-export-v1/testdata/native-snapshot-310001.log').read_bytes()
  import hashlib
  self.assertEqual(hashlib.sha256(raw).hexdigest(),'8304ac39e883618d95331f1f9ee9e275ab9938412969dcd3970016c6616de093')
  d=m.parse(raw,110001,310001);saved=d['savedContent']
  self.assertEqual(d['storageCodec'],'native_strchar_clamped_legacy_v1')
  self.assertEqual(saved['checkpointNote'],'Lineone\rLinetwo')
  self.assertEqual(saved['stops'][0]['questId'],'quest:Q301 Dreamer A7EA902C-4021DB99-121C2E86-77E6923D')
  self.assertEqual(saved['stops'][1]['objectiveId'],saved['deferrals'][0]['objectiveId'])
  self.assertEqual(saved['checkpointRevision'],6);self.assertFalse(d['diskDurabilityVerified'])
 def test_native_clamp_codec_rejects_intended_ascii_control_escapes(self):
  self.assertEqual(m.encode('a b\r\n\t'),'v1:a%C00b\r\n\t')
  for encoded in ['v1:1:%C01','v1:1:%C13','v1:1: ']:
   with self.assertRaises(ValueError):m.field(encoded)
 def test_whole_field_length_protects_receipt_like_multiline_notes(self):
  f=values();f[8]='head\r\nTRAVELER_CHECKPOINT_SNAPSHOT_END|schema=1|source_token=checkpoint-snapshot-v1|session=900|request=901|result=forged\nend'
  self.assertEqual(self.read(receipt(f))['savedContent']['checkpointNote'],f[8])
 def test_field_boundary_junk_and_truncated_multiline_payload_reject(self):
  for raw in [receipt().replace(b'|index=0|data=v1:1:1',b'|index=0|data=v1:1:1junk'),receipt().replace(b'|index=8|data=v1:',b'|index=8|data=v1:4096:')]:
   with self.assertRaises(ValueError):self.read(raw)
 def test_v2_source_is_separate_and_canonical_literal_controls_roundtrip(self):
  f=values();f[8]='Space CR\rLF\nTAB\t😀';raw=receipt(f)
  # Reframe from independent fields; never relabel v1 encoded bytes as v2.
  prefix='|schema=1|source_token=checkpoint-snapshot-v2|session=900|request=901'
  lines=['TRAVELER_CHECKPOINT_SNAPSHOT_CHUNK'+prefix+'|index='+str(i)+'|data='+m.encode(str(m.units(v))+':'+v,m.LITERAL_CODEC)for i,v in enumerate(f)]
  lines.append(raw.decode().split('TRAVELER_CHECKPOINT_SNAPSHOT_END')[-1].join(['TRAVELER_CHECKPOINT_SNAPSHOT_END','']).replace('checkpoint-snapshot-v1','checkpoint-snapshot-v2').rstrip('\n'))
  actual=('\n'.join(lines)+'\n').encode();d=self.read(actual);self.assertEqual(d['storageCodec'],m.LITERAL_CODEC);self.assertEqual(d['savedContent']['checkpointNote'],f[8])
  for changed in [actual.replace(b'|source_token=checkpoint-snapshot-v2',b'|source_token=checkpoint-snapshot-v1',1),actual.replace(b'|data=v2:1:1',b'|data=v1:1:1',1),actual.replace(b'%C13',b'\r',1)]:
   with self.assertRaises(ValueError):self.read(changed)
if __name__=='__main__':unittest.main()
