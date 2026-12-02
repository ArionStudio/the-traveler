#!/usr/bin/env python3
"""Explicit one-shot manual-list smoke steps; import never contacts Windows.

Every action requires a fresh reviewed preceding capture. Native structural
receipts prove request/count/CAS, never exact identity/order or visible rendering.
No discard, retries, console commands, automatic new list, or quest mutation.
Use scenario.py to prepare the owned clone, paused fixture and desktop lease.
"""
import argparse
import hashlib
import json
from pathlib import Path
import time

from acceptance import Acceptance,parse_receipts,number,journal_gate,map_open_gate,MAX_REVIEW_AGE_SECONDS,planner_entry_point
from client import DesktopRunner,positive_seconds,validate_id
from deploy import durable_json
from lifecycle import Lifecycle,LifecycleError,owned_main,parse_not_after,same_process,utc_now,utc_text
from smoke import unsafe_transition

# name, required visual state, key, resulting visual state, receipt action
STEPS=(
 ('open','map','CLICK','manual_list','open'),
 ('selected_empty','manual_list','RIGHT','manual_list','tab_selected'),
 ('begin_empty','manual_list','Y','manual_list','begin'),
 ('known','manual_list','LEFT','manual_list','tab_known'),
 ('add_first','manual_list','X','manual_list','add'),
 ('next_known','manual_list','DOWN','manual_list','visual'),
 ('add_second','manual_list','X','manual_list','add'),
 ('selected','manual_list','RIGHT','manual_list','tab_selected'),
 ('move_first_down','manual_list','PERIOD','manual_list','move'),
 ('details','manual_list','ENTER','manual_details','details'),
 ('back','manual_details','ESC','manual_list','visual'),
 ('planner_close','manual_list','ESC','map','close'),
 ('map_close','map','M','gameplay','visual'),
 ('map_open','gameplay','M','map','map'),
 ('reopen','map','CLICK','manual_list','reopen'),
 ('selected_retained','manual_list','RIGHT','manual_list','visual'),
 ('remove_first','manual_list','X','manual_list','remove'),
 ('remove_last','manual_list','X','manual_list','remove'))


