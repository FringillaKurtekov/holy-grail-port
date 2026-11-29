# Source publication checklist

This checklist covers source publication and runtime-only GitHub Release assets.
It does not authorize redistribution of game data or a ready-to-run game build.

## Before creating a public repository

- [x] Confirm authorship and copyright attribution for first-party materials;
      the root MIT `LICENSE` applies only within its stated scope and exclusions.
- [x] Verify that the author attribution in `LICENSE`, the package MIT notice,
      and `ports/holygrail/port.json` is the intended public identity.
- [x] Keep `local/` and `dist/` out of Git. They contain owner game files,
      derived assets, private archives and test binaries.
- [ ] Review every staged path and the full Git history. `.gitignore` does not
      remove already-tracked files or purge old commits.
- [x] Keep private reverse-engineering notes out of the public tree; Steam's
      terms and any applicable legal exception are separate from the project's
      MIT licence. See `docs/legal.md`.
- [x] Confirm third-party notices and the status of the GMLoaderNext patches.
      Runtime asset bundles must carry matching FFmpeg notices and source/build
      materials required by its LGPL terms; see `docs/legal.md`.
- [ ] Finish and accurately record the live regression tests. Do not call the
      music issue fixed until the relevant battle scenes and longer sessions
      have passed.

## Before publishing an archive

Build the source-only archive into a temporary directory and inspect every
entry:

```sh
python3 scripts/build_public.py --out /tmp/holygrail-public-review
python3 tests/run_static_tests.py
unzip -l /tmp/holygrail-public-review/holygrail.zip
```

The builder has a fail-closed file allowlist for `ports/holygrail/`. This does
not audit the rest of the repository or its history.

## Before publishing any runnable Release assets

This project currently has no Release assets. `scripts/build_runtime_assets.py`
assembles only the allowlisted runtime components and notices; it does not
establish legal permission or verify the completeness of upstream source/build
materials. Review each proposed asset bundle before publication.

- [ ] Check that the GameMaker runtime is distributed in the integrated,
      inseparable PortMaster/content package described by the applicable runtime
      terms. The separate runtime ZIP is only a build input; it must never be a
      playable game package. The PortMaster convention is not written clearance
      from YoYo Games.
- [ ] For GMLoaderNext, its guest libraries, and the exact FFmpeg plugin build,
      include applicable notices and make corresponding source, configuration,
      and relinking materials available as required by their licences. Source
      links alone do not satisfy every binary-redistribution obligation.
- [ ] Exclude all Steam game files and derived game content: `game.droid`,
      `holygrail.port`, music, videos, language data, and converted textures.
      Do not upload a locally generated private ZIP.
- [ ] Publish a component inventory, licences/notices, exact versions, target
      device/ABI, checksums, and instructions explaining that users must supply
      their own game files and build their personal package locally.
- [ ] Inspect the final archive contents and run the static checks before
      attaching it to a Release.

## Git review once a repository exists

The development repository's history contains earlier versions of the analysis
and test report, including material since redacted. Do not publish that history;
create the public repository from a clean snapshot of the reviewed tree.

```sh
git status --short --ignored
git diff --check
git diff --cached --name-status
git ls-files
```

Use a clean clone or a newly created repository with no private history for the
first public release. Never publish `dist/private/`, `local/`, or a ready-to-run
archive.
