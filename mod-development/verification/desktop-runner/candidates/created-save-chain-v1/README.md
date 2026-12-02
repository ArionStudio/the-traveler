# Confirmed cold-load selection chain

This private helper repeats the exact observed Save208001 target after a confirmed cold load and normal close. The original observed-created-save descriptor, its PID24264, native uncertainty, and complete Save-file provenance remain unchanged. A new descriptor separately pins the genuine cold24 loaded result/context/attachment and closed-session/result evidence for PID12368.

Use a fresh Python interpreter with the generated package first on `sys.path`, then the ordinary desktop-runner directory. Run the bootstrap below before importing the coordinator: its `isolated_prepare` dependency otherwise prepends the ordinary runner directory and selects the wrong relaunch module. The bootstrap imports private lifecycle/relaunch first, then all six private modules, and verifies their exact file paths and manifest SHA pins. A foreign module already imported is rejected; never reload an active lifecycle or substitute this package into an already attached object.

```python
from pathlib import Path
from bootstrap_chain import load_private_modules
modules = load_private_modules()
prepare_chain = modules['created_save_chain'].prepare_chain
cold = modules['isolated_cold_prepare']
prior = Path('/mnt/data/user/agent-state/the-traveler/completion-20261008/cold-created-save-3d3cded1d1be4a67878d2053f8c25f07')
selection = prepare_chain(
    prior / 'lifecycle',
    prior / 'lifecycle/1791556266097486269-0123-isolated-start-complete.json',
    prior / 'cold-restart-inputs.json',
    NEW_LOCAL_EVIDENCE / 'previously-loaded-created-save.json')
```

Pass `selection` through the existing private `isolated_cold_prepare.run_cycle(..., created_save=selection)` flow, along with the exact prior closedSession and closeResult from cold-restart-inputs.json. The existing flow obtains a fresh no-editor observation, creates the exact new normal-close receipt and launch reservation, validates all eight config overlays and profile hashes, observes the new Welcome, and uses the existing one-shot guarded file-dialog loader. Continue to supply the current explicit exclusive desktop authorization, cutoff, personal snapshot, and before-fixture graphics gate.

The historical loaded result is the authority for the previously confirmed load: it records the exact loadedSavePath and nativeLoadVerified. The archived fresh-load.log lacks the filename line, so this package does not manufacture an additional historical raw filename proof. Every new load still requires the existing exact native filename/Game-start/loading-unlock sequence.

No Save replay, in-process native Load, original broker phase repair, input, or native launch is performed by prepare_chain. No restoration or durability claim is added. The old v3 package remains unchanged. Chains beyond this one explicitly confirmed original selection are refused.
