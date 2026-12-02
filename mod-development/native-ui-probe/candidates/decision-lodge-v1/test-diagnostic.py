#!/usr/bin/env python3
"""Positive/negative synthetic states test diagnostic safety, not native recovery."""
import importlib.util
from pathlib import Path
import unittest
import json
S=importlib.util.spec_from_file_location('lodge_diagnostic',Path(__file__).with_name('diagnostic.py'));D=importlib.util.module_from_spec(S);S.loader.exec_module(D)

def scope():return dict(owner='journal-browser:fixture',bindingGeneration=2,loadSerial=3,checkpointRevision=4,world='fixture:novigrad')
def run(values=(0,0,0)):
    calls=[]
    def read(name):calls.append(name);return dict(zip(D.FACTS,values))[name]
    return D.probe(scope,read),calls

class DiagnosticTests(unittest.TestCase):
    def test_complete_positive_opposite_pairs(self):
        for values,option in [((1,0,0),'together'),((0,1,0),'alone'),((2,0,1),'together'),((0,2,1),'alone')]:
            with self.subTest(values=values):
                r,calls=run(values);self.assertEqual(r['candidateOptionId'],option);self.assertEqual(r['status'],'candidate');self.assertIsNone(r['actualOptionId']);self.assertFalse(r['nativeDetectionVerified']);self.assertFalse(r['routeAvailabilityVerified']);self.assertFalse(r['historyChanged']);self.assertEqual(calls,list(D.FACTS)*2)
    def test_no_branch_fact_and_shared_completion_do_not_choose(self):
        for values in [(0,0,0),(0,0,1),(0,0,D.MAX_INT)]:
            r,_=run(values);self.assertEqual(r['status'],'unresolved');self.assertIsNone(r['candidateOptionId'])
    def test_opposite_positive_is_conflict(self):
        for values in [(1,1,0),(1,2,1),(D.MAX_INT,D.MAX_INT,1)]:
            r,_=run(values);self.assertEqual(r['status'],'conflict');self.assertIsNone(r['candidateOptionId']);self.assertIsNone(r['actualOptionId'])
    def test_invalid_values_fail_closed(self):
        for bad in [-1,True,False,None,'1',1.0,float('nan'),D.MAX_INT+1]:
            for index in range(3):
                values=[1,0,0];values[index]=bad;r,_=run(values);self.assertEqual(r['reason'],'unsupported_fact_value')
    def test_missing_current_scope_never_reads_facts(self):
        for bad in [None,{},dict(scope(),loadSerial=0),dict(scope(),owner=''),dict(scope(),checkpointRevision=True),dict(scope(),world='x'*129)]:
            calls=[];r=D.probe(lambda:bad,lambda name:calls.append(name));self.assertEqual(r['reason'],'invalid_scope');self.assertEqual(calls,[])
    def test_each_scope_component_changed_mid_read_stops(self):
        for key in D.SCOPE_KEYS:
            for at in [2,3]:
                initial=scope();n=0;reads=[]
                def current():
                    nonlocal n
                    n+=1;v=initial.copy()
                    if n==at:v[key]=v[key]+1 if type(v[key])is int else v[key]+':new'
                    return v
                r=D.probe(current,lambda name:(reads.append(name)or 0));self.assertEqual(r['reason'],'scope_changed');self.assertLessEqual(len(reads),6)
    def test_changed_fact_snapshot_has_no_result_or_retry(self):
        n=0
        def facts(name):
            nonlocal n
            n+=1;return 1 if n==4 else 0
        self.assertEqual(D.probe(scope,facts)['reason'],'facts_changed');self.assertEqual(n,6)
    def test_exceptions_do_not_reuse_previous_candidate(self):
        self.assertEqual(run((1,0,0))[0]['status'],'candidate')
        def fail(*_):raise RuntimeError('unavailable')
        self.assertEqual(D.probe(scope,fail)['reason'],'read_failed');self.assertEqual(D.probe(fail,fail)['reason'],'read_failed')
    def test_unsupported_retrospective_identity_does_not_read(self):
        reads=[];r=D.probe(lambda:dict(scope(),saveFilename='old.sav'),lambda n:reads.append(n));self.assertEqual(r['reason'],'invalid_scope');self.assertEqual(reads,[])
    def test_invalid_logs_are_bounded_immutable_json(self):
        cycle=[];cycle.append(cycle)
        for bad in [cycle,{'huge':'x'*100000},float('nan'),float('inf'),10**100000]:
            r,_=run((bad,0,0));self.assertEqual(r['reason'],'unsupported_fact_value');encoded=json.dumps(r,allow_nan=False);self.assertLess(len(encoded),2500)
        value=[];r,_=run((value,0,0));before=json.dumps(r,allow_nan=False);value.append('changed');self.assertEqual(before,json.dumps(r,allow_nan=False))
    def test_logs_include_rule_sources_scope_raw_values_and_uncertainty(self):
        r,_=run((0,1,1));log=r['diagnosticLog'];self.assertEqual(log['ruleId'],D.RULE_ID);self.assertEqual(log['sourcePins'],D.SOURCE_PINS);self.assertEqual(len(log['scopeSamples']),3);self.assertEqual([v['value']for v in log['rawFactSamples']],[0,1,1]*2);self.assertFalse(log['runtimeVerified']);self.assertEqual(log['candidateOptionId'],'alone')
    def test_results_do_not_mutate_input_or_share_samples(self):
        first,_=run((1,0,0));first['scope']['loadSerial']=99;first['samples'][D.FACTS[0]]=0;second,_=run((1,0,0));self.assertEqual(second['scope']['loadSerial'],3);self.assertEqual(second['candidateOptionId'],'together')

if __name__=='__main__':unittest.main()
