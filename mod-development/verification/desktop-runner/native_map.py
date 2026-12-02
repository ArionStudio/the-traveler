"""Explicit native map helper commands; import does not contact Windows.

One reviewed empty-console proof per call. Native phase/configuration never
certifies pixels, keyboard input or a complete smoke pass.
"""
import hashlib
import json
import time
from pathlib import Path
import uuid

from client import positive_seconds
from console_state import cursor,drain,restore,write_state
from lifecycle import owned_main,parse_not_after,ready_evidence,same_process,utc_now,utc_text
from smoke import ConsoleReceiptDriver,SmokeError,receipt,unsafe_transition

SOURCE_TOKEN='native-map-lifecycle-v1'
SESSION_SOURCE_TOKEN='test-session-paused-v2'


def map_receipt(line):
    if 'TRAVELER_TEST_MAP|' not in line:return None
    result={}
    for part in line.split('TRAVELER_TEST_MAP|',1)[1].strip().split('|'):
        if '=' not in part:raise SmokeError('Malformed native map receipt')
        key,value=part.split('=',1)
        if not key or key in result:raise SmokeError('Ambiguous native map receipt')
        result[key]=value
    return result


class NativeMapDriver(ConsoleReceiptDriver):
    def __init__(self,lifecycle):
        super().__init__(lifecycle,source_token=SOURCE_TOKEN)
        self.path=lifecycle.directory/'native-map-state.json'
        self.state=json.loads(self.path.read_text()) if self.path.exists() else None

    def _health(self):
        path=self.life.directory/'console-session-state.json'
        if not path.exists():raise SmokeError('Correlated healthy test-session proof required')
        health=json.loads(path.read_text());fields=health.get('receipt',{})
        observed=parse_not_after(health.get('observedAtUtc'))
        if (health.get('schemaVersion')!=1 or health.get('healthy') is not True or
            not same_process(health.get('identity',{}),self.life.session or {}) or
            fields.get('source_token')!=SESSION_SOURCE_TOKEN or
            not ready_evidence(['TRAVELER_TEST|'+'|'.join(k+'='+v for k,v in fields.items())]) or
            observed is None or not 0<=(utc_now()-observed).total_seconds()<=120):
            raise SmokeError('Owned healthy session proof missing, stale or invalidated; explicit status required')
        token=fields.get('request_token','')
        if not token.isdigit() or not 1<=int(token)<=2147483647:raise SmokeError('Session receipt token invalid')
        return health

    def _target(self,main):
        status=self.life.observe();current=owned_main(status['windows'],self.life.session)
        if (not current or current['hwnd']!=main['hwnd'] or current.get('rect')!=main.get('rect') or
            not current.get('enabled') or status.get('foreground')!=main['hwnd']):
            raise SmokeError('Native map target geometry or foreground changed; no replay')

    def _read(self,generation,lines,*,request_token=None,prior_request=None):
        fresh=drain(self.life,generation);lines.extend(fresh)
        if fresh:
            with (self.life.directory/'native-map-receipts.log').open('a') as file:file.write('\n'.join(fresh)+'\n')
        if any(unsafe_transition(line) for line in fresh):raise SmokeError('Death or loading invalidated native map context')
        for line in fresh:
            if receipt(line) is not None:raise SmokeError('Session command changed the native map health interval')
            fields=map_receipt(line)
            if fields:
                expected=request_token if request_token is not None else prior_request
                if fields.get('source_token')!=SOURCE_TOKEN or fields.get('request_token')!=str(expected):
                    raise SmokeError('Foreign native map transition requires reconciliation')
            if request_token is None and self.state and not self.state.get('closeAttempted') and self.state.get('phase') not in ('closed','closing','unknown'):
                if 'OnClosingMenu' in line or ('OnCloseMenu' in line and 'MapMenu' in line):
                    raise SmokeError('Owned map closed outside the native helper')
        return fresh

    def _matched(self,lines,operation,request_token,map_token):
        matches=[]
        for line in lines:
            fields=map_receipt(line)
            if not fields:continue
            if fields.get('request_token')!=str(request_token):raise SmokeError('Foreign native map receipt')
            if (fields.get('schema')!='1' or fields.get('source_token')!=SOURCE_TOKEN or
                fields.get('map_token')!=str(map_token) or fields.get('operation')!=operation):
                raise SmokeError('Native map receipt correlation mismatch')
            if any(fields.get(key)!='false' for key in ('ready','render_verified','keyboard_verified')):
                raise SmokeError('Native map receipt overclaims visual readiness')
            phase=fields.get('phase')
            if fields.get('reason')!='' or phase in ('rejected','unknown'):
                raise SmokeError('Native map rejected: '+fields.get('reason','missing reason'))
            if phase=='requesting' and operation in ('open','close'):continue
            allowed={'open':('requested',),'status':('pending','allocated','configured','closing','closed'),'close':('closing',)}[operation]
            if phase not in allowed:raise SmokeError('Unexpected native map phase')
            if fields.get('configured')!=str(phase=='configured').lower():raise SmokeError('Native map configuration fields disagree')
            if fields.get('request_accepted')!=str(phase!='closed').lower():raise SmokeError('Native map acceptance fields disagree')
            matches.append(fields)
        if len(matches)>1:raise SmokeError('Ambiguous native map terminal receipt')
        return matches[0] if matches else None

    def execute_map(self,operation,proof,*,request_token,map_token=None,timeout=20):
        if operation not in ('open','status','close'):raise ValueError('Only native map open/status/close supported')
        if type(request_token) is not int or not 1<=request_token<=2147483647:raise ValueError('Positive 31-bit request token required')
        if operation=='open':
            if map_token is not None:raise ValueError('Open allocates its own map token')
            map_token=request_token
        elif type(map_token) is not int or not 1<=map_token<=2147483647:
            raise ValueError('Positive owned map token required')
        self.last_receipt=None
        self.life.deadline=time.monotonic()+positive_seconds(timeout)
        if (not self.life.exclusive or not self.life.not_after or utc_now()>=self.life.not_after or
            not self.life.session or self.life.session.get('state')!='fixture_loaded'):
            raise SmokeError('Native map command requires loaded owned fixture and unexpired exclusive lease')
        health=self._health();identity=health['identity']
        # Reload before every command; never operate from a cached older CAS.
        self.state=json.loads(self.path.read_text()) if self.path.exists() else None
        if self.state:
            if (not same_process(self.state.get('identity',{}),self.life.session) or
                self.state.get('identity',{}).get('hwnd')!=identity.get('hwnd') or self.state.get('sourceToken')!=SOURCE_TOKEN):
                raise SmokeError('Native map process/owner changed')
            if request_token<=self.state['lastRequest']:raise SmokeError('Native map request already used or older; no replay')
        if operation=='open':
            if self.state and self.state.get('phase')!='closed':raise SmokeError('Native map transition already pending')
        elif not self.state or self.state.get('mapToken')!=map_token or self.state.get('phase')=='closed':
            raise SmokeError('Foreign or closed map token')
        if operation=='close' and (self.state.get('phase')!='configured' or self.state.get('closeAttempted')):
            raise SmokeError('Close requires configured owned map and no previous close attempt')
        cursor_value=health['logCursor']
        if self.state and self.state.get('healthRequest')==health['receipt']['request_token']:
            cursor_value=self.state['logCursor']
        generation=restore(self.life.log,cursor_value);before=[]
        self._read(generation,before,prior_request=self.state.get('lastRequest') if self.state else None)
        reservation=self.life.directory/f'native-map-request-{request_token}.json'
        if reservation.exists():raise SmokeError('Native map request already reserved; no replay')
        main=self._proof(proof)
        if main['hwnd']!=identity.get('hwnd'):
            raise SmokeError('Healthy session belongs to a different main window; explicit status required')
        if proof.get('windowRect')!=main.get('rect') or proof.get('evidenceSHA256')!=hashlib.sha256(Path(proof['evidencePath']).read_bytes()).hexdigest():
            raise SmokeError('Native map console proof geometry/hash differs')
        self._target(main)
        self.state={**(self.state or {}),'schemaVersion':1,'sourceToken':SOURCE_TOKEN,'identity':self.life.target(main),
            'lastRequest':request_token,'mapToken':map_token,'phase':'unknown',
            'healthRequest':health['receipt']['request_token'],'logCursor':cursor(self.life.log),
            'closeAttempted':operation=='close' or bool(self.state and self.state.get('closeAttempted') and operation!='open')}
        command=f'traveler_test_map_{operation}('+ (str(request_token) if operation=='open' else f'{map_token},{request_token}') + ')'
        with reservation.open('x') as file:json.dump({'operation':operation,'command':command,'identity':self.state['identity'],
            'sourceToken':SOURCE_TOKEN,'mapToken':map_token,'requestToken':request_token,'proofId':proof['id'],'inputIds':[]},file,indent=2)
        write_state(self.path,self.state);lines=[]
        try:
            typed=self.life.mutate('typekeys',main,text=command)
            self._input_id(reservation,typed)
            if typed.get('inputDispatched') is not True:raise SmokeError('Native map characters unconfirmed; Enter withheld')
            self._target(main)
            entered=self.life.mutate('key',main,key='ENTER');self._input_id(reservation,entered)
            if entered.get('inputDispatched') is not True:raise SmokeError('Native map Enter unconfirmed; no replay')
            while True:
                self.life.remaining();self._target(main);self._read(generation,lines,request_token=request_token)
                fields=self._matched(lines,operation,request_token,map_token)
                if fields:
                    self._target(main);self._read(generation,lines,request_token=request_token)
                    fields=self._matched(lines,operation,request_token,map_token)
                    capture=self.life.capture_window(main)
                    self._target(main);self._read(generation,lines,request_token=request_token)
                    if fields!=self._matched(lines,operation,request_token,map_token):raise SmokeError('Native map result changed during capture')
                    self.state.update(phase=fields['phase'],logCursor=cursor(self.life.log))
                    write_state(self.path,self.state);self.last_receipt=fields
                    result={'state':'visual_pending','receipt':fields,'capture':capture,'mapToken':map_token,
                        'identity':self.life.target(main),'windowRect':list(main['rect']),
                        'captureSHA256':hashlib.sha256(Path(capture['file']).read_bytes()).hexdigest(),
                        'nativeConfigured':fields['configured']=='true','readyVerified':False,
                        'mapRenderedVerified':False,'keyboardVerified':False,'smokeVerified':False}
                    result['consoleProofTemplate']={'id':uuid.uuid4().hex,**self.life.target(main),
                        'windowRect':list(main['rect']),'observedAtUtc':utc_text(utc_now()),
                        'evidencePath':capture['file'],'evidenceSHA256':result['captureSHA256'],
                        'consoleOpenVerified':False,'consoleInputEmptyVerified':False}
                    self.life.record('native-map-result',result);return result
                time.sleep(min(.05,self.life.remaining()))
        except Exception as error:
            self.life.record('native-map-failure',{'operation':operation,'requestToken':request_token,'mapToken':map_token,'error':str(error),'smokeVerified':False})
            raise

    @staticmethod
    def _input_id(path,response):
        value=json.loads(path.read_text());value['inputIds'].append(response.get('id'));write_state(path,value)

    def open(self,proof,*,request_token,timeout=20):
        return self.execute_map('open',proof,request_token=request_token,timeout=timeout)

    def status(self,proof,*,map_token,request_token,timeout=20):
        return self.execute_map('status',proof,map_token=map_token,request_token=request_token,timeout=timeout)

    def close(self,proof,*,map_token,request_token,timeout=20):
        return self.execute_map('close',proof,map_token=map_token,request_token=request_token,timeout=timeout)
