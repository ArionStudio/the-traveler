"""One-time read-only repair of the historical generation-only Arm cursor bug.

Offsets come from exact accepted receipt bytes in a retained full native file,
validated against a fresh complete native snapshot. No EOF checkpoint, input,
receipt timestamp renewal, Save, load, or native session mutation is performed.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import time

import isolated_persistence as p
from console_state import cursor,drain,restore,write_state
from lifecycle import owned_main,same_process,ready_evidence
from client import positive_seconds
from smoke import SmokeError,receipt,unsafe_transition


def receipt_cursors(raw,health,state):
    """Pure byte-offset derivation; reject missing/duplicate/unsafe transitions."""
    begins=[];arms=[];rows=[];offset=0
    for line in raw.splitlines(keepends=True):
        start=offset;offset+=len(line)
        text=line.decode('utf-8',errors='strict').rstrip('\r\n')
        session=receipt(text);native=p.parse_receipt(text)
        if session==health['receipt']:begins.append(offset)
        if native==state['receipt']:arms.append(offset)
        rows.append((start,offset,text,session,native))
    if len(begins)!=1 or len(arms)!=1 or begins[0]>=arms[0]:
        raise SmokeError('Unique ordered accepted Begin and Arm receipt bytes required')
    for start,end,text,session,native in rows:
        if start<begins[0]:continue
        if unsafe_transition(text) or "NoSave unlock 'TheTravelerVerificationSession'" in text:
            raise SmokeError('Unsafe native interval prevents cursor repair')
        if session is not None or (native is not None and (end!=arms[0] or native!=state['receipt'])):
            raise SmokeError('Foreign native interval prevents cursor repair')
    if not raw[begins[0]-1:begins[0]]==b'\n' or not raw[arms[0]-1:arms[0]]==b'\n':
        raise SmokeError('Complete newline-terminated receipt bytes required')
    def at(offset):
        length=min(128,offset)
        return dict(generation=0,offset=offset,head=hashlib.sha256(raw[:length]).hexdigest(),head_length=length,partial='')
    return at(begins[0]),at(arms[0])


def repair_missing_cursors(broker,snapshot_path,*,timeout=60):
    life=broker.life;life.deadline=time.monotonic()+positive_seconds(timeout)
    if (not life.exclusive or not life.session or life.session.get('state')!='fixture_loaded' or
        not life.not_after or p.utc_now()>=life.not_after):
        raise SmokeError('Owned loaded fixture and current lease required')
    state_path=broker.path;health_path=life.directory/'console-session-state.json'
    state_bytes=state_path.read_bytes();health_bytes=health_path.read_bytes()
    state=json.loads(state_bytes);health=json.loads(health_bytes);broker.state=state
    if (state.get('schemaVersion')!=1 or state.get('sourceToken')!=p.SOURCE_TOKEN or
        state.get('manifestSHA256')!=p.profile.fingerprint(broker.manifest) or state.get('operationId')!=broker.manifest['operationId'] or
        state.get('phase')!='armed' or state.get('logCursor')!={'generation':0} or health.get('logCursor')!={'generation':0} or
        state.get('identity')!=health.get('identity') or not same_process(state.get('identity',{}),life.session) or
        health.get('healthy') is not True or health.get('schemaVersion')!=1 or
        health.get('receipt',{}).get('operation')!='begin' or health['receipt'].get('request_token')!=str(state.get('sessionToken')) or
        health['receipt'].get('source_token')!='test-session-paused-v2' or
        not ready_evidence(['TRAVELER_TEST|'+'|'.join(k+'='+v for k,v in health['receipt'].items())]) or
        state.get('receipt',{}).get('stage')!='armed' or state['receipt'].get('phase')!='1' or
        state['receipt'].get('source_token')!=p.SOURCE_TOKEN or state['receipt'].get('schema')!='1' or
        state['receipt'].get('lock_owned')!='true' or state['receipt'].get('pause_owned')!='true' or
        state['receipt'].get('session')!=str(state['sessionToken']) or state['receipt'].get('request')!=str(state.get('token')) or
        state['receipt'].get('operation')!=state['operationId'] or state['receipt'].get('external_proof')!=state.get('authorizationSHA256')):
        raise SmokeError('Exact generation-only accepted Arm and Begin evidence required')
    token=state['token'];reservation=life.directory/f'isolated-persistence-{token}-arm.json'
    reservation_bytes=reservation.read_bytes();reserved=json.loads(reservation_bytes)
    expected=f'traveler_isolated_persistence_arm({state["sessionToken"]},{token},"{state["operationId"]}","{state["authorizationSHA256"]}",-1)'
    if (reserved.get('stage')!='arm' or reserved.get('token')!=token or reserved.get('command')!=expected or
        reserved.get('identity')!=state['identity'] or reserved.get('authorizationSHA256')!=state['authorizationSHA256'] or
        len(reserved.get('inputIds',[]))!=2 or len(set(reserved['inputIds']))!=2):
        raise SmokeError('Exact submitted one-shot Arm reservation required')
    def check_events():
        events=[]
        for path in life.directory.glob('*.json'):
            event=re.fullmatch(r'(\d+)-(\d+)-(typekeys|key|unknown-request)\.json',path.name)
            if event:events.append((int(event[1]),event[3],json.loads(path.read_text())))
        ends=[stamp for stamp,kind,value in events if kind=='key' and value.get('id')==reserved['inputIds'][1] and value.get('inputDispatched') is True]
        starts=[stamp for stamp,kind,value in events if kind=='typekeys' and value.get('id')==reserved['inputIds'][0] and value.get('inputDispatched') is True]
        if len(ends)!=1 or len(starts)!=1 or starts[0]>=ends[0] or any(stamp>ends[0] for stamp,_,_ in events):
            raise SmokeError('Later or uncertain input prevents cursor repair')
        if set(life.directory.glob(f'isolated-persistence-{token}-*.json'))!={reservation}:
            raise SmokeError('Later persistence reservation prevents cursor repair')
    check_events()
    source=Path(snapshot_path)
    if source.is_symlink() or not source.is_file() or not 1<=source.stat().st_size<=p.MAX_LOG:
        raise SmokeError('Bounded retained raw native snapshot required')
    raw=source.read_bytes();begin_cursor,arm_cursor=receipt_cursors(raw,health,state)
    before=broker._inspect()
    if p.signature(before['owned']['files'])!=state['ownedBefore']:raise SmokeError('Owned save inventory changed')
    # _inspect validates snapshot provenance and byte hashes, including UTF8 BOM.
    observed=before['nativeLog'].encode('utf-8')
    if before['nativeLogSnapshot']['capturedBytes']==len(observed)+3:observed=b'\xef\xbb\xbf'+observed
    if not observed.startswith(raw):raise SmokeError('Retained native bytes are not a prefix of the fresh exact log')
    if (getattr(life.log,'path',None)!=broker.manifest['runtimeRoot']+'/bin/editor.log' or
        getattr(life.log,'runner',None) is not life.runner):
        raise SmokeError('Exact native log reader path and transport required')
    # Full protocol restore rejects the historical unknown/test-adapter branch.
    restore(life.log,arm_cursor)
    if cursor(life.log)!=arm_cursor:raise SmokeError('Full real native cursor protocol required')
    main=owned_main(life.observe()['windows'],life.session)
    if not main or life.target(main)!=state['identity']:raise SmokeError('Original protected main window changed')
    broker._target(main)
    if any(unsafe_transition(line) or receipt(line) is not None or p.parse_receipt(line) is not None or
           "NoSave unlock 'TheTravelerVerificationSession'" in line for line in drain(life,0)):
        raise SmokeError('Late native transition prevents cursor repair')
    if (state_path.read_bytes()!=state_bytes or health_path.read_bytes()!=health_bytes or
        reservation.read_bytes()!=reservation_bytes or source.read_bytes()!=raw):
        raise SmokeError('Cursor repair evidence changed during inspection')
    check_events()
    archive=life.directory/f'persistence-cursor-repair-{token}'
    archive.mkdir() # Exclusive; a partial repair must be reconciled, never replayed.
    for name,data in (('state-before.json',state_bytes),('health-before.json',health_bytes),('arm-reservation.json',reservation_bytes)):
        with (archive/name).open('xb') as file:file.write(data);file.flush();os.fsync(file.fileno())
    report={'schemaVersion':1,'token':token,'nativeSnapshotPath':str(source),'nativeSnapshotSHA256':hashlib.sha256(raw).hexdigest(),
            'stateBeforeSHA256':hashlib.sha256(state_bytes).hexdigest(),'healthBeforeSHA256':hashlib.sha256(health_bytes).hexdigest(),
            'beginCursor':begin_cursor,'armCursor':arm_cursor,'inputDispatched':False,'saveSubmitted':False,'healthTimestampRenewed':False}
    write_state(archive/'report.json',report)
    health['logCursor']=begin_cursor;state['logCursor']=arm_cursor
    # Preserve the original health timestamp; next Save still requires renewal.
    state['originalProtection']=health;state['cursorRepair']=str(archive/'report.json')
    write_state(health_path,health);write_state(state_path,state);broker.state=state
    life.record('isolated-persistence-cursors-repaired',report)
    return report
