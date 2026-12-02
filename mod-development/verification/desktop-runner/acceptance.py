#!/usr/bin/env python3
"""One-shot native acceptance steps. Captures always await caller visual review.

No Windows input runs on import. A failed/unknown reserved step cannot be replayed.
Use scenario.py for preparation, native health begin/status/end and normal closure.
"""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import time

from client import DesktopRunner,positive_seconds,validate_id
from deploy import durable_json
from lifecycle import FreshLog,Lifecycle,LifecycleError,owned_main,parse_not_after,same_process,utc_now,utc_text
from smoke import ConsoleReceiptDriver,map_initialized,unsafe_transition

STEPS=(('planner_list','map','CLICK'),('planner_details','planner_list','ENTER'),
       ('planner_return','planner_details','ESC'),('planner_close','planner_list','ESC'),
       ('map_close','map','M'),('map_open','gameplay','M'),
       ('console_open','map','CONSOLE'),('route_scan','console',None))
OUTPUT_STATES=('planner_list','planner_details','planner_list','map','gameplay','map','console','console')
SOURCE_TOKEN='test-session-paused-v2'
MAX_TAIL_BYTES=2*1024*1024
MAX_TAIL_CHUNKS=8
MAX_REVIEW_AGE_SECONDS=120


def planner_entry_point(proof,main):
    """Caller-reviewed window-relative point, never inferred from an old layout."""
    if proof.get('plannerEntryVerified') is not True:
        raise LifecycleError('Reviewed Planner entry required')
    rect=proof.get('windowRect')
    if (not isinstance(rect,list) or len(rect)!=4 or any(type(v) is not int for v in rect) or
        rect!=main.get('rect') or rect[2]<=rect[0] or rect[3]<=rect[1]):
        raise LifecycleError('Planner entry capture geometry changed')
    point=proof.get('plannerEntryPoint')
    if not isinstance(point,dict) or set(point)!= {'x','y'}:
        raise LifecycleError('Reviewed Planner entry point required')
    x,y=point['x'],point['y']
    if (type(x) is not int or type(y) is not int or not 0<=x<=32767 or not 0<=y<=32767 or
        x>=rect[2]-rect[0] or y>=rect[3]-rect[1]):
        raise LifecycleError('Planner entry point outside reviewed window')
    return {'x':x,'y':y}


def parse_receipts(lines,prefix):
    parsed=[]
    for line in lines:
        marker=prefix+'|'
        if marker not in line:continue
        value=line.split(marker,1)[1].strip()
        # Scaleform wraps trace text in one pair of apostrophes in native logs.
        if prefix.endswith('_UI') and value.endswith("'"):value=value[:-1]
        row={}
        for item in value.split('|'):
            if '=' not in item:raise LifecycleError('Malformed acceptance receipt')
            key,text=item.split('=',1)
            if not re.fullmatch(r'[a-z_]+',key) or key in row:raise LifecycleError('Ambiguous acceptance receipt')
            row[key]=text
        parsed.append(row)
    return parsed


def number(row,key,minimum=1):
    value=row.get(key,'')
    if not re.fullmatch(r'[0-9]{1,10}',value):raise LifecycleError('Invalid native receipt '+key)
    result=int(value)
    if not minimum<=result<=2147483647:raise LifecycleError('Native receipt integer outside bounds')
    return result


