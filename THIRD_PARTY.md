# Third-party source record

The [top-level MIT license](LICENSE) applies to the original installer, tests, documentation and diagram in this repository. Bundled third-party files retain their own notices and terms. The installer invokes the compiled command-line utilities as separate processes.

## Sparqle / Sparq

[Ultrawide resolution fix for Enemy Within, v3.2.0](https://github.com/sparqle/XComEW-Ultrawide-Fix/tree/39fc3763f8e7f4b911ea6e1c071cde66761d23d6/mods/Ultrawide-resolution-fix)<br>
Copyright © 2026 Sparqle · [MIT license](vendor/sparqle/LICENSE)

The [patch](vendor/sparqle/Ultrawide-resolution-fix.txt) comes from Sparqle’s GitHub release source at commit `39fc3763f8e7f4b911ea6e1c071cde66761d23d6`, Git blob `046b80b1a54c92466975326da16b07d74055646c`. It is distributed unchanged with its license. During preparation the installer lowercases five filename references in a temporary working copy. This project does not mirror a Nexus archive.

## wghost / UPKUtils

[UPKUtils 7.3](https://github.com/wghost/UPKUtils/tree/f4a7149cb25389b3d3e0b4ee1bf4bfefd7b02c29) · [GNU GPL version 2](vendor/upkutils/LICENSE)

The [source subset](vendor/upkutils) contains unmodified source and headers required for `DecompressLZO` and `PatchUPK`, build context and license files at commit `f4a7149cb25389b3d3e0b4ee1bf4bfefd7b02c29`. [native.py](native.py) contains the build commands. Only source is distributed. The included upstream README describes the larger upstream project.

## Markus F. X. J. Oberhumer / miniLZO

[miniLZO 2.06](vendor/upkutils/README.LZO) as supplied with UPKUtils · [GNU GPL version 2 or later](vendor/upkutils/COPYING)

The four miniLZO source and header files retain upstream notices. The accompanying README.LZO and COPYING are included.

## Integrity

Run `sha256sum --check vendor/SHA256SUMS` from the repository root to check the 29 bundled upstream files. The checksums detect changes relative to this checkout. Get the checkout itself from a trusted source. This project has no affiliation with the game publisher, the mod author or Valve.
