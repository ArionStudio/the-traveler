#!/usr/bin/env python3
import argparse,copy,importlib.util,json,struct,tempfile,types,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('semantics',HERE/'quest_semantics.py');Q=importlib.util.module_from_spec(s);s.loader.exec_module(Q)
G=Q.E._reader

def fixture(inverted=False):
 g=G.Graph();g.name('CJournalResource');g.imports.append(('gameplay/journal/quests/fixture.journal','CJournalResource',4))
 def ptr(x):return struct.pack('<i',x)
 def array(xs):return struct.pack('<I',len(xs))+b''.join(ptr(x)for x in xs)
 def enum(x):return struct.pack('<H',g.name(x))
 g.chunk('CQuestPhase',0,g.obj([('graph','ptr:CQuestGraph',ptr(2))]))
 g.chunk('CQuestGraph',1,g.obj([('graphBlocks','array:2,0,ptr:CGraphBlock',array([3,4,10,11]))]))
 g.chunk('CQuestPhaseInputBlock',2,g.obj([]))
 g.chunk('CQuestPauseConditionBlock',2,g.obj([('conditions','array:2,0,ptr:IQuestCondition',array([5]))]))
 g.chunk('CQuestLogicOperationCondition',4,g.obj([('logicOperation','ELogicOperation',enum('LO_Or')),('conditions','array:2,0,ptr:IQuestCondition',array([6,7]))]))
 for status in ('JS_Active','JS_Success'):
  props=[('entry','handle:CJournalPath',ptr(8)),('status','EJournalStatus',enum(status))]
  if inverted is not None:props.append(('inverted','Bool',bytes([int(inverted)])))
  g.chunk('CQuestJournalStatusCondition',5,g.obj(props))
 g.chunk('CJournalPath',0,g.obj([('guid','CGUID',bytes(range(16))),('resource','soft:CResource',struct.pack('<H',1)),('child','handle:CJournalPath',ptr(9))]))
 g.chunk('CJournalPath',0,g.obj([('guid','CGUID',bytes(range(16,32)))]))
 g.chunk('CJournalQuestBlock',2,g.obj([('questEntry','ptr:CJournalPath',ptr(8))]))
 g.chunk('CQuestConditionBlock',2,g.obj([('questCondition','ptr:IQuestCondition',ptr(12))]))
 g.chunk('CQuestFactsDBCondition',11,g.obj([('factId','String',G.string('fixture_has_item')),('queryFact','EQueryFact',enum('QF_DoesExist'))]))
 def edge(a,b,output='Out',input='In'):
  i=len(g.chunks)+1
  g.chunk('CQuestGraphSocket',0,g.obj([('block','ptr:CGraphBlock',ptr(a)),('direction','ELinkedSocketDirection',enum('LSD_Output')),('name','CName',enum(output))]))
  g.chunk('CQuestGraphSocket',0,g.obj([('block','ptr:CGraphBlock',ptr(b)),('name','CName',enum(input))]))
  g.chunk('CGraphConnection',0,g.obj([('source','ptr:CGraphSocket',ptr(i)),('destination','ptr:CGraphSocket',ptr(i+1))]))
 edge(3,4);edge(4,11);edge(11,10,'False','Failure')
 return g

def run(g):
 raw=g.write();return Q.extract(raw,Q.E.digest(raw),'quests/fixture.w2phase',4)