def journal_gate(step,lines,identity):
    rows=parse_receipts(lines,'TRAVELER_JOURNAL_UI')
    if step=='planner_list':
        configured=[r for r in rows if r.get('stage')=='configure_accepted']
        if not configured:return None
        # More than one opened browser is an unexpected context transition.
        scopes={(r.get('owner'),number(r,'generation'),r.get('seed')) for r in configured}
        if len(scopes)!=1:raise LifecycleError('Journal owner changed within opening step')
        owner,generation,seed=next(iter(scopes))
        if not owner or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,96}',owner):raise LifecycleError('Invalid native journal owner')
        if not seed or not any(r.get('stage')=='open_dispatch' and r.get('seed')==seed for r in rows):return None
    else:
        if not identity:raise LifecycleError('Owned journal context unavailable')
        owner,generation,seed=identity['owner'],identity['generation'],identity['seed']
    owned=[r for r in rows if r.get('owner')==owner and r.get('generation')==str(generation) and r.get('seed')==seed]
    if step!='planner_list' and any(r.get('stage')=='configure_accepted' and
       (r.get('owner')!=owner or r.get('generation')!=str(generation) or r.get('seed')!=seed) for r in rows):
        raise LifecycleError('Journal binding changed during step')
    if any(r.get('stage') in ('context_invalidated','map_invalidate','catalogue_rejected','details_rejected','timeout','invalidation') for r in owned):
        raise LifecycleError('Native journal step rejected or invalidated')
    if step!='planner_close' and any(r.get('stage')=='close' for r in owned):raise LifecycleError('Owned journal closed during step')
    if step=='planner_close':
        if any(r.get('stage')=='close' for r in owned):return {'owner':owner,'generation':generation,'seed':seed,'nativeOwnerClosed':True}
        return None
    if step=='planner_list':
        accepted=[r for r in owned if r.get('stage')=='catalogue_accepted']
        for row in accepted:
            request=number(row,'request')
            drawn=[r for r in owned if r.get('stage')=='draw_rows' and r.get('request')==str(request) and r.get('reason')=='native_draw_commands_issued']
            if drawn:return {'owner':owner,'generation':generation,'seed':seed,'request':request,'rowCount':number(drawn[-1],'count',0),'nativeDrawCommandsIssued':True}
    elif step=='planner_details':
        requests=[r for r in owned if r.get('stage') in ('details_dispatch','focus_dispatch')]
        for row in requests:
            request=number(row,'request')
            if any(r.get('stage')=='details_accepted' and r.get('request')==str(request) for r in owned):
                return {'owner':owner,'generation':generation,'request':request,'nativeDetailsAccepted':True,
                        'nativeFocusAcknowledged':any(r.get('stage')=='focus_ack' and r.get('request')==str(request) for r in owned)}
    return None


def route_gate(lines):
    ui=parse_receipts(lines,'TRAVELER_ROUTE_UI')
    requests=[r for r in ui if r.get('stage')=='request_dispatched']
    if not requests:return None
    identities={(number(r,'token'),number(r,'generation')) for r in requests}
    if len(identities)!=1:raise LifecycleError('Route request changed within scan step')
    token,generation=next(iter(identities))
    results=[r for r in parse_receipts(lines,'MAP_ROUTE_RESULT') if r.get('token')==str(token)]
    if not results:return None
    result=results[-1]
    if result.get('probe')!='scan':raise LifecycleError('Route result has wrong probe mode')
    count=number(result,'point_count',0)
    if count>24:raise LifecycleError('Scan geometry exceeds native bound')
    owned=[r for r in ui if r.get('token')==str(token)]
    if result.get('status')=='ok':
        if count<2:raise LifecycleError('Successful route has no geometry')
        frame=[r for r in owned if r.get('stage')=='frame_consumed' and r.get('generation')==str(generation) and r.get('count')==str(count)]
        draw=[r for r in owned if r.get('stage')=='draw_commands_issued' and r.get('count')==str(count)]
        if frame and draw:
            last_draw=max(i for i,r in enumerate(owned) if r.get('stage')=='draw_commands_issued')
            if any(r.get('stage') in ('clear','rejected') for r in owned[last_draw+1:]):
                raise LifecycleError('Route invalidated after drawing')
            return {'token':token,'generation':generation,'status':'ok','pointCount':count,
                    'nativeDrawCommandsIssued':True,'routeVisibleVerified':False,'groundVerified':False}
    else:
        if count!=0:raise LifecycleError('Failed route contains geometry')
        if any(r.get('stage')=='clear' for r in owned):
            return {'token':token,'generation':generation,'status':result.get('status'),
                    'solverStatus':result.get('solver_status'),'pointCount':0,'nativeFailureClearObserved':True,
                    'routeVisibleVerified':False,'groundVerified':False}
    return None


