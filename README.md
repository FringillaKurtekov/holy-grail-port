# HOLY GRAIL for DUMMIES — experimental PortMaster port (RG40XX H / KNULLI)

**Experimental; not a ready-to-run public release.** The baseline private build
was smoke-tested on an Anbernic RG40XX H / KNULLI (2026-11-14): boot, menu,
intro, gameplay, input, audio, saves and clean exit. The reported intermittent
music loss after respawn has been fixed and confirmed in-game; see
`tests/test-report.md` for the test scope and remaining caveats. The hardware
test used private game files, not the source-only public ZIP.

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
| `scripts/build_public.py` | builds the shareable, source-only ZIP |
| `scripts/make_splash.py` | generates the original 640×480 pixel-art loader splash |
| `scripts/patch_private_splash.py` | updates an existing private ZIP without rerunning texture export |
| `scripts/adapt.csx` | GameMaker data patch (fullscreen + native-handheld display) |
| `scripts/export_textures.csx`, `scripts/stub_textures.csx` | texture externalisation for the 1 GB device |
| `scripts/texture_tools.py` | PNG → ASTC 4x4 → PVR packing and 2×1 stub generation |
| `tests/run_static_tests.py` | checks that do not need the handheld |
| `tests/test-report.md` | results and the hardware test plan |
| `docs/compatibility.md` | component/device compatibility matrix |
| `docs/legal.md` | what may and may not be distributed |
| `docs/PUBLISHING.md` | source-only publication checklist |
| `patches/` | experimental GPL-2.0 GMLoaderNext patch and provenance |