def manual_gate(lines,owner,action,previous=None):
    """Match real receipt ordering, including synchronous UI accept before publish."""
    ui=parse_receipts(lines,'TRAVELER_MANUAL_UI')
    scoped=[r for r in ui if r.get('owner')==owner['owner'] and r.get('generation')==str(owner['generation'])]
    if any(r.get('stage') in ('rejected','timeout','command_rejected') for r in scoped):
        raise LifecycleError('Manual UI rejected or lost the request')
    dispatch=[r for r in scoped if r.get('stage')=='dispatch' and r.get('reason')==action]
    if not dispatch:return None
    tokens={number(r,'request') for r in dispatch}
    if len(tokens)!=1:raise LifecycleError('Manual action dispatched more than once')
    token=next(iter(tokens))
    bridges=[r for r in parse_receipts(lines,'TRAVELER_MANUAL_BRIDGE') if r.get('request')==str(token)]
    if any(r.get('stage') in ('request_rejected','publish_rejected','cancelled') for r in bridges):
        raise LifecycleError('Native manual bridge rejected request')
    publishes=[r for r in bridges if r.get('stage')=='publish_submitted' and r.get('action')==action and
               r.get('generation')==str(owner['generation']) and r.get('schema')=='1']
    if not publishes:return None
    if len(publishes)!=1:raise LifecycleError('Ambiguous native manual publication')
    publish=publishes[0];mutation=action in ('begin','add','remove','move')
    if publish.get('complete')!='true' or publish.get('reason')!='' or publish.get('applied')!=str(mutation).lower():
        raise LifecycleError('Incomplete native manual result')
    dispatch_index=next(i for i,r in enumerate(scoped) if r.get('stage')=='dispatch' and r.get('request')==str(token))
    if any(r.get('stage')=='dispatch' for r in scoped[dispatch_index+1:]):raise LifecycleError('Manual request superseded within action')
    if not any(r.get('stage')=='accepted' and r.get('request')=='0' and r.get('reason')=='native_selection'
               for r in scoped[dispatch_index+1:]):return None
    if action=='describe':
        return {'request':token,'metadataAccepted':True,'renderedVerified':False}
    stores=[r for r in parse_receipts(lines,'TRAVELER_MANUAL_SELECTION') if r.get('request')==str(token)]
    operation={'begin':'begin_empty','move':'move_unverified'}.get(action,action)
    matches=[r for r in stores if r.get('operation')==operation]
    reads=[r for r in stores if r.get('operation')=='read']
    if not matches or not reads:return None
    snapshots=[]
    for row in matches+reads:
        if row.get('schema')!='1' or row.get('active')!='true' or row.get('reason')!='' or row.get('dependencies')!='unknown' or row.get('navigation')!='false':
            raise LifecycleError('Unsafe or failed manual store result')
        snapshot={k:number(row,k,0 if k=='count' else 1) for k in ('epoch','revision','count')}
        if snapshot['count']>64:raise LifecycleError('Manual store exceeds capacity')
        snapshots.append(snapshot)
    current=snapshots[-1]
    if any(r!=current for r in snapshots):raise LifecycleError('Manual store changed during publication')
    if number(publish,'rows',0)!=current['count']:raise LifecycleError('Manual row count does not match store')
    if action=='begin' and current['count']!=0:raise LifecycleError('New list was not empty')
    if previous:
        expected=dict(previous)
        if mutation:expected['revision']+=1
        if action=='begin':expected['epoch']+=1
        if action=='add':expected['count']+=1
        if action=='remove':expected['count']-=1
        if current!=expected:raise LifecycleError('Manual CAS/count retention mismatch')
    return {'request':token,'store':current,'nativeCASObserved':previous is not None,
            'exactPairsVerified':False,'exactOrderVerified':False,'renderedVerified':False,
            'dependencyCoverage':'unknown','navigationAvailable':False}


