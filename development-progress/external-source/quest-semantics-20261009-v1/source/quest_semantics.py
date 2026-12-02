#!/usr/bin/env python3
"""Exact authored condition/phase rules. Never current-save warning authority."""
import argparse
import hashlib
import importlib.util
import json
import re
import struct
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = HERE.parents[1] / 'quest_graph_evidence.py'
spec = importlib.util.spec_from_file_location('quest_authored_core', CORE)
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
MAX_TREE = 256
MAX_DEPTH = 16
MAX_CHILDREN = 64
MAX_PATHS = 64
MAX_WORK = 4096
EXTRA = {'CQuestJournalStatusCondition', 'CQuestGraph', 'CQuestPhase', 'CQuestPhaseBlock',
         'CQuestPhaseInputBlock', 'CQuestDeletionMarkerBlock', 'CQuestScriptBlock'}
SCHEMA = 'https://github.com/WolvenKit/WolvenKit-7/blob/c3c1c2028177de37c97a2706412b499a5c04cbf4/WolvenKit.CR2W/Types/W3/RTTIConvert/'
SEMANTICS = 'https://cdprojektred.atlassian.net/wiki/spaces/W3REDkit/pages/1189412865'


def read(raw):
    graph, nodes = E.read_nodes(raw)
    # Parse only the additional classes. Check before fields() allocates a list.
    for i, c in enumerate(graph.chunks, 1):
        if c[0] not in EXTRA:
            continue
        body = c[3]
        if not body or body[0] != 0:
            raise ValueError('Unsupported property prefix')
        at, count = 1, 0
        while at + 2 <= len(body) and struct.unpack_from('<H', body, at)[0]:
            count += 1
            if count > E.MAX_PROPERTIES or at + 8 > len(body):
                raise ValueError('Additional property-count bound')
            size = struct.unpack_from('<I', body, at + 4)[0]
            if size < 4 or at + 4 + size > len(body):
                raise ValueError('Additional property byte bound')
            at += 4 + size
        fields, tail = graph.fields(body)
        props, types = {}, {}
        for name, kind, value in fields:
            if name in types:
                raise ValueError('Duplicate additional property')
            types[name] = kind
            decoded = E.scalar(kind, value, graph.names)
            if decoded is not None:
                props[name] = decoded
        nodes[i] = dict(index=i, **{'class': c[0]}, parent=c[2], properties=props,
                        propertyTypes=types, uninterpretedTailBytes=len(tail))
    return graph, nodes


def pointer(nodes, index, cls=None):
    if type(index) is not int or index <= 0 or index not in nodes:
        raise ValueError('Exact supported native pointer required')
    n = nodes[index]
    if cls is not None and n['class'] not in cls:
        raise ValueError('Native pointer class mismatch')
    return n


def field_types(graph, index):
    fields,_=graph.fields(graph.chunks[index-1][3])
    return {n:k for n,k,_ in fields}


def journal_path(nodes, graph, index):
    path=E.journal_target(nodes,graph,index)
    if not path:raise ValueError('Exact journal path required')
    for row in path:
        fields,_=graph.fields(graph.chunks[row['index']-1][3]);types={n:k for n,k,_ in fields}
        if types.get('guid')!='CGUID' or ('resource' in types and types['resource']!='soft:CResource') or ('child' in types and types['child'] not in ('handle:CJournalPath','ptr:CJournalPath')):
            raise ValueError('Exact journal path field types required')
    return path


