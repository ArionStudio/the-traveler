# Journey ground-distance window

Private Linux candidate, 2026-10-09. This connects the existing native Selected-stop lookahead to a correlated Map response and a read-only companion on the journey result. It exposes a distance subtotal for up to five saved stops, exact affected pairs and original ordinals, corridor/world identity, and per-leg coverage reasons. Unknown legs have `distanceMetres: null` in AS. Travel duration and prerequisite coverage remain unknown; optimization and navigation authority remain false.

The bounded implementation is source-complete and locally tested. It has **not** been compiled as WitcherScript, imported into the native Map SWF, installed, or verified in game. It does not complete the accepted full-route or travel-time requirements.

| Evidence | Result |
| --- | --- |
| Actual private WS lookahead → Map publisher → AS model | 22 tests pass; native engine IO mocked |
| Guards against deliberately removed validation | 13 mutation checks pass |
| Map fragment | Executes in the same pipeline harness; frame dispatch, callback correlation, expiry, reset and disposal covered |
| AS model compilation | FFDec ABC compile: 1 class, 15 method bodies, 5,761 bytes |
| Composition | New `/tmp/traveler-journey-ground-window-review-v4/MapMenu.as`; existing methods unchanged except `dfInit`, `dfDispose`, `jpReset` |
| WitcherScript compile / native import / installation / runtime | Not performed |

## Contract and ownership

`OnPlannerReadJourneyGroundWindow` accepts a monotonically increasing request ID, exact browser owner/generation and latest catalogue request/context, checkpoint load/revision, and deferral revision. It calls the real `TravelerGroundLookaheadRead()`; it neither starts navigation searches nor constructs distances from map pins. The response publishes on `map.planner.journey.ground.window` only after endpoint revalidation, live Map ownership checks, and pure request/catalogue/checkpoint/deferral/corridor fences. Cancellation and a newer request invalidate the old publication without cancelling the new one.

AS matches every leg against its captured manual projection, including separate quest/objective strings and original saved ordinal. From-pairs must refer to the preceding emitted leg; the first leg originates from the accepted player corridor. Skipped completed or deferred stops remain in manual membership. Unknown costs cannot contribute zero-cost travel to the journey graph. `knownDistanceMetres` is only the sum of verified legs in this observation window, even when `completeWindowCoverage` is true.

The response lease uses the native observation age, capped at 15 seconds. AS subtracts the entire request round trip, rejects backward clocks and requests older than five seconds, and never renews an expired observation. An exposed observation explicitly says `nativeFreshnessVerified: false` and `requiresFreshRead: true`: the saved metadata can change before another native read. Cached getters do not query native state or trigger travel.

No accepted Selected-origin corridor, Known-only planning, missing producer data, stale scope or unavailable endpoint yields no invented route. A native read that cannot publish leaves the request pending until its bounded timeout. There is no automatic Known-objective start, prerequisite producer, calibrated duration, fast-travel/boat graph, full-route optimization or new journey rendering in this candidate.

## Files and integration

| File | Role |
| --- | --- |
| `planner_journey_ground_window.ws` | Read-only native publisher, request cancellation, exact correlation and final freshness checks |
| `TravelerJourneyGroundWindow.as` | Strict response model, bounded expiry, defensive copies and unknown-cost representation |
| `PlannerJourneyGroundWindow.as.inc` | Deferred Map request/callback lifecycle and journey companion getters |
| `compose.py` | Adds the fragment to an explicitly chosen assembled Map source; writes only a new `/tmp` directory |
| `test-window.py` | Actual source pipeline, reentry/stale/mismatch scenarios and mutations |
| `evidence.json` | Commands, source hashes and evidence limits |

Start from the **current assembled Map source**, including `PlannerJourney.as.inc`, `PlannerDeferrals.as.inc`, route policy/candidates, and the Selected-origin Next seam. Do not replace the currently installed Map with the older review base. For example:

```sh
python3 mod-development/native-ui-probe/candidates/journey-ground-window-v1/compose.py \
  --base /tmp/current-assembled-map/MapMenu.as \
  --out-dir /tmp/new-journey-ground-window
```

The composer registers the companion with `dfInit`, disposes it with `dfDispose`, and invalidates it from `jpReset`. Its method audit preserves the journey planner and policy code. Compile the additional `TravelerJourneyGroundWindow.as` support class in the same package as `TravelerJourneyPlanner`, then compile/import the composed Map through the existing native import workflow. The output manifest is a composition inventory, **not an install bundle**; existing classes, scripts, assets, localization and registrations must be preserved.

After a fresh manual policy projection and matching fresh deferral snapshot are available, an explicit caller can use:

