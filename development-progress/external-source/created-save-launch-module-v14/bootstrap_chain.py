"""Fresh-interpreter bootstrap for a pinned private cold loader; no native actions."""
import hashlib
import importlib
import json
from pathlib import Path
import sys

MODULES=('isolated_profile','lifecycle','isolated_relaunch','isolated_persistence','created_save_load','created_save_chain','created_save_success','created_save_intermediary','created_save_loader','created_save_operation','isolated_cold_prepare')

def load_private_modules(directory=None):
    directory=Path(directory or Path(__file__).parent).resolve()
    manifest=json.loads((directory/'manifest.json').read_text())
    def check_file(name):
        path=directory/(name+'.py')
        expected=manifest['files'][path.name]
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError('Pinned private module bytes changed: '+name)
        return path.resolve()
    for name in MODULES:
        expected=check_file(name)
        prior=sys.modules.get(name)
        if prior is not None and Path(prior.__file__).resolve()!=expected:
            raise ValueError('Foreign module already imported; use a fresh interpreter: '+name)
    sys.path.insert(0,str(directory))
    modules={}
    # isolated_prepare changes sys.path during coordinator import. Retain the
    # exact private lifecycle/relaunch/selection modules in sys.modules first.
    for name in MODULES:
        expected=check_file(name)
        module=importlib.import_module(name)
        if Path(module.__file__).resolve()!=expected:raise ValueError('Private module import escaped package: '+name)
        modules[name]=module
    for name,module in modules.items():
        if Path(module.__file__).resolve()!=check_file(name):raise ValueError('Private module changed during bootstrap: '+name)
    if modules['created_save_load'].cold is not modules['isolated_relaunch'] or not hasattr(modules['isolated_relaunch'],'validate_recorded_relaunch_attachment'):
        raise ValueError('Private created-save historical validator is unavailable')
    return modules
