# Licensing and distribution

This project mixes four different kinds of material. They have different rules,
and only one combination may be published.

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
* This project does not redistribute `libyoyo.so`, a ready-to-run `.port`, or
  any GameMaker runtime binary. Confirm the current GameMaker runtime terms
  before distributing any build that contains one.

## 3. Third-party components used to build or run the private package

| Component | Licence | Role | Redistributable? |
| --- | --- | --- | --- |
| GMLoaderNext patches in `patches/` | GPL-2.0 (upstream project license) | AAsset stream, seek, and portable-music changes | patch files only; retain upstream attribution and GPL notice; no binary included |
| `libgmlvideo-ffmpeg.so` (FFmpeg-based plugin) | **Exact plugin build/licence not independently verified** | private-test MP4 cutscenes | not included in Git or public source archive; do not redistribute without verifying its exact licence |
| `astcenc` | Apache-2.0 | build-host texture compression | not shipped |
| UndertaleModTool / UndertaleModCli | GPLv3 | build-host data patching | not shipped |
| gptokeyb | GPLv2 | provided by PortMaster on device | not shipped |
| PortMaster scripts (`control.txt`, `funcs.txt`) | MIT | loaded from the user's PortMaster install | not shipped |

The private test archive contains third-party binaries. It is ignored by Git
and must not be published from this project. Do not infer that a binary is
redistributable from its presence in a local test build.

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
| `dist/private/holygrail-private.zip` | the above plus `game.droid`, `libyoyo.so`, GMLoaderNext and its guest libs, FFmpeg plugin, `options.ini`, game audio/video/JSON, ASTC textures | **no** — personal use only |

`scripts/build_public.py` uses an explicit file allowlist and refuses symlinks,
oversized files, and known binary/game extensions. This is a packaging guard,
not a substitute for reviewing the complete Git tree and history.

## 6. Attribution

* Game: Контора Оптимистов / doctor_hummer, published by Emotional Bytes.
* GMLoaderNext: JohnnyonFlame, JeodC and contributors (GPLv2).
* FFmpeg: FFmpeg upstream is LGPL v2.1+; this does not establish the licence of the private plugin build.
* UndertaleModTool: the Underminers team (GPLv3).
* astc-encoder: Arm Limited (Apache-2.0).
* PortMaster: the PortMaster crew (MIT for scripts).

If a rights holder objects to any part of this work, the correct response is to
stop distributing the affected archive, not to argue about it.
