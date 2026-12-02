"""Fresh Linux interpreter only. No device actions."""
import hashlib,json,sys
from pathlib import Path
PACKAGE=Path('/mnt/data/user/agent-state/the-traveler/created-save-success-v12')
if hashlib.sha256((PACKAGE/'manifest.json').read_bytes()).hexdigest()!='0f55d5c85b9d585d2d80826ae25299f94faba5cc8e113ac1dcffd1c4ba9eb724':raise ValueError('Reviewed v12 manifest changed')
sys.path[:0]=[str(PACKAGE),'/home/user/projects/private/the-traveler/mod-development/verification/desktop-runner']
import bootstrap_chain
bootstrap_chain.load_private_modules(PACKAGE)
from created_save_success import prepare_successful
p=Path(sys.argv[1]);value=prepare_successful(p/'before-save.json',p/'state.json',p/'reservation.json',p/'save-result.json',p/'inspection.json',p/'native.log',p/'typed.json',p/'entered.json',p/'files',p/'selection.json')
print(json.dumps(dict(validated=True,kind=value['kind'],createdSave=value['createdSave'],diskDurabilityVerified=False)))
