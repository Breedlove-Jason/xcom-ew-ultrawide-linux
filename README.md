# XCOM: Enemy Within ultrawide fix for native Linux

Play on a 32:9 display with a wider tactical view and correctly aligned mouse input. This installer applies **[Sparqle’s ultrawide fix](https://github.com/sparqle/XComEW-Ultrawide-Fix) v3.2.0** to the native Linux version of Enemy Within. It preserves the original packages and handles the three compression files that caused a launch crash in our test.

**5120 × 1440 · Garuda Linux · Native Steam**<br>
A player completed the first mission and tested the barracks using the manual procedure automated here. The installer has separate [automated tests](docs/testing.md). Reports from 21:9 players are welcome.

[Install](#install) · [Already patched?](docs/adopt.md) · [Restore](#restore) · [Startup crash](docs/recovery.md) · [How it works](docs/how-it-works.md)

![Field-of-view diagram showing 1280 extra horizontal pixels on each side of a 2560 by 1440 viewport](docs/field-of-view.svg)

## Before you start

- Launch **Enemy Within** once and confirm it works. Exit the game and launcher. Let Steam finish any updates.
- Use the native Linux port with its lowercase `xew` folder. This installer targets unmodified Enemy Within. It does not target Enemy Unknown alone, XCOM 2, Proton, Windows or mod stacks such as Long War.
- Use your regular Steam account on Linux. Keep a separate backup of any existing mods. The installer only manages five game packages and their size files. It leaves saves and graphics settings alone.
- Have Python 3.9+ and GCC with G++ available. Check with `python3 --version`, `gcc --version` and `g++ --version`. On Garuda or Arch the packages are `python` and `gcc`. On Debian or Ubuntu use `python3`, `gcc` and `g++`.

The patch, tool sources and licenses are included. Once you have the repository and compiler, installation runs offline. No Nexus account, Wine, CMake, Python packages or separate GUI patcher required.

## Install

Use **Code → Download ZIP**, extract it, and open a terminal in the folder containing `xew.py`. Or clone it with Git.

```sh
git clone https://github.com/Breedlove-Jason/xcom-ew-ultrawide-linux.git
cd xcom-ew-ultrawide-linux
```

**1. Check the detected game path.** This command only reads the installation.

```sh
python3 xew.py check
```

Expect five packages and three size files on a fresh installation. If you already have a working manual fix, [register it without reinstalling](docs/adopt.md).

**2. Install.** Keep the launcher closed. The first run builds the two programs locally, backs up the originals, decompresses copies and checks that the patch made 20 writes across five files. Read the path and type `yes` to replace the game files.

```sh
python3 xew.py install
```

Want to stop before any game changes? Run `python3 xew.py prepare` instead. You can review the local snapshot before running `install`.

**3. Play.** Launch Enemy Within from Steam and select your monitor’s native resolution in the game. Visit the barracks, then try a tactical mission. Hover a tile at each edge and check that the cursor, selection and health bars line up.

### Extra drives or multiple copies

If automatic detection fails or picks the wrong library, pass the same `--game` option to **every command**. Replace the example path with your library, game root or `xew` directory. Quoted paths work with spaces, in Fish and Bash.

```sh
python3 xew.py check --game "/mnt/Games/SteamLibrary"
python3 xew.py install --game "/mnt/Games/SteamLibrary"
```

## Restore

Close the game and launcher. Use the same account and game path.

```sh
python3 xew.py restore
python3 xew.py check
```

Expect `Status: original`. This returns all five original packages **and the three matching size files**. Run `install` to switch back to the verified local patch. Repeated installs do not stack patches.

> Keep the directory printed after **Local snapshot**. Deleting the downloaded repository does not uninstall the patch. If Steam changes files, read [Recovery](docs/recovery.md) before doing anything else.

## Help test another display

If this worked on your setup, a star helps others find the project. A [compatibility report](https://github.com/Breedlove-Jason/xcom-ew-ultrawide-linux/issues/new?template=compatibility.md) with your resolution, distro and the screens you actually tested is even more useful. See [Contributing](CONTRIBUTING.md) for tests and privacy guidance.

## Credits and licensing

**Sparqle (Sparq)** wrote the camera and UI fix. **wghost** created UPKUtils. **Markus F. X. J. Oberhumer** wrote miniLZO. The Linux installer and field testing are by **Breedlove-Jason** and contributors.

[Source revisions and third-party licenses](THIRD_PARTY.md) · [Installer license](LICENSE) · [Release notes](CHANGELOG.md)

Unofficial community project. XCOM and related names belong to their respective owners. No game assets, saves or prebuilt game packages are included.
