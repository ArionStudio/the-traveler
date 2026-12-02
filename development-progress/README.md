# Development progress

This directory preserves the external source and verification records for the ongoing Traveler mod work. It does not represent a finished release.

`external-source/` contains byte-verified copies of every source file and compact JSON receipt from the existing external progress archive. It retains the archive's relative paths. `external-artifacts.jsonl` records the path, size and SHA-256 of the full archive, including large builds, screenshots, native logs, save backups and nested recovery contexts. Those large artifacts remain at their original paths under `/mnt/data/user/agent-state/the-traveler/`; no original artifact was removed or rewritten. This keeps the existing pinned recovery history valid.

The latest implementation checkpoint is `external-source/completion-20261011/native71-authored-v1/`. Its 69 native scripts compiled and its Map UI was officially imported and installed in the isolated Windows verification project. Full native UI, persistence, region/minimap and release acceptance remain pending.

The product-only candidate is `external-source/completion-20261011/native72-product-v1/`. It contains 52 scripts and excludes verification commands. Its native compilation has not run. The minimum graphics and NVIDIA launch candidate is `external-source/completion-20261011/minimum-graphics-nvidia-v2/`; its 70 settings and copied launch guards passed local checks but have not been applied to Windows. The combined graphics/product source checks passed 12 test cases.

The T3 server restart cancelled the old controllers. Their process IDs, desktop state and earlier operational deadlines must be checked afresh before any Windows work. The user's latest availability instruction is local work only while they use the PC. Do not replay an old launch or fixture-load request.

The complete agreed scope remains in `../docs/plans/witcher-mod-working-decisions.json`, and the current assessment is in `../docs/reviews/accepted-requirements-status.json`. Complete and verify the native mod before starting the standalone web alternative.

## Backup and cleanup, 2 December 2026

This branch is now the only copy of the project work. After it was pushed, the working copies were deleted:

- Linux: `/mnt/data/user/agent-state/the-traveler/` (11 GB of test runs). Its sources and receipts were already copied into `external-source/`. Screenshots, logs, dumps, game builds and test saves were not kept, so paths to them in `external-artifacts.jsonl` and the review files no longer resolve.
- Windows: `C:\WitcherMod` (REDkit depot, verification clone and test folders), the `Traveler*` scheduled tasks, the test profiles in Documents and temp folders. `windows/` holds the scripts, reports, task definitions and REDkit project copied from there. Large binaries, captures and copied game files were not kept.

Decompiled or copied game files (`*readback*/`, `combined-script-depot/`) are excluded by `.gitignore` because this repository is public.
