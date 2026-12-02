This candidate reads the installed game’s cache metadata and extracts only the two named human footprint texture entries. It installs no DLL, alters no game/runtime/project file, and does not launch an editor or WCC. Root must execute the frozen package with an explicit fresh UTC cutoff. A started marker, each cache receipt, and every payload use CreateNew; an interrupted operation requires a new package/UUID.

The native uncook trial returned exit 0 but left both cooked textures at 1,354 bytes. Its native warnings say “Failed to find texture caches” and report each exact cached texture missing. The archived native log is `/mnt/data/user/agent-state/the-traveler/footprint-uncook-native-20261009-v2/logs/two-footprint-uncook-stdout.txt`. Exit 0 therefore did not establish full texture recovery.

The parser follows the pinned WolvenKit-7 source at commit `c3c1c2028177de37c97a2706412b499a5c04cbf4`: [Texture_Cache.cs](https://github.com/WolvenKit/WolvenKit-7/blob/c3c1c2028177de37c97a2706412b499a5c04cbf4/WolvenKit.Cache/TextureCache/Texture_Cache.cs) and [CR2WReaderExtensions.cs](https://github.com/WolvenKit/WolvenKit-7/blob/c3c1c2028177de37c97a2706412b499a5c04cbf4/WolvenKit.CR2W/CR2W/CR2WReaderExtensions.cs). Footer version 6, 52-byte rows, page/table boundary, end-of-name offsets, exact keys and texture shape are required. Other layouts stop or return unsupported evidence. The actual installed cache version, filename and offset convention remain unobserved until this trial. The footer checksum and whole cache hash are not certified.

The source scan stays under fixed installed `content/content0`: at most 32 directories, 1,024 entries and 32 `.cache` files, using lazy enumeration. Native reads total at most 128 MiB, admitted metadata is at most 64 MiB per cache, each read is deadline-fenced in 32 KiB blocks, and only two exact entries/eight compressed packets can be published. Multiple copies of either selected key require an explicit priority review rather than arbitrary selection. File metadata, footer, metadata hash, selected rows and selected packet hashes are reobserved. These observations are not an atomic filesystem snapshot.

The actual keys are `569c9fec` (left) and `4838523b` (right), computed from backslash depot names. Each entry must contain the exact 256×256 BC1, nine-level chain: 32,768 + 8,192 + 2,048 + 696 decoded bytes. Offline `decode.py <downloaded package> --output <new directory>` bounds zlib output and rejects concatenated/trailing/incomplete streams. The final 696 bytes must match the archived original XBM after its pinned SHA and CR2W header/table/chunk CRC checks. It emits full BC1 and DDS candidates with provenance receipts. This does not prove a native texture parser, authorial authenticity of upper mips, cook or render.

Prepare and local checks:

```sh
python3 prepare.py --output /tmp/witcher-audit/<new-cache-operation>
python3 test-cache.py
python3 test-prepare.py
```

Run the package’s `test-native.ps1` first with its exact reader hash, `synthetic.cache`, and a new owned fixture directory. The ten checks execute the actual C# reader; they include unknown layout, malformed headers, mip-offset drift, cutoff rejection and typed payload-path serialization. Linux tests use C# language version 5 and the PowerShell SDK host. Windows PowerShell 5.1 and actual installed cache reads remain native gates.

The next shipping steps are bounded: recover the two actual cache entries; validate all eight packets and original resident tails; supply the two authenticated full chains to the official texture/resource import or cook path after its supported arguments are established; finish the existing chimney-smoke material dependency closure; then parse/cook the exact two owned footprint templates and mist resource. The current asset candidates are `/tmp/witcher-audit/world-route-assets-parser-v2-native-entity`, authoring source is `prepare-world-trail-assets.py`, and the Selected-only product service is `/tmp/witcher-audit/world-route-selected-product-v2-depot-path`. Preserve those freezes and regenerate a new asset package once the texture/dependency inputs are proven.

Finally root must observe native spawn/render and lifecycle cleanup in the protected Selected-origin trial. The product service’s `nextContentVerified`/`NextContentIntent` gates must remain attached to the actual first remaining Selected activity. Arbitrary Known corridors remain diagnostic. Current candidate output is not evidence of native trail visibility, surface fit, save exclusion or player-facing route completion.
