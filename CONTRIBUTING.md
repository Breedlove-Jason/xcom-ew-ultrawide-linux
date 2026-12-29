# Contributing

A useful first contribution is a report from another display. Use the **Display compatibility** issue template and mark only checks you performed. For a crash, include whether the unmodified game launches and whether the three sidecars are present. See the [player checklist](docs/testing.md).

For a code change, keep the diff focused and run the [offline test suite](docs/testing.md). Add a regression test for every change to file selection or rollback. Keep the original and patched states separate. Use generated data for tests.

For an upstream update, record its exact commit, source path and license in [THIRD_PARTY.md](THIRD_PARTY.md), review the patch targets and update the checksums and test expectations. Document real gameplay tests separately from automated checks.

Never commit game data, saves, compiled tools, generated uninstall scripts, logs or identifying paths. Remove identifying details from screenshots. Please credit the mod author and the original tool developers in downstream packages.
