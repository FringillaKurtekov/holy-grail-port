# Building the private test port

**Language:** English · [Русский](BUILDING.ru.md)

This guide builds a **private, local-use** package from files and tools that you
obtain separately. It does not create a ready-to-run public release. The public
source ZIP is only a launcher/configuration example and cannot run without the
external game and runtime files.

Before proceeding, read [`legal.md`](legal.md). Steam's Subscriber Agreement
restricts reverse engineering, decompiling, deriving source, and modifying
Steam content unless Valve has given written consent or applicable law permits
it. This build guide is technical documentation, not permission or legal advice.

## 1. Host and storage

The scripts are intended for Linux or WSL2 with Python 3, Git, Bash, and enough
free disk space for the extracted game, texture intermediates, and output. Allow
several GB of temporary space; the finished private ZIP is roughly 420 MB and
the extracted port is roughly 500 MB. Do not build inside a synced/public folder.

The commands below assume the shell is at the root of a clean clone:

```bash
git clone https://github.com/FringillaKurtekov/holy-grail-port.git
cd holy-grail-port
```

No Python packages need to be installed; the Python scripts use the standard
library. The external executables listed below are still required.

## 2. Required inputs

Keep all proprietary or locally obtained files outside the tracked source tree.
The builder will not download them.

| Input | Requirement | Used for |
| --- | --- | --- |
| Game install | Your own Steam install, App ID `4435720`, tested build `26355069` | `data.win`, language JSON, music, videos |
| [UndertaleModCli](https://github.com/UnderminersTeam/UndertaleModTool/releases) | Version `0.9.2.0` was used; executable on the build host | Applying the included GameMaker data scripts |
| GameMaker Android runtime | ARM64 `libyoyo.so` for `2024.14.x` (tested `2024.14.1`); provide either the wrapper APK or the extracted `.so` from a Release asset | Runtime embedded in the local game package |
| GMLoaderNext runner | ARM64 build compatible with the wrapper; preferably built with the AAsset stream patch below | Loads the Android runner on the device |
| GMLoaderNext guest libraries | `libm.so`, `libc++_shared.so`, `libcompiler_rt.so` from its `lib/arm64-v8a` redist directory | Android compatibility layer |
| PortMaster FFmpeg video plugin | `libgmlvideo-ffmpeg.so`, compatible with the runner/device | MP4 cutscenes |
| `astcenc` | Executable for the build host | Compresses the game's texture pages to ASTC |

The tested plugin is byte-for-byte matched by SHA-256 to the 4,168,600-byte
PortMaster Deltarune plugin. Its accompanying notice identifies FFmpeg 4.4.5,
statically linked under LGPL-2.1-or-later. Include matching FFmpeg notices and
provide the corresponding source/build information with a binary Release. See
[`legal.md`](legal.md).

### Build the installable PortMaster package

The release builder creates one PortMaster ZIP containing the runner, runtime,
device-side conversion tools and notices—but no Steam game files. The packaged
runner must include both the AAsset stream patch and the portable-music patch.
The release builder checks for the portable-music path marker and rejects a
runner that lacks it.
Extract `libyoyo.so` from a matching wrapper APK if needed:

```bash
unzip -p "/path/to/2024.14.x-wrapper.apk" lib/arm64-v8a/libyoyo.so \
  > local/libyoyo.so
```

Build the self-contained ARM64 UndertaleModCli from the pinned upstream tag:

```bash
bash scripts/build_utmt_arm64.sh "$ROOT/local/device-tools/utmt-linux-arm64"
```

Prepare the remaining maintainer inputs: ARM64 NEON `astcenc`, ARM64 Info-ZIP
`zip`, and a notices directory
containing the applicable licenses for GMLoaderNext, UndertaleModCli, astcenc,
Info-ZIP, .NET 10.0.15 and its dependencies, SDL_kitchensink and FFmpeg. The
repository carries the .NET runtime notices and SDL_kitchensink license; retain
them in the package. Obtain the matching FFmpeg notices from the
[PortMaster Deltarune runtime notices](https://github.com/PortsMaster/PortMaster-New/tree/main/ports/deltarune/deltarune/license).
Then assemble the installable package:

```bash
python3 scripts/build_port_release.py \
  --runner "$RUNNER" \
  --libyoyo "$ROOT/local/libyoyo.so" \
  --guest-libs "$GUEST_LIBS" \
  --video-plugin "$VIDEO_PLUGIN" \
  --utmt-dir "/path/to/UndertaleModCli-linux-arm64" \
  --astcenc "/path/to/astcenc-neon" \
  --zip "/path/to/zip-aarch64" \
  --notices-dir "/path/to/third-party-notices" \
  --out "$ROOT/dist/release"
```

The resulting `holygrail.zip` is a files-needed PortMaster package.
Users add their own Windows Steam files to `holygrail/gamedata/`; on first launch
the packaged patcher converts those files on-device. The setup has been run on
the RG40XX-V / KNULLI; the user confirmed graphics and music. Broader gameplay
and save/reload coverage remains open. Review `RELEASE-MANIFEST.json`, licenses,
binary versions and package contents before publication.

### Check the game install

The known-good game folder should contain at least:

```text
data.win
data/en.json
data/ru.json
data/video/story_en.mp4
data/video/story_ru.mp4
data/music/*.ogg
```

The checked `data.win` SHA-256 is:

```text
7e263f0f334ab15777ee5a2cb9338bb106642b47f8f6419afb32fe2b96785a48
```

Check it before building (replace the path, quoting it if it contains spaces):

```bash
sha256sum "/path/to/HOLY GRAIL for DUMMIES/data.win"
```

The script warns if the hash differs, but a warning does not mean a different
game build is compatible. The data adaptation scripts and resource-count checks
were validated against build `26355069`; stop and investigate if your file is
different.

## 3. Build a compatible GMLoaderNext runner

The repository contains GPL-2.0 patches, not GMLoaderNext source or a binary.
For the tested music fix, build the runner from the pinned JeodC fork revision
and apply `gmloader-aasset-streams.patch`. The patch README records provenance
and the superseded alternative.

```bash
mkdir -p local/tool-src
git clone --recursive https://github.com/JeodC/gmloader-next.git \
  local/tool-src/gmloader-next
git -C local/tool-src/gmloader-next checkout \
  02ef2c15f8bb6b05cbc7c8375a7bacc6a073697c
git -C local/tool-src/gmloader-next submodule update --init --recursive
git -C local/tool-src/gmloader-next apply --check \
  "$PWD/patches/gmloader-aasset-streams.patch"
git -C local/tool-src/gmloader-next apply \
  "$PWD/patches/gmloader-aasset-streams.patch"
```

Build it with the cross-compiler, target SDL2/zlib development libraries, and
LLVM/Clang development files required by the upstream project. The exact
toolchain paths vary by distribution. This is the form shown by the upstream
build instructions; adjust `LLVM_FILE` and `LLVM_INC` to match your host:

```bash
cd local/tool-src/gmloader-next
make -f Makefile.gmloader \
  ARCH=aarch64-linux-gnu \
  LLVM_FILE=/usr/lib/llvm-11/lib/libclang-11.so.1 \
  LLVM_INC=/usr/aarch64-linux-gnu/include/c++/10/aarch64-linux-gnu \
  -j"$(nproc)"
cd ../../..
```

The expected runner output is:

```text
local/tool-src/gmloader-next/build/aarch64-linux-gnu/gmloader/gmloadernext.aarch64
```

The corresponding guest libraries should be available under:

```text
local/tool-src/gmloader-next/lib/arm64-v8a/
```

For texture compression, obtain the host executable from the
[astc-encoder releases](https://github.com/ARM-software/astc-encoder/releases).
The builder calls the `astcenc` CLI with `-cl` and the selected block size.

If the cross-build fails, consult the upstream
[GMLoaderNext build instructions](https://github.com/JeodC/gmloader-next#building-and-deploying-example)
for the dependencies and toolchain settings for your distribution. Do not
silently substitute a runner for a different GameMaker ABI; a mismatched
wrapper/runner pair can fail at startup or render incorrectly.

### Optional: portable music paths

The default build writes music aliases for the device install path. To avoid
those aliases, build the runner with **both**
`gmloader-aasset-streams.patch` and then
`gmloader-aasset-portable-music.patch`, and pass `--portable-music` to the port
builder. This mode only received a smoke test on RG40XX H / KNULLI; other
devices and install layouts are untested. Do not use the superseded
`gmloader-aasset-seek.patch` in place of the stream patch.

## 4. Set paths and build

Use absolute paths, especially when running from WSL. For a Windows Steam
library, the game path may look like `/mnt/c/Program Files (x86)/Steam/steamapps/common/HOLY GRAIL for DUMMIES`.
Set the variables to your own locations:

```bash
ROOT="$PWD"
GAME="/path/to/HOLY GRAIL for DUMMIES"
UTMT="/path/to/UndertaleModCli"
LIBYOYO="$ROOT/dist/runtime/runtime/lib/arm64-v8a/libyoyo.so"
RUNNER="$ROOT/local/tool-src/gmloader-next/build/aarch64-linux-gnu/gmloader/gmloadernext.aarch64"
GUEST_LIBS="$ROOT/local/tool-src/gmloader-next/lib/arm64-v8a"
VIDEO_PLUGIN="/path/to/libgmlvideo-ffmpeg.so"
ASTCENC="/path/to/astcenc"
DEVICE_GAMEDIR="/userdata/roms/ports/holygrail"
STAGE="$ROOT/local/stage-built-$(date +%Y%m%d-%H%M%S)"
```

Run the private builder:

```bash
python3 scripts/build_private.py \
  --game "$GAME" \
  --utmt "$UTMT" \
  --libyoyo "$LIBYOYO" \
  --runner "$RUNNER" \
  --guest-libs "$GUEST_LIBS" \
  --video-plugin "$VIDEO_PLUGIN" \
  --astcenc "$ASTCENC" \
  --device-gamedir "$DEVICE_GAMEDIR" \
  --astc-block 4x4 \
  --out "$ROOT/dist/private" \
  --stage "$STAGE"
```

Pass either `--libyoyo` (standalone runtime from the Release bundle) or
`--wrapper` (an APK from which the builder extracts `libyoyo.so`). `--stage`
must name a directory that does not already exist. The script refuses
to overwrite it; choose a new timestamped path for each build. The builder reads
the Steam install without modifying it, creates temporary texture/data outputs,
and writes:

* `dist/private/holygrail-private.zip` — **private**, contains the purchased
  game data and proprietary runtime components;
* the staged PortMaster tree at the path in `STAGE` — also **private** and
  contains game data and runtime components.

The normal build uses ASTC 4×4 and aliases each OGG under the absolute
`--device-gamedir` path in the `.port` file. The path must match the eventual
device install directory. If the device is memory-constrained, `--astc-block
6x6` lowers texture memory at reduced visual quality. `--no-music-aliases`
intentionally disables the aliases and results in silent streamed music on the
standard runner; it is for diagnosis, not normal use.

For the optional portable-music runner described above, add:

```bash
  --portable-music
```

Do not pass `--portable-music` unless the runner was built with both required
patches.

## 5. Verify the private build

Check that the archive is readable and run the tests against the exact build
outputs. These commands only inspect local files; do not upload them:

```bash
python3 -m zipfile -t "$ROOT/dist/private/holygrail-private.zip"
GRAIL_PRIVATE="$ROOT/dist/private/holygrail-private.zip" \
GRAIL_STAGE="$STAGE" \
python3 tests/run_static_tests.py
```

The test suite checks archive layout, hashes recorded in the private manifest,
PVR texture headers, the launcher/configuration, and the public-package
allowlist. Hardware testing is still required; static checks do not prove that
the game runs correctly on a device.

## 6. Install and smoke-test on the handheld

1. Back up any existing `<ports>/holygrail/saves/` directory.
2. Transfer `holygrail-private.zip` privately to the device/SD card.
3. Extract it **into the PortMaster `ports` directory**. The resulting launcher
   should be `<ports>/HOLY GRAIL for DUMMIES.sh`; do not extract into an extra
   nested directory.
4. Confirm that the install path matches `--device-gamedir` when using the
   normal absolute-alias build.
5. Launch from EmulationStation/PortMaster. Let the first boot finish and
   check `holygrail/log.txt` for the main loop, video plugin, and audio startup.
6. Test intro video, gameplay/input, audible music and effects, save/reload, and
   clean exit. The known baseline is RG40XX H / KNULLI; other devices are not
   established as compatible.

The launcher sets `XDG_RUNTIME_DIR=/var/run` if missing, which is needed for
SDL audio to reach PipeWire on the tested firmware. For failures, collect the
device log and firmware/device details; see the README troubleshooting table.

## 7. Build the source-only ZIP (optional)

This is not the runnable build. It contains only the allowlisted launcher,
metadata, configuration, instructions, and package MIT notice:

```bash
python3 scripts/build_public.py --out "$ROOT/dist/public"
python3 -m zipfile -l "$ROOT/dist/public/holygrail.zip"
```

The builder fails closed if files are added to or removed from its allowlist.
Never add `local/`, `dist/private/`, game files, runtime binaries, or a runnable
archive to Git or the public ZIP. See [`legal.md`](legal.md) for license and
Steam-term caveats.
