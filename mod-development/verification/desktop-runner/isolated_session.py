#!/usr/bin/env python3
"""Operate one already-attached copied editor; never launch, load, save or unlock.

All lifecycle reconstruction is delegated to isolated_lifecycle.load_attached.
Captures are unverified until a caller reviews their exact pixels. Unknown input
reservations cannot replay, including after restarting this CLI.
"""
import argparse
import hashlib
import json
from pathlib import Path
import time

import isolated_bootstrap as bootstrap
import isolated_lifecycle as bridge
import isolated_profile as profile
from acceptance import Acceptance,STEPS as ACCEPTANCE_STEPS
from client import DesktopRunner,positive_seconds,validate_id
from deploy import durable_json
from lifecycle import LifecycleError,owned_main,parse_not_after,same_process,utc_now,utc_text
from manual_acceptance import ManualAcceptance,STEPS as MANUAL_STEPS
from smoke import ConsoleReceiptDriver

SOURCE_TOKEN='test-session-paused-v2'
KEYS=('CONSOLE','M','ESC','ENTER','UP','DOWN','LEFT','RIGHT','X','Y','COMMA','PERIOD','N','F','C')
COMMANDS=('capture','activate-viewport','key','click','begin','status','prepare-close','close','acceptance','manual')
INPUT_REVIEW_SECONDS=30


