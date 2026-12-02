"""Actual installer orchestration at its SSH/SCP boundary; no Windows actions."""
import json
import unittest
from unittest.mock import patch
import install

class TaskPriorityTests(unittest.TestCase):
    def run_install(self, receipt=None):
        scripts=[]
        def remote(target,code):
            scripts.append(code)
            return '' if len(scripts)==1 else json.dumps(receipt or {'task':install.TASK,'taskPriority':4,'priorityVerified':True,'editorControlled':False})
        with patch.object(install,'ps',side_effect=remote),patch.object(install.subprocess,'run') as upload:
            result=install.install('owned-target')
        return scripts,result,upload
    def test_new_task_sets_normal_priority_before_start(self):
        scripts,result,_=self.run_install();code=scripts[-1]
        self.assertIn('New-ScheduledTaskSettingsSet -Priority 4',code)
        self.assertLess(code.index('Worker task priority readback mismatch'),code.index('Start-ScheduledTask'))
        self.assertEqual(json.loads(result)['taskPriority'],4)
    def test_existing_task_reuses_settings_only_changes_priority(self):
        scripts,_,_=self.run_install();code=scripts[-1]
        self.assertIn('$s=$existing.Settings;$s.Priority=4;',code)
        self.assertIn("Set-ScheduledTask -TaskName 'TravelerPersistentDesktopV1' -Settings $s",code)
        self.assertNotIn('Unregister-ScheduledTask',code);self.assertNotIn('Stop-Process',code)
        self.assertIn('-LogonType Interactive -RunLevel Limited',code)
        self.assertIn('-ExecutionTimeLimit (New-TimeSpan -Hours 8) -MultipleInstances IgnoreNew',code)
    def test_priority_receipt_cannot_claim_verification_for_wrong_or_boolean_value(self):
        for value in [7,True,None,'4']:
            with self.subTest(value=value),self.assertRaises(RuntimeError):
                self.run_install({'task':install.TASK,'taskPriority':value,'priorityVerified':True,'editorControlled':False})
    def test_missing_or_false_verified_receipt_rejects(self):
        for value in [False,None,1]:
            with self.subTest(value=value),self.assertRaises(RuntimeError):
                self.run_install({'task':install.TASK,'taskPriority':4,'priorityVerified':value,'editorControlled':False})
    def test_native_priority_failure_not_replayed(self):
        with patch.object(install,'ps',side_effect=['',RuntimeError('Worker task priority readback mismatch')]) as remote,patch.object(install.subprocess,'run') as upload:
            with self.assertRaises(RuntimeError):install.install('owned-target')
        self.assertEqual(remote.call_count,2);self.assertEqual(upload.call_count,1)

if __name__=='__main__':unittest.main()
