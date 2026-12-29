# Keep a working manual installation

Use `adopt` if you already tested Sparqle's v3.2.0 patch manually on native Linux. This command makes a private snapshot. It **never patches, restores or writes to the game**. It requires your original game backup and your previously tested patched packages. No compiler is needed.

## Original walkthrough layout

Close the game and launcher. If your original backup is `xew-backup` directly inside the Steam library and the working patched copies are in `~/XCOM-Ultrawide/testing/decompressed`, specify your library path.

```sh
python3 xew.py adopt --game "/mnt/Games/SteamLibrary"
python3 xew.py check --game "/mnt/Games/SteamLibrary"
```

The result should say `Status: patched` and confirm verified checksums. Save the path marked **Local snapshot**. Your current game is ready to play.

## Custom layout

```sh
python3 xew.py adopt --game "/mnt/Games/SteamLibrary" --originals "/mnt/Backup/xew-backup" --patched "$HOME/XCOM-Ultrawide/testing/decompressed"
```

- `--originals` points to the saved copy of `xew` containing `xcomgame/cookedpcconsole`, including the original three size files.
- `--patched` points directly to the five tested patched packages, **not** the clean decompressed copies.
- The installer compares your live packages to the tested copies and checks the structure of the original backup. It cannot establish the history of an arbitrary backup. Only use your own known-good pair.
- Once adopted, use `check`, `restore` and `install` with the same `--game`. No further backup arguments are needed. An existing snapshot is verified and never silently replaced.

Keep the full original backup and old testing directory until you have independently confirmed recovery. The smaller managed backup covers the eight files involved in this fix. It does not back up the entire game, other mods or saves.
