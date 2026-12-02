# Combined v3 official import pair

Run the worldmap operation first, then ingamemenu, using an explicit future UTC cutoff. Each script reserves its own operation before remote preparation. If an outcome is unknown, inspect that operation's retained receipts; do not rerun it. The scripts use new isolated source/output/workspace roots and never install the result.

Both operations hash the three protected original files and both clone resources before and after import. Baselines come from the complete focus deployment receipt, with map30f23fb2 and menuddbd47c1. They validate the entire local and uploaded candidate SWF hash.

Commands and paths are in import-pair-plan.json. For each command replace the cutoff placeholder with the authorized future UTC cutoff. Run only one official WCC operation at a time.

After both imports complete, run `python3 run-post-import-gates.py`. Its command vectors are also in post-import-gates.json. It verifies native readback hashes and all seven Map/one menu serialized ABCs against their candidate, then runs Map, journey-window, editor-closure and full menu structural gates. These checks establish imported bytecode preservation; native pixels and controller behavior remain unverified.

Six transport-disabled importer tests passed for both candidates. Local candidate structural gates passed Map409/38068, window15/1743, editor2/69 and menu204/16740, all zero failures. No Windows imports have been executed by this preparation.