def condition(nodes, graph, index, parent, budget=None):
    used, ancestors = set(), set()
    budget={'used':0} if budget is None else budget
    def visit(i, owner, depth):
        if depth > MAX_DEPTH or budget['used'] >= MAX_TREE:
            raise ValueError('Authored condition tree bound')
        budget['used']+=1
        node = pointer(nodes, i)
        if i in ancestors or node['parent'] != owner:
            raise ValueError('Cyclic or foreign condition ownership')
        if i in used:
            raise ValueError('Repeated condition child')
        used.add(i); ancestors.add(i)
        p, cls = node['properties'], node['class']
        types=field_types(graph,i)
        result = dict(index=i, nativeClass=cls, semanticComplete=False)
        if cls == 'CQuestJournalStatusCondition':
            if types.get('entry') != 'handle:CJournalPath' or types.get('status') != 'EJournalStatus':
                raise ValueError('Exact journal predicate field types required')
            path = journal_path(nodes, graph, p.get('entry'))
            if not path or p.get('status') not in ('JS_Inactive','JS_Active','JS_Success','JS_Failed'):
                raise ValueError('Exact journal target/status required')
            inverse = p.get('inverted')
            if 'inverted' in types and (types['inverted'] != 'Bool' or type(inverse) is not bool):
                raise ValueError('Typed inversion required')
            result.update(kind='journal_status', journalPath=path, expectedStatus=p['status'],
                          inverted=inverse, semanticComplete=type(inverse) is bool,
                          missingNativeDefaults=[] if type(inverse) is bool else ['inverted'],
                          schemaSource=SCHEMA+'CQuestJournalStatusCondition.cs')
        elif cls == 'CQuestLogicOperationCondition':
            children = p.get('conditions'); operation = p.get('logicOperation')
            if types.get('conditions')!='array:2,0,ptr:IQuestCondition' or ('logicOperation' in types and types['logicOperation']!='ELogicOperation'):
                raise ValueError('Exact logical condition types required')
            if type(children) is not list or not 1 <= len(children) <= MAX_CHILDREN:
                raise ValueError('Condition children bound')
            if operation not in ('LO_And', 'LO_Or'):
                result.update(kind='unknown', reason='unsupported_or_omitted_logic_operation')
            else:
                values = [visit(child, i, depth+1) for child in children]
                result.update(kind='and' if operation=='LO_And' else 'or', nativeOperation=operation,
                              children=values, semanticComplete=all(x['semanticComplete'] for x in values),
                              schemaSource=SCHEMA+'CQuestLogicOperationCondition.cs')
        else:
            # Preserve authored fields, never infer facts query/operator/actor defaults.
            result.update(kind='unknown', reason='unsupported_condition_semantics', authoredProperties=p)
        ancestors.remove(i)
        return result
    return visit(index, parent, 0)


def guard(nodes, graph, index):
    node = pointer(nodes, index, {'CQuestConditionBlock','CQuestPauseConditionBlock'})
    p = node['properties'];types=field_types(graph,index)
    if node['class'] == 'CQuestConditionBlock':
        if types.get('questCondition')!='ptr:IQuestCondition':raise ValueError('Exact branch condition pointer type required')
        ast = condition(nodes, graph, p.get('questCondition'), index)
        return dict(index=index, nativeClass=node['class'], mode='branch', expression=ast,
                    semanticComplete=ast['semanticComplete'])
    children = p.get('conditions')
    if types.get('conditions')!='array:2,0,ptr:IQuestCondition':raise ValueError('Exact pause condition array type required')
    if type(children) is not list or not 1 <= len(children) <= MAX_CHILDREN:
        raise ValueError('Pause children bound')
    budget={'used':0}
    values = [condition(nodes, graph, child, index,budget) for child in children]
    # Do not invent AND/OR for the enclosing pause node's conditions array.
    ast = values[0] if len(values)==1 else dict(kind='unknown', children=values,
              semanticComplete=False, reason='pause_array_aggregation_unverified')
    return dict(index=index, nativeClass=node['class'], mode='wait', expression=ast,
                semanticComplete=ast['semanticComplete'])