The public ZIP contains no game data, no runner and no binaries. It cannot
launch. That is deliberate: the game files and the GameMaker runtime are not
redistributable (see `docs/legal.md`).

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
       ├─ holygrail.port             (zip: runner + data + options + music aliases)
       │    ├─ lib/arm64-v8a/libyoyo.so   2024.14.x Android runner
       │    ├─ assets/game.droid    patched, extension removed, 2×1 texture stubs
       │    ├─ assets/options.ini   original GameMaker options
       │    └─ /userdata/.../saves/data/music/*.ogg   absolute-path aliases
       ├─ lib/arm64-v8a/            libm, libc++_shared, libcompiler_rt
       ├─ libs.aarch64/libgmlvideo-ffmpeg.so   MP4 cutscene backend
       ├─ saves/textures/*.pvr       real texture pages, ASTC 4x4
       └─ saves/data/                language JSON, music, story videos
```

Why the data lives outside `game.droid`:

* `data/en.json`, `data/ru.json` are read with `file_find_first("data/*.json")`
  and `file_read`, relative to the runner's save directory. Without them the
  game refuses to start and shows a localisation error.
* `data/music/*.ogg` (173 MB) and `data/video/*.mp4` (22 MB) are streamed at
  runtime, also relative to the save directory. The video plugin additionally
  prefixes the configured `save_dir` itself.
* The GMLoaderNext `AAssetManager_open` shim only reads entries from the
  `.port`/APK zip. For absolute save-dir paths it performs an exact zip-name
  lookup instead of falling back to the filesystem. The game asks for
  `/userdata/roms/ports/holygrail/saves/data/music/<name>.ogg`, so the private
  build mirrors every OGG under that exact absolute name. This is the one
  device-path-specific part of the package; `--device-gamedir` sets it.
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

## 4. Building the private test package

Requirements:

* a PC that owns the game (Steam App ID 4435720, build 26355069);
* Python 3;
* [UndertaleModCli](https://github.com/UnderminersTeam/UndertaleModTool/releases)
  (0.9.2.0 was used);
* GMLoaderNext `aarch64` build and an Android 2024.14.x GameMaker wrapper
  (`libyoyo.so`), e.g. from the
  [GMloader-ports wrappers](https://github.com/Fraxinus88/GMloader-ports);
* the three guest libraries from GMLoaderNext's `lib/arm64-v8a` redist folder
  (`libm.so`, `libc++_shared.so`, `libcompiler_rt.so`), passed as
  `--guest-libs`;
* the FFmpeg video plugin `libgmlvideo-ffmpeg.so` from a current PortMaster
  GameMaker port;
* `astcenc` from the
  [ARM astc-encoder releases](https://github.com/ARM-software/astc-encoder/releases).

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

The build runs two UndertaleModTool passes that matter for the runner:

1. `adapt.csx` forces fullscreen and disables the desktop window-restore path.
2. `remove_shell_extension.csx` removes the Windows-only
   `execute_shell_simple_ext` extension/function. GMLoaderNext resolves
   extension declarations at load time even when the GML never calls them.
3. `make_splash.py` creates the original title card using only the Python
   standard library; the builder stores it as `assets/splash.png`.

Output: `dist/private/holygrail-private.zip`. It is larger than the earlier
package because the 173 MB of external OGGs are also mirrored as absolute-path
entries inside `holygrail.port` for the runner. The original Steam installation
is only read, never modified.

The build is reproducible and guarded: `data.win` is hashed against
`7e263f0f334ab15777ee5a2cb9338bb106642b47f8f6419afb32fe2b96785a48`. A different
build prints a warning and should be re-analysed. Use
`--no-music-aliases` only for a knowingly silent build.

## 5. Installing on KNULLI

1. Back up `<ports>/holygrail/saves/` if it already exists.
2. Extract `holygrail-private.zip` **into the Ports folder**. The archive root
   contains `HOLY GRAIL for DUMMIES.sh`, `port.json`, `gameinfo.xml` and one
   `holygrail/` game folder, matching the PortMaster layout.
3. Refresh the Ports list in EmulationStation.

Expected disk use: ~500 MB unpacked (96 MB textures + 189 MB streamed data +
22 MB data file + ~201 MB port archive with music aliases + runner/plugin).
The music aliases duplicate the external OGGs; that is the price of the current
runner's AAsset implementation.

## 6. Controls

The game reads the controller natively, so the `.gptk` file deliberately maps
almost nothing (double input would otherwise occur).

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

1. **Music aliases are install-path specific in the verified build.** The
   private package mirrors OGGs under
   `/userdata/roms/ports/holygrail/saves/data/music/...`; for another install
   path, rebuild with the matching `--device-gamedir`. An experimental alternative
   is `patches/gmloader-aasset-portable-music.patch`, which maps those requests
   to relative ZIP entries; it requires rebuilding GMLoaderNext with both that
   patch and `gmloader-aasset-streams.patch`, then building with
   `--portable-music`. The portable candidate passed a hardware smoke test on
   RG40XX H / KNULLI on 2026-11-28; other devices and install environments
   remain untested.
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
| `Cannot locate .../saves/data/music/*.ogg` | `log.txt` | install path differs from `music_alias_prefix`; rebuild with `--device-gamedir` |
| No music/SFX, PipeWire sink-input empty | launch environment | `XDG_RUNTIME_DIR` missing; use PortMaster/ES or export `/var/run` |
| Intermittent music loss after respawn | runtime | verify the installed runtime includes `gmloader-aasset-streams.patch` |

Collect `holygrail/log.txt`, `dmesg | tail`, and the CFW version before
reporting anything.

## 10. Project status

* Static analysis: complete.
* Package assembly: complete (private + public).
* Static tests: see `tests/test-report.md`.
* Baseline core hardware test: **PASS on Anbernic RG40XX H / KNULLI,
  2026-11-14** — boot, main menu, intro video, gameplay, input, audible audio,
  save/reload and clean exit were exercised. This does not establish that music
  never drops in every scene. The AAsset stream fix passes automated
  concurrent-read tests and the rapid-respawn scenario; see `tests/test-report.md` §3.
* Custom startup splash: **verified on the RG40XX H**; the XOR squares are gone.
* Public release: no ready-to-run port is provided. The source-only archive
  contains no game data or runtime; review the per-file licensing notes before
  redistributing the repository or archive. The private ZIP is not for release.

## 11. Licence

Original project materials are licensed under MIT, subject to the exclusions
and scope described in the root [`LICENSE`](LICENSE). The GMLoaderNext patches
have separate GPL-2.0 terms and license copy under `patches/`. Game content and
runtime binaries are not part of the public source archive. See `docs/legal.md`
and `docs/PUBLISHING.md` before redistributing anything.
