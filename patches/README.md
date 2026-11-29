# GMLoaderNext patches

These patch files modify GMLoaderNext and are distributed under GPL-2.0, not
the repository's root MIT license. The upstream project is
[JohnnyonFlame/gmloader-next](https://github.com/JohnnyonFlame/gmloader-next);
the stream and portable-music patches target the
[JeodC fork](https://github.com/JeodC/gmloader-next). The full GPL-2.0 text is
in [`COPYING.GPL-2.0`](COPYING.GPL-2.0). The added source comments identify the
modifications and their date.

## `gmloader-aasset-streams.patch`

Fixes Android-asset stream handling used by GameMaker/FM0D. Assets now keep
their cursor across reads, can be sought before their first read, return EOF
without reopening the stream, and serialize libzip operations shared by the
audio decoder threads. This prevents seek/read races that corrupt OGG data and
can leave music silent after rapid room reloads/respawns.

* Intended base: `jeod-gmloader` revision
  `02ef2c15f8bb6b05cbc7c8375a7bacc6a073697c` (the texture-layout-compatible
  candidate already under device testing).
* Regression test: `tests/build_aasset_test.py` compiles the actual shim with a
  deterministic ZIP fixture; `tests/aasset_streams.cpp` checks sequential reads,
  initial and relative/end seeks, EOF, and concurrent stream restarts.
* The test runtime passed 2,000 concurrent stream restarts on the RG40XX H.
  The game reached its main loop with active PipeWire audio and no OGG
  bitstream/read/seek errors in the smoke-test log. The rapid-respawn bug has
  since been confirmed fixed in-game.

## `gmloader-aasset-seek.patch` (superseded)

The earlier seek-only change. Use `gmloader-aasset-streams.patch` instead; the
seek-only change did not correct sequential cursor resets or concurrent ZIP
access.

* Intended base: `gmloader-next` revision
  `522d964025e8ecb739c5aeb0f57afaf6f7927849`.
* Upstream project and license: [JohnnyonFlame/gmloader-next](https://github.com/JohnnyonFlame/gmloader-next), GPL-2.0; a copy of its license is in [`COPYING.GPL-2.0`](COPYING.GPL-2.0).
* This patch remains experimental and is not included in a public distributable.
  Its base rendered incorrectly on the test device.

The repository publishes a patch, not GMLoaderNext source or a runtime binary.
Review GPL requirements and retain upstream notices when redistributing it.

## `gmloader-aasset-portable-music.patch` (experimental portability change)

Apply this after `gmloader-aasset-streams.patch` to the matching
`jeod-gmloader` revision. It lets the AAsset shim resolve the game's absolute
`.../saves/data/music/<track>.ogg` request to a relative
`saves/data/music/<track>.ogg` ZIP entry. The fallback is restricted to direct
children of that music directory; other asset lookups retain their existing
behavior. This avoids embedding a firmware-specific install path in each port
archive.

Build the private package with `--portable-music` only when using a runner built
with both patches. The patched AAsset shim compiles and passes the host fixture
tests for cross-install path lookup, sequential/seek reads, and concurrent
restarts. The ARM64 candidate passed a smoke test on RG40XX H / KNULLI
(2026-11-28); other devices and install environments remain untested.