class Tests(unittest.TestCase):
 def test_exact_status_or_and_qualified_path(self):
  r=run(fixture());ast=r['guard']['expression'];self.assertEqual(ast['kind'],'or');self.assertTrue(ast['semanticComplete'])
  self.assertEqual([x['expectedStatus']for x in ast['children']],['JS_Active','JS_Success'])
  key=Q.journal_identity(ast['children'][0]['journalPath'])
  for status,want in [('JS_Active','true'),('JS_Success','true'),('JS_Failed','false'),('JS_Inactive','false')]:self.assertEqual(Q.evaluate_expression(ast,{key:status}),want)
  self.assertEqual(Q.evaluate_expression(ast,{ast['children'][0]['journalPath'][-1]['guid']:'JS_Active'}),'unknown')
 def test_missing_native_inverse_never_defaults_false(self):
  ast=run(fixture(None))['guard']['expression'];self.assertFalse(ast['semanticComplete']);self.assertEqual(ast['children'][0]['missingNativeDefaults'],['inverted'])
  self.assertEqual(Q.evaluate_expression(ast,{Q.journal_identity(ast['children'][0]['journalPath']):'JS_Active'}),'unknown')
 def test_explicit_inverse_kept(self):
  ast=run(fixture(True))['guard']['expression'];self.assertTrue(all(x['inverted']for x in ast['children']))
  key=Q.journal_identity(ast['children'][0]['journalPath']);self.assertEqual(Q.evaluate_expression(ast,{key:'JS_Failed'}),'true')
 def test_authored_phase_and_false_branch_kept_without_authority(self):
  r=run(fixture());self.assertEqual(r['phaseScope'][0]['owner'],1);self.assertEqual(r['activationPaths'][0]['phaseInput'],3)
  self.assertEqual(r['authoredFailurePaths'][0]['branchClauses'][0]['output'],'False')
  self.assertFalse(r['currentPhaseActivationVerified']);self.assertEqual(r['certifiedCutoffRules'],[]);self.assertEqual(r['mandatoryPrerequisites'],[])
 def test_same_leaf_guid_other_resource_does_not_match(self):
  ast=run(fixture())['guard']['expression'];path=copy.deepcopy(ast['children'][0]['journalPath']);path[0]['resource']='another.journal'
  self.assertEqual(Q.evaluate_expression(ast,{Q.journal_identity(path):'JS_Active'}),'unknown')
 def test_foreign_parent_and_owner_link_rejected(self):
  for idx in (5,6):
   g=fixture();g.chunks[idx][2]=3
   with self.assertRaisesRegex(ValueError,'ownership'):run(g)
  g=fixture();g.chunks[0][3]=g.obj([('graph','ptr:CQuestGraph',struct.pack('<i',3))])
  with self.assertRaisesRegex(ValueError,'owner reference'):run(g)
 def test_graph_membership_rejects_missing_or_duplicate(self):
  for xs in ([3,10,11],[3,4,4,10,11]):
   g=fixture();v=struct.pack('<I',len(xs))+b''.join(struct.pack('<i',x)for x in xs);g.chunks[1][3]=g.obj([('graphBlocks','array:2,0,ptr:CGraphBlock',v)])
   with self.assertRaisesRegex(ValueError,'owned graph'):run(g)
 def test_logic_operator_and_facts_defaults_are_unknown(self):
  g=fixture();g.chunks[4][3]=g.obj([('conditions','array:2,0,ptr:IQuestCondition',struct.pack('<Iii',2,6,7))]);r=run(g)
  self.assertFalse(r['guard']['semanticComplete']);self.assertEqual(r['guard']['expression']['reason'],'unsupported_or_omitted_logic_operation')
  self.assertFalse(run(fixture())['authoredFailurePaths'][0]['branchClauses'][0]['predicate']['semanticComplete'])
 def test_enum_and_pointer_fields_need_exact_native_types(self):
  g=fixture();g.chunks[4][3]=g.obj([('logicOperation','String',G.string('LO_Or')),('conditions','array:2,0,ptr:IQuestCondition',struct.pack('<Iii',2,6,7))])
  with self.assertRaisesRegex(ValueError,'condition types'):run(g)
  g=fixture();g.chunks[0][3]=g.obj([('graph','Int32',struct.pack('<i',2))])
  with self.assertRaisesRegex(ValueError,'pointer type'):run(g)

 def test_duplicate_child_and_tree_size_reject(self):
  g=fixture();g.chunks[4][3]=g.obj([('logicOperation','ELogicOperation',struct.pack('<H',g.name('LO_Or'))),('conditions','array:2,0,ptr:IQuestCondition',struct.pack('<Iii',2,6,6))])
  with self.assertRaisesRegex(ValueError,'Repeated'):run(g)
  g=fixture();g.chunks[4][3]=g.obj([('logicOperation','ELogicOperation',struct.pack('<H',g.name('LO_Or'))),('conditions','array:2,0,ptr:IQuestCondition',struct.pack('<I',65)+struct.pack('<i',6)*65)])
  with self.assertRaisesRegex(ValueError,'children bound'):run(g)
 def test_crc_pin_and_path_rejections(self):
  g=fixture();b=bytearray(g.write());b[-1]^=1
  with self.assertRaisesRegex(ValueError,'CRC'):Q.extract(bytes(b),Q.E.digest(b),'quests/x.w2phase',4)
  b=g.write()
  with self.assertRaisesRegex(ValueError,'hash'):Q.extract(b,'0'*64,'quests/x.w2phase',4)
  with self.assertRaises(ValueError):Q.extract(b,Q.E.digest(b),'../x.w2phase',4)
 def test_actual_mq3012_status_predicate_and_deletion_marker(self):
  rel='quests/minor_quests/novigrad/mq3012_jade_statuettes.w2phase';p=Path('/tmp/witcher-cutoff-graphs')/rel
  if not p.exists():self.skipTest('Private exact native fixture missing')
  r=Q.extract(p.read_bytes(),'729039822f7a222a77ed9637267effe8433a7bcf0023845d54f99bd5281af586',rel,20)
  self.assertEqual(r['guard']['expression']['nativeOperation'],'LO_Or');self.assertEqual([x['index']for x in r['guard']['expression']['children']],[827,832])
  self.assertEqual(r['guard']['expression']['children'][0]['journalPath'][-1]['guid'],'6adaf3fa4d1227fd25b50093b550c9c4')
  self.assertEqual(r['activationPaths'][0]['phaseInput'],28);self.assertEqual(r['activationPaths'][0]['barriers'][0]['index'],24)
  self.assertEqual(len(r['authoredFailurePaths']),3);self.assertFalse(r['guard']['semanticComplete'])
 def test_actual_mq3005_escort_scope_and_missing_pause_aggregation(self):
  rel='quests/minor_quests/novigrad/mq3005_bad_alley.w2phase';p=Path('/tmp/witcher-cutoff-graphs')/rel
  if not p.exists():self.skipTest('Private exact native fixture missing')
  r=Q.extract(p.read_bytes(),'fd8a8098928edf5a0a8283a9f2159023306be9ecc708d1bb0af511ba0289d3ee',rel,186)
  self.assertEqual(r['phaseScope'][0]['owner'],22);self.assertEqual(r['phaseScope'][0]['ownerName'],'Eskort')
  self.assertEqual(r['guard']['expression']['reason'],'pause_array_aggregation_unverified');self.assertEqual(r['certifiedCutoffRules'],[])
 def test_journal_guid_type_not_just_hex_string(self):
  g=fixture();g.chunks[8][3]=g.obj([('guid','String',G.string('1'*32))])
  with self.assertRaisesRegex(ValueError,'field types'):run(g)
 def test_pause_forest_aggregate_tree_bound_before_257th_node(self):
  g=fixture();nodes=[]
  # Existing single tree has3 nodes. Add65 four-node trees to exceed256 overall.
  for _ in range(65):
   root=len(g.chunks)+1;children=list(range(root+1,root+4));nodes.append(root)
   g.chunk('CQuestLogicOperationCondition',4,g.obj([('logicOperation','ELogicOperation',struct.pack('<H',g.name('LO_Or'))),('conditions','array:2,0,ptr:IQuestCondition',struct.pack('<I',3)+b''.join(struct.pack('<i',i)for i in children))]))
   for i in children:g.chunk('CQuestFactsDBCondition',root,g.obj([]))
  #64 roots, each4 =256 succeeds; one extra existing3 pushes total259 and rejects.
  children=nodes[:63]+[5];g.chunks[3][3]=g.obj([('conditions','array:2,0,ptr:IQuestCondition',struct.pack('<I',len(children))+b''.join(struct.pack('<i',i)for i in children))])
  self.assertEqual(len(children),64)
  # Make one root have an additional child, taking forest from255 to256 first,
  # then257. All pointers/classes/owners are valid raw native structures.
  root=nodes[0];more=len(g.chunks)+1;g.chunk('CQuestFactsDBCondition',root,g.obj([]));g.chunk('CQuestFactsDBCondition',root,g.obj([]))
  children=list(range(root+1,root+4))+[more,more+1]
  g.chunks[root-1][3]=g.obj([('logicOperation','ELogicOperation',struct.pack('<H',g.name('LO_Or'))),('conditions','array:2,0,ptr:IQuestCondition',struct.pack('<I',len(children))+b''.join(struct.pack('<i',i)for i in children))])
  with self.assertRaisesRegex(ValueError,'tree bound'):run(g)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests);result=unittest.TextTestRunner().run(suite)
 if not result.wasSuccessful():raise SystemExit(1)
 if a.mutations:
  original=Q;source=(HERE/'quest_semantics.py').read_text()
  mutations=[('inverse_default',"inverse = p.get('inverted')","inverse = p.get('inverted',False)",'test_missing_native_inverse_never_defaults_false'),
   ('condition_ownership',"if i in ancestors or node['parent'] != owner:","if i in ancestors:",'test_foreign_parent_and_owner_link_rejected'),
   ('qualified_journal',"statuses.get(journal_identity(path))","statuses.get(path[-1]['guid'])",'test_exact_status_or_and_qualified_path'),
   ('branch_false',"clauses.append(dict(output=edge['sourceName'],","clauses.append(dict(output='True',",'test_authored_phase_and_false_branch_kept_without_authority'),
   ('aggregate_forest',"budget['used'] >= MAX_TREE","len(used) >= MAX_TREE",'test_pause_forest_aggregate_tree_bound_before_257th_node')]
  for label,old,new,test in mutations:
   assert source.count(old)==1,label
   mod=types.ModuleType('mutant');mod.__file__=str(HERE/'quest_semantics.py');exec(compile(source.replace(old,new),mod.__file__,'exec'),mod.__dict__);Q=mod
   r=unittest.TestResult();Tests(test).run(r)
   if not r.failures and not r.errors:raise SystemExit('Survived mutant '+label)
   print('Killed',label)
  Q=original

