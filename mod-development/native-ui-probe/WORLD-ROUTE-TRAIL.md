# World-space route trail

The candidate renders eight discrete native footprint entities over a current validated local FOOT corridor. It samples original 3D route points, checks native surface contact and destroys its own entities on invalidation. It neither creates clues nor changes native markers, discovery, tracking, senses or save protection.

**This is an implementation with generated native-parser asset candidates, not a native appearance pass.** The `.w2ent`/`.w2p` files have been generated locally but have not yet been accepted by the native resource loader or cooked. Missing templates stop the renderer without a stock-clue fallback. The current GroundGuidance reader can target a Known objective outside the Selected list. The default service has no automatic production activation. The separate Selected-Next product package below requires authenticated native role validation and remains pending native acceptance. The separate protected trial is explicitly a local-corridor asset test.

## Native source and limits

[planner_world_route_trail.ws](source/planner_world_route_trail.ws) contains the script-side native `CEntity` handle wrapper, value-type 3D sampler, native contact check and transient pool. It uses actual `CreateEntity` with `PM_DontPersist`, `CComponent.SetShouldSave(false)`, `StaticTrace`, `VecHeading`, `RotForward`, `RotRight`, `AtanF` and `Rad2Deg`. These declarations and a stock `PM_DontPersist` call are checked before test lowering against the captured native sources under `/tmp/witcher-feasibility-current/ground-route-full-imports/scripts`.

Resource loads use `LoadResource("owned/depot/path.w2ent", true)`. Native `core/resource.ws` declares a string plus an optional depot-path flag; the shipped journal uses that exact call form. Single-quoted paths are native name literals and were rejected by the official compiler. Omitting `true` would request an alias lookup. Raw-source regressions check both constraints before JavaScript lowering, and the failed compile is retained.

The service reads the actual game-owned `TravelerGroundGuidanceRead` and checks its final pure `TravelerGroundGuidanceIntent(serial)` after native calls. It never promotes cached AS geometry. Map closure can retain a still-valid game-owned corridor. Endpoint status, expiry, load/revision, player death and corridor deviation remain the producer's responsibility and are exercised in the full pipeline tests.

- Eight live entities, at most four new entities per update, at most eight surface traces.
- Update interval 250ms, checked native-call budget 25ms. Individual native calls cannot be preempted.
- Step spacing 1.2m, first step 0.6m ahead of the nearest original polyline point. Short paths end without invented extension.
- Trace endpoints are only 0.35m above/below the original route Z. Contact must lie within 0.2m of that original point, have a finite near-unit normal and `normal.Z >= 0.8`. Unsupported/missing/steep/different-floor contact hides the corresponding step.
- World mode is read independently of minimap preferences. `none` hides, `witcher_senses` reads stock active senses, `always` allows display without senses. Combat, death and menus suppress it. It never writes the remembered mode or allocates a shortcut.
- Save-start removes all owned visuals and blocks regeneration until Save-completed. Game-end removes and blocks; Game-start clears transient state. No save is requested by this module. Unsaved fields plus `PM_DontPersist` are source-backed intent; actual save serialization remains a native gate.

There is no boat/riding/interior/global-route fallback. Correct Euler slope orientation and decal-axis alignment require native pixels, even though the mathematical contact checks pass offline.

## Author only owned visual resources

The exact fixed paths and proposed appearance values are in [planner-world-route-assets.json](source/planner-world-route-assets.json). Do not include, duplicate and instantiate the whole `generic_footprints_clue.w2ent`. Its string table names `W3MonsterClue` and `InteractiveClue`. Only its two texture references are candidates for visual reuse.

