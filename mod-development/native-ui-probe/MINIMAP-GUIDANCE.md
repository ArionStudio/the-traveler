# Minimap guidance integration

The local implementation adds a separate, noninteractive planner line beneath
the native minimap pins. It uses the stock world conversion, container transforms,
rotation, zoom and existing native mask. Native pins, path IDs, breadcrumb pools,
tracked quest and quest-direction controls are unchanged.

The current native producer supplies **verified local corridor diagnostics**.
The game-owned native endpoint/search producer supplies a bounded, objective-linked
local corridor. There is no full XYZ journey producer. The journey planner's
connections with unknown travel costs must not be published as traversable lines.
Interior geometry is unavailable; entering an interior clears this overlay.
The exterior four-metre height band is a display filter, not floor certification.

| Boundary | Contract |
| --- | --- |
| Flash bindings | `hud.minimap.traveler.route` and `hud.minimap.traveler.preferences` |
| Identity | Exact HUD configuration generation/world basename; strictly increasing HUD publication token |
| Geometry | Finite original XYZ, 64 legs, 256 total points, 2–64 points per leg |
| Local diagnostic | `scope: verified_local_corridor`, one non-content leg; never counted as an itinerary visit |
| Future itinerary producer | `scope: verified_itinerary_geometry`; verified journey geometry only |
| Visit window | Default five; shared preference accepts 1–20 visits, model envelope bound 1–64; completed visits skipped without changing stored order |
| Grouping | Same `visitId` groups actions; a real return visit has a distinct visit identity |
| Transport | Non-content leg's `visitId` names the content visit it leads to; transport toward an excluded/completed visit is omitted |
| Display | Clip final transformed segments to the minimap viewport; inherit the actual native mask |
| Optional direction | `show_native_quest_direction`, default false, adds an owned native arrow only for the current highlighted quest pin inside the viewport and height band; stock offscreen arrows remain |
| World visibility | `world_route_mode` and remembered mode remain independent of map/minimap; this module does not render a world-space trail |
| Disable | Existing `minimap_guidance_enabled` preference clears only owned geometry on the normal native tick; enabling requires fresh geometry |

The complete envelope has `schemaVersion: 1`, `token`, `generation`, `worldName`,
`scope`, `complete`, `lookahead`, and `legs`. Each leg contains `visitId`,
`content`, `completed`, and `points`; every point has numeric `x`, `y`, `z`.
Failure/new request publishes an incomplete empty envelope. Cached initial binding
pushes are ignored. World/settings reconfiguration, HUD removal, interior entry
and disabled native masking clear only owned display state.

Run the portable source checks:

```bash
python3 mod-development/native-ui-probe/test-minimap-guidance.py --mutations
python3 mod-development/native-ui-probe/test-minimap-publisher.py --mutations
python3 mod-development/native-ui-probe/test-minimap-ground-pipeline.py --mutations
```

For a private candidate, first export **the exact intended baseline SWF's**
`red.game.witcher3.hud.modules.HudModuleMinimap2` and
`red.game.witcher3.hud.modules.minimap2.CommonMap` classes using FFDec. Its exported
AS source avoids authoring-source syntax which FFDec cannot compile. Then run
`compose-minimap-guidance.py --baseline <exported-HUD.as> --common-map <exported-CommonMap.as> --bridge <current-route-bridge.ws>
--out <new-private-/tmp-directory>`. It preserves all stock method bodies except
four explicit lifecycle hooks. CommonMap gains one readonly highlighted-pin getter;
its 26 existing methods remain unchanged in source. FFDec recompiles that class,
so its body bytes are covered by structural validation rather than an unchanged
bytecode claim. Keep compiler failures in their original folders.

Compile `CompileMinimapGuidance.java` with the existing FFDec JAR and invoke it
with `<baseline.swf> <support/TravelerMinimapRoute.as> <new-support.swf>`. Import
the composer's `scripts` directory into that support SWF using FFDec
`-onerror abort -importScript`. Compile `VerifyOwnedBytecode.java` together with
`VerifyMinimapGuidance.java`; run `VerifyMinimapGuidance <baseline.swf> <candidate.swf>`.
The latter checks the complete new model, HUD and CommonMap classes, exact native
assets, and raw bytecode of all other native class bodies. It identifies methods
by qualified traits rather than mutable method table indices. The generic MapMenu gate intentionally refuses a mixed HUD
ABC; do not treat that refusal as a successful minimap gate.

Root's next native steps remain separate: compile the composed route bridge plus
`planner_minimap_guidance.ws` with `planner_ground_guidance.ws`, its actual
endpoint/search/bridge dependencies, and the shared preference source; import the new minimap SWF with the official tool into a
private output; verify imported bytecode/assets before any clone-only staging.
The original project/resource must remain hash-protected.

Native acceptance must check the local line's actual pixels, rotation/zoom,
viewport edge clipping, native marker/breadcrumb coexistence, preference disable,
world/HUD rebuild and interior clearing. Full itinerary, all floors, other UI
mods, native direction artwork/fit and ground/world trail remain separate
data or runtime gates. This implementation does not create a world-space trail.

The native HUD tick reads `TravelerGroundGuidanceRead()` every quarter-second
when guidance is enabled. That game-owned snapshot outlives MapMenu, but each
read checks the exact objective, native marker, world/checkpoint, living actor,
15-second expiry, 0.75-metre corridor adherence, and current native navigation.
Only the original accepted XYZ is published. The adapter checks the snapshot's
pure `TravelerGroundGuidanceIntent(serial)` after every native/Flash getter,
immediately before committing its owned publication. An inactive result clears
only the previously published ground serial. A new search retires the old route.
The legacy diagnostic publisher remains a separate explicit source and does not
gain content-visit or itinerary authority from this handoff.

Native event wrappers require the shipped event's implicit boolean return type.
For this `OnTick(timeDelta : float)` wrapper, omit an explicit `: bool`, call
`wrappedMethod(timeDelta)` exactly once, and return its result. The raw-source
regression checks this declaration before JavaScript test lowering. The initial
official compiler rejection is retained in completion-integration-v1 evidence;
portable source checks do not replace a successful native compile.
The configured Flash event also has an implicit boolean result, despite its
annotation `: void`: early rejection returns `false`, successful setup returns
`true`. Bare event returns were rejected by the next official compile and are
covered by a second raw-source regression. Ordinary void functions retain their
normal bare returns.

The repaired native publisher `fd00234a...` is included in the archived 37-source
native compile, which exited zero with no script/compiler errors. That receipt
also contains unrelated engine asset assertions and warnings; it is not a
warning-free or gameplay/rendering result. The locally compiled minimap v10
artifact separately fixes variable-length input array iteration: it captures
row/point bounds, performs bounded copies, and verifies every input array's final
size before accepting the snapshot.
