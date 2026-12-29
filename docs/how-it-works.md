# How the Linux fix works

A successful patch log only proves the patcher wrote data. During testing, Enemy Within quit even with freshly decompressed **unmodified** files. A controlled launch test isolated a second variable.

| Packages in the native Steam installation | Original matching size files | Observed result |
| --- | --- | --- |
| Original | Present | Launched |
| Ultrawide patch | Present | Quit at startup |
| Decompressed with no patch | Present | Quit at startup |
| Decompressed with no patch | Set aside | Launched |
| Ultrawide patch | Set aside | First mission completed and barracks tested |

The three files ending in `.uncompressed_size` accompanied fully compressed packages. After decompression, the native game needed the matching markers out of the directory. This behavior is also documented in the [Linux XCOM modding discussion](https://forums.nexusmods.com/topic/1829365-modding-xcom-under-linux/page/3/). No download is required there.

## Exactly what changes

All paths are relative to `XCom-Enemy-Unknown/xew/xcomgame/cookedpcconsole`. Names are case-sensitive.

| Package | Related change | Original companion restored on uninstall |
| --- | --- | --- |
| `engine.upk` | Camera field of view | `engine.upk.uncompressed_size` |
| `xcomgame.upk` | Input coordinates and floating information | `xcomgame.upk.uncompressed_size` |
| `xcomstrategygame.upk` | HQ interface and facility view | `xcomstrategygame.upk.uncompressed_size` |
| `uicollection_common_sf.upk` | Dialog placement | None |
| `uicollection_strategy_sf.upk` | Strategy interface | None |

The supported layout is intentionally narrow. A different combination of fully compressed headers and sidecars should be investigated separately. No folder-wide cleanup is performed.

## Installation sequence

1. Detect Steam libraries or resolve a specified installation. Check filenames, package signatures, layout and bundled source digests. These structural checks cannot authenticate a game installation. Use trusted, unmodified Steam packages.
2. Save byte-verified copies of the original five UPKs and three sidecars outside Steam.
3. Compile just `DecompressLZO` and `PatchUPK` from pinned source. The build uses GCC and GNU C++14 with explicit `cstdint` and `cstring` includes for newer compilers.
4. Decompress copies. Lowercase only `UPK_FILE` target values in a temporary copy of the patch. Keep game object names and the upstream file intact.
5. Require successful native tool exits, all five targets, 20 reported writes, and a changed digest for every package. Record both complete sets in a private manifest.
6. Recheck the live installation, stage replacement and rollback copies on the game filesystem, then switch files and verify every digest. The three backed-up markers are absent in the patched state and present in the original state.

A per-directory lock prevents concurrent installer runs. The process check is best effort. Steam and other tools do not honor the lock, so close the launcher and wait for updates to finish.

## Local data and reproducibility

Snapshots live under `$XDG_DATA_HOME/xew-ultrawide/<path-key>`, normally `~/.local/share/xew-ultrawide/<path-key>`. The key depends on the resolved game directory. A sibling `<path-key>-logs` directory records native tool output. The installer never uploads these files.

The script has no network or package-manager step. To review the tools directly, run `python3 native.py` to build both in `build/`. The installer always builds its own fresh copies for a new snapshot. See [third-party sources](../THIRD_PARTY.md) and [tests](testing.md).
