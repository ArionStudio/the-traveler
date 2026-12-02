"""Linux checks for the actual worker alphabet and pre-focus plan ordering.

Native PowerShell execution is separately covered by test_typekeys.ps1.
"""
from pathlib import Path
import re
import unittest
import isolated_persistence as persistence

class TypingContract(unittest.TestCase):
    def test_actual_worker_alphabet_matches_broker_and_exact_bound(self):
        source=Path(__file__).with_name('worker.ps1').read_text()
        helper=source.split('function ConsoleKeyPlan($text){',1)[1].split('\nfunction ',1)[0]
        expression=re.search(r"-cnotmatch '([^']+)'",helper)[1].replace(r'\z',r'\Z')
        cases=['a'*160,'a'*161,'f("hello",-1)',"f('no')",'f(“no”)','x\n','x\r','x;quit','', 'x\\y','x\t']
        for value in cases:
            worker_ok=len(value)<=160 and re.fullmatch(expression,value) is not None
            try:persistence.validate_console_command(value);broker_ok=True
            except persistence.SmokeError:broker_ok=False
            self.assertEqual(worker_ok,broker_ok,value)
        self.assertIn('$text.Length -gt 160',helper)

    def test_whole_key_plan_before_target_focus_or_first_key_and_no_late_translation(self):
        source=Path(__file__).with_name('worker.ps1').read_text()
        branch=source.split("     'typekeys' {",1)[1].split("     'text' {",1)[0]
        self.assertLess(branch.index('ConsoleKeyPlan $job.text'),branch.index('Target $job'))
        self.assertLess(branch.index('ConsoleKeyPlan $job.text'),branch.index('FocusInput'))
        self.assertNotIn('VkKeyScan',branch)
        self.assertIn('foreach($code in $codes)',branch)
        self.assertLess(branch.index('$result.inputAttempted=$true'),branch.index('[TravelerDesktop]::Key'))
        helper=source.split('function ConsoleKeyPlan($text){',1)[1].split('\nfunction ',1)[0]
        self.assertNotIn('Focus',helper);self.assertNotIn('::Key(',helper)
        self.assertLess(helper.index("throw 'Unsupported console character'"),helper.index('return $codes.ToArray()'))

if __name__=='__main__':unittest.main()
