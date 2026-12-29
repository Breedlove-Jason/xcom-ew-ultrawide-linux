#!/usr/bin/env python3
"""Reversible native Linux installer for Sparqle's Enemy Within ultrawide fix."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import native

VERSION = "1.0.0"
PACKAGE_DIR = Path("xcomgame/cookedpcconsole")
STEAM_GAME = Path("steamapps/common/XCom-Enemy-Unknown/xew")
PACKAGES = ("engine.upk", "xcomgame.upk", "xcomstrategygame.upk",
            "uicollection_common_sf.upk", "uicollection_strategy_sf.upk")
SIDECARS = tuple(name + ".uncompressed_size" for name in PACKAGES)
FILES = PACKAGES + SIDECARS
PATCH = native.ROOT / "vendor/sparqle/Ultrawide-resolution-fix.txt"
PATCH_SHA = "f9d23c286aee919a14ba889fa7bbe2ec06d1a7ddafe7afaf7b7a4acee9a14303"
MAGIC = bytes.fromhex("c1832a9e")
BLOCK = bytes.fromhex("00000200")
UPK_VERSION = bytes.fromhex("4d03")  # 845
ORIGINAL = "original"
PATCHED = "patched"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def regular_file(path):
    require(not path.is_symlink() and path.is_file(), f"Expected a regular file: {path}")
    if path.name not in SIDECARS:
        require(path.stat().st_size > 0, f"Empty file: {path}")


def sha(path):
    regular_file(path)
    h = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def snapshot(folder):
    data = {}
    for name in FILES:
        path = folder / name
        if name in SIDECARS and not os.path.lexists(path):
            continue
        data[name] = sha(path)
    return data


def validate_headers(folder, compressed):
    for name in PACKAGES:
        path = folder / name
        regular_file(path)
        with path.open("rb") as f:
            head = f.read(16)
        full = head[4:8] == BLOCK
        require(len(head) == 16 and head[:4] == MAGIC and
                (head[4:6] == UPK_VERSION or full), f"Unexpected package format: {name}")
        # Fully compressed packages have a matching size file. The other
        # packages on the native release use internal compression instead.
        require((folder / (name + ".uncompressed_size")).exists() == full,
                f"Compression metadata mismatch for {name}. Check the original backup.")
        if compressed:
            require(full == (name in PACKAGES[:3]),
                    f"Unsupported original package layout: {name}. See docs/recovery.md.")
        else:
            require(not full, f"Still fully compressed: {name}")


def steam_roots():
    home = Path.home()
    for base in (home / ".steam/steam", home / ".local/share/Steam",
                 home / ".var/app/com.valvesoftware.Steam/.local/share/Steam"):
        yield base
        config = base / "steamapps/libraryfolders.vdf"
        if config.is_file():
            data = config.read_text(errors="replace")
            for value in re.findall(r'^\s*"path"\s+"([^"]+)"', data, re.M):
                if Path(value).is_absolute():
                    yield Path(value.replace("\\\\", "\\"))


def find_game(explicit):
    if explicit:
        root = explicit.expanduser().resolve()
        paths = [root / extra / PACKAGE_DIR for extra in (STEAM_GAME, Path("xew"), Path("."))]
        if root.name == "cookedpcconsole":
            paths.append(root)
    else:
        paths = [root / STEAM_GAME / PACKAGE_DIR for root in steam_roots()]
    found = {p.resolve() for p in paths if p.is_dir() and p.parent.parent.name == "xew"}
    require(len(found) == 1, "Expected one native Enemy Within installation. "
            "Use --game with your Steam library, XCom-Enemy-Unknown or xew directory.")
    game = found.pop()
    require(game.parts[-3:] == ("xew", "xcomgame", "cookedpcconsole"),
            "Expected the native lowercase xew/xcomgame/cookedpcconsole directory.")
    return game


def state_dir(game):
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    require(base.is_absolute(), "XDG_DATA_HOME must be absolute.")
    key = hashlib.sha256(os.fsencode(game)).hexdigest()[:20]
    state = base.resolve() / "xew-ultrawide" / key
    require(game not in state.resolve().parents and not state.is_symlink(),
            "Backup location must be separate from game files.")
    return state


def closed_game():
    # A best-effort guard, in addition to the explicit confirmation.
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            name = (proc / "comm").read_text(errors="replace").strip().lower()
        except OSError:
            continue
        require(not name.startswith(("xcomlauncher", "xcomew", "xcomeu", "xcomgame"))
                and name not in {"xcom", "xcom.sh", "xcom.exe"},
                f"Close the game and launcher first ({name} is running).")


def verify_vendor():
    entries = (native.ROOT / "vendor/SHA256SUMS").read_text().splitlines()
    require(len(entries) == 29, "Incomplete sources list.")
    for entry in entries:
        expected, relative = entry.split("  ", 1)
        require(sha(native.ROOT / relative) == expected,
                f"Bundled file differs from release: {relative}")


def patch_text():
    require(sha(PATCH) == PATCH_SHA, "Bundled patch differs from the pinned v3.2.0 file.")
    with PATCH.open(encoding="utf-8", newline="") as f:
        text = f.read()
    pattern = r"^(UPK_FILE[ \t]*=[ \t]*)(\S+)"
    targets = [name.lower() for _, name in re.findall(pattern, text, re.M)]
    require(sorted(targets) == sorted(PACKAGES), "Unexpected patch targets.")
    return re.sub(pattern, lambda m: m[1] + m[2].lower(), text, flags=re.M)


def run_tool(args, cwd, log):
    with log.open("wb") as stream:
        result = subprocess.run(args, cwd=cwd, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode != 0:
        tail = log.read_text(errors="replace")[-600:]
        raise RuntimeError(f"{Path(args[0]).name} exited {result.returncode}.\n{tail}\nLog: {log}")


def validate_log(text):
    touched = re.findall(r"^Package file: \./(\S+)", text, re.M)
    require(set(touched) == set(PACKAGES) and text.count("Write successful!") == 20,
            "Expected five package targets and 20 writes. Stopping before deployment.")


def patch_files(work, logs):
    verify_vendor()
    text = patch_text()
    tools = native.build(work / "tools")
    patched = work / PATCHED
    patched.mkdir()
    logs.mkdir(parents=True, exist_ok=True)
    for name in PACKAGES:
        print("Decompressing", name, flush=True)
        source = work / ORIGINAL / name
        run_tool([tools / "DecompressLZO", source, patched / name], work, logs / (name + ".log"))
        require((patched / name).stat().st_size > source.stat().st_size,
                f"Unexpected decompressed size for {name}.")
    validate_headers(patched, False)
    before = snapshot(patched)
    (patched / "linux.txt").write_bytes(text.encode("utf-8"))
    run_tool([tools / "PatchUPK", "linux.txt", "."], patched, logs / "patch.log")
    validate_log((logs / "patch.log").read_text(errors="replace"))
    for name in PACKAGES:
        require(sha(patched / name) != before[name], f"Patch left {name} unchanged.")
    print("Verified five modified packages and 20 writes.")
    # Keep only the managed files in the permanent snapshot.
    for extra in ("linux.txt", "linux.txt.uninstall.txt"):
        (patched / extra).unlink(missing_ok=True)
    shutil.rmtree(tools)


def copy_set(source, destination, expected):
    destination.mkdir()
    for name, digest in expected.items():
        shutil.copy2(source / name, destination / name)
        require(sha(destination / name) == digest, f"Copy verification failed for {name}.")


def prepare(game, state, adoption=None):
    """Publish a complete, verified backup before permitting any game writes."""
    require(not state.exists(), "An existing snapshot cannot be replaced.")
    original = game if adoption is None else adoption[0]
    source = snapshot(original)
    validate_headers(original, True)
    live = snapshot(game)
    if adoption:
        validate_headers(adoption[1], False)
        require(live == snapshot(adoption[1]), "Live files differ from your tested patch copies.")
    else:
        require(live == source, "Game changed during verification.")
    state.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    logs = state.with_name(state.name + "-logs")
    with tempfile.TemporaryDirectory(dir=state.parent) as tmp:
        work = Path(tmp) / "snapshot"
        work.mkdir()
        copy_set(original, work / ORIGINAL, source)
        if adoption:
            copy_set(game, work / PATCHED, live)
        else:
            print("Local logs:", logs)
            patch_files(work, logs)
        validate_headers(work / PATCHED, False)
        after = snapshot(work / PATCHED)
        require(all(source[k] != after[k] for k in PACKAGES), "An original package was unchanged.")
        require(snapshot(game) == live and snapshot(work / ORIGINAL) == source,
                "Files changed during preparation. No deployment made.")
        meta = {"schema": 1, "game": str(game), "source": "adopted" if adoption else PATCH_SHA,
                ORIGINAL: source, PATCHED: after}
        (work / "manifest.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
        work.rename(state)
    print("Saved verified original and patched copies outside Steam.")


def load_state(game, state):
    path = state / "manifest.json"
    regular_file(path)
    meta = json.loads(path.read_text())
    require(isinstance(meta, dict) and meta.get("schema") == 1 and meta.get("game") == str(game),
            "Invalid snapshot or mismatched game directory.")
    for label in (ORIGINAL, PATCHED):
        folder = state / label
        require(not folder.is_symlink() and snapshot(folder) == meta.get(label),
                f"Damaged {label} snapshot. No game files changed.")
        validate_headers(folder, label == ORIGINAL)
    return meta


def classify(live, meta):
    for label in (ORIGINAL, PATCHED):
        if live == meta[label]:
            return label
    for name in FILES:
        if live.get(name) not in (meta[ORIGINAL].get(name), meta[PATCHED].get(name)):
            raise RuntimeError(f"Unrecognized change to {name}. Refusing to overwrite it. "
                               "See docs/recovery.md.")
    return "mixed"


def swap(game, state, meta, target):
    """Stage beside the game for per-file atomic renames, with a rollback set."""
    old = snapshot(game)
    current = classify(old, meta)
    if current == target:
        print(f"Already {target}. No changes.")
        return
    require(current != "mixed" or target == ORIGINAL, "Mixed installation. Run restore first.")
    desired = meta[target]
    with tempfile.TemporaryDirectory(prefix=".xew-", dir=game) as tmp:
        prior, ready = Path(tmp) / "prior", Path(tmp) / "ready"
        copy_set(game, prior, old)
        copy_set(state / target, ready, desired)
        closed_game()
        require(snapshot(game) == old, "Game changed during staging. Stopped.")
        changed = []
        try:
            for name in FILES:
                if old.get(name) == desired.get(name):
                    continue
                dest = game / name
                require((sha(dest) if os.path.lexists(dest) else None) == old.get(name),
                        f"{name} changed during deployment.")
                changed.append(name)
                if name in desired:
                    os.replace(ready / name, dest)
                else:
                    dest.unlink()  # Only backed-up, matching sidecars can be absent in desired.
            require(snapshot(game) == desired, "Post-install verification failed.")
        except BaseException:
            print("Deployment interrupted. Restoring previous files.", file=sys.stderr)
            for name in reversed(changed):
                dest = game / name
                if name in old:
                    os.replace(prior / name, dest)
                else:
                    dest.unlink(missing_ok=True)
            require(snapshot(game) == old, "Rollback incomplete. See docs/recovery.md.")
            raise
    print(f"Verified {target} installation. {len(desired) - 5} matching size files active.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("action", choices=["check", "prepare", "install", "restore", "adopt"],
                        help="check status, prepare offline, install, restore, or adopt a tested patch")
    parser.add_argument("--game", type=Path, help="Steam library, game root or native xew folder")
    parser.add_argument("--originals", type=Path, help="adopt only: path to the backed-up xew tree")
    parser.add_argument("--patched", type=Path, help="adopt only: tested directory of patched UPKs")
    parser.add_argument("--yes", action="store_true", help="confirm install/restore non-interactively")
    args = parser.parse_args()
    require(os.geteuid() != 0, "Run as your normal Steam user, without sudo.")
    if args.action != "adopt":
        require(not args.originals and not args.patched, "Backup inputs are only valid for adopt.")
    game = find_game(args.game)
    state = state_dir(game)
    print("Game:", game)
    print("Local snapshot:", state)
    fd = os.open(game, os.O_DIRECTORY | os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.action == "check" and not state.exists():
            live = snapshot(game)
            print("Unmanaged. Found five packages and", len(live) - 5, "size files.")
            if len(live) == 5:
                validate_headers(game, False)
                print("Already playing with a manual fix? Use adopt. See docs/adopt.md.")
                return
            validate_headers(game, True)
            verify_vendor()
            patch_text()
            print("Recognized native package layout. No game changes.")
            for tool in ("gcc", "g++"):
                print(tool, shutil.which(tool) or "missing (required for prepare)")
            return
        if args.action != "check":
            closed_game()
        if not state.exists():
            if args.action == "restore":
                raise RuntimeError("No snapshot. See docs/recovery.md.")
            if args.action == "adopt":
                if not args.originals:
                    require(len(game.parents) > 5 and game.parents[4].name == "steamapps",
                            "Supply --originals pointing at your xew backup.")
                base = args.originals or game.parents[5] / "xew-backup"
                patched = args.patched or Path.home() / "XCOM-Ultrawide/testing/decompressed"
                prepare(game, state, (base.expanduser().resolve() / PACKAGE_DIR,
                                      patched.expanduser().resolve()))
            else:
                prepare(game, state)
        meta = load_state(game, state)
        current = classify(snapshot(game), meta)
        print(f"Status: {current}. Snapshot checksums verified.")
        if args.action == "adopt":
            require(current == PATCHED, "Existing snapshot found. Run check to inspect.")
            print("Verified five working packages and three backed-up size files. No game files written.")
        if args.action not in ("install", "restore"):
            if current == "mixed":
                raise RuntimeError("Mixed installation. Close the game and run restore.")
            return
        target = PATCHED if args.action == "install" else ORIGINAL
        if current != target:
            require(current != "mixed" or target == ORIGINAL, "Mixed installation. Run restore first.")
            print(f"Switch to {target}. This replaces five UPKs and "
                  + ("removes three backed-up size files." if target == PATCHED
                     else "restores three size files."))
            if not args.yes and input("Game and launcher closed? Type yes to proceed: ").strip() != "yes":
                print("Cancelled. No game files changed.")
                return
        swap(game, state, meta, target)
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, ValueError, subprocess.CalledProcessError, EOFError) as error:
        sys.exit(f"Stopped: {error}")
    except KeyboardInterrupt:
        sys.exit("Interrupted. Run check before launching the game.")