def phase_scope(nodes, index):
    node = pointer(nodes,index); graph_id = node['parent']; chain=[]; seen=set()
    while True:
        g = pointer(nodes,graph_id,{'CQuestGraph'})
        if graph_id in seen or len(chain)>=16:
            raise ValueError('Phase scope depth/cycle')
        seen.add(graph_id)
        blocks=g['properties'].get('graphBlocks')
        if g['propertyTypes'].get('graphBlocks')!='array:2,0,ptr:CGraphBlock':raise ValueError('Exact graph member array type required')
        if type(blocks) is not list or index not in blocks or any(type(x) is not int for x in blocks) or len(set(blocks))!=len(blocks):
            raise ValueError('Block missing from exact owned graph')
        owner=pointer(nodes,g['parent'],{'CQuestPhase','CQuestPhaseBlock'})
        key='graph' if owner['class']=='CQuestPhase' else 'embeddedGraph'
        if owner['propertyTypes'].get(key)!='ptr:CQuestGraph':raise ValueError('Exact graph owner pointer type required')
        if owner['properties'].get(key)!=graph_id:
            raise ValueError('Graph owner reference mismatch')
        chain.append(dict(graph=graph_id, owner=owner['index'], ownerClass=owner['class'],
                          ownerGuid=owner['properties'].get('guid'), ownerName=owner['properties'].get('name')))
        if owner['class']=='CQuestPhase':
            if owner['parent']!=0:raise ValueError('Foreign phase root')
            return chain
        index=owner['index'];graph_id=owner['parent']


def activation_paths(nodes, edges, index):
    graph_id=pointer(nodes,index)['parent'];incoming={}
    member_rows=pointer(nodes,graph_id,{'CQuestGraph'})['properties'].get('graphBlocks')
    if type(member_rows) is not list or any(type(x) is not int for x in member_rows) or len(set(member_rows))!=len(member_rows):raise ValueError('Exact graph member list required')
    members=set(member_rows)
    for edge in edges:
        if edge['ordinaryFlowCandidate']:
            incoming.setdefault(edge['destination'],[]).append(edge)
    queue=deque([(index, [], {index})]);paths=[];work=0
    while queue:
        current,path,seen=queue.popleft();work+=1
        if work>MAX_WORK:raise ValueError('Activation work bound')
        n=nodes.get(current)
        if n is None or n['parent']!=graph_id:
            continue
        if current not in members:raise ValueError('Activation step not in owned graph')
        if n['class']=='CQuestPhaseInputBlock':
            if len(paths)>=MAX_PATHS:raise ValueError('Activation path count bound')
            barriers=[]
            for edge in path:
                step=nodes.get(edge['destination'])
                if step is not None and step['class']=='CQuestDeletionMarkerBlock':
                    barriers.append(dict(index=step['index'],reason='deletion_marker_patch_semantics_unknown'))
                elif step is None or (step['index']!=index and step['class'] not in ('CQuestConditionBlock','CQuestPauseConditionBlock')):
                    barriers.append(dict(index=edge['destination'],reason='opaque_activation_step'))
            paths.append(dict(phaseInput=current, edges=path, barriers=barriers,
                              staticPathVerified=True, currentPhaseActivationVerified=False))
            continue
        if len(path)>=8:continue
        for edge in incoming.get(current,[]):
            if edge['source'] in seen:continue
            if work+len(queue)>=MAX_WORK:raise ValueError('Queued activation work bound')
            queue.append((edge['source'],[edge]+path,seen|{edge['source']}))
    return paths


