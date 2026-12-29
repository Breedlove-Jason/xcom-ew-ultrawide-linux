"""No game data or Steam account required. Tests always use a disposable library."""
import contextlib
import ctypes
import io
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import native
import xew as x


def header(full):
    return x.MAGIC + (x.BLOCK if full else x.UPK_VERSION + b"\x40\x00") + bytes(120)


class Library(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.library = self.root / "Steam Library"
        self.game = self.library / x.STEAM_GAME / x.PACKAGE_DIR
        self.game.mkdir(parents=True)
        env = patch.dict(os.environ, HOME=str(self.root), XDG_DATA_HOME=str(self.root / "Data"))
        env.start()
        self.addCleanup(env.stop)
        self.state = x.state_dir(self.game)
        self.backup = self.library / "xew-backup" / x.PACKAGE_DIR
        self.patched = self.root / "XCOM-Ultrawide/testing/decompressed"
        self.patched.mkdir(parents=True)
        for i, name in enumerate(x.PACKAGES):
            (self.game / name).write_bytes(header(i < 3) + name.encode())
            (self.patched / name).write_bytes(header(False) + name.encode() + b"-mod")
        for name in x.SIDECARS[:3]:
            (self.game / name).write_bytes(b"123")
        (self.game / "other.upk.uncompressed_size").write_bytes(b"keep me")
        shutil.copytree(self.game, self.backup)
        self.original = x.snapshot(self.game)

    def manual(self):
        shutil.copytree(self.patched, self.game, dirs_exist_ok=True)
        for name in x.SIDECARS[:3]:
            (self.game / name).unlink()

    def adopt(self):
        self.manual()
        x.prepare(self.game, self.state, (self.backup, self.patched))
        return x.load_state(self.game, self.state)

    def cli(self, *args):
        with patch.object(sys, "argv", ["xew.py", *args, "--game", str(self.library)]), \
             patch("os.geteuid", return_value=1000), patch.object(x, "closed_game"):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                x.main()
            return out.getvalue()


class Installer(Library):
    def test_path_choices(self):
        for loc in [self.library, self.game.parents[2], self.game.parents[1], self.game]:
            self.assertEqual(x.find_game(loc), self.game)

    def test_base_game_rejected(self):
        base = self.game.parents[2] / x.PACKAGE_DIR
        base.mkdir(parents=True)
        with self.assertRaises(RuntimeError):
            x.find_game(base)

    def test_vdf_and_ambiguity(self):
        steam = self.root / ".local/share/Steam"
        config = steam / "steamapps/libraryfolders.vdf"
        config.parent.mkdir(parents=True)
        config.write_text(f'\t"path"\t"{self.library}"\n')
        self.assertEqual(x.find_game(None), self.game)
        (steam / x.STEAM_GAME / x.PACKAGE_DIR).mkdir(parents=True)
        with self.assertRaises(RuntimeError):
            x.find_game(None)

    def test_patch_matches_pinned_targets(self):
        text = x.patch_text()
        for name in x.PACKAGES:
            self.assertEqual(text.count("UPK_FILE = " + name), 1)
        self.assertIn("XComHQHUD.DrawHUD", text)

    def test_bad_patch_rejected(self):
        with patch.object(x, "PATCH", self.game / x.PACKAGES[0]), self.assertRaises(RuntimeError):
            x.patch_text()

    def test_log_missing_target(self):
        with self.assertRaises(RuntimeError):
            x.validate_log("Write successful!\n" * 20)

    def test_log_incomplete_writes(self):
        with self.assertRaises(RuntimeError):
            x.validate_log("".join("Package file: ./" + k + "\n" for k in x.PACKAGES)
                           + "Write successful!\n" * 19)

    def test_adopt_cli_no_game_writes_and_offline_restore(self):
        self.manual()
        ids = {p: p.stat().st_ino for p in self.game.iterdir()}
        self.assertIn("No game files written", self.cli("adopt"))
        self.assertEqual(ids, {p: p.stat().st_ino for p in self.game.iterdir()})
        self.assertIn("patched", self.cli("check"))
        self.assertIn("Already patched", self.cli("install", "--yes"))
        shutil.rmtree(self.backup)
        shutil.rmtree(self.patched)
        self.cli("restore", "--yes")
        self.assertEqual(x.snapshot(self.game), self.original)
        self.assertIn("Already original", self.cli("restore", "--yes"))
        self.cli("install", "--yes")
        self.assertEqual(x.snapshot(self.game), x.snapshot(self.state / x.PATCHED))
        self.assertEqual((self.game / "other.upk.uncompressed_size").read_bytes(), b"keep me")

    def test_check_no_side_effects(self):
        self.assertIn("3 size files", self.cli("check"))
        self.assertFalse(self.state.exists())
        self.assertEqual(x.snapshot(self.game), self.original)

    def test_no_implicit_replacement(self):
        self.adopt()
        with patch("builtins.input", return_value="no"):
            self.assertIn("Cancelled", self.cli("restore"))
        self.assertEqual(x.snapshot(self.game), x.snapshot(self.patched))

    def test_adopt_mismatch(self):
        self.manual()
        (self.patched / x.PACKAGES[0]).write_bytes(header(False) + b"other")
        with self.assertRaises(RuntimeError):
            self.cli("adopt")
        self.assertFalse(self.state.exists())

    def test_refuse_extra_metadata(self):
        (self.game / x.SIDECARS[-1]).write_bytes(b"extra")
        with self.assertRaises(RuntimeError):
            self.cli("prepare")

    def test_refuse_missing_metadata(self):
        (self.game / x.SIDECARS[1]).unlink()
        with self.assertRaises(RuntimeError):
            self.cli("install", "--yes")

    def test_refuse_symlink(self):
        f = self.game / x.PACKAGES[0]
        f.unlink()
        f.symlink_to(self.backup / f.name)
        with self.assertRaises(RuntimeError):
            self.cli("install", "--yes")

    def test_refuse_damaged_backup(self):
        self.adopt()
        (self.state / x.ORIGINAL / x.PACKAGES[1]).write_bytes(b"damaged")
        with self.assertRaises(RuntimeError):
            self.cli("restore", "--yes")
        self.assertEqual(x.snapshot(self.game), x.snapshot(self.patched))

    def test_restore_refuses_unknown_mod(self):
        self.adopt()
        unknown = self.game / x.PACKAGES[0]
        unknown.write_bytes(b"other mod")
        with self.assertRaises(RuntimeError):
            self.cli("restore", "--yes")
        self.assertEqual(unknown.read_bytes(), b"other mod")

    def test_mixed_recovery(self):
        self.adopt()
        for k in (x.PACKAGES[0], x.SIDECARS[0]):
            shutil.copy2(self.backup / k, self.game / k)
        with self.assertRaises(RuntimeError):
            self.cli("install", "--yes")
        self.cli("restore", "--yes")
        self.assertEqual(x.snapshot(self.game), self.original)

    def test_failed_prepare_leaves_no_state(self):
        with patch.object(x, "patch_files", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            self.cli("install", "--yes")
        self.assertFalse(self.state.exists())
        self.assertEqual(x.snapshot(self.game), self.original)

    def test_interrupted_restore_rolls_back(self):
        self.adopt()
        replace = os.replace

        def fail_once(src, dst):
            if src.parent.name == "ready" and dst.name == x.SIDECARS[1]:
                raise OSError("simulated error")
            replace(src, dst)

        with patch("os.replace", fail_once), self.assertRaises(OSError):
            self.cli("restore", "--yes")
        self.assertEqual(x.snapshot(self.game), x.snapshot(self.patched))

    def test_interrupted_install_rolls_back(self):
        self.adopt()
        self.cli("restore", "--yes")
        unlink = Path.unlink

        def fail_once(p, **kwargs):
            if p == self.game / x.SIDECARS[2]:
                raise KeyboardInterrupt
            unlink(p, **kwargs)

        with patch.object(Path, "unlink", fail_once), self.assertRaises(KeyboardInterrupt):
            self.cli("install", "--yes")
        self.assertEqual(x.snapshot(self.game), self.original)


def fake_package(compress, full):
    """UE3-shaped dummy data with no game content. Use both compression paths."""
    def ints(*values):
        return struct.pack("<" + "I" * len(values), *values)

    def chunk(raw):
        dst = ctypes.create_string_buffer(2 * len(raw) + 1024)
        size = ctypes.c_size_t(len(dst))
        scratch = ctypes.create_string_buffer(1 << 20)
        result = compress(raw, ctypes.c_size_t(len(raw)), dst, ctypes.byref(size), scratch)
        if result:
            raise RuntimeError("Synthetic data compression failed")
        sizes = ints(size.value, len(raw))
        return x.MAGIC + x.BLOCK + sizes + sizes + dst.raw[:size.value]

    # A 100-byte summary, no object tables, followed by a dummy payload.
    def summary(compressed):
        return (x.MAGIC + ints(845 + (64 << 16), 100, 0, 0x2000000 if compressed else 0,
                               0, 100, 0, 100, 0, 100, 100, 100) + bytes(40)
                + (ints(2, 1) if compressed else ints(0, 0)))

    payload = b"linux" * 1024
    clean = summary(False) + payload
    if full:
        return chunk(clean), clean
    body = chunk(payload)
    return summary(True) + ints(100, len(payload), 116, len(body)) + body, clean


class NativeIntegration(Library):
    def test_real_tools_on_synthetic_files(self):
        so = self.root / "minilzo.so"
        subprocess.run(["gcc", "-std=gnu11", "-shared", "-fPIC", native.SRC / "minilzo.c",
                        "-o", so], check=True)
        compress = ctypes.CDLL(str(so)).lzo1x_1_compress
        expected = {}
        dummy = ""
        for i, name in enumerate(x.PACKAGES):
            data, clean = fake_package(compress, i < 3)
            (self.game / name).write_bytes(data)
            expected[name] = clean[:200] + bytes([7] * 4) + clean[204:]
            dummy += f"UPK_FILE = {name}\n"
            for pos in range(200, 204):
                dummy += f"OFFSET = {pos}\nBYTE = 7\n"
        before = x.snapshot(self.game)
        # Replace only the game-specific instructions. Real native tools, file
        # operations and the exact five-target, twenty-write check still run.
        with patch.object(x, "patch_text", return_value=dummy):
            self.cli("prepare")
        self.assertEqual(before, x.snapshot(self.game))
        self.cli("install", "--yes")
        for k, content in expected.items():
            self.assertEqual((self.game / k).read_bytes(), content)
        self.cli("restore", "--yes")
        self.assertEqual(before, x.snapshot(self.game))


class GuardTests(Library):
    def test_sources_match_release(self):
        x.verify_vendor()

    def test_bad_package_header(self):
        (self.game / x.PACKAGES[-1]).write_bytes(b"bad header" * 8)
        with self.assertRaises(RuntimeError):
            self.cli("install", "--yes")
        self.assertFalse(self.state.exists())

    def test_unmanaged_no_restore(self):
        with self.assertRaises(RuntimeError):
            self.cli("restore", "--yes")
        self.assertEqual(self.original, x.snapshot(self.game))

    def test_wrong_game_path_in_manifest(self):
        self.adopt()
        with self.assertRaises(RuntimeError):
            x.load_state(self.root, self.state)

    def test_explicit_adoption_paths(self):
        self.manual()
        alternate = self.root / "an external backup"
        self.backup.parents[1].rename(alternate)
        with self.assertRaises(RuntimeError):
            self.cli("adopt", "--originals", str(self.root / "absent"))
        self.assertIn("No game files written", self.cli("adopt", "--originals", str(alternate),
                                                        "--patched", str(self.patched)))

    def test_steam_verify_then_reapply(self):
        self.adopt()
        shutil.copytree(self.backup, self.game, dirs_exist_ok=True)
        self.assertIn("Status: original", self.cli("check"))
        self.cli("install", "--yes")
        self.assertEqual(x.snapshot(self.game), x.snapshot(self.patched))
