# HOLY GRAIL for DUMMIES — experimental PortMaster port (RG40XX H / KNULLI)

**Quick start:** [Install (English)](docs/INSTALL.md) · [Установка (русский)](docs/INSTALL.ru.md) · [Build from source (English)](docs/BUILDING.md) · [Сборка (русский)](docs/BUILDING.ru.md) · [Русский README](README.ru.md)

**Experimental; no installable package has been published yet.** The on-device
first-run flow was exercised on an RG40XX-V / KNULLI. The user confirmed that
graphics render and music plays after setup; broader gameplay and save/reload
coverage for this generated build remains incomplete. The earlier private build
was also smoke-tested on an RG40XX H / KNULLI (2026-11-14). See
`tests/test-report.md` for test scope and remaining caveats.

**AI disclosure:** This project was created almost entirely with generative AI
assistance. Its code, patches, and documentation require human review; hardware
testing covers only the scenarios explicitly listed in the test report.

The game is a GameMaker bytecode title, so the port runs the official Android
GameMaker runner (`libyoyo.so`) through **GMLoaderNext**, not Wine, not Box64
and not an ARM translation layer.

---

## 1. What is here

| Path | Purpose |
| --- | --- |
| `ports/holygrail/` | the PortMaster package (launcher, `port.json`, `gameinfo.xml`, loader config, key mapping, licence) |
| `scripts/build_private.py` | builds a **private** runnable package from your own game files |
| `scripts/build_port_release.py` | assembles the installable PortMaster ZIP with runtime and first-run tools |
| `scripts/build_utmt_arm64.sh` | builds the bundled ARM64 first-run converter for maintainers |
| `scripts/build_public.py` | builds the shareable, source-only ZIP |
| `scripts/make_splash.py` | generates the original 640×480 pixel-art loader splash |
| `scripts/patch_private_splash.py` | updates an existing private ZIP without rerunning texture export |
| `scripts/adapt.csx` | GameMaker data patch (fullscreen + native-handheld display) |
| `scripts/export_textures.csx`, `scripts/stub_textures.csx` | texture externalisation for the 1 GB device |
| `scripts/texture_tools.py` | PNG → ASTC 4x4 → PVR packing and 2×1 stub generation |
| `tests/run_static_tests.py` | checks that do not need the handheld |
| `tests/test-report.md` | results and the hardware test plan |
| `docs/compatibility.md` | component/device compatibility matrix |
| `docs/BUILDING.md` / `docs/BUILDING.ru.md` | private build and verification guide (EN/RU) |
| `docs/INSTALL.md` / `docs/INSTALL.ru.md` | PortMaster installation and first-run setup guide (EN/RU) |
| `docs/legal.md` | what may and may not be distributed |
| `docs/PUBLISHING.md` | source and PortMaster release checklist |
| `patches/` | experimental GPL-2.0 GMLoaderNext patch and provenance |

The intended PortMaster package contains the runtime and conversion tools, but
no game data. Users copy their own Steam game into `holygrail/gamedata/`; the
first launch prepares it on-device. The source-only ZIP remains a separate,
non-runnable developer archive. See `docs/legal.md` for distribution notes.

## Quick start: install or build

1. **Install and provide your game:** install the PortMaster package, copy your
   own Windows Steam game files into `holygrail/gamedata/`, then launch. The
   first-run patcher prepares the game on-device; see
   [the installation guide](docs/INSTALL.md) or its
   [Russian version](docs/INSTALL.ru.md). The package is implemented but is not
   available in Releases yet.
2. **Developer build:** the existing host-side private builder and its
   prerequisites are documented in the
   [English build guide](docs/BUILDING.md) and
   [Russian build guide](docs/BUILDING.ru.md). It is for development/testing,
   not the intended end-user installation flow.

## 2. Target

* Anbernic RG40XX H: Allwinner H700, 4× Cortex-A53 1.5 GHz, Mali-G31 MP2,
  1 GB RAM, 640×480 4:3 panel.
* KNULLI (aarch64), PortMaster installed.
* Controller only; no keyboard, mouse or touch input.
* The game's native room size is 480×256. The loader keeps the 4:3 aspect and
  pillarboxes to 640×341 inside the 640×480 panel. No art is stretched.

