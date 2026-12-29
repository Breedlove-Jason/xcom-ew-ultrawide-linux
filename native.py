"""Build the two pinned UPKUtils programs in an isolated directory."""
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "vendor" / "upkutils"
COMMON = "ModParser ModScript UObject UObjectFactory UPKInfo UPKUtils UToken UTokenFactory".split()
TOOLS = ("DecompressLZO", "PatchUPK")


def build(dest):
    if not all(shutil.which(c) for c in ("gcc", "g++")):
        raise RuntimeError("Install GCC with C++ support first. See README.md.")
    dest = dest.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    print("Building UPKUtils 7.3 from bundled source…", flush=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        def run(*command):
            subprocess.run(command, cwd=tmp, check=True)

        run("gcc", "-std=gnu11", "-O2", "-c", SRC / "minilzo.c")
        flags = ("g++", "-std=gnu++14", "-O2", "-include", "cstdint", "-include", "cstring")
        run(*flags, "-c", *(SRC / (name + ".cpp") for name in COMMON))
        for tool in TOOLS:
            run(*flags, SRC / (tool + ".cpp"), "minilzo.o",
                *(name + ".o" for name in COMMON), "-o", dest / tool)
    return dest


if __name__ == "__main__":
    print(build(ROOT / "build"))
