"""Native-token reproduction plus exact default quoting and production validation."""
from pathlib import Path
import hashlib,importlib.util,json,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
PATHS=[ROOT/'config/checkpoint-library/bin/config',ROOT/'config/settings-presets/bin/config',ROOT/'candidates/branch-working-plans-v1/config/bin/config',ROOT/'candidates/run-preferences-copy-v1/config/bin/config']
GENERATORS=[ROOT/'prepare-checkpoint-library-registration.py',ROOT/'candidates/branch-working-plans-v1/prepare-registration.py',ROOT/'candidates/run-preferences-copy-v1/prepare-registration.py']
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Tests(unittest.TestCase):
 def test_all_four_colon_defaults_quoted_exactly_twice_and_no_keys_changed(self):
  old={'the_traveler_library.ini':'9e2d8ac58554f661c83206cd71eb6d66191c4eaba88cd29b9029ec69e3c9d65a','the_traveler_presets.ini':'be2222c60c5d6dac4f36954812dff8fdb4ae7abc59d6b1514f712b7ec93ee843','the_traveler_branch_plans.ini':'049ee86cba6d96a3875a1b433bb136dfb03e4d42036293241b199c7e51188453','the_traveler_run_copies.ini':'c5b6f432baf5306143906ccd613ffc492d6fb2c1e0ca4d003cd5705b6edd381c'}
  for directory in PATHS:
   p=next((directory/'base').glob('*.ini'));raw=p.read_bytes()
   self.assertEqual(raw.count(b'="1:0:0:0"\n'),2)
   prior=raw.replace(b'head="1:0:0:0"\n',b'head=1:0:0:0\n').replace(b'ready0="1:0:0:0"\n',b'ready0=1:0:0:0\n')
   self.assertEqual(hashlib.sha256(prior).hexdigest(),old[p.name]);self.assertNotIn(b'head=1:',raw)
 def test_three_production_validators_keep_semantic_defaults_and_reject_unquoted_regression(self):
  for i,path in enumerate(GENERATORS):
   m=load(path,'quotes_generator_'+str(i));schema=m.validate_templates();self.assertEqual(schema['fields']['head']['default'],'1:0:0:0');self.assertEqual(schema['fields']['ready0']['default'],'1:0:0:0')
   with tempfile.TemporaryDirectory()as d:
    import shutil
    copy=Path(d)/'config';shutil.copytree(m.TEMPLATES,copy);ini=copy/'base'/(m.GROUP+'.ini');ini.write_bytes(ini.read_bytes().replace(b'head="1:0:0:0"',b'head=1:0:0:0'))
    with patch.object(m,'TEMPLATES',copy):
     with self.assertRaises(ValueError):m.validate_templates()
 def test_actual_native_amd64_tokenizer_reproduces_bug_and_quoted_fix(self):
  # Requires archived matched editor code; does not load/run an editor on Windows.
  m=load(ROOT/'candidates/native-registry-default-quotes-v1/native-token-emulation.py','native_token_emulation')
  self.assertEqual(hashlib.sha256(m.EXE.read_bytes()).hexdigest(),'422cebbcefde36375908cdd78d097a4672ef26f28494b2f1dc09b66b7a72aa46')
  self.assertEqual(hashlib.sha256(m.CODE).hexdigest(),'ea6e32bbb9c8aea278c2300ff0b1999c42b7721ddee9f08e8531ffa42ebabc07')
  before=m.token('1:0:0:0');self.assertEqual((before['token'],before['remaining']),('1',':0:0:0'))
  after=m.token('"1:0:0:0"');self.assertEqual((after['token'],after['remaining']),('1:0:0:0',''))
  self.assertEqual(m.token('unused')['token'],'unused')
if __name__=='__main__':unittest.main()
