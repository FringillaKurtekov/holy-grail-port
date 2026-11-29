# Installation

**Language:** English · [Русский](INSTALL.ru.md)

## Runtime assets in GitHub Releases

This project does **not** provide a ready-to-run game package. GitHub Releases
are intended to include the non-game runtime assets used by the PortMaster
GameMaker workflow: GMLoaderNext, `libyoyo.so`, its guest libraries, and the
video plugin. This follows the packaging convention described in the
[PortMaster GameMaker guide](https://portmaster.games/contribute/porting/engines/gamemaker-studio/).
The GameMaker runtime terms describe distribution as an integrated and
inseparable part of content; this project does not have written clearance from
Opera/YoYo Games. See [`legal.md`](legal.md) for the terms and known limits.

Even if a Release provides all legally redistributable runtime binaries, it
does **not** contain the game-specific files generated from your Steam install.
The current builder adapts your own `data.win`, exports and converts textures,
and packages your game data locally. A runtime-binaries bundle alone is not an
installable game port. Do not download or use a purported ready-to-run archive
containing game data unless you have independently verified its provenance and
rights.

## 1. Prepare the Release assets

1. Open the project's [GitHub Releases](https://github.com/FringillaKurtekov/holy-grail-port/releases).
2. Select a Release whose notes list the target (currently tested:
   Anbernic RG40XX H with KNULLI), supported GameMaker version, asset contents,
   checksums, and licences/notices.
3. Download the runtime/build-tools asset(s) named in that Release. Do not
   substitute a binary from another release or device build. Extract them to a
   private working directory, not into the public source tree.
4. Confirm the assets include the components that the build guide requires:
   ARM64 `gmloadernext.aarch64`, the three guest libraries, a compatible
   `libgmlvideo-ffmpeg.so`, and ARM64 `libyoyo.so`. `astcenc` and UndertaleModCli are host build tools and may
   be separate downloads if the Release does not include them.

Release asset filenames and directory layout are defined by each Release's
notes. If a required component is missing, follow the full
[build guide](BUILDING.md) to obtain/build it. Do not assume a source archive
contains prebuilt binaries.

## 2. Build your personal game package

You need your own Steam installation (App ID `4435720`) and the build tools. The
Release binaries do not replace your game files, and the build process does not
download them. Follow [Building the private test port](BUILDING.md) for the
complete prerequisites and commands. Set the command's paths to the files you
downloaded from the selected Release, for example:

```bash
--runner "/path/to/release/runtime/gmloadernext.aarch64" \
--libyoyo "/path/to/release/runtime/lib/arm64-v8a/libyoyo.so" \
--guest-libs "/path/to/release/runtime/lib/arm64-v8a" \
--video-plugin "/path/to/release/runtime/libs.aarch64/libgmlvideo-ffmpeg.so"
```

The exact paths depend on the Release asset layout. The output
`dist/private/holygrail-private.zip` includes game data from your Steam install;
keep it private. Do not upload it to GitHub Releases or share it.

## 3. Install on the device

1. Back up `<ports>/holygrail/saves/` if it already exists.
2. Copy the private ZIP to the device/SD card using a private transfer method.
3. Extract it **directly into the PortMaster `ports` directory**. The launcher
   should be `<ports>/HOLY GRAIL for DUMMIES.sh`, with the game folder at
   `<ports>/holygrail/` — not nested as `<ports>/holygrail/holygrail/`.
4. The default music aliases are tied to the install path
   `/userdata/roms/ports/holygrail`. If using another path, rebuild with the
   matching `--device-gamedir`; see the build guide before installing.
5. Refresh the Ports list in EmulationStation and launch the port.
6. Check `holygrail/log.txt` and test video, input, music/effects, save/reload,
   and clean exit.

The known-good test target is Anbernic RG40XX H / KNULLI. Other hardware and
firmware combinations have not been confirmed. For issues, collect the device,
firmware version, and `holygrail/log.txt`; see the troubleshooting section in
the [README](../README.md#9-troubleshooting).

## Source-only ZIP

The `holygrail.zip` produced by `scripts/build_public.py` is **not an installer**
and cannot launch the game. It contains source/configuration files only, with no
game data, runner, or runtime binaries. Use the local build workflow above.
