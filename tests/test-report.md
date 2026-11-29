# Test report

Date: 2026-11-14

Host: x86_64 Linux (WSL2 on Windows); Windows Python 3.14.7 was used for the
local package update and static checks. Runtime/UI verification was performed
on the handheld.
Device: Anbernic RG40XX H (`RG40XX-V`), Allwinner H700, 4× Cortex-A53,
Mali-G31 MP2, 973 MB RAM, 640×480 panel, KNULLI aarch64 (`gladiator-ii`,
kernel 4.9.170). PortMaster installed.

> **Baseline hardware checks passed; extended music testing remains open.**
> The baseline game booted, rendered, played video and audio, accepted input,
> saved/reloaded and exited cleanly. Intermittent streamed-music reports are
> not disproved by that smoke test. A separate candidate is under user test.
> The runnable package is private; the public ZIP is source-only.

## 1. Automated static checks

Updated suite (`tests/run_static_tests.py`) run on the host: **18/18 passed**.
Checks cover packaging, the first-run shell flow with fixture tools, music paths,
and reproducibility of the generated splash.

| Check | Result | Detail |
| --- | --- | --- |
| launcher syntax | PASS | `bash -n` clean |
| json | PASS | `port.json` + `gmloader.json`; `disable_texhack: false`, `disable_extensions: true` |
| xml | PASS | `gameinfo.xml` parses |
| line endings | PASS | shipped text LF-only; launcher has shebang |
| no binaries in source | PASS | `ports/` contains no large blobs |
| gptk | PASS | Select maps to Enter; Start maps to unused F10 to avoid duplicate keyboard input |
| private zip | PASS | 145 entries; required layout; no `.exe`/`.dll`; no `data.win` |
| port archive | PASS | 105 stored entries: libyoyo, `game.droid`, `options.ini`, splash, 101 absolute music aliases |
| absolute zip writer | PASS | leading `/` retained exactly in the ZIP directory |
| splash reproducibility | PASS | packed PNG exactly matches the local standard-library generator |
| manifest | PASS | runner, `.port`, `game.droid`, libyoyo hashes match `PRIVATE-MANIFEST.json` |
| pvr headers | PASS | 25 ASTC PVR files, PVR v3, format `0x1B` |
| public zip | PASS | 8 allowlisted files, no binaries/game data |
| docs | PASS | EN/RU README, build/install guides, PortMaster release builder, report, compatibility and legal docs present |
| installable PortMaster package | PASS | fixture build includes runtime/tools and setup docs, excludes user game files |
| on-device first-run setup | PASS | fixture pipeline preserves supplied game files and creates the expected local outputs |

Run command (from the project root on a Python 3 host):

```bash
GRAIL_PRIVATE=dist/private/holygrail-private.zip \
GRAIL_PUBLIC=dist/public/holygrail.zip \
python3 tests/run_static_tests.py
```

## 2. On-device first-run implementation test (2026-11-29)

* Test target: this KNULLI installation on RG40XX-V / H700, aarch64, 973 MB
  RAM. Existing `/userdata/roms/ports/holygrail` and its saves were left
  untouched; the test package was installed under
  `/userdata/roms/ports/holygrail-ondevice-test/`.
* Built the self-contained ARM64 UndertaleModCli from UTMT 0.9.2.0 and ran the
  new first-run script against the user's Steam build 26355069. The Steam
  `data.win` SHA-256 matched the known build; all 105 files under `data/`
  matched the PC source by path and size.
* **PASS:** device-side conversion completed for all 25 texture pages. The
  generated `.port` passed ZIP integrity checking, contained 101 music tracks,
  and all 25 PVR v3/ASTC 4x4 headers were verified. The original `data.win`
  remained unchanged. The game archive was 210,786,435 bytes.
* UndertaleModCli RSS was about 340–365 MB while converting; MemAvailable stayed
  around 300 MB or higher. Total first-run time was approximately five minutes
  on this device, including copying assets and creating the uncompressed music
  archive.
* **Partial launch check:** the PortMaster launcher started GMLoaderNext, which
  loaded the generated archive and reached `Entering main loop`; it exited with
  code 0 after being stopped. A framebuffer capture showed unrelated stale
  content, so this SSH-launched run does **not** verify that the new game screen
  rendered correctly. Gameplay, audio/video, save/reload, and the PortMaster
  patcher UI remain to be tested interactively on-device.