1. Create two NEW entity templates in an isolated REDkit project at the recipe's left/right paths, with the exact native class `CEntity` and no includes. They do not require a custom script class to parse/cook. REDkit's [entity template editor](https://cdprojektred.atlassian.net/wiki/spaces/W3REDkit/pages/6328716/TOOL%2BEntity%2Btemplate%2Beditor) and [new template workflow](https://cdprojektred.atlassian.net/wiki/spaces/W3REDkit/pages/6326348/HOW-TO%3A%2BCreate%2Ba%2Bnew%2BNPC) describe the native authoring tools. This recipe uses a display-only entity, not an NPC.
2. Add exactly a native `CDecalComponent` named `traveler_route_decal` and a native `CParticleComponent` named `traveler_route_mist`. Both drawable components encode empty `drawableFlags:EDrawableFlags`, which omits `DF_IsVisible`. `Prepare` requires native `IsVisible()==false`, then disables simulation and sets ShouldSave=false. Visibility and enabled state are different; no enabled property is fabricated. `SetVisible(true)` and `SetEnabled(true)` occur only after current-route fences. Native birth visibility must still be verified. Wrong component types, missing texture/system and `visibleThroughWalls=true` reject the entity.
3. Resolve the stock left/right footprint texture references through the prepared native depot. Their loose-file absence is recorded, so dependency resolution is a prerequisite. If a tint derivative is needed, place it under an owned texture path and reference only that derivative. Keep subdued appearance distinguishable from real clues. Do not change stock textures or use interaction/reporting components.
4. Author `fx/the_traveler/world_route/traveler_route_mist.w2p`. The captured small-mist resource is a reference for native particle modules only. Use a separate owned system with an unchanged stock visual material reference, ordinary depth testing, `visibleThroughWalls=false`, no prewarming and the bounded low-density proposal in the recipe. Verify actual editable emitter fields in REDkit; maximum particles, opacity, lifetime and scale remain proposed values until previewed.
5. Align decal art and local component axes against actual `RotForward`/`RotRight`. Confirm flat, inclined stone, mud, snow, vegetation, steps, stacked interiors, day/night and senses appearance. The contact test deliberately hides unsupported surfaces rather than projecting onto a different floor.
6. Save/cook the owned resources, resolve all dependencies, record exact hashes and inspect class/components/includes. Reject any clue, interaction, trigger, quest reporting, AI, collision or world-layer reference. Preserve the source stock footprint and mist hashes. Asset availability, source type compilation and cook are separate from runtime rendering.

### Generated resource candidates

[prepare-world-trail-assets.py](prepare-world-trail-assets.py) emits new CR2W162 templates using the pinned primary [WolvenKit-7 serialization source](https://github.com/WolvenKit/WolvenKit-7/tree/c3c1c2028177de37c97a2706412b499a5c04cbf4). Each template has exactly four chunks: CEntityTemplate, native CEntity, CDecalComponent and CParticleComponent. Its flatCompiledData contains an independently generated three-chunk graph. There are no clue includes, interaction/focus components, tags or copied clue buffers.

The generator clones only the exact hash-pinned native161 small-mist particle graph to the owned path. It keeps the stock visual material dependency, replaces the alpha evaluator with a constant0.08, and sets six particles,0.5s lifetime,3 births/s,0.08–0.12m size,0.06m radius, zero wind/prewarming and visibleThroughWalls=false. All unrelated chunks and imports retain their exact data. The old visual curve chunk remains unreferenced. These are source properties, not a native appearance or depth-test proof.

```sh
python3 mod-development/native-ui-probe/prepare-world-trail-assets.py \
  --out NEW_PRIVATE_DIRECTORY \
  --mist-source EXACT_CAPTURED_SMALL_MIST.w2p
python3 mod-development/native-ui-probe/test-world-trail-assets.py \
  --mist-source EXACT_CAPTURED_SMALL_MIST.w2p
```

The native161 baseline round-trips byte-for-byte through the narrow writer. Tests separately check CRCs, native name hashes, parent/pointer/component buffers, embedded graph scope and bounded edits. This does not substitute for a native parser: root must stage the three exact candidate files into the isolated project, open the two templates and particle system in REDkit, inspect exact class/component names/dependencies, save/cook into a NEW candidate and record readback hashes. If a parser rejects the candidates, preserve the rejection and use the six-step native authoring sequence above. Do not deploy rejected or uninspected files.

## Protected native trial

`verification/probes/traveler_world_trail_trial.ws` is verification-project-only. It wraps the existing ordinary `CR4Game.OnTick` function once, and calls the real entity service only during an explicitly requested 30-second trial. It requires an exact positive protected Begin token, live owned pause/save lock, one current GroundGuidance serial and a monotonically consumed request token. New route, protection loss, closing, world change, backward time or expiry clears only owned art. It never saves, loads, unlocks, changes settings or claims a content visit.

Before any scene trial, cook/read the native-only resource candidates in an isolated tool workspace. Then prepare a NEW isolated compile bundle containing the current native Ground producer, shared preferences, the new trail service and the trial plus its existing protected-session/checkpoint-probe dependencies. Compile first, inspect actual entity templates and cook, then import only into the verified clone. Parent owns all Windows steps. Preserve all prior failures and hashes; do not install into the original project.

After a healthy protected session and a native accepted ground route, close the map normally while retaining protection, then execute once:

```text
traveler_world_trail_trial(REQUEST_TOKEN, BEGIN_TOKEN)
```

The structural log explicitly says `scope=verified_local_corridor`, `next_content_verified=false` and `appearance_verified=false`. Use fresh screenshots and actual native entity lifecycle observations to assess appearance. Do not turn its receipt into a product/render pass. Snapshot lifetime is 15 seconds, so a trial can clear before its maximum 30 seconds.

## Selected-Next product package

[prepare-world-route-product.py](prepare-world-route-product.py) generates a separate private package against the reviewed Selected-origin producer. It substitutes the trail service and Guidance definition, then adds the Selected-origin source and one product `CR4Game.OnTick` wrapper. Do not compile both Guidance definitions or both trail services.

```sh
python3 mod-development/native-ui-probe/prepare-world-route-product.py \
  --out /tmp/witcher-audit/NEW_SELECTED_WORLD_TRAIL_PACKAGE
python3 mod-development/native-ui-probe/test-world-route-product.py --mutations
```

Product calls carry `requireNextContent=true` through every contact, spawn, placement and visibility fence. They require the native reader's `nextContentVerified` plus its final pure `TravelerGroundGuidanceNextContentIntent(serial)`. The producer revalidates the first remaining saved Selected pair and its deferrals/status. Known-only objective corridors cannot activate this trail. Unknown prerequisites remain unknown, and the geometry remains `verified_local_corridor`, without a global itinerary or content-visit claim. Explicit diagnostic calls keep the false default.

The actual-source pipeline exercises saved checkpoint order, native deferrals/resolution, ground search, Selected-origin validation and the renderer together. Native compilation, asset parsing, appearance, frame cost and transient save behavior remain required checks. The separately archived parser/cook bundles use fresh immutable operations. Both direct `uncook` and the later exact-folder `-unbundleonly` trial exited zero without the requested texture. Those failures are retained, and no broad extraction fallback ran. The current REDkit executable has not demonstrated support for those old command-model flags.

[prepare-world-route-bundle-index.py](prepare-world-route-bundle-index.py) prepares a separate read-only archive-index trial. The legacy `POTATO70`/320-byte reader passed its 11 synthetic native checks, but the installed scan refused a table-byte bound and published no final index. That operation remains preserved without replay.

[prepare-world-route-bundle-headers.py](prepare-world-route-bundle-headers.py) reads only each archive's first 672 bytes, records raw bytes and individual failures, and caps admitted prefix reads at 1MiB. The native six-case fixture passed; the installed diagnostic enumerated 31 archives and captured 29 prefixes. The two archives above 7GiB hit a PowerShell Int32 `Math.Min` conversion. A new operation fixes the explicit Int64 overload and adds a sparse 7,680,309,920-byte native fixture; it has not yet run.

All 29 exact captured prefixes use header version5 and a 304-byte row stride, with complete rows at offsets32 and336. Their declared tables total76,492,784 bytes. This contradicts the pinned legacy WolvenKit reader, so its field offsets cannot be reused. The new parser checks those observed header fields and streams tables through one19,456-byte buffer. It allows at most128MiB per table and512MiB overall, including declared charges for failed table reads. Each archive receives an immutable result before the final index. Matched offsets in archives above4GiB or with a nonzero high word reject as unverified. No wrap rule is inferred from the 29 smaller archives.

Run the newly emitted C# fixture before a fresh installed scan. This candidate does not read payloads, decompress, extract, choose a patch winner or write game files. Its17 intended native checks and full-table compatibility remain pending. Prefix observations do not establish payload checksums, compression semantics or unchanged whole archives.

## Local verification

```sh
python3 mod-development/native-ui-probe/test-world-route-trail.py --mutations
python3 mod-development/native-ui-probe/test-world-route-trial.py --mutations
python3 mod-development/native-ui-probe/test-world-route-ground-pipeline.py --mutations
python3 mod-development/native-ui-probe/test-world-trail-assets.py --mist-source EXACT_CAPTURED_SMALL_MIST.w2p
```

These execute the actual WS service and protected trial at named engine boundaries. The pipeline executes the actual catalogue/endpoint/native search/gameplay reader for 12m and streamed128m paths before the actual renderer. They verify bounds, source geometry, modes, protection, stale creation, scoped destruction, native status/expiry/adherence/death and save/world cleanup. They prove neither native asset appearance nor frame cost nor disk durability.
