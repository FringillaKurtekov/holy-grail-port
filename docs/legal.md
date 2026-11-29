# Licensing and distribution

This project mixes materials with different distribution terms. The source-only
ZIP contains no binaries. The installable PortMaster package is intended to
contain the runtime and on-device conversion tools, but no game files. Users
provide their own Steam files; first launch prepares a local `.port` on-device.

## 1. The game (proprietary)

* `data.win`, `data/` (music, videos, language files), `HolyGrail.exe`,
  `steam_api64.dll`, `Steamworks_x64.dll`, and every texture, sound, sprite and
  string extracted from them belong to the game's authors and publisher.
* This project does not claim permission to redistribute the game or extracted
  game content. Check the applicable game/Steam terms for your own use; this
  document is a packaging policy, not legal advice.
* Private technical notes based on examining the game are intentionally
  excluded from the public repository. The [Steam Subscriber Agreement, §2.G](https://store.steampowered.com/subscriber_agreement/)
  restricts reverse engineering, decompiling, deriving source, and modifying
  Steam Content and Services without Valve's prior written consent, except
  where applicable law permits otherwise. A developer's permission may address
  the developer's rights, but does not by itself change the separate Steam
  agreement with Valve. No accessible game-specific EULA was found on the
  [Steam store page](https://store.steampowered.com/app/4435720/HOLY_GRAIL_for_DUMMIES/)
  during this review; this is not proof that no additional terms apply. Review
  the terms applicable to your jurisdiction before relying on an exception.
* Never upload, share or commit these owner-supplied/derived files:
  * `data.win` / `game.droid`
  * `saves/data/` (JSON, OGG, MP4)
  * `saves/textures/*.pvr` (derived from the game's art)
  * `holygrail.port`
  * `dist/private/holygrail-private.zip`
  * any reverse-engineered content that reproduces game assets

The private package is intended only for the owner's local testing. The public
source package deliberately requires the user to provide their own game files.

## 2. The GameMaker runtime (`libyoyo.so`)

* The GameMaker runtime is proprietary YoYo Games software.
* The [Free](https://gamemaker.io/en/legal/gamemaker-runtime-licence-free) and
  [Professional](https://gamemaker.io/en/legal/gamemaker-runtime-licence-professional)
  runtime terms describe distribution of the runtime in executable form only
  as an "integrated and inseparable part" of content.
* The [PortMaster GameMaker guide](https://portmaster.games/contribute/porting/engines/gamemaker-studio/)
  describes bundling runtime and user-provided game data inside `.port` as its
  good-faith packaging approach. This project follows that established
  community convention: the distributed PortMaster package contains the
  runtime, while each user supplies their game and first-run setup combines both
  into a local `.port`. No game data is included in the distributed ZIP.
* This is not written clearance from Opera/YoYo Games or a legal ruling. The
  PortMaster convention is the distribution approach selected for this project;
  the final `.port` is assembled locally from the distributed runtime and the
  user's content. The terms' integration condition still applies to each
  distributed package.

## 3. Third-party components in the PortMaster package

| Component | Licence | Role | Redistributable? |
| --- | --- | --- | --- |
| GMLoaderNext | GPL-2.0 | ARM64 runner in the PortMaster package; AAsset stream and portable-music support | include corresponding source, patches, and GPL notice |
| `libgmlvideo-ffmpeg.so` | plugin notice identifies static FFmpeg 4.4.5 under LGPL-2.1-or-later; the tested 4,168,600-byte artifact matches the PortMaster Deltarune plugin by recorded SHA-256 | MP4 cutscenes | upstream plugin/FFmpeg sources are identified below, but the exact FFmpeg configure line for this binary is still unverified; do not describe the binary release as LGPL-complete until that is resolved |
| `astcenc` | Apache-2.0 | ARM64 texture compression during first-run setup | include upstream license/notice |
| UndertaleModCli | GPLv3 | on-device first-run game data conversion | include corresponding source and GPL notice; optional upstream `Scripts/` examples are excluded from our package |
| .NET runtime and UndertaleModCli dependencies | MIT, Apache-2.0 and other notices listed by the pinned .NET runtime and NuGet packages | run the self-contained ARM64 converter | include matching .NET runtime notices and package licenses; inventory in `licenses/third-party/` |
| Info-ZIP `zip` | upstream license | creates the local `.port` archive | include upstream license/notice |
| gptokeyb | GPLv2 | provided by PortMaster on device | not shipped |
| PortMaster scripts (`control.txt`, `funcs.txt`) | MIT | loaded from the user's PortMaster install | not shipped |

The locally generated `.port` and `saves/` output contain user-supplied/derived
game content and must not be published. `scripts/build_port_release.py` assembles
the installable files-needed package and rejects known game-data extensions.

### FFmpeg plugin source and notices

The matching PortMaster plugin bundle identifies FFmpeg n4.4.5, statically
linked under LGPL 2.1 or later. Its plugin implementation and Makefile are in
the pinned [GMLoaderNext source](https://github.com/JeodC/gmloader-next/tree/02ef2c15f8bb6b05cbc7c8375a7bacc6a073697c/plugins/video-ffmpeg);
the plugin also uses the `SDL_kitchensink` submodule pinned by that GMLoaderNext
revision. The FFmpeg source is available from
[ffmpeg.org](https://ffmpeg.org/releases/ffmpeg-4.4.5.tar.xz). The package carries
the FFmpeg license/readme and SDL_kitchensink MIT notice.

The accompanying FFmpeg README says the build used `--disable-everything` plus
a fixed LGPL-only set and points to a `build.txt` for the exact configure line.
That file is absent at the pinned GMLoaderNext revision, so the original binary
cannot currently be reproduced bit-for-bit from the recorded build instructions.
This is a reproducibility and verification gap; LGPL-2.1 does not itself require
bit-identical rebuilding. Its static-linking terms do require the corresponding
library source and the source/object materials for the work that uses it so a
recipient can modify the library and relink the application. The source bundle
contains the identified FFmpeg version, plugin source/Makefile and pinned
SDL_kitchensink source. Publish that bundle, or provide direct, version-pinned
links to equivalent source and relinking materials alongside the binary; a link
to the repository root alone is not a clear source offer. Explain that the
original configure flags are unavailable. The upstream notice identifies the
binary as LGPL-only, but we have not independently verified its enabled
components. FFmpeg's [compliance guidance](https://ffmpeg.org/legal.html)
recommends publishing the configure/build details; the package builder only
copies notices and does not certify compliance.

## 4. This project's own material

Original project-authored source code, scripts, tests, and documentation are
licensed under MIT as described in the root `LICENSE`, except where a file or
directory has a separate license or notice. In particular, that license does
not cover the game's code or content, reproductions of that content,
third-party components, or the GMLoaderNext patches.

The MIT notice at
`ports/holygrail/holygrail/licenses/LICENSE.port-scripts.txt` is included in
the public package for the PortMaster launcher/configuration files. It does not
grant rights beyond the scope of the root MIT license or grant rights to any
excluded material.

## 5. What each archive contains

| Archive | Contents | May be shared? |
| --- | --- | --- |
| `dist/public/holygrail.zip` | launcher, config, gptk, instructions, MIT notice, `port.json`, `gameinfo.xml` | source-only; review applicable notices before redistribution |
| `dist/release/holygrail.zip` | PortMaster launcher, runtime, first-run conversion tools and notices; no game data | files-needed installer; user provides game files and setup creates local game package |
| `dist/private/holygrail-private.zip` | local final package including `game.droid`, `libyoyo.so`, game audio/video/JSON and derived textures | **no** — contains user-supplied game data; personal local use only |

`scripts/build_public.py` uses an explicit file allowlist and refuses symlinks,
oversized files, and known binary/game extensions. This is a packaging guard,
not a substitute for reviewing the complete Git tree and history.

## 6. Attribution

* Game: Контора Оптимистов / doctor_hummer, published by Emotional Bytes.
* GMLoaderNext: JohnnyonFlame, JeodC and contributors (GPLv2).
* FFmpeg: FFmpeg 4.4.5 under LGPL v2.1+ in the matching PortMaster video-plugin build; retain the matching source and notices.
* UndertaleModTool: the Underminers team (GPLv3).
* astc-encoder: Arm Limited (Apache-2.0).
* PortMaster: the PortMaster crew (MIT for scripts).

If a rights holder objects to any part of this work, the correct response is to
stop distributing the affected archive, not to argue about it.
