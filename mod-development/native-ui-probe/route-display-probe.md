# Isolated full-map route display probe

Status: 16 offline geometry and lifecycle checks pass. The private candidate compiled with FFDec and imported with the official REDkit tool, both exit 0. The asset check preserves all non-code tags and matches cooked bytecode. Native display and the explicit driver remain unverified. The deployed planner is unchanged.

Build receipt: `docs/reviews/feasibility-evidence/native-route-display-probe-build.json`.

The fragment draws an explicitly supplied, owned fixture polyline on the full hub map. It preserves original XYZ in its private copy and projects XY only. It does not calculate a route, establish ground height, or call native tracking, journal, or save APIs.

## Private composition seams

Append `source/PlannerRouteDisplayProbe.as.inc` inside a **private copy** of `MapMenu`. Required stock imports are `Sprite`, `Event`, `Point`, and `Rectangle`; current `source/ui/MapMenu.as` already has them. Keep every existing planner method unchanged.

| Existing method | Probe hook |
| --- | --- |
| `SetMapSettings(...)` | After `mcHubMap.SetMapSettings(...)`, call `trpConfigureMap(mapSize, textureSize, imagePath);` |
| `setCurrentArea(areaId)` | Before the native body, call `trpInvalidateMap();` |
| `ReinitializeMap()` | Before the native body, call `trpInvalidateMap();` |
| `closeMenu()` | Before native close dispatch, call `trpClose();` |

Compile this private candidate using the existing isolated AS3 verification pipeline and its original native dependencies. Record the fragment SHA256, composed-source SHA256, compiler result and output SWF SHA256. Do not change `compose.py`, deployed `MapMenu`, map resources, or the game to perform this check.

`expectedArea` is the exact `imagePath` supplied by native `SetMapSettings`, originating from `CR4MapMenu.GetShownMapName()` and `CCommonMapManager.GetMapName(m_shownArea)`. It is not a world path, CName, displayed localized map title, or player position.

Settings establish a new positive generation. Current-area changes, reinitialization and close clear the overlay and invalidate configuration. A fresh native `SetMapSettings` is required before accepting another route. Native same-area reinitialization can occur without new settings; this probe deliberately remains unavailable in that case. A private driver must not manufacture settings to bypass it.

## Explicit fixture call

Only a private verification driver may call this API after settings and native loading have completed:

```as3
var generation:int = GetTravelerRouteProbeGeneration();
SetTravelerRouteProbe(verifiedFixturePoints, verifiedMapImageKey, generation);
// Each point: {x:Number, y:Number, z:Number, source:"the-traveler-owned-fixture"}
// Remove only the owned route:
ClearTravelerRouteProbe();
```

Supply 2 to 64 points with finite numeric XYZ and absolute coordinates at most 1,000,000. Preserve coordinates captured or verified through the owned native probe; record the private fixture hash and its native map-image key. The point marker is a schema requirement, not proof of provenance. No fixture loading, event registration, menu action, or native adapter is included.

## Grounded display seams and verification

Stock `HubMap.WorldXToMapX/WorldYToMapY` use `2 * textureSize / mapSize`, with negative Y. The fragment uses `mcHubMap.mcHubMapZoomContainer.mcHubMapContainer.localToGlobal(...)` and its own overlay's `globalToLocal(...)` for the actual pan, zoom and parent transforms. Stock `HubMap` stores map size as an integer; the probe uses the same conversion.

The owned noninteractive Sprite is inserted immediately before the stock `mcHubMapPinContainer`, only when that container has the expected direct parent. The probe owns a separate mask derived from `mcVisibleArea.getBounds(ownedOverlay)`. It never replaces a native mask, clears native graphics, removes native pins, or removes another listener. Each frame transforms at most 64 vertices; unchanged geometry skips graphics redraw. Invalid replacement data clears the old owned overlay.

```bash
python3 mod-development/native-ui-probe/test-route-display-probe.py
```

The 16 offline checks execute the actual fragment with affine display-tree and graphics boundaries stubbed. They cover conversion, Y direction, transformed pan/zoom, fixture validation, stale generation/key rejection, layer/mask ownership, bounded redraw and cleanup. They do not verify native timeline hierarchy, Flash mask rendering, Scaleform compatibility, or an in-game route display. Those remain explicit private runtime checks operated by the user.