## 3. How it works

```
PortMaster launcher
  └─ gmloadernext.aarch64            (ARM64 GameMaker compatibility layer)
        ├─ holygrail.port             (zip: game + runner + options + music assets)
       │    ├─ lib/arm64-v8a/libyoyo.so   2024.14.x Android runner
       │    ├─ assets/game.droid    patched, extension removed, 2×1 texture stubs
       │    ├─ assets/options.ini   original GameMaker options
        │    └─ saves/data/music/*.ogg   relative music assets
       ├─ lib/arm64-v8a/            libm, libc++_shared, libcompiler_rt
       ├─ libs.aarch64/libgmlvideo-ffmpeg.so   MP4 cutscene backend
       ├─ saves/textures/*.pvr       real texture pages, ASTC 4x4
        └─ saves/data/                language JSON, copied music, story videos
```

Why the data lives outside `game.droid`:

* `data/en.json`, `data/ru.json` are read with `file_find_first("data/*.json")`
  and `file_read`, relative to the runner's save directory. Without them the
  game refuses to start and shows a localisation error.
* `data/music/*.ogg` (about 173 MB) and `data/video/*.mp4` are streamed at
  runtime relative to the configured save directory. The first-run package
  keeps the music in the `.port` and copies the original OGGs to
  `saves/data/music/`; the filesystem copy is required by the game's relative
  `audio_create_stream` lookup. The launcher restores missing tracks without
  overwriting existing non-empty files.
* GMLoaderNext's `AAssetManager_open` shim reads entries from the `.port`/APK
  ZIP. The patched runner also maps the game's absolute music asset paths to the
  relative `saves/data/music/` ZIP entries; this does not depend on the firmware
  install root.
* Without `assets/splash.png`, this GMLoaderNext build intentionally paints a
  blue/purple XOR placeholder. The private package now includes an original
  640×480 pixel-art title card; it does not alter game textures or `game.droid`.
* Uncompressed, the 24 × 2048×2048 texture pages would need ~402 MB of GPU/RAM
  on a 1 GB handheld. They are converted to ASTC 4x4 (~96 MB) and the data file
  keeps only 2×1 stub PNGs; GMLoaderNext's texture hack streams the PVR files.
* Audio is FMOD → SDL → ALSA → PipeWire. The launcher exports
  `XDG_RUNTIME_DIR=/var/run` when PortMaster/ES has not already done so;
  without it the ALSA PipeWire plugin cannot reach the socket and SDL falls
  back to a silent dummy device (observed when launching over SSH).

## 4. Building and installing

End users install the PortMaster package and provide their own Steam files for
on-device preparation; no local compilation is required. Maintainer build inputs
and commands are in the detailed guides in [English](docs/BUILDING.md) and
[Russian](docs/BUILDING.ru.md). The host-side private builder remains available
for development. Any package containing derived game data must remain private.

## 5. Installing

Use the separate [installation guide](docs/INSTALL.md) or
[Russian installation guide](docs/INSTALL.ru.md). The on-device setup retains
the original files in `gamedata/`, then stores derived game content locally;
never publish `holygrail.port`, `saves/data/`, or `saves/textures/`.

## 6. Controls

The game reads the controller natively, so the `.gptk` file keeps mappings
minimal. Select maps to Enter for text prompts; Start maps to unused F10 so
gptokeyb does not inject its default Enter in addition to native gamepad Start.

| Input | Action |
| --- | --- |
| A | jump |
| X | attack |
| R1 | down-strike |
| D-pad / left stick | move |
| Start | pause / back |
| Select | Enter (only used by text prompts) |
| Select + Start | quit (gptokeyb/PortMaster kill combo) |

Bindings can be changed in the game's own Options menu and are stored as
gamepad codes, so they survive on the handheld.

## 7. Saves and logs

* `holygrail/saves/settings.sav` — settings, language, controller bindings.
* `holygrail/saves/grail1.sav` … `grail3.sav` — the three save slots.
* `holygrail/log.txt` — launcher and loader output, overwritten each run.
* `holygrail/saves/loctemp/` — temporary localised sprites, recreated on boot.

The whole `saves/` directory is portable between devices.

## 8. Known risks (read before testing)

