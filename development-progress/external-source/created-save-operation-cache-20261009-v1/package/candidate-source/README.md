# Created-save operation cache

This private package composes onto approved chain v4. Use a fresh interpreter and the package's `bootstrap_chain.load_private_modules()` before importing the coordinator. It pins seven private modules. Never replace the package beneath an active session or reload a live lifecycle.

The selection preparation and `run_cycle(..., created_save=selection)` procedure remain the chain-v4 procedure. The original observed Save208001 selection and previous PID24264 stay unchanged; the confirmed historical PID12368 load/close remains a separate chain. Neither original Save nor native Load is replayed by this module.

Each lifecycle owns an immutable context snapshot and, for a chained selection, an immutable historical-validation snapshot. Full context and all four historical files are reread and SHA checked on every reuse. Cached metadata is stored as private immutable JSON strings and returned as fresh copies; the full manifest is the existing genuine `ValidatedManifest`. A changed file is rejected, even if its size and mtime are restored. No new content is automatically adopted.

Current on-disk session and attachment, native process/profile/save membership, personal integrity and cutoff still run through their existing guards. The final refresh also checks cutoff after inspection. Only invariant parsing, canonical digests and historical validation are reused. Ordinary noncached calls keep full original validation.

Measured locally on the actual 115,873,943-byte cold58 context, without profiling: original guarded `load_target(refresh=False)` took 34.14 seconds; cached first validation took 19.60 seconds and repeated uses took 0.508/0.507 seconds. These are Linux pure-validation measurements with no native calls, not a Windows input latency guarantee. A separate cProfile run confirms repeated full-manifest validation was the dominant old cost.

Ten focused tests cover actual context reuse, immutable independent snapshots, same-length/restored-mtime mutation, historical evidence mutation, current session/attachment changes, save inventory changes, expired lease, foreign cache, native inspection reentry and cutoff crossing. Native execution and new load/restoration/durability remain root verification gates.
