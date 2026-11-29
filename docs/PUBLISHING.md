# Source and PortMaster release checklist

This checklist covers source publication and the installable PortMaster release.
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
      materials required by its LGPL terms; see `docs/legal.md` and
      `docs/FFMPEG-SOURCE-STATUS.md`.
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

## Before publishing the installable PortMaster package

An ignored local test artifact exists at `dist/release/holygrail.zip`, assembled
by `scripts/build_port_release.py`. It contains runtime and first-run tools, but
no game data. It is not yet cleared for a public Release: the builder does not
establish legal permission or verify the completeness of upstream
source/build materials.

- [ ] Check the GameMaker runtime and PortMaster packaging terms for the chosen
      workflow. Users combine the distributed runtime with their own content
      during first-run setup. The PortMaster convention is not written clearance
      from YoYo Games.
- [ ] Publish the FFmpeg source bundle with the binary, or provide direct,
      version-pinned links to equivalent source and relinking materials in the
      Release description. A repository-root link alone is insufficiently
      specific. The exact historical configure flags are unavailable; disclose
      this reproducibility gap rather than inventing a command. Verify or
      accurately qualify the upstream LGPL-only build claim.
- [ ] Include applicable notices for every binary in the package: GMLoaderNext,
      guest libraries, UndertaleModCli/.NET dependencies, astcenc, Info-ZIP,
      SDL_kitchensink, and the exact FFmpeg plugin build. Make corresponding
      source and relinking materials available as required by their licences.
      The original FFmpeg configure line is unavailable; disclose that fact and
      do not claim a bit-for-bit reproducible build. If the plugin remains,
      attach the archive produced by
      `scripts/build_ffmpeg_source_bundle.sh` or provide equally complete,
      version-pinned source links in the Release description.
- [ ] Exclude all Steam game files and derived game content: `game.droid`,
      `holygrail.port`, music, videos, language data, and converted textures.
      Do not upload a locally generated private ZIP.
- [ ] Publish a component inventory, licences/notices, exact versions, target
      device/ABI, checksums, and instructions explaining that users must supply
      their own Steam game files and let first-run setup prepare them on-device.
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
