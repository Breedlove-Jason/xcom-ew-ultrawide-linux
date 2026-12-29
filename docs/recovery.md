# Recovery and troubleshooting

**Close Enemy Within and its launcher before changing files.** Pause any Steam download for the game. If you selected a library explicitly, include the same `--game` argument throughout.

## What does the installer see?

```sh
python3 xew.py check
```

| Result | Next step |
| --- | --- |
| Unmanaged, five packages and three size files | Confirm that the stock game launches. Run `prepare` or `install`. |
| Unmanaged, five packages and no size files | If this is a working manual fix with backups, use [adopt](adopt.md). Otherwise establish a clean installation first. |
| `original` | All eight managed files match the original snapshot. You can launch or run `install`. |
| `patched` | The five UPKs match the patched snapshot and their size files are absent. To undo it, run `restore`. |
| `mixed` | The files match known versions individually but the set is inconsistent. Run `restore` before launching. |
| Missing package, unfamiliar change or damaged snapshot | Stop. Save a separate copy of the game directory and snapshot. Identify updates, other mods or a moved library before overwriting anything. |

### Enemy Within closes right after launch

1. Confirm you launched **Enemy Within**. The base game uses different packages and may still work.
2. If managed, run `python3 xew.py restore`. Check that the stock game launches.
3. For a manual installation, examine the **three exact sidecars** listed in [How it works](how-it-works.md). An unpacked package paired with its old size marker caused this symptom during our test. Never delete every size marker in the folder.
4. If the original game still crashes, investigate the base installation first. The last lines of the native game log may help.

```sh
tail -40 "$HOME/.local/share/feral-interactive/XCOM/XEW/Logs/Launch.log"
```

That is the path on the tested native Steam system. Other installs may use a different data directory. An abrupt log ending is inconclusive.

### Steam verified or updated the game

If `check` reports `original`, Steam restored the same files and `install` can reuse your verified snapshot. If files are unfamiliar, **do not force an old patch onto a new build**.

Preserve existing mods and the old snapshot separately. If needed, use Steam’s installed-file verification to restore stock files. This may overwrite other mods. Verify stock gameplay. To create a new baseline, move the old snapshot directory printed by `check` to a separate safe location, then run `check` and `prepare` again. Keep the old snapshot until the new installation works. A moved library also changes the snapshot key.

### Compiler or patch failed

`prepare` leaves live packages untouched. Look at the terminal output and the local logs directory printed during preparation. If you see a source mismatch, start with a fresh checkout. Do not bypass the five-target or twenty-write checks. Test a clean copy of the game before reporting a failure. For permission errors, use the account that owns the Steam files. Avoid `sudo`.

### Emergency manual recovery

If you cannot run the installer, open the snapshot directory it printed. The `original` subfolder contains five UPKs and three matching size files. Check them against `manifest.json` using `sha256sum`. Only with the game closed, a verified matching backup and a separate copy of the current files, copy those eight originals together back into `xew/xcomgame/cookedpcconsole`. Keep all unrelated files intact. A partial restore may crash. If originals are missing or damaged, use Steam verification after preserving other mods.

The installer stages files before changing the game. It attempts rollback on normal exceptions and Ctrl+C. The eight operations cannot be atomic as a group. After a hard stop or power loss, run `check` before launch. Never post your snapshot, game files, uninstall scripts, full logs or crash dumps publicly.