1. **Music is streamed from user-provided files.** The launcher copies missing
   OGGs into `saves/data/music/`, where GameMaker resolves its relative
   `data/music/*.ogg` requests. Music playback was confirmed by the user on the
   RG40XX-V / KNULLI after this path was populated.
2. **Streamed music fix is confirmed.** The newer AAsset patch
   fixes stream cursor resets and serializes ZIP access shared by decoder
   threads. The regression harness passes, including 2,000 concurrent stream
   restarts on the RG40XX H, and the rapid-respawn bug is confirmed fixed; see
   `tests/test-report.md`.
3. **Runner/data version pairing.** The wrapper must be GameMaker 2024.14.x;
   the game data is `2024.14.1.0`, bytecode 17, VM (not YYC).
4. **Memory.** ASTC reduces texture RAM to ~96 MB, but the runtime, audio
   streams and video decoder still compete for 1 GB. The tested process used
   ~290–320 MB RSS and 100–200 % CPU. If the game is killed by the OOM killer,
   rebuild with `--astc-block 6x6` (~45 MB of textures, lower detail) and
   retest.
5. **Texture hack assumptions.** `gmloader.json` sets `disable_texhack: false`.
   GMLoaderNext 2024.14 knows four texture-struct layouts and picks one at
   runtime; if the hook cannot be found it aborts with a clear log line.
6. **Steam features are absent.** Steamworks functions are stubbed; there are
   no achievements, no overlay and no cloud saves. This does not affect play.
7. **Cutscenes** rely on `libgmlvideo-ffmpeg.so`. If the plugin fails to load,
   the loader logs `Plugin ... not found` and the game will stall on the intro.
8. **Legal.** The private package must never be published.

## 9. Troubleshooting

| Symptom | Look at | Likely cause |
| --- | --- | --- |
| Port exits instantly | `log.txt` | missing `holygrail.port`, wrong architecture, non-writable `saves/` |
| `Missing external ASTC texture pages` | install layout | private ZIP extracted one level too deep |
| `Failed to upload texture` | `log.txt` | GPU rejects ASTC, or `.pvr`/index mismatch |
| Black screen with audio | `log.txt` | video plugin not found or FFmpeg decode failure |
| Game closes at startup | `dmesg` | out-of-memory kill |
| Controller dead | `log.txt` | `SDL_GAMECONTROLLERCONFIG` empty; check PortMaster `get_controls` |
| `audio_create_stream: could not find file 'data/music/…'` | `log.txt` | confirm original OGGs exist in `gamedata/data/music/` and are copied to `saves/data/music/` |
| No music/SFX, PipeWire sink-input empty | launch environment | `XDG_RUNTIME_DIR` missing; use PortMaster/ES or export `/var/run` |
| Intermittent music loss after respawn | runtime | verify the installed runtime includes `gmloader-aasset-streams.patch` |

Collect `holygrail/log.txt`, `dmesg | tail`, and the CFW version before
reporting anything.

## 10. Project status

* Static analysis: complete.
* Package assembly: installable PortMaster package builder implemented; public
  release not published.
* Static tests: see `tests/test-report.md`.
* Baseline core hardware test: **PASS on Anbernic RG40XX H / KNULLI,
  2026-11-14** — boot, main menu, intro video, gameplay, input, audible audio,
  save/reload and clean exit were exercised. This does not establish that music
  never drops in every scene. The AAsset stream fix passes automated
  concurrent-read tests and the rapid-respawn scenario; see `tests/test-report.md` §3.
* Custom startup splash: **verified on the RG40XX H**; the XOR squares are gone.
* First-run flow: conversion was completed on RG40XX-V / KNULLI; the user
  confirmed graphics and music. Full gameplay/save coverage for this generated
  build remains open. The private ZIP is not for release.
* Public release: not published. Review the per-file licensing notes before
  redistributing the repository or package.

## 11. Licence

Original project materials are licensed under MIT, subject to the exclusions
and scope described in the root [`LICENSE`](LICENSE). The GMLoaderNext patches
have separate GPL-2.0 terms and license copy under `patches/`. Game content and
runtime binaries are not part of the public source archive. See `docs/legal.md`
and `docs/PUBLISHING.md` before redistributing anything.