* Follow-up user report: graphics display correctly, but music is silent. The
  deployed runner did not contain the portable-music AAsset fallback even though
  the archive contains all 101 tracks. A corrected ARM64 runner was built and
  passes the host AAsset path/stream regression harness; deployment and audio
  verification were pending at report time. On 2026-11-29, the corrected runner
  was deployed to the standard port path, its device dependencies were checked,
  and the previous runner was retained as
  `gmloadernext.aarch64.bak-before-portable-music-20261129`. Playback still needs
  confirmation after the user restarts the port.
* The user still reported silence after the runner update. The device log
  continued to show `audio_create_stream: could not find file
  'data/music/mus_menu.ogg'` even though the same file was readable at the port
  root. GameMaker resolves this relative path through its configured save
  directory, so the runtime file belongs at `saves/data/music/mus_menu.ogg`.
  The first-run pipeline had removed that external music directory under the
  mistaken assumption that ZIP/AAsset entries were sufficient. The launcher now
  restores missing tracks from the user's original `gamedata` into
  `saves/data/music` without overwriting existing non-empty tracks. Playback
  still needed a fresh on-device test at that point.
* **User-confirmed PASS:** after the 101 OGG files were copied to
  `saves/data/music/`, the user reported that sound and music now work. Graphics
  had already been confirmed. This verifies the reported music issue on this
  RG40XX-V / KNULLI installation; broader gameplay and save/reload coverage for
  the first-run build remains open.

## 3. Private artifact identities

Hashes, sizes, manifests, and local backup paths for private artifacts are
intentionally omitted from this public report. The private package and game
files remain local and are not distributed.

Private package layout: launcher + `port.json` + `gameinfo.xml` at the ports
root, one `holygrail/` game folder. The `.port` contains the 2024.14.x
`libyoyo.so`, the patched data, the original `assets/options.ini`, and 101
absolute-path music aliases under
`/userdata/roms/ports/holygrail/saves/data/music/`, and the custom splash.

## 4. Hardware test results

### 3.1 Boot and display

* Launched with `XDG_RUNTIME_DIR=/var/run` (and later with EmulationStation
  running). The launcher logged `aarch64`, found the port archive, loaded the
  video plugin and started `gmloadernext.aarch64`.
* Log reached `Entering main loop`; screen captured with
  `fbgrab -d /dev/fb0` at 640×480, 32 bpp.
* Main menu rendered correctly. The game's 480×256 image is letterboxed inside
  640×480; no stretching or distortion.
* Textures uploaded from the external ASTC PVR pages; no GL texture error.
* Splash/language checks passed; no localisation error box.

### 3.2 Intro video and gameplay

* `data/video/story_en.mp4` (H.264 960×512 + AAC) played through
  `libgmlvideo-ffmpeg.so`; log showed `Loading video file
  data/video/story_en.mp4`.
* After the intro, gameplay and dialogue rendered; a dialogue prompt was
  advanced with injected `Z`.
* Input was exercised with `/dev/uinput` keyboard injection: Down moved the
  menu selection; Z confirmed/started and jumped; Right moved the player;
  Escape opened the pause menu. The game's controller layer also enumerated
  `ANBERNIC-keys` as player 0. A separate physical-pad button pass was not
  scripted; the game reads the pad natively, so that remains the one manual
  input check worth repeating.

### 3.3 Audio and music

* Initial SSH launch had no audio because `XDG_RUNTIME_DIR` was unset: SDL's
  ALSA output could not reach PipeWire and fell back to a silent dummy device
  (no `sink-input`, PCM closed).
* With `XDG_RUNTIME_DIR=/var/run` (the value set by KNULLI's
  `/etc/profile.d/xdg.sh`), PipeWire showed a 22050 Hz sink-input and card0
  PCM was RUNNING.
* A 2-second monitor capture during gameplay measured **peak 1401, RMS 327.7**
  (non-silent), confirming audible music/SFX rather than a silent stream.
* Menu music initially logged `AAssetManager_open failed` for
  `mus_menu.ogg`. After mirroring all 101 OGGs as absolute-path `.port`
  entries, `grep "Cannot locate .*music" log.txt` returned 0 and gameplay
  loaded `mus_wind.ogg` without errors.
* Some prior sessions logged `[AAsset] Cannot seek NULL asset` during stream
  startup. The monitor capture established that audio was audible in that
  session, but did not show whether every requested track started correctly.
  Treat the warning and reported dropouts as unresolved, not cosmetic.

### 3.4 Saves and reload

* `saves/settings.sav` (106 bytes) and `saves/grail_global.sav` (27 bytes) were
  created/updated.
