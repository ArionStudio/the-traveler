# Owned AVM2 bytecode gate

Run this gate on the exact SWF or GFX candidate before importing it into REDkit. Successful ActionScript compilation alone did not catch the malformed `TravelerManualSelection` constructor in the cold-14 candidate.

```bash
python3 mod-development/native-ui-probe/verify-owned-bytecode.py \
  --artifact /path/to/panel_worldmap.candidate.swf \
  --map-prefix wm --map-prefix wj --map-prefix wp \
  --map-prefix ConfigureTravelerJournalBrowser \
  --map-prefix RefreshTravelerJournalBrowser
```

The command prints a JSON receipt with artifact, validator, and compiler-library hashes. It exits nonzero for a structural failure. It uses the existing FFDec JAR at `/tmp/witcher-audit/ffdec/ffdec-cli.jar`; pass `--jar` to select another existing copy. Java and `javac` are required. Nothing is downloaded or deployed, and Flash code is never executed.

By default, the gate checks every emitted body in the ABC containing `TravelerJournalBrowser` and `TravelerManualSelection`, including initializers and closures. The optional MapMenu prefixes add its initializer, matching owned methods, and their referenced closures. Other stock classes are outside the gate. Mixed support ABCs require an explicit class scope rather than silent exclusion.

The reachable control-flow checks cover operand-stack underflow and declared maximum, compatible branch merges, instruction-boundary destinations, local-register bounds, captured and local scope bounds, and exception handlers. Handler entries receive one operand and zero local scopes while retaining captured outer scopes, following the [Adobe AVM2 verifier](https://github.com/adobe/avmplus/blob/master/core/Verifier.cpp). Exceptional edges are conservative: every reachable protected instruction can enter its handler. This may reject specialized otherwise valid bytecode.

The gate does not check AVM2 value or trait types, complete class-initialization semantics, native Scaleform behavior, layout, or rendering. A passed receipt permits the next native test; it does not replace that test.

Run the emitted-code regression cases with:

```bash
python3 mod-development/native-ui-probe/test-bytecode-structure.py
```

The tests compile the actual owned support sources and mutate private emitted bytecode. Optional `--old-artifact` and `--repaired-artifact` arguments also check the captured failing and repaired candidates, including the owned MapMenu scope. The cold-14 constructor fails at byte offset 3: `setproperty` needs two operands but only one is present. The explicit-constructor repair passes the captured 146-body structural scope; native acceptance remains a separate receipt.