def extract(raw, sha256, relative, guard_id):
    # Reuse the original strict source pin, CRC and edge extraction contract.
    base=E.extract(raw,sha256,relative);graph,nodes=read(raw)
    tree=guard(nodes,graph,guard_id);scope=phase_scope(nodes,guard_id)
    edges,_=E.connections(nodes,graph.chunks)
    paths=[];cache={};ast_count=0
    def get_guard(i):
        nonlocal ast_count
        if i not in cache:
            value=guard(nodes,graph,i)
            queue=[value['expression']]
            while queue:
                x=queue.pop();ast_count+=1
                if ast_count>1024:raise ValueError('Slice aggregate condition bound')
                queue.extend(x.get('children',[]))
            cache[i]=value
        return cache[i]
    cache[guard_id]=tree
    queue=[tree['expression']]
    while queue:
        x=queue.pop();ast_count+=1;queue.extend(x.get('children',[]))
        if ast_count>1024:raise ValueError('Slice aggregate condition bound')
    for trace in base['structuralFailurePaths']:
        if trace['guard']!=guard_id:continue
        if len(paths)>=MAX_PATHS:raise ValueError('Failure path count bound')
        for edge in trace['edges']:
            for i in (edge['source'],edge['destination']):
                if graph.chunks[i-1][2]!=nodes[guard_id]['parent']:raise ValueError('Foreign failure path graph')
        clauses=[];opaque=[]
        for edge in trace['edges']:
            n=nodes.get(edge['source'])
            if n and n['class']=='CQuestConditionBlock':
                if edge['sourceName'] not in ('True','False'):
                    opaque.append(dict(index=n['index'],reason='unverified_condition_output'))
                else:
                    clauses.append(dict(output=edge['sourceName'], predicate=get_guard(n['index'])))
            elif not n or n['class'] not in ('CQuestPauseConditionBlock','CQuestFactsDBChangingBlock','CJournalQuestBlock','CJournalQuestObjectiveBlock','CJournalEntryBlock'):
                opaque.append(dict(index=edge['source'],reason='opaque_execution_step'))
        setter=pointer(nodes,trace['setter'],{'CJournalQuestBlock','CJournalQuestObjectiveBlock','CJournalEntryBlock'})
        target=journal_path(nodes,graph,setter['properties'].get('questEntry',setter['properties'].get('journalEntry')))
        paths.append(dict(setter=setter['index'], journalPath=target, authoredInput='Failure',
                          branchClauses=clauses, opaqueSteps=opaque, edges=trace['edges'],
                          currentOutcomeVerified=False, preActionWarningVerified=False))
    return dict(schemaVersion=1,kind='authored_quest_condition_slice',source=base['source'],guard=tree,
                phaseScope=scope,activationPaths=activation_paths(nodes,edges,guard_id),authoredFailurePaths=paths,
                semanticsReference=SEMANTICS,activationCoverage='partial_authored_paths',currentPhaseActivationVerified=False,
                nativeDefaultsInferred=False,mandatoryPrerequisites=[],certifiedCutoffRules=[],
                actualDecisionOutcomeRules=[],runtimeVerified=False,storyStateWritten=False)


def journal_identity(path):
    if type(path) is not list or not 1<=len(path)<=32:raise ValueError('Exact bounded journal path required')
    return json.dumps([[x['resource'],x['guid']] for x in path],separators=(',',':'))


def evaluate_expression(expression, statuses):
    """Three-valued static expression test. No snapshot/phase/warning certification."""
    if type(statuses) is not dict or len(statuses)>256:
        raise ValueError('Bounded journal-state fixture required')
    work=0
    def visit(x,depth):
        nonlocal work
        work+=1
        if work>MAX_TREE or depth>MAX_DEPTH or type(x) is not dict:raise ValueError('Evaluation bound')
        if not x.get('semanticComplete'):
            return 'unknown'
        kind=x.get('kind')
        if kind=='journal_status':
            if type(x.get('inverted')) is not bool:return 'unknown'
            path=x.get('journalPath');current=statuses.get(journal_identity(path)) if type(path) is list and path else None
            if current not in ('JS_Inactive','JS_Active','JS_Success','JS_Failed'):return 'unknown'
            value=current==x.get('expectedStatus')
            if x['inverted']:value=not value
            return 'true' if value else 'false'
        if kind in ('and','or'):
            children=x.get('children')
            if type(children) is not list or not 1<=len(children)<=MAX_CHILDREN:raise ValueError('Evaluation children bound')
            values=[visit(c,depth+1) for c in children]
            if kind=='and':return 'false' if 'false' in values else 'unknown' if 'unknown' in values else 'true'
            return 'true' if 'true' in values else 'unknown' if 'unknown' in values else 'false'
        return 'unknown'
    return visit(expression,0)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--sha256',required=True);p.add_argument('--relative',required=True);p.add_argument('--guard',type=int,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.source.is_symlink() or not a.source.is_file() or a.source.stat().st_size>E.MAX_BYTES:raise ValueError('Bounded regular input required')
    with a.source.open('rb') as f:raw=f.read(E.MAX_BYTES+1)
    result=extract(raw,a.sha256,a.relative,a.guard);out=(json.dumps(result,indent=2)+'\n').encode()
    if len(out)>4*1024*1024:raise ValueError('Evidence byte bound')
    with a.output.open('xb') as f:f.write(out)
    print(json.dumps({'paths':len(result['authoredFailurePaths']),'certifiedCutoffRules':0,'runtimeVerified':False}))