class ManualAcceptance(Acceptance):
    def __init__(self,life):
        self.life=life;self.path=life.directory/'manual-acceptance-state.json'
        self.state=json.loads(self.path.read_text()) if self.path.exists() else {'schemaVersion':1,'nextIndex':0,'steps':[],'journal':None,'store':None}

    def _tail(self,generation,lines,*,previous_step=None):
        # Reuse the existing bounded EOF drain without allowing its unrelated
        # browser/route state checks to reinterpret this distinct sequence.
        journal=self.state.get('journal');self.state['journal']=None
        # Preserve the existing native map-close guard when checking the
        # completed map_open interval before reserving a fresh entry click.
        try:fresh=super()._tail(generation,lines,previous_step=previous_step or {})
        finally:self.state['journal']=journal
        return fresh

    def _intervening(self,lines):
        owner=self.state.get('journal')
        for row in parse_receipts(lines,'TRAVELER_JOURNAL_UI'):
            if row.get('stage')=='configure_accepted' or (owner and row.get('stage') in ('close','context_invalidated','map_invalidate')):
                raise LifecycleError('Journal changed between reviewed steps')
        if any(r.get('stage') in ('queued','dispatch','timeout','rejected','command_rejected') for r in parse_receipts(lines,'TRAVELER_MANUAL_UI')):
            raise LifecycleError('Manual input changed between reviewed steps')
        if self.state.get('store'):
            for row in parse_receipts(lines,'TRAVELER_MANUAL_SELECTION'):
                if row.get('operation')=='invalidate':raise LifecycleError('Manual store invalidated')
                if any(number(row,k,0)!=v for k,v in self.state['store'].items()):
                    raise LifecycleError('Manual store changed between reviewed steps')

    def _proof(self,proof,index):
        if not isinstance(proof,dict) or proof.get('visualVerified') is not True or proof.get('state')!=STEPS[index][1]:
            raise LifecycleError('Fresh explicit manual visual proof required')
        validate_id(proof.get('id'));observed=parse_not_after(proof.get('observedAtUtc'))
        if observed is None or not 0<=(utc_now()-observed).total_seconds()<=MAX_REVIEW_AGE_SECONDS:raise LifecycleError('Manual proof is stale')
        if not same_process(proof,self.life.session or {}) or type(proof.get('hwnd')) is not int:raise LifecycleError('Manual proof editor changed')
        path=Path(proof.get('evidencePath',''))
        if not path.is_file() or path.stat().st_size==0 or proof.get('evidenceSHA256')!=hashlib.sha256(path.read_bytes()).hexdigest():raise LifecycleError('Manual image/hash invalid')
        if index:
            old=self.state['steps'][-1]
            if old.get('state')!='visual_pending' or old['capture']['file']!=str(path) or old['captureSHA256']!=proof['evidenceSHA256']:raise LifecycleError('Review the exact preceding manual capture')
            captured=parse_not_after(old.get('recapturedAtUtc',old['finishedUtc']))
            if captured is None or not 0<=(utc_now()-captured).total_seconds()<=MAX_REVIEW_AGE_SECONDS:raise LifecycleError('Manual capture stale; recapture required')
            if proof.get('windowRect')!=old.get('captureWindowRect'):raise LifecycleError('Reviewed capture geometry differs')
        name=STEPS[index][0]
        required={'begin_empty':('newEmptyListButtonVerified','previousListAbsentVerified'),
                  'add_first':('addButtonVerified',),'add_second':('addButtonVerified','differentKnownStopVerified'),
                  'move_first_down':('twoSelectedStopsVerified','firstSelectedStopHighlightedVerified','moveDownButtonVerified'),
                  'details':('selectedStopResolvedVerified',),'remove_first':('retainedOrderVerified','removeButtonVerified'),
                  'remove_last':('oneSelectedStopVerified','removeButtonVerified')}.get(name,())
        if any(proof.get(k) is not True for k in required):raise LifecycleError('Required manual action visual facts absent')
        if name=='begin_empty' and (type(proof.get('selectedCountVerified')) is not int or proof['selectedCountVerified']!=0):raise LifecycleError('Explicit empty-list proof required; discard unsupported')
        tabs={'begin_empty':'selected','add_first':'known','add_second':'known','move_first_down':'selected','details':'selected','remove_first':'selected','remove_last':'selected'}
        if name in tabs and proof.get('activeTabVerified')!=tabs[name]:raise LifecycleError('Wrong manual tab for action')
        status=self.life.observe();main=owned_main(status['windows'],self.life.session)
        if not main or main['hwnd']!=proof['hwnd'] or status.get('foreground')!=main['hwnd'] or not main.get('enabled'):raise LifecycleError('Manual target lost foreground')
        if self.state.get('identity') and main['hwnd']!=self.state['identity']['hwnd']:raise LifecycleError('Manual main window changed')
        if proof.get('windowRect')!=main.get('rect'):raise LifecycleError('Window geometry changed since visual proof')
        if STEPS[index][2]=='CLICK':planner_entry_point(proof,main)
        with (self.life.directory/('manual-proof-'+proof['id']+'.json')).open('x') as f:json.dump(proof,f)
        return main

    def _geometry(self,main):
        status=self.life.observe();current=owned_main(status['windows'],self.life.session)
        if not current or current['hwnd']!=main['hwnd'] or current.get('rect')!=main.get('rect'):
            raise LifecycleError('Manual geometry changed; fresh capture required')
        if not current.get('enabled') or status.get('foreground')!=current['hwnd']:raise LifecycleError('Manual desktop lease lost')

    def _gate(self,kind,lines):
        owner=self.state.get('journal')
        if owner:
            journal_rows=parse_receipts(lines,'TRAVELER_JOURNAL_UI')
            if any(r.get('stage')=='configure_accepted' and (r.get('owner')!=owner['owner'] or r.get('generation')!=str(owner['generation']) or r.get('seed')!=owner['seed']) for r in journal_rows):raise LifecycleError('Journal binding changed during manual action')
            scoped=[r for r in journal_rows if r.get('owner')==owner['owner'] and r.get('generation')==str(owner['generation'])]
            if any(r.get('stage') in ('context_invalidated','map_invalidate','catalogue_rejected','details_rejected','timeout','invalidation') for r in scoped):raise LifecycleError('Journal invalidated during manual action')
            if kind!='close' and any(r.get('stage')=='close' for r in scoped):raise LifecycleError('Journal closed during manual action')
            if kind in ('visual','details') or kind.startswith('tab_'):
                self._intervening([line for line in lines if 'TRAVELER_MANUAL_SELECTION|' in line])
        if kind in ('open','reopen'):
            opened=journal_gate('planner_list',lines,None)
            if opened is None:return None
            bound={k:opened[k] for k in ('owner','generation','seed')}
            if kind=='reopen' and bound==self.state.get('previousJournal'):raise LifecycleError('Map reopen did not establish new binding')
            native=manual_gate(lines,bound,'read' if kind=='reopen' else 'describe',self.state['store'])
            return {'journal':bound,**native} if native is not None else None
        if kind=='map':return map_open_gate(lines)
        if kind=='details':return journal_gate('planner_details',lines,owner)
        if kind=='close':return journal_gate('planner_close',lines,owner)
        if kind.startswith('tab_'):
            tab=kind[4:];rows=parse_receipts(lines,'TRAVELER_MANUAL_UI')
            if any(r.get('stage')=='tab' and r.get('reason')==tab and r.get('owner')==owner['owner'] and r.get('generation')==str(owner['generation']) for r in rows):return {'nativeTabChanged':tab,'renderedVerified':False}
            return None
        if kind=='visual':return {'nativeStateUnproven':True}
        return manual_gate(lines,owner,kind,self.state['store'])

    def step(self,name,proof,*,timeout=30):
        index=self.state.get('nextIndex')
        if type(index) is not int or not 0<=index<len(STEPS) or name!=STEPS[index][0]:raise LifecycleError('Manual step out of order or complete')
        if not self.life.exclusive or self.life.not_after is None or utc_now()>=self.life.not_after:raise LifecycleError('Unexpired exclusive desktop lease required')
        if not self.life.session or self.life.session.get('state')!='fixture_loaded':raise LifecycleError('Owned loaded clone required')
        self.life.deadline=time.monotonic()+positive_seconds(timeout)
        if self.state.get('identity') and not same_process(self.state['identity'],self.life.session):raise LifecycleError('Manual editor identity changed')
        attempt=self.life.directory/f'manual-step-{index:02d}-{name}.json'
        if attempt.exists() or any(r.get('index')==index for r in self.state['steps']):raise LifecycleError('Manual step already reserved; never replay')
        main=self._proof(proof,index);prior_step=self.state['steps'][-1] if self.state['steps'] else {};row={'index':index,'name':name,'state':'reserved','identity':self.life.target(main),'inputIds':[]}
        with attempt.open('x') as f:json.dump(row,f)
        self.state['identity']=self.life.target(main);self.state['steps'].append(row);self.persist();lines=[]
        try:
            if self.state.get('logCursor'):
                self._tail(self._restore_cursor(),lines,previous_step=prior_step);self._intervening(lines)
            else:self.life.remote_io(self.life.log.checkpoint)
            generation=getattr(self.life.log,'generation',0);lines=[]
            if not 0<=(utc_now()-parse_not_after(proof['observedAtUtc'])).total_seconds()<=MAX_REVIEW_AGE_SECONDS:raise LifecycleError('Manual visual proof expired before input')
            self._geometry(main)
            if STEPS[index][2]=='CLICK':
                response=self.life.mutate('click',main,**planner_entry_point(proof,main))
            else:
                response=self.life.mutate('key',main,key=STEPS[index][2],holdMs=20 if name=='map_open' else 120)
            row['inputIds'].append(response.get('id'));self.persist()
            if response.get('inputDispatched') is not True:raise LifecycleError('Manual input unconfirmed; no repeat')
            kind=STEPS[index][4]
            while True:
                self.life.remaining();self._geometry(main);self._tail(generation,lines)
                native=self._gate(kind,lines)
                if native is not None:break
                time.sleep(min(.05,self.life.remaining()))
            if kind=='visual':time.sleep(min(.2,self.life.remaining()))
            capture=self.life.capture_window(main);self._tail(generation,lines);self.life.remaining()
            self._geometry(main)
            if self._gate(kind,lines)!=native:raise LifecycleError('Manual native receipt changed during capture')
            row.update(state='visual_pending',native=native,capture=capture,captureWindowRect=list(main['rect']),captureSHA256=hashlib.sha256(Path(capture['file']).read_bytes()).hexdigest(),expectedVisualState=STEPS[index][3],finishedUtc=utc_text(utc_now()),smokeVerified=False)
            if 'journal' in native:self.state['journal']=native['journal']
            if 'store' in native:self.state['store']=native['store']
            if kind=='close':self.state['previousJournal']=self.state['journal'];self.state['journal']=None
            self.state['nextIndex']=index+1;self.state['logCursor']=self._cursor();self.persist();durable_json(attempt,row);return row
        except Exception as error:
            row.update(state='failed_or_unknown',error=str(error),smokeVerified=False);self.persist();durable_json(attempt,row);raise
        finally:(self.life.directory/f'manual-{index:02d}-{name}.log').write_text('\n'.join(lines)+'\n')

    def recapture(self,*,timeout=15):
        self.life.deadline=time.monotonic()+positive_seconds(timeout)
        if not self.state['steps'] or self.state['steps'][-1].get('state')!='visual_pending':raise LifecycleError('Manual recapture requires completed step')
        row=self.state['steps'][-1]
        if not self.life.session or not same_process(row['identity'],self.life.session):raise LifecycleError('Manual recapture editor changed')
        generation=self._restore_cursor();lines=[];self._tail(generation,lines,previous_step=row);self._intervening(lines)
        status=self.life.observe();main=owned_main(status['windows'],self.life.session)
        if not main or main['hwnd']!=row['identity']['hwnd']:raise LifecycleError('Manual recapture window changed')
        capture=self.life.capture_window(main);self._tail(generation,lines,previous_step=row);self._intervening(lines);self.life.remaining()
        self._geometry(main)
        row.setdefault('captureHistory',[]).append({'capture':row['capture'],'captureSHA256':row['captureSHA256']})
        row.update(capture=capture,captureWindowRect=list(main['rect']),captureSHA256=hashlib.sha256(Path(capture['file']).read_bytes()).hexdigest(),recapturedAtUtc=utc_text(utc_now()),smokeVerified=False)
        self.state['logCursor']=self._cursor();self.persist();return row


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=[r[0] for r in STEPS]+['capture']);p.add_argument('--proof',type=Path);p.add_argument('--evidence-dir',required=True,type=Path);p.add_argument('--exclusive-desktop',required=True,action='store_true');p.add_argument('--not-after',required=True,type=parse_not_after);p.add_argument('--timeout',type=lambda s:positive_seconds(float(s)),default=30);p.add_argument('--host',default='windows-pc');p.add_argument('--username',default='user');a=p.parse_args(argv)
    if a.step!='capture' and (a.proof is None or utc_now()>=a.not_after):p.error('Mutating step requires proof and unexpired cutoff')
    with DesktopRunner(a.host,username=a.username) as runner:
        controller=ManualAcceptance(Lifecycle(runner,a.evidence_dir,exclusive_desktop=a.exclusive_desktop,not_after=a.not_after))
        result=controller.recapture(timeout=a.timeout) if a.step=='capture' else controller.step(a.step,json.loads(a.proof.read_text()),timeout=a.timeout)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
