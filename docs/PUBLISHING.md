# Source publication checklist

This checklist concerns publication of the source repository only. It does not
authorize redistribution of the game, a runnable port, or any private build.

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
      The FFmpeg plugin is not included; verify its exact build/licence before
      distributing it in any future runnable package.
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