```actionscript
RequestTravelerJourneyGroundWindow(); // queues one read on a later owned frame
GetTravelerJourneyGroundWindow();     // bounded distance observation or unavailable
GetTravelerJourneyWithGroundWindow(); // copied journey with .groundWindow attached
```

There is deliberately no new UI label/button or polling loop. A later presentation change can consume this API, labelling the value “known distance in this window”; it must not call the subtotal a complete route or show an ETA.

## Required native producer chain

These existing dependencies must be composed and native-verified together before runtime acceptance. Paths are relative to `mod-development/native-ui-probe`:

| Dependency | Required evidence or behavior |
| --- | --- |
| `source/planner_manual_selection.ws`, checkpoint state and deferred checkpoint scripts | Exact saved pairs, initialized manual queue, current load/checkpoint/deferral revisions |
| `source/planner_objective_follow.ws` and journal browser ownership | Latest catalogue correlation and live Map identity |
| `source/planner_ground_guidance.ws` **with the Selected-origin variant** from `compose-ground-selected-origin.py` | Native accepted geometry and `nextContentVerified`; do not install a second duplicate guidance definition |
| `candidates/ground-selected-origin-v1/planner_ground_selected_origin.ws` plus its `PlannerGroundSelectedOrigin.as.inc` seam | Authenticates actual Selected Next intent before accepting geometry |
| `source/planner_ground_recompute.ws`, `source/planner_ground_background_step.ws` and existing streamed-search/endpoint/route bridge dependencies | Existing gameplay geometry refresh and bounded native query support |
| `candidates/ground-successor-v1/planner_ground_successor.ws`, `planner_ground_successor_search.ws` | Current saved-order successor and real endpoint provenance |
| `candidates/ground-lookahead-v1/planner_ground_lookahead.ws`, `planner_ground_lookahead_search.ws` | Typed snapshot, exact window queue, native endpoint freshness, verified directed distance and honest gaps |
| Existing gameplay/HUD caller of `TravelerGroundGuidanceRead()` | Advances lookahead over owned frames; this publisher only reads it |

The source chain is exercised by `test-ground-lookahead.py` and this candidate's tests. Those tests lower WS and AS syntax and mock engine IO; their success does not establish native script load, wrapper installation order, the native HUD update path, or actual gameplay distances.

## Review repair

Independent review reproduced a scope getter that queues a newer request while an older cached getter or receive callback is validating. The former unconditional reset could delete that new request. Both paths now fence their reset/publication against the captured epoch, pending request, projection, deferral snapshot and model. Two regression cases failed before the repair and pass now; removing either guard is detected by its mutation check. The independent rerun approved that repair. Integration preparation also corrected the native Map clock call to use the explicit game receiver, checked against the imported engine API; a raw-source mutation test prevents the syntax-lowering harness from masking that receiver again.

## Verification

```sh
python3 mod-development/native-ui-probe/candidates/journey-ground-window-v1/test-window.py --mutations
```

The tests cover real known and missing-endpoint distances, pending legs, skipped manual deferrals, absent Selected authority, cancellation/newer request, catalogue/checkpoint/deferral/corridor drift, endpoint/completion changes during serialization, detached Map ownership during the final read, AS getter reentry and array growth, malformed tails and subtotals, caller mutation, frame lifecycle and lease expiry/rollback.

Native acceptance still requires compiling the whole producer chain; importing the support class and composed Map; installing the exact resulting scripts/UI; observing an accepted Selected route and its later-frame window; and exercising Map close/reopen, deferral changes, save/load, endpoint loss and unknown legs. Keep duration unknown and global/optimization flags false throughout those checks.

## Native declaration preparation

The first 54-script WCC attempt rejected comma-grouped `@addField` declarations
at lookahead line 53 and window publisher line 18. Four such groups now use one
annotation per field. Function bodies and grouped local/struct declarations are
unchanged. The preparation gate checks raw patch declarations because the
JavaScript lowering used by pipeline tests accepted the invalid annotation form.

```sh
python3 mod-development/native-ui-probe/candidates/journey-ground-window-v1/test-native-preparation.py
python3 mod-development/native-ui-probe/candidates/journey-ground-window-v1/prepare-native.py \
  --baseline /mnt/data/user/agent-state/the-traveler/journey-ground-window-deferral-cache-20261009-v1 \
  --output /tmp/witcher-audit/journey-window-declarations-new-attempt
```

Preparation requires a new output directory, verifies the exact 54-source
baseline and reviewed artifact hashes, and permits only the declaration split
in two native files. It preserves all Map/menu/preset bytes, retains old reports,
runs the raw-source and pipeline regressions, and writes updated source/package
manifests. Use a separate fresh WCC output for the native retry. Passing these
Linux checks does not establish native compilation or runtime acceptance.
