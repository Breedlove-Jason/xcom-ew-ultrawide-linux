# Release notes

## 1.0.0 · 2026-12-29

First Linux installer for the workflow tested on Garuda at 5120 × 1440.

- Includes Sparqle’s MIT-licensed Enemy Within patch v3.2.0 and the source needed to build UPKUtils 7.3 offline.
- Backs up five packages with their three original size markers before installation.
- Supports a preparation-only run, checked restore, and adoption of a working manual installation.
- Detects common native Steam libraries and accepts custom paths including paths with spaces.
- Includes 27 tests with a native synthetic install and rollback test.

The real-game result comes from the manual workflow. This release targets a clean native Linux Steam copy of Enemy Within. Existing mod packs, Proton, Windows and Enemy Unknown alone are outside the tested configuration.
