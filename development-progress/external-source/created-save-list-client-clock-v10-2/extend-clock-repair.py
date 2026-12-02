from pathlib import Path
p=Path(__file__).parent/'isolated_relaunch.py';s=p.read_text()
s=s.replace('    attempt_id: str\n','    attempt_id: str\n    action: str\n',1).replace("action='inspectIsolatedRelaunch',","action=self.action,",1)
s=s.replace('request_started, received_monotonic):','request_started, received_monotonic, action="inspectIsolatedRelaunch", maximum_seconds=120):',1)
s=s.replace("    validate_id(attempt_id)\n    if not isinstance(inventory,dict)", "    validate_id(attempt_id)\n    if action not in ('inspectIsolatedRelaunch','inspectIsolatedRelaunchCurrent','coldProfile') or maximum_seconds not in (30,120):raise ValueError('Exact bounded live observation kind required')\n    if not isinstance(inventory,dict)",1)
s=s.replace("    for value in (request_started, received_monotonic):", "    if len(raw_bytes(inventory)) > MAX_SPEC_BYTES:raise ValueError('Bounded profile response required')\n    for value in (request_started, received_monotonic):",1)
s=s.replace('received_monotonic-request_started <= 120','received_monotonic-request_started <= maximum_seconds',1)
s=s.replace('return ClientProfileObservation(attempt_id,digest(inventory)', 'return ClientProfileObservation(attempt_id,action,digest(inventory)',1)
s=s.replace('observation, attempt_id, now):','observation, attempt_id, now, action="inspectIsolatedRelaunch", maximum_seconds=120):',1)
s=s.replace('if not 0 <= age <= 120:raise ValueError', 'if not 0 <= age <= maximum_seconds:raise ValueError',1).replace('        return\n    if type(observation)', '        return True\n    if type(observation)',1)
s=s.replace('if observation.attempt_id != attempt_id or observation.response_sha256', 'if observation.action != action or observation.attempt_id != attempt_id or observation.response_sha256',1)
s=s.replace('received_monotonic=observation.received_monotonic)', 'received_monotonic=observation.received_monotonic, action=action, maximum_seconds=maximum_seconds)',1)
s=s.replace('not 0 <= age <= 120 or not 0 <= elapsed <= 120 or not 0 <= total <= 120', 'not 0 <= age <= maximum_seconds or not 0 <= elapsed <= maximum_seconds or not 0 <= total <= maximum_seconds',1)
s=s.replace("    p.utc(inventory.get('observedAtUtc'))\n", "    p.utc(inventory.get('observedAtUtc'))\n    return True\n",1)
at=s.index('\ndef file_rows(')
s=s[:at]+'''
def validate_historical_profile_time(inventory,proof,*,attempt_id,now):
    """Check prior freshness at its locally bound proof time; no live authority."""
    receipt=proof.get('profileClientObservation')
    if receipt is None:
        return validate_profile_freshness(inventory,observation=None,attempt_id=attempt_id,now=now)
    keys={'schemaVersion','clock','action','attemptId','responseSHA256','receivedAtUtc',
          'requestStartedMonotonic','receivedMonotonic','elapsedSeconds'}
    if type(receipt) is not dict or set(receipt)!=keys or receipt['schemaVersion']!=1 or receipt['clock']!='client' or receipt['action']!='inspectIsolatedRelaunchCurrent':
        raise ValueError('Bound historical client profile receipt required')
    typed=observe_profile_inventory(inventory,attempt_id=attempt_id,received_at=receipt['receivedAtUtc'],
        request_started=receipt['requestStartedMonotonic'],received_monotonic=receipt['receivedMonotonic'],
        action='inspectIsolatedRelaunchCurrent')
    if typed.receipt()!=receipt:raise ValueError('Historical profile response/attempt/duration changed')
    received=p.utc(receipt['receivedAtUtc']);proved=p.utc(proof['observedAtUtc'])
    age=(now-received).total_seconds();at_proof=(proved-received).total_seconds()
    if not 0<=at_proof<=120 or not 0<=age<=120 or receipt['elapsedSeconds']+age>120:
        raise ValueError('Historical client profile was stale/future at bound time')
    p.utc(inventory.get('observedAtUtc'))
    return True

''' +s[at:]
s=s.replace('observed_at,welcome_only):','observed_at,welcome_only,client_observation=None):',1)
old="not 0<=(now-p.utc(profile_observation.get('observedAtUtc'))).total_seconds()<=120"
# First occurrence belongs to live proof creation; second to initial attach.
pos=s.index(old);s=s[:pos]+s[pos:].replace(old,"not validate_profile_freshness(profile_observation,observation=client_observation,attempt_id=spec['attemptId'],now=now,action='inspectIsolatedRelaunchCurrent')",1)
s=s.replace('    return dict(schemaVersion=2,manifestSHA256=p.fingerprint(m),relaunchSpecSHA256=p.sha(raw_bytes(spec)),process=process,','    result = dict(schemaVersion=2,manifestSHA256=p.fingerprint(m),relaunchSpecSHA256=p.sha(raw_bytes(spec)),process=process,',1)
s=s.replace('gameplayAuthorized=False,saveTrialAuthorized=False,diskDurabilityVerified=False)\n',"gameplayAuthorized=False,saveTrialAuthorized=False,diskDurabilityVerified=False)\n    if client_observation is not None:result['profileClientObservation']=client_observation.receipt()\n    return result\n",1)
s=s.replace('profile_observation,*,exclusive,not_after,now=None):','profile_observation,*,exclusive,not_after,now=None,client_observation=None):',1)
s=s.replace(old,"not validate_historical_profile_time(profile_observation,proof,attempt_id=spec['attemptId'],now=now)",1)
s=s.replace("    if not 0<=(current-p.utc(profile_observation['observedAtUtc'])).total_seconds()<=120:\n        raise ValueError('Current profile observation expired during attachment')", "    if proof.get('profileClientObservation') is not None and client_observation is None:\n        raise ValueError('Fresh in-process client observation required for live attachment')\n    validate_profile_freshness(profile_observation,observation=client_observation,attempt_id=spec['attemptId'],now=current,action='inspectIsolatedRelaunchCurrent')")
s=s.replace("not 0<=(created-p.utc(profile_observation.get('observedAtUtc'))).total_seconds()<=120", "not validate_historical_profile_time(profile_observation,proof,attempt_id=spec['attemptId'],now=created)")
p.write_text(s)
p=p.parent/'isolated_cold_prepare.py';s=p.read_text();s=s.replace("        current = life.request('inspectIsolatedRelaunchCurrent'","        current_started = time.monotonic()\n        current = life.request('inspectIsolatedRelaunchCurrent'",1)
s=s.replace("        bootstrap.atomic_new(out/'owned-profile-current.json', current)", "        current_received = time.monotonic()\n        current_observation = cold.observe_profile_inventory(current,attempt_id=spec['attemptId'],\n            received_at=now_utc(),request_started=current_started,received_monotonic=current_received,\n            action='inspectIsolatedRelaunchCurrent')\n        bootstrap.atomic_new(out/'owned-profile-current.json', current)\n        bootstrap.atomic_new(out/'owned-profile-current-client-observation.json', current_observation.receipt())",1)
s=s.replace('profile_observation=current, observed_at=now_utc(), welcome_only=True)', 'profile_observation=current, observed_at=now_utc(), welcome_only=True, client_observation=current_observation)',1)
s=s.replace('exclusive=True, not_after=cutoff)\n        if created_save', 'exclusive=True, not_after=cutoff, client_observation=current_observation)\n        if created_save',1);p.write_text(s)
p=p.parent/'isolated_persistence.py';s=p.read_text();s=s.replace('now,*,cold_scope=None):','now,*,cold_scope=None,cold_client_observation=None):',1)
s=s.replace("observation.get('coldProfile'),process,now)","observation.get('coldProfile'),process,now,client_observation=cold_client_observation)",1)
s=s.replace('def validate_cold_profile(manifest,spec,value,process,now):','def validate_cold_profile(manifest,spec,value,process,now,*,client_observation=None):',1)
s=s.replace("not 0<=(profile.utc(now)-profile.utc(value.get('observedAtUtc'))).total_seconds()<=30", "not cold.validate_profile_freshness(value,observation=client_observation,attempt_id=spec['attemptId'],now=profile.utc(now),action='coldProfile',maximum_seconds=30)",1)
s=s.replace("        value['coldProfile']=read_json(life,cold_profile_script(life,manifest,self.cold_spec,self.cold_owner))", "        import isolated_relaunch as cold\n        started=time.monotonic()\n        value['coldProfile']=read_json(life,cold_profile_script(life,manifest,self.cold_spec,self.cold_owner))\n        received=time.monotonic()\n        self._cold_profile_receipt=cold.observe_profile_inventory(value['coldProfile'],\n            attempt_id=self.cold_spec['attemptId'],received_at=utc_now(),request_started=started,\n            received_monotonic=received,action='coldProfile',maximum_seconds=30)\n        value['coldProfileClientReceipt']=self._cold_profile_receipt.receipt()",1)
s=s.replace('        observation=self.observer(self.life,self.manifest)\n        validate_isolation(self.manifest,self.bootstrap,observation,self.life.session,utc_now(),cold_scope=self.cold_spec)', '        self._cold_profile_receipt=None\n        observation=self.observer(self.life,self.manifest)\n        validate_isolation(self.manifest,self.bootstrap,observation,self.life.session,utc_now(),cold_scope=self.cold_spec,cold_client_observation=self._cold_profile_receipt)',1)
p.write_text(s)