* `saves/grail1.sav` reached 112 bytes and its mtime advanced after autosave and
  after "Quit To Menu" (15:30:30), proving writes to the game directory.
* After returning to the main menu and pressing Start again, the game resumed
  the checkpoint with four hearts instead of replaying the intro — save reload
  works.

### 3.5 Clean exit

Selecting **Pause → Quit To Desktop → Yes** produced:

```
MoveTaskToBack called.
###game_end###0
GMLoaderNext exit=0
```

The `gmloadernext` process and PipeWire sink-input disappeared; no crash or
error dialog. The launcher returned normally. EmulationStation was restarted
after testing with `/etc/init.d/S31emulationstation start`.

A later session observed while ES was running also ended with
`GMLoaderNext exit=0`; `grail1.sav` grew to 195 bytes, and the final screen was
the ES Ports list with **HOLY GRAIL for DUMMIES** selected. That confirms the
normal launch/exit path back to EmulationStation, not just the SSH test setup.

### 3.6 Resource use

* `gmloadernext.aarch64` RSS: ~289–320 MB during menu/gameplay.
* CPU: ~100–204 % (multi-threaded; H700 has four A53 cores).
* 973 MB RAM device; no OOM kill observed. Headroom is still limited, so
  `--astc-block 6x6` remains the fallback if future scenes pressure memory.

### 3.7 Loader splash revision

* Source inspection confirmed the colored square pattern is GMLoaderNext's
  deliberate XOR fallback: when neither `saves/splash.png` nor
  `assets/splash.png` exists, `gmloader/splash.cpp` draws that pattern.
* Added an original 640×480 pixel-art title card (`HOLY GRAIL / FOR DUMMIES`,
  cup emblem, “PORTMASTER EDITION / PLEASE WAIT”) at `.port:assets/splash.png`.
  It is generated by `scripts/make_splash.py` using only the Python standard
  library; it does not reuse or modify game texture pages.
* The updated private `.port` was installed on the RG40XX H after preserving a
  local backup; it matched the local private manifest.
* A burst of framebuffer captures during startup showed the custom card on
  frame 3; it fills the 640×480 screen without distortion. Later frames
  advanced into the game's own intro and menu screens.
* The loader log no longer reports `assets/splash.png` missing and does not
  emit `creating xor pattern`. The only splash-related file lookup is the
  expected absent optional `saves/splash.png`, followed by the packaged asset.
* The game exited normally with `GMLoaderNext exit=0`; EmulationStation was
  restarted and is running again.

### 3.8 AAsset seek runtime test build

* Rebuilt the runtime from `gmloader-next` revision
  `522d964025e8ecb739c5aeb0f57afaf6f7927849` with the AAsset seek patch in
  `patches/gmloader-aasset-seek.patch`. It reached the main loop, but the
  device displayed corrupted, dim orange square graphics.
* **Candidate rejected and rolled back.** The previously tested runtime and
  private package were restored.
* The Saracen battle audio was not tested with this candidate. The proposed
  runtime-level fix is not ready to ship; music remains an open issue.

### 3.9 Texture-compatible seek candidate

* Built a new test-only runtime from `jeod-gmloader` revision
  `02ef2c15f8bb6b05cbc7c8375a7bacc6a073697c`, which includes the GameMaker
  2024.14 texture-layout detector (`LoadTextureFromPNG_4` and
  `LoadTextureFromQOIF_4`), plus the seek-before-first-read change.
* The candidate was installed on the RG40XX H for testing only; the private
  distributable remained unchanged and the baseline was backed up locally.
* **Rendering smoke test: PASS.** The device log reports both texture hooks
  selecting variant 4, and a captured game menu renders normally (not orange
  squares). The process remains running and a PipeWire audio stream is
  present.
* The user reports no new problem so far and is performing more live testing.
  **Saracen battle music remains unverified in this report.** Do not mark the
  audio issue fixed until the relevant scenes and longer sessions pass.

### 3.10 AAsset stream/cursor regression fix

* Inspection of the Android asset shim exposed two defects relevant to streamed
  music: non-seek streams reopened the ZIP member on each read (resetting the
  cursor), and FMOD decoder threads could operate on the shared libzip archive
  concurrently. This also explains the intermittent invalid Vorbis bitstream
  errors observed in earlier logs.
* Added `patches/gmloader-aasset-streams.patch`: persistent per-asset cursor,
  safe initial seek, correct EOF/error results, and a mutex around shared ZIP
  operations. The older seek-only patch did not address cursor resets/races.
