# What has been tested

## Gameplay evidence

| Configuration | Method | Result |
| --- | --- | --- |
| Garuda Linux, KDE, native Steam runtime, NVIDIA RTX 3080 Ti, 5120 × 1440 (32:9), Enemy Within | Manual procedure using UPKUtils 7.3, GCC 16.2 and Sparq’s 3.2.0 patch | Player confirmed the first tactical mission completed and barracks worked on December 29, 2026 |
| Automated installer on a real Steam copy | Awaiting independent playtest | Please report results |
| 3440 × 1440 (21:9) | [Upstream patch testing](https://github.com/sparqle/XComEW-Ultrawide-Fix/tree/39fc3763f8e7f4b911ea6e1c071cde66761d23d6/mods/Ultrawide-resolution-fix) | Linux installer validation welcome |

The bundled GitHub patch was compared with the player's tested file. All nonblank, non-comment instruction lines matched after normalizing line endings. The upstream release has extra comments. Game packages and account data are never part of the test suite.

## Reproduce the automated tests

Run from the repository root as an ordinary Linux user with Python 3.9+, GCC and G++.

```sh
sha256sum --check vendor/SHA256SUMS
python3 -m unittest discover -s tests -v
```

The tests use disposable directories. Two intentional failure tests print a rollback notice. The native integration test compiles both real tools, generates synthetic data in both compression formats, runs a dummy patch with 20 writes, and compares restored files with the original bytes. It cannot test game-specific objects or display behavior without the game.

## Player checklist

1. Confirm that stock Enemy Within reaches the menu. Record your native resolution, desktop scaling, GPU and distro.
2. Run `check`, `prepare` and `install`. Confirm `check` reports `patched`.
3. Launch at native resolution. Check the HQ menu, facility view, barracks, soldier loadout and centered confirmation dialogs.
4. On a mission, test selections near both screen edges and verify that health bars and damage numbers follow units. Complete a mission and return to HQ.
5. If testing recovery, close the game and launcher. Run `restore`, confirm `original` and check stock launch. Run `install` to return to the verified patch.
6. Share only what you tested using the display compatibility issue template. Please do not post personal paths, logs or game files.
