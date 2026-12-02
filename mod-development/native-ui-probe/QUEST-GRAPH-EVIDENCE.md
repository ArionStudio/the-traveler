# Native quest authoring evidence

`quest_graph_evidence.py` extracts bounded source records from a hash-pinned native `.w2phase`, `.w2quest` or `.w2scene`. It reuses the existing CRC-checked CR2W159–163 reader. The extractor has no native execution, story mutation, save access or live planner installation path.

The private actual-source run is `/tmp/witcher-audit/quest-graph-authoring-evidence-v1/report.json`. Fourteen of fifteen archived official REDkit resources passed the strict reader. They yielded 499 journal setter nodes, 109 structural guard-to-Failure paths and four scene choice groups. The Triss default scene failed its name FNV check and remains unavailable. The source manifests do not establish identity with the current installed game build.

## What the records establish

| Output | Exact source evidence | Authority still required |
| --- | --- | --- |
| Directed connections | Native socket indices, block indices, explicit `LSD_Output`, mirrored connection aliases | Omitted input direction is recorded separately. Specialized cut-control sockets are excluded from ordinary failure traces. |
| Journal setters | Original GUID chain, native journal resource import, incoming socket names | Actual activation, setter semantics and native current-save status. A whole-quest Failure target is not an objective prerequisite. |
| Fact guards and authored writes | Original fact ID, explicit value/operator properties and owning node index | Omitted query defaults, operation/lifetime semantics, activation and measured outcome observations. Zero or absence is not an opposite decision. |
| Scene choices | Exact owned choice/line indices, localized string IDs and original link properties | Whether a choice is consequential, which option was actually selected, and its stable outcome predicate. Dialogue text is not parsed into a decision. |
| Failure traces | At most eight explicit edges from a guard to a Failure socket | Phase scheduling, joins, imported phases, scripts, warning lead time and a safe interception point. |

Every result explicitly retains unknown prerequisite coverage, empty certified prerequisite/outcome/cutoff rules, and false runtime verification. Supported property types are decoded exactly. Other properties retain their type, length and SHA rather than guessed values. Invalid CRCs, pointer classes, duplicate properties, ambiguous directions, cyclic journal paths and malformed choices fail or remain explicitly unavailable. An unsupported resource is never promoted to an empty complete catalogue.

## Authoring and native validation

The minimum usable rule begins with an exact resource SHA, node index/GUID, journal target chain and explicit condition properties. Join this evidence to the native journal catalogue through GUIDs and resource paths. Resolve runtime objective tags separately; do not turn node order or parent journal order into a dependency.

For a decision predicate, audit the actual fact query operator, value, validity and negative/absence meaning. A native read must capture the current load generation and checkpoint revision before querying, reread its context afterward, and publish true, false or unknown separately. Compare paired native states for the actual options before treating the predicate as historical-choice evidence. Loading an earlier save must discard later observations.

For a cutoff rule, first prove the phase is active and identify the impending transition before its Failure setter runs. A distance/death guard in an escort phase is not a global deadline. Validate a timely native trigger separately from eventual journal failure; polling a completed failure cannot supply a pre-loss warning or detour.

For a mandatory prerequisite, the whole supported activation subgraph and all alternative/parallel/imported paths need an audit. A structural path through one guard supplies candidate evidence, not proof that every valid completion traverses it. Only a separately verified mandatory-AND catalogue may feed `TravelerJourneyPlanner` or eligibility metadata. This extractor deliberately supplies no such authority yet.

The exact archived mq3005 graph contains guard186 and a path to whole-quest GUID `6ef66a4f4a74160d9d1b88bf4891a5c4` through the Failure setter. Its actor distance condition and killed-actor fact are source-visible. The Lambert scene contains choice37 with native line1035491. These are concrete validation fixtures; neither is a current-save observation or a certified routing rule.

## Use and bounds

```sh
python3 mod-development/native-ui-probe/quest_graph_evidence.py \
  --source /private/native/quest.w2phase \
  --relative quests/path/quest.w2phase \
  --sha256 EXACT_ARCHIVED_SOURCE_SHA256 \
  --output /tmp/new-quest-authoring-evidence.json
python3 mod-development/native-ui-probe/test-quest-graph-evidence.py
```

The CLI refuses an existing output and requires a regular bounded source with its exact SHA. It reads at most16MiB, at most32,768 native exports, 256 fields per supported node and 4,096 pointers per decoded array. It limits journal paths to32 nodes, failure paths to8 edges, reverse search to4,096 processed and queued entries combined and traces to512. It checks this budget before adding each predecessor and rejects oversized evidence instead of returning truncated paths. The source stays unchanged, and proprietary raw resources are not copied into the repository or generated report.

The source tests exercise CRC-checked binary fixtures, invalid pins/paths/CRCs, mirrored and specialized connections, native GUID/import identity, choice ownership, cyclic pointers, field/array/string bounds, unknown query defaults and actual CLI no-overwrite behavior. Genuine mq3005 and Lambert resources are tested when the private archives are available. Native semantic coverage, current-build identity, event timing and actual prerequisite certification remain pending.