* The new `tests/build_aasset_test.py` builds the real AAsset shim against
  deterministic fixtures. On the RG40XX H, sequential reads, initial seek,
  SEEK_CUR/SEEK_END, EOF and 2,000 concurrent open/seek/read/close stream
  cycles all passed byte-for-byte. The previous seek-only shim failed both
  sequential cursor and concurrent stream checks.
* The prior runtime was backed up locally. The game reached its main loop;
  PipeWire sink inputs were active and no OGG bitstream/read/seek errors were
  emitted during the smoke test.
* SSH keyboard injection activated the KNULLI frontend overlay, preventing an
  independent remote reproduction. The user subsequently confirmed the
  rapid-death/respawn music bug is fixed in-game. The test process was stopped;
  EmulationStation remains running. Local save files were restored from the
  pre-test backup; no gameplay progress from the SSH smoke test was retained.

## 4. Remaining caveats

1. **Music aliases are install-path specific in the baseline runner.** Its
   `AAssetManager_open_impl` does exact zip-name lookup for absolute paths and
   has no filesystem fallback. The private package mirrors OGGs under
   `/userdata/roms/ports/holygrail/saves/data/music/`; this remains true for
   the absolute-alias build mode. The portable-music runner mode instead maps
   the known music path to relative ZIP entries and passed on RG40XX H / KNULLI.
   Other install environments remain untested.
2. **Streamed music:** AAsset cursor/concurrency defects and the reported
   rapid-respawn symptom are fixed. The portable-music candidate was also
   manually tested by the user on RG40XX H with no reported problems; the
   public package does not include a runtime binary.
3. **Steam features** are absent (stubbed/disabled): no achievements, overlay
   or cloud saves.
4. **Private package only.** It contains purchased game data and a proprietary
   GameMaker runtime and must not be redistributed.
5. **Other devices remain untested.** The optional
   `gmloader-aasset-portable-music.patch` is in a private ARM64 candidate and
   passed the host regression harness and an RG40XX H / KNULLI smoke test. It
   is not part of a public distributable; validate each target's ABI and
   runtime separately.

### 3.11 Portable-music candidate on RG40XX H / KNULLI

* Built GMLoaderNext from revision
  `02ef2c15f8bb6b05cbc7c8375a7bacc6a073697c` with both AAsset patches, and
  packaged the 101 OGG files as relative `saves/data/music/` ZIP entries.
* Private runner and `.port` identity details are intentionally omitted from
  this public report.
* The device log reached the main loop, PipeWire audio streams were active, and
  no missing streamed-music asset was reported. The user tested the candidate
  in-game and reported no problems.
* Original runtime, `.port`, and save files were backed up locally. Saves were
  not automatically restored after testing. Other consoles and
  install environments have not been tested.

## 5. Display-mask follow-up (RG40XX H / KNULLI, 2026-11-29)

* v4 successfully masked the bars but changed the GUI transform, which caused a
  zoomed/offset frame. Replaced that approach with a single Draw GUI End mask
  which draws outside the default GUI bounds without changing the transform.
* Built and installed private display-fix v6; its artifact hash is omitted.
* GMLoaderNext reached `Entering main loop` and detected the controller. The
  640×480 framebuffer capture showed the game at its normal centered scale and
  no obvious sprites in the letterbox bars. This was a visual spot-check, not
  an exhaustive test of every room or boundary effect.
* Stopped the runner; the log reported `GMLoaderNext exit=0`. The main save files
  remained byte-identical to the pre-v6 local backup.
* Static checks against v6 passed **18/18**. Audio and every game scene were not
  retested in this follow-up.

## 6. Reproduction

Build the private package on a PC that owns the game:

```bash
python3 scripts/build_private.py \
  --game "/path/to/HOLY GRAIL for DUMMIES" \
  --utmt /path/to/UndertaleModCli \
  --wrapper /path/to/2024.14.x-wrapper.apk \
  --runner /path/to/gmloadernext.aarch64 \
  --guest-libs /path/to/gmloader-next/lib/arm64-v8a \
  --video-plugin /path/to/libgmlvideo-ffmpeg.so \
  --astcenc /path/to/astcenc \
  --device-gamedir /userdata/roms/ports/holygrail
```

Then run the static suite:

```bash
python3 tests/run_static_tests.py
python3 scripts/build_public.py
```

The hardware run is only considered valid when the device evidence above can
be reproduced: main menu, intro video, gameplay input, audible audio, saved
game reload, and `GMLoaderNext exit=0`.