def capture(life,*,timeout=15):
    life.deadline=time.monotonic()+positive_seconds(timeout)
    main=owned_main(life.observe()['windows'],life.session)
    if not main:raise LifecycleError('Owned isolated main window absent')
    image=life.capture_window(main)
    current=owned_main(life.observe()['windows'],life.session)
    if not current or current['hwnd']!=main['hwnd'] or current.get('rect')!=main.get('rect'):
        raise LifecycleError('Capture target geometry changed; no visual proof')
    life.remaining()
    path=Path(image['file']);identifier=validate_id(path.stem)
    result={'schemaVersion':1,'identity':life.target(main),'windowRect':list(main['rect']),
            'capture':image,'captureSHA256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'capturedAtUtc':utc_text(utc_now()),'visualVerified':False,'smokeVerified':False}
    durable_json(life.directory/('isolated-capture-'+identifier+'.json'),result)
    return result


def reviewed_input(life,proof,*,key=None):
    if not isinstance(proof,dict) or proof.get('visualVerified') is not True:
        raise LifecycleError('Fresh explicit input visual review required')
    identifier=validate_id(proof.get('id'))
    observed=parse_not_after(proof.get('observedAtUtc'))
    if observed is None or not 0<=(utc_now()-observed).total_seconds()<=INPUT_REVIEW_SECONDS:
        raise LifecycleError('Input review expired')
    if not same_process(proof,life.session or {}) or type(proof.get('hwnd')) is not int:
        raise LifecycleError('Input review identifies another process/window')
    path=Path(proof.get('evidencePath',''))
    if path.parent.resolve()!=life.directory.resolve() or not path.is_file() or path.is_symlink():
        raise LifecycleError('Exact owned isolated capture required')
    captured,_=bootstrap.bounded_json(life.directory/('isolated-capture-'+validate_id(path.stem)+'.json'))
    captured_at=parse_not_after(captured.get('capturedAtUtc'))
    if (captured_at is None or not 0<=(utc_now()-captured_at).total_seconds()<=INPUT_REVIEW_SECONDS or
        captured.get('schemaVersion')!=1 or captured.get('capture',{}).get('file')!=str(path) or
        captured.get('captureSHA256')!=proof.get('evidenceSHA256') or
        hashlib.sha256(path.read_bytes()).hexdigest()!=proof.get('evidenceSHA256') or
        captured.get('identity')!={k:proof.get(k) for k in ('pid','startedUtc','hwnd')} or
        captured.get('windowRect')!=proof.get('windowRect')):
        raise LifecycleError('Input capture provenance/hash/geometry changed')
    status=life.observe();main=owned_main(status['windows'],life.session)
    if (not main or main['hwnd']!=proof['hwnd'] or not main.get('enabled') or
        status.get('foreground')!=main['hwnd'] or main.get('rect')!=proof.get('windowRect')):
        raise LifecycleError('Input target lost geometry/foreground; no refocus')
    if key is not None:
        if key not in KEYS or proof.get('keyActionVerified') is not True or proof.get('key')!=key:
            raise LifecycleError('Exact allowlisted reviewed key action required')
        data={'key':key,'holdMs':20 if key=='M' else 120}
    else:
        point=proof.get('clickPoint');rect=main['rect']
        if proof.get('clickTargetVerified') is not True or not isinstance(point,dict) or set(point)!={'x','y'}:
            raise LifecycleError('Explicit reviewed click point required')
        x,y=point['x'],point['y']
        if (type(x) is not int or type(y) is not int or not 0<=x<=32767 or not 0<=y<=32767 or
            x>=rect[2]-rect[0] or y>=rect[3]-rect[1]):
            raise LifecycleError('Click point outside reviewed window')
        data={'x':x,'y':y}
    return identifier,main,data


def input_once(life,proof,*,key=None,timeout=15):
    if (not life.session or life.session.get('state')!='fixture_loaded' or
        not life.session.get('isolatedOperationId') or life.session.get('isolatedRequireProtectionHeld') is not True):
        raise LifecycleError('Exact loaded isolated session required')
    life.deadline=time.monotonic()+positive_seconds(timeout)
    identifier,main,data=reviewed_input(life,proof,key=key)
    path=life.directory/('isolated-input-'+identifier+'.json')
    if path.exists():raise LifecycleError('Input already reserved; reconcile without replay')
    row={'schemaVersion':1,'state':'reserved','identity':life.target(main),
         'action':'key' if key is not None else 'click','data':data,'proof':proof}
    bootstrap.atomic_new(path,row)
    try:
        # Refresh the caller review/geometry after durable reservation; the
        # existing mutation path independently checks foreground and cutoff.
        _,current,checked=reviewed_input(life,proof,key=key)
        if checked!=data or life.target(current)!=row['identity']:
            raise LifecycleError('Reviewed input changed after reservation')
        result=life.mutate(row['action'],current,**data)
        row['workerResult']=result;durable_json(path,row)
        if result.get('inputDispatched') is not True:raise LifecycleError('Input unknown; no replay')
        row.update(state='visual_pending',result=capture(life,timeout=life.remaining()),smokeVerified=False)
        durable_json(path,row);return row
    except Exception as error:
        row.update(state='failed_or_unknown',error=str(error),smokeVerified=False)
        durable_json(path,row);raise


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=COMMANDS)
    for name in ('manifest','owner','bootstrap-proof','fixture-spec','fixture-receipt','evidence-dir'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--proof',type=Path)
    p.add_argument('--key',choices=KEYS)
    p.add_argument('--step')
    p.add_argument('--request-token',type=int)
    p.add_argument('--open-map',action='store_true')
    p.add_argument('--exclusive-desktop',action='store_true',required=True)
    p.add_argument('--not-after',type=parse_not_after,required=True)
    p.add_argument('--timeout',type=lambda value:positive_seconds(float(value)),default=30)
    p.add_argument('--host',default='windows-pc');p.add_argument('--username',default='user')
    return p


def main(argv=None):
    p=parser();args=p.parse_args(argv)
    health=args.command in ('begin','status','prepare-close','close')
    needs_proof=health or args.command in ('key','click') or (args.command in ('acceptance','manual') and args.step!='capture')
    if needs_proof and args.proof is None:p.error('This action requires an exact reviewed --proof')
    if health and (args.request_token is None or not 1<=args.request_token<=2147483647):
        p.error('Health/close requires a fresh positive31bit --request-token')
    if not health and args.request_token is not None:p.error('--request-token is health/close only')
    if (args.command=='key')!=(args.key is not None):p.error('--key is required only for key')
    if args.open_map and args.command!='activate-viewport':p.error('--open-map is viewport only')
    expected_steps={'acceptance':ACCEPTANCE_STEPS,'manual':MANUAL_STEPS}
    if args.command in expected_steps:
        if args.step not in [r[0] for r in expected_steps[args.command]]+['capture']:p.error('Exact controller --step required')
    elif args.step is not None:p.error('--step is acceptance/manual only')
    loaded={name:bootstrap.bounded_json(getattr(args,name))[0] for name in
            ('manifest','owner','bootstrap_proof','fixture_spec','fixture_receipt')}
    loaded['manifest']=profile.validated_manifest(loaded['manifest'])
    proof=bootstrap.bounded_json(args.proof)[0] if args.proof else None
    cutoff=min(profile.utc(args.not_after),profile.utc(loaded['manifest']['notAfterUtc']))
    if utc_now()>=cutoff:p.error('Explicit isolated-session cutoff expired')
    with DesktopRunner(args.host,username=args.username) as runner:
        life=bridge.load_attached(runner,args.evidence_dir,loaded['manifest'],loaded['owner'],
            loaded['bootstrap_proof'],loaded['fixture_spec'],loaded['fixture_receipt'],exclusive=True,not_after=cutoff)
        driver=ConsoleReceiptDriver(life,source_token=SOURCE_TOKEN)
        if args.command=='capture':result=capture(life,timeout=args.timeout)
        elif args.command=='activate-viewport':result=driver.activate_viewport(open_map=args.open_map,timeout=args.timeout)
        elif args.command in ('key','click'):result=input_once(life,proof,key=args.key,timeout=args.timeout)
        elif args.command=='close':result=driver.stop_and_close(proof=proof,request_token=args.request_token,timeout=args.timeout)
        elif health:result=driver.execute(args.command.replace('-','_'),proof,request_token=args.request_token,timeout=args.timeout)
        else:
            controller=Acceptance(life) if args.command=='acceptance' else ManualAcceptance(life)
            result=controller.recapture(timeout=args.timeout) if args.step=='capture' else controller.step(args.step,proof,timeout=args.timeout)
    print(json.dumps(result,ensure_ascii=False));return result


if __name__=='__main__':main()
