# Compatibility matrix

Legend:

* **Verified** — checked directly on the referenced artifact.
* **Source-verified** — the behaviour is proven by reading the game's
  decompiled GML or the loader/plugin source, but has not been executed.
* **Assumed** — plausible, not proven.
* **Untested** — no evidence yet.
* **Unsupported** — known not to work.

## 1. Components

| Component | Version / identity | Status | Evidence |
| --- | --- | --- | --- |
| Game build | Steam build 26355069, `v1.1.0.6` | Verified | file sizes, `data.win` SHA-256 |
| GameMaker runtime in data | 2024.14.1.0, bytecode 17 | Verified | UTMT metadata |
| Build type | VM bytecode, not YYC | Verified | `Is YYC - False` |
| Android runner wrapper | `libyoyo.so`, 2024.14.x, arm64-v8a | Verified on device | boot, menu, gameplay, audio |
| GMLoaderNext | packaged build 2026-07-19; test-only candidate from `jeod-gmloader` `02ef2c1` | Baseline verified; candidate rendering smoke-tested | candidate selects GameMaker 2024.14 texture variant 4 and renders the menu correctly; not yet packaged or audio-regression-tested |
| Guest libs | `libm.so`, `libc++_shared.so`, `libcompiler_rt.so` | Verified on device | copied to `lib/arm64-v8a` |
| Video plugin | `libgmlvideo-ffmpeg.so`, 4,168,600 bytes | Verified on device | intro MP4 played |
| Texture compression | ASTC 4×4, PVR format `0x1B` | Verified on device | 25 PVR pages uploaded, no GL error |
| Display scaling | 480×256 logical, 4:3 preserved | Verified on device | screenshot 640×480, letterboxed, no stretch |
| Controller input | native gamepad, rebindable | Verified on device (injected) | pad enumerated as `ANBERNIC-keys`; uinput events moved menu/player and jumped |
| Save files | `settings.sav`, `grail1..3.sav`, `grail_global.sav` | Verified on device | 112-byte `grail1.sav` written, reloaded |
| Audio | FMOD → SDL → ALSA → PipeWire | Verified on device | sink-input 22050 Hz, monitor peak 1401/RMS 328 |
| Music streaming | OGG from `saves/data/music` + `.port` aliases | Extended test pending | baseline playback was audible but intermittent dropouts were reported; test-only candidate renders the menu and is undergoing user testing; Saracen scene not yet documented as passed |
| Loader splash | Original 640×480 pixel-art PNG | Verified on device | captured during boot; XOR fallback removed |
| Steam features | stubbed, absent | Source-verified | `stubs_steam.cpp`, `disable_extensions` |
| URL shell extension | removed | Verified on device | `execute_shell_simple_ext` patch; no load error |

## 2. Device / firmware

| Target | Status | Notes |
| --- | --- | --- |
| Anbernic RG40XX H, KNULLI | **Verified PASS (2026-11-14; portable music 2026-11-28)** | H700, 1 GB RAM, 640×480; game flow, audio, saves, exit, revised splash, and portable-music smoke test verified |
| Anbernic RG40XX H, muOS / stock | Untested | launcher requires PortMaster `control.txt` |
| Other H700 devices (RG35XX H/Plus/SP, RG40XX V) | Untested | same SoC/GPU; use matching `--device-gamedir` aliases or the untested portable-music runner/build mode |
| 1 GB RAM devices | Verified with caution | tested RSS ~290–320 MB; OOM not observed, but headroom is limited |
| 2 GB+ devices | Expected easier | could use ASTC 4×4 without concern |

## 3. Feature matrix

| Feature | Windows (reference) | Planned handheld | Status |
| --- | --- | --- | --- |
| Native resolution | 1440×768 window | 640×480 panel, 480×256 image | Verified on device |
| Aspect ratio | 16:9-ish window | 4:3 letterbox, no stretching | Verified on device |
| Keyboard | yes | not used (uinput only for tests) | — |
| Controller | optional | required | Verified on device |
| Rumble | — | disabled (`disable_rumble`) | by design |
| Music streaming | OGG files | OGG from `saves/data/music` + absolute aliases in `.port` | Partial: audible baseline playback; intermittent issue and candidate regression testing remain |
| MP4 cutscenes | Windows video | FFmpeg plugin | Verified on device (`story_en.mp4`) |
| Russian / English | both | both | files shipped |
| Save slots | 3 | 3 | Verified on device |
| Steam achievements | yes | no | unsupported |
| Steam overlay / screenshots | yes | no (stubs) | unsupported |
| Steam Cloud | yes | no | unsupported |
| Mouse / touch | n/a | no | — |

## 4. Runtime assumptions that must hold

1. `libyoyo.so` is really 2024.14.x. A mismatched wrapper usually fails early
   with unresolved symbols or a `Function_Add` abort.
2. The loader can find the `LoadTextureFromPNG` signature for the 2024.14
   texture struct (variant 4). If not, it logs
   `could not find PNG signature` and stops.
3. Mali-G31 exposes `GL_KHR_texture_compression_astc_ldr` in the SDL/GLES
   context. If not, texture upload fails with a GL error.
4. The FFmpeg plugin can open the game's H.264/AAC MP4 files with the
   libraries it was built against.
5. The runner's save directory is writable and resolves relative reads there;
   this is what makes `saves/data` and `saves/textures` work.
6. Streamed music is reachable through the runner's AAsset shim. The verified
   build mirrors each OGG under its absolute install path inside the `.port`
   archive, so another install path requires a matching `--device-gamedir`.
   The optional relative-path fallback in
   `gmloader-aasset-portable-music.patch` is compiled, fixture-tested, and
   smoke-tested on RG40XX H / KNULLI (2026-11-28); other devices remain
   untested. It must be paired with `build_private.py --portable-music`.
7. `XDG_RUNTIME_DIR` points at `/var/run` so SDL's ALSA output can reach the
   PipeWire socket. PortMaster/ES normally provides it; the launcher also sets
   a fallback.

Each assumption has a distinct log line, so a single boot log identifies the
first one that fails.

## 5. Minimum requirements for a hardware test

* KNULLI with PortMaster installed and up to date;
* the private package built from the owner's Steam copy;
* ~500 MB free on the ports partition;
* a controller (built-in);
* a way to retrieve `holygrail/log.txt` (SSH, SFTP or SD card).

## 6. Version pinning summary

```
Game data  : Steam 26355069 / data.win 7e263f0f...85a48
Engine     : GameMaker 2024.14.1.0, bytecode 17, VM
Loader     : gmloadernext.aarch64 BUILD_DATE_20260719_003848
Wrapper    : libyoyo.so 0a5168c5...ba202 (2024.14.x)
Plugin     : libgmlvideo-ffmpeg.so 9878824b...720e4
Guest libs : libm 4c74a629..., libc++ c0e17171..., compiler_rt d9a4cc6e...
Textures   : ASTC 4x4, 25 pages, 96.0 MiB
Port zip   : 210,787,085 bytes, 105 entries (splash + 101 music aliases)
Private ZIP: 418,794,652 bytes, SHA-256 2ee0007e...1b412661
Splash     : 640x480 PNG, 24,854 bytes, source-generated, verified on device
Public ZIP : 5,608 bytes, SHA-256 02fd0a0f...264ece
Tested     : Anbernic RG40XX H / KNULLI, 2026-11-14
```