def map_open_gate(lines):
    """Initialization is a native receipt; a subsequent closing event cancels it."""
    for index in range(len(lines)):
        if map_initialized(lines[:index+1]):
            if any('OnClosingMenu' in row or ("OnCloseMenu" in row and 'MapMenu' in row) for row in lines[index+1:]):
                raise LifecycleError('Native map closed after initialization; no repeated input')
            return {'nativeMapInitialized':True,'mapRenderedVerified':False}
    return None


class Acceptance:
    def __init__(self,life):
        self.life=life;self.path=life.directory/'acceptance-state.json'
        self.state=json.loads(self.path.read_text()) if self.path.exists() else {'schemaVersion':1,'nextIndex':0,'steps':[],'journal':None}
        self.driver=ConsoleReceiptDriver(life,source_token=SOURCE_TOKEN)

    def persist(self):durable_json(self.path,self.state)

    def _cursor(self):
        log=self.life.log
        cursor={'generation':getattr(log,'generation',0)}
        if isinstance(log,FreshLog):
            cursor.update(offset=log.offset,head=log.head.hex() if log.head is not None else None,
                          head_length=log.head_length,partial=log.partial.hex())
        return cursor

    def _restore_cursor(self):
        cursor=self.state.get('logCursor')
        if not isinstance(cursor,dict):raise LifecycleError('Acceptance native log cursor absent')
        if type(cursor.get('generation')) is not int or not 0<=cursor['generation']<=2147483647:
            raise LifecycleError('Invalid persisted native log generation')
        if isinstance(self.life.log,FreshLog):
            if not all(key in cursor for key in ('offset','head','head_length','partial')):
                raise LifecycleError('Acceptance native cursor requires reconciliation')
            if (type(cursor['offset']) is not int or not 0<=cursor['offset']<=9223372036854775807 or
                type(cursor['head_length']) is not int or not 0<=cursor['head_length']<=min(128,cursor['offset']) or
                not isinstance(cursor['head'],str) or not re.fullmatch('[0-9a-f]{64}',cursor['head']) or
                not isinstance(cursor['partial'],str) or len(cursor['partial'])>2097152 or len(cursor['partial'])%2 or
                not re.fullmatch('[0-9a-f]*',cursor['partial'])):
                raise LifecycleError('Invalid persisted native log cursor')
            for key in ('offset','head_length'):setattr(self.life.log,key,cursor[key])
            self.life.log.head=bytes.fromhex(cursor['head'])
            self.life.log.partial=bytes.fromhex(cursor['partial'])
        self.life.log.generation=cursor['generation']
        return cursor['generation']

    def _tail(self,generation,lines,*,previous_step=None):
        fresh=[];log=self.life.log
        if isinstance(log,FreshLog):
            def size():
                with log.runner.sftp.open(log.path,'rb') as file:return file.stat().st_size
            end=self.life.remote_io(size)
            if end-log.offset>MAX_TAIL_BYTES:raise LifecycleError('Native interval exceeds bounded log drain; reconcile before input')
            for _ in range(MAX_TAIL_CHUNKS):
                previous=log.offset;fresh.extend(self.life.remote_io(log.read))
                if log.generation!=generation or log.offset>=end:break
                if log.offset<=previous:raise LifecycleError('Native log drain stalled')
            else:raise LifecycleError('Native interval exceeded bounded chunk drain')
        else:fresh=self.life.remote_io(log.read)
        lines.extend(fresh)
        if getattr(self.life.log,'generation',0)!=generation or any(unsafe_transition(row) for row in fresh):
            raise LifecycleError('Native transition invalidated acceptance')
        identity=self.state.get('journal')
        if identity:
            for row in parse_receipts(fresh,'TRAVELER_JOURNAL_UI'):
                if row.get('stage') in ('context_invalidated','close') and row.get('owner')==identity['owner'] and row.get('generation')==str(identity['generation']):
                    raise LifecycleError('Owned journal context invalidated')
                if row.get('stage')=='configure_accepted' and (row.get('owner')!=identity['owner'] or
                    row.get('generation')!=str(identity['generation']) or row.get('seed')!=identity['seed']):
                    raise LifecycleError('Owned journal binding changed')
        previous=previous_step if previous_step is not None else (self.state['steps'][-1] if self.state['steps'] else {})
        native=previous.get('native',{})
        if previous.get('name')=='map_open' and native.get('nativeMapInitialized') and any('OnClosingMenu' in row or ("OnCloseMenu" in row and 'MapMenu' in row) for row in fresh):
            raise LifecycleError('Previously initialized map closed')
        if previous.get('name')=='route_scan' and native.get('status')=='ok':
            for row in parse_receipts(fresh,'TRAVELER_ROUTE_UI'):
                if row.get('stage')=='request_dispatched' or (row.get('token')==str(native['token']) and row.get('stage') in ('clear','rejected')):
                    raise LifecycleError('Previously accepted route invalidated')
        return fresh

    def recapture(self,*,timeout=15):
        """Refresh only completed visual-pending evidence. Sends no input."""
        self.life.deadline=time.monotonic()+positive_seconds(timeout)
        if not self.state['steps'] or self.state['steps'][-1].get('state')!='visual_pending':
            raise LifecycleError('Recapture requires a completed visual-pending step')
        row=self.state['steps'][-1]
        if not self.life.session or not same_process(row['identity'],self.life.session):
            raise LifecycleError('Recapture editor identity changed')
        generation=self._restore_cursor();lines=[]
        status=self.life.observe();main=owned_main(status['windows'],self.life.session)
        if not main or main['hwnd']!=row['identity']['hwnd']:raise LifecycleError('Recapture main window changed')
        self._tail(generation,lines)
        capture=self.life.capture_window(main)
        self._tail(generation,lines);self.life.remaining()
        history=row.setdefault('captureHistory',[])
        history.append({'capture':row['capture'],'captureSHA256':row['captureSHA256'],
                        'capturedAtUtc':row.get('recapturedAtUtc',row['finishedUtc'])})
        row.update(capture=capture,captureSHA256=hashlib.sha256(Path(capture['file']).read_bytes()).hexdigest(),
                   recapturedAtUtc=utc_text(utc_now()),smokeVerified=False)
        self.state['logCursor']=self._cursor();self.persist()
        durable_json(self.life.directory/f'acceptance-step-{row["index"]:02d}-{row["name"]}.json',row)
        (self.life.directory/f'acceptance-recapture-{len(history):02d}-{row["name"]}.log').write_text('\n'.join(lines)+'\n')
        return row

    def _reviewed(self,proof,index):
        if not isinstance(proof,dict) or proof.get('visualVerified') is not True:raise LifecycleError('Explicit fresh caller visual proof required')
        validate_id(proof.get('id'))
        if proof.get('state')!=STEPS[index][1]:raise LifecycleError('Reviewed image has wrong stage state')
        observed=parse_not_after(proof.get('observedAtUtc'))
        if observed is None or not 0<=(utc_now()-observed).total_seconds()<=MAX_REVIEW_AGE_SECONDS:raise LifecycleError('Acceptance visual proof is stale')
        if not same_process(proof,self.life.session or {}) or type(proof.get('hwnd')) is not int:raise LifecycleError('Visual proof identifies another editor')
        evidence=Path(proof.get('evidencePath',''))
        if not evidence.is_file() or evidence.stat().st_size==0:raise LifecycleError('Visual proof image absent')
        digest=hashlib.sha256(evidence.read_bytes()).hexdigest()
        if proof.get('evidenceSHA256')!=digest:raise LifecycleError('Reviewed screenshot hash changed')
        if index:
            previous=self.state['steps'][-1]
            if previous.get('state')!='visual_pending' or previous['capture']['file']!=str(evidence) or previous['captureSHA256']!=digest:
                raise LifecycleError('Proof must review the preceding exact step capture')
            captured=parse_not_after(previous.get('recapturedAtUtc',previous.get('finishedUtc')))
            if captured is None or not 0<=(utc_now()-captured).total_seconds()<=MAX_REVIEW_AGE_SECONDS:
                raise LifecycleError('Previous capture is stale; read-only recapture required')
        status=self.life.observe();main=owned_main(status['windows'],self.life.session)
        if not main or main['hwnd']!=proof['hwnd'] or status.get('foreground')!=main['hwnd'] or not main.get('enabled'):
            raise LifecycleError('Acceptance target lost foreground; no refocus')
        if self.state.get('identity') and main['hwnd']!=self.state['identity'].get('hwnd'):
            raise LifecycleError('Acceptance main window identity changed')
        if STEPS[index][2]=='CLICK':planner_entry_point(proof,main)
        path=self.life.directory/('acceptance-proof-'+proof['id']+'.json')
        with path.open('x') as file:json.dump(proof,file)
        return main

    def _wait(self,step,generation,lines):
        while True:
            self.life.remaining();self.life.observe()
            fresh=self.life.remote_io(self.life.log.read)
            if getattr(self.life.log,'generation',0)!=generation:raise LifecycleError('Native log rotated during acceptance')
            lines.extend(fresh)
            if any(unsafe_transition(row) for row in fresh):raise LifecycleError('Unsafe native player transition during acceptance')
            if step in ('planner_list','planner_details','planner_close'):
                value=journal_gate(step,lines,self.state['journal'])
            elif step=='map_open':
                value=map_open_gate(lines)
            elif step=='route_scan':value=route_gate(lines)
            else:return {'nativeStateUnproven':True}
            if value is not None:return value
            time.sleep(min(.05,self.life.remaining()))

    def step(self,name,proof,*,timeout=30):
        index=self.state.get('nextIndex')
        if type(index) is not int or not 0<=index<len(STEPS):raise LifecycleError('Acceptance sequence complete or invalid')
        if name!=STEPS[index][0]:raise LifecycleError('Acceptance step out of order')
        if not self.life.exclusive or self.life.not_after is None or utc_now()>=self.life.not_after:
            raise LifecycleError('Exclusive desktop and unexpired UTC cutoff required')
        if not self.life.session or self.life.session.get('state')!='fixture_loaded':raise LifecycleError('Acceptance requires owned loaded fixture')
        self.life.deadline=time.monotonic()+positive_seconds(timeout)
        if self.state.get('identity') and not same_process(self.state['identity'],self.life.session):raise LifecycleError('Acceptance editor identity changed')
        attempt=self.life.directory/f'acceptance-step-{index:02d}-{name}.json'
        if attempt.exists() or any(row.get('index')==index for row in self.state['steps']):
            raise LifecycleError('Step already reserved; reconcile outcome without replay')
        main=self._reviewed(proof,index)
        prior_step=self.state['steps'][-1] if self.state['steps'] else {}
        row={'index':index,'name':name,'state':'reserved','identity':self.life.target(main),'proofId':proof['id'],'inputIds':[]}
        with attempt.open('x') as file:json.dump(row,file)
        self.state['identity']=self.life.target(main);self.state['steps'].append(row);self.persist()
        lines=[]
        try:
            if self.state.get('logCursor'):
                # Consume intervening native changes before replacing the EOF checkpoint.
                self._tail(self._restore_cursor(),lines,previous_step=prior_step)
            if name=='route_scan':self.driver._proof(proof)
            if not self.state.get('logCursor'):self.life.remote_io(self.life.log.checkpoint)
            generation=getattr(self.life.log,'generation',0)
            lines=[]
            if not 0<=(utc_now()-parse_not_after(proof['observedAtUtc'])).total_seconds()<=MAX_REVIEW_AGE_SECONDS:
                raise LifecycleError('Visual proof expired before input dispatch')
            if name=='route_scan':
                jobs=(('typekeys',{'text':'traveler_probe_map_scan()'}),('key',{'key':'ENTER','holdMs':120}))
            elif STEPS[index][2]=='CLICK':
                jobs=(('click',planner_entry_point(proof,main)),)
            # Cycle11: five warm native M20 reopens passed. Timing mitigation,
            # not universal readiness proof; ordered logs and visual gates stay.
            else:jobs=(('key',{'key':STEPS[index][2],'holdMs':20 if name=='map_open' else 120}),)
            for action,data in jobs:
                dispatched=self.life.mutate(action,main,**data)
                row['inputIds'].append(dispatched.get('id'));self.persist()
                if dispatched.get('inputDispatched') is not True:raise LifecycleError('Input delivery unconfirmed; no repeat')
            native=self._wait(name,generation,lines)
            if name not in ('planner_list','planner_details','planner_close','map_open','route_scan'):
                time.sleep(min(.2,self.life.remaining()))
            capture=self.life.capture_window(main);self.life.remaining()
            self._tail(generation,lines)
            if name in ('planner_list','planner_details','planner_close'):
                if journal_gate(name,lines,self.state['journal'])!=native:
                    raise LifecycleError('Journal receipt changed during capture')
            if name=='map_open' and map_open_gate(lines)!=native:
                raise LifecycleError('Map initialization changed during capture')
            if name=='route_scan' and route_gate(lines)!=native:
                raise LifecycleError('Route receipt changed during capture')
            digest=hashlib.sha256(Path(capture['file']).read_bytes()).hexdigest()
            row.update(state='visual_pending',native=native,capture=capture,captureWindowRect=list(main['rect']),captureSHA256=digest,
                       expectedVisualState=OUTPUT_STATES[index],finishedUtc=utc_text(utc_now()),smokeVerified=False)
            if name=='planner_list':self.state['journal']={key:native[key] for key in ('owner','generation','seed')}
            if name=='planner_close':self.state['journal']=None
            self.state['nextIndex']=index+1;self.state['logCursor']=self._cursor()
            self.persist();durable_json(attempt,row)
            return row
        except Exception as error:
            row.update(state='failed_or_unknown',error=str(error),smokeVerified=False)
            self.persist();durable_json(attempt,row);raise
        finally:
            (self.life.directory/f'acceptance-{index:02d}-{name}.log').write_text('\n'.join(lines)+'\n')


def arguments(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step',choices=[row[0] for row in STEPS]+['capture']);parser.add_argument('--proof',type=Path)
    parser.add_argument('--evidence-dir',type=Path,required=True);parser.add_argument('--exclusive-desktop',action='store_true',required=True)
    parser.add_argument('--not-after',type=parse_not_after,required=True)
    parser.add_argument('--timeout',type=lambda value:positive_seconds(float(value)),default=30)
    parser.add_argument('--host',default='windows-pc');parser.add_argument('--username',default='user')
    args=parser.parse_args(argv)
    if args.step!='capture' and utc_now()>=args.not_after:parser.error('Authorization cutoff expired')
    if args.step!='capture' and args.proof is None:parser.error('Mutating steps require --proof')
    return args


def main(argv=None):
    args=arguments(argv);proof=json.loads(args.proof.read_text()) if args.proof else None
    with DesktopRunner(args.host,username=args.username) as runner:
        life=Lifecycle(runner,args.evidence_dir,exclusive_desktop=args.exclusive_desktop,not_after=args.not_after)
        controller=Acceptance(life)
        result=controller.recapture(timeout=args.timeout) if args.step=='capture' else controller.step(args.step,proof,timeout=args.timeout)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
