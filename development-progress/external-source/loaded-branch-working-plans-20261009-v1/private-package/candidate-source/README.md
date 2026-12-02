# Route-change Map view candidate

Private implementation, 9 October 2026. Linux compilation and source tests are separate from native installation and game acceptance.

The Selected pane shows the latest observed guidance change. **Affected stops** expands the cause and the previous/destination names; **Hide affected stops** restores the ordinary information text. The expanded view uses the existing 320-pixel information area and abbreviates long native titles to 64 UTF-16 units. **Refresh changes** queues a read for the next frame. A fresh deferral snapshot triggers one automatic read. A failed read does not repeatedly retry.

| Accepted requirement | This candidate | Still missing |
| --- | --- | --- |
| Compact Map explanation and expandable affected stops | Actual selected-guidance completion, unavailable stop, reconciled order, geometry refresh, or guidance-stop reason; exact ID-pair name lookup | Native visual and interaction acceptance |
| Notice-board quests, out-of-order completion, availability/cutoff, actual/planned choice changes | Only events already emitted by the reviewed successor producer | Broader cause producers, verified cutoff integration, choices and notice-board provenance |
| Independent cutoff warnings | No alert state, switches, journal progress, membership, tracking or geometry writes | Whole-mod verified cutoff coverage remains separate |
| Localization | 19 keys in all 17 native language slots; native DB version lookup and old-row preservation tested | Human language review, Arabic/CJK font/layout and spoiler review |

The displayed history is a session observation, not persisted save history or route authority. Within an unchanged checkpoint scope, Refresh is explicit. The native ring retains 16 observations; this compact view expands only the latest affected pair. Unknown names receive a localized unavailable label; stable IDs are never displayed as names.

## Source and composition

- `PlannerRouteChanges.as.inc` supplies read lifecycle, correlation, renderer and pointer callbacks.
- `TravelerRouteChanges.as` is byte-identical to the reviewed `route-changes-v1` model.
- `planner_route_changes.ws` changes only the old prototype's grouped `@addField` declaration into individually annotated fields. Native function bodies are unchanged.
- `compose.py` requires the assembled checkpoint/deferral Map. It changes only the listed init/reset/dispose, drawing and action-registry methods. Existing input key handlers and bindings remain byte-identical. The two new actions use the existing focus navigation and confirm behavior.
- `prepare-localization.py` opens the source database read-only and writes a new `/tmp` database. All original language, key and text-version rows are preserved.

The frozen baseline is `/tmp/witcher-audit/journey-ground-window-deferral-persistence-20261009-v1`. Preparation preserves its 54 native scripts byte-for-byte and adds the route-change script as number 55. This includes the reviewed successor/search/selected-origin producer chain, declaration repair and persistence probe repair. It preserves the preset menu SWF and preset config files. The **top-level** `LocalEditorStringDataBaseW3_UTF8_mod.db` is the new merged database; the archived database inside `presets-integration` is lineage, not the installation target.

```bash
python3 mod-development/native-ui-probe/candidates/route-changes-ui-v1/test-ui.py --mutations
python3 mod-development/native-ui-probe/candidates/route-changes-ui-v1/test-localization.py
python3 mod-development/native-ui-probe/candidates/route-changes-ui-v1/prepare-private.py --out /tmp/witcher-audit/route-changes-ui-NEW
```

Preparation compiles the actual combined Map and added support ABC using FFDec, then checks stack/scope structure, existing editor closures, native asset preservation, all prior support ABCs and all unlisted named bodies. These checks do not prove AVM2 type correctness or game behavior.

## Native handoff

1. Reconcile the new package with root's latest installed source/artifact manifest. Do not overwrite later run/library or route work with this archived baseline.
2. Compile the exact 55 staged scripts with official WCC, import the candidate Map into the clone, and repeat serialized ABC/preservation checks against the import output. The menu and preset files require no change.
3. Install through the existing guarded compare-and-swap path, using the new top-level merged localization database. Retain rollback artifacts and the native receipt.
4. Cold-start the clone. Exercise Selected guidance completion and unavailable/no-pin outcomes, refresh, expand/collapse and exact title rendering. Check ordinary list/details restoration, existing keyboard/controller focus, menu close/reload invalidation and absence of routine HUD messages. Verify long translated names and Arabic/CJK layout at supported resolutions.

No Windows operation is performed by this candidate's preparation tools. The canonical route-change requirement remains incomplete until its missing producers and native acceptance are delivered.
