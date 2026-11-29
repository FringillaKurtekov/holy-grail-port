# FFmpeg video plugin source status

This records the source identity for the video plugin in the experimental
PortMaster archive. It is not a claim that LGPL compliance is complete.

## Identified materials

* Plugin binary: `holygrail/libs.aarch64/libgmlvideo-ffmpeg.so`, 4,168,600 bytes;
  its known tested SHA-256 is recorded in `docs/compatibility.md`.
* The binary matches the PortMaster Deltarune plugin by the recorded hash.
* Plugin implementation and Makefile: [JeodC/gmloader-next at
  `02ef2c15f8bb6b05cbc7c8375a7bacc6a073697c`](https://github.com/JeodC/gmloader-next/tree/02ef2c15f8bb6b05cbc7c8375a7bacc6a073697c/plugins/video-ffmpeg).
  Relevant files include `plugins/video-ffmpeg/Makefile`,
  `plugins/video-ffmpeg/src/plugin_main.cpp`, and `gmloader/video_ffmpeg.cpp`.
* The Makefile links FFmpeg static archives `libavformat`, `libavcodec`,
  `libswresample`, `libswscale`, and `libavutil`. It compiles source from
  `SDL_kitchensink`; the superproject pins that submodule at
  `84b82fd00fda3ce8cd47e22139d3c07d2c0ac0dc`.
* The PortMaster notice identifies FFmpeg n4.4.5, LGPL-2.1-or-later, static
  linking, and a minimal LGPL-only configuration. Unmodified FFmpeg source is
  available at <https://ffmpeg.org/releases/ffmpeg-4.4.5.tar.xz>.
* Binary-package notices are included under
  `ports/holygrail/holygrail/licenses/third-party/`.
* `bash scripts/build_ffmpeg_source_bundle.sh` creates an attachment containing
  the pinned GMLoaderNext tree, pinned SDL_kitchensink source and FFmpeg 4.4.5
  source archive. Attach it beside any release binary that includes this plugin.

## Build-record limitation

The supplied `FFmpeg.README` says the build used `--disable-everything` plus a
fixed LGPL-only set and points to `gmloader-next build.txt` for the exact
configure line. That file is not present at the pinned GMLoaderNext revision.
The plugin Makefile expects already-built FFmpeg archives, so it does not
document how those archives were configured or built. The exact original binary
cannot currently be reproduced bit-for-bit from the available record.

This is a build reproducibility and independent-verification gap, not by itself
proof of an LGPL violation: LGPL-2.1 does not require a bit-identical rebuild.
For static linking, §6 requires the corresponding FFmpeg source and the
application/plugin source or object materials that let a recipient modify the
library and relink the work. The source bundle created by the script above
provides the pinned FFmpeg source, GMLoaderNext/plugin source and Makefile, and
the pinned SDL_kitchensink source. Publish that bundle, or give direct,
version-pinned links to equivalent source and relinking materials alongside the
binary. A link to the repository root alone is not a clear source offer. State
that the exact original configure flags were not recovered; do not present an
invented command as the historical recipe. The
accompanying upstream notice identifies the build as LGPL-only, but that claim
has not been independently confirmed from the binary. FFmpeg's
[compliance guidance](https://ffmpeg.org/legal.html) recommends recording the
configure/build details.
