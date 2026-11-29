# Installation

**Language:** English · [Русский](INSTALL.ru.md)

This guide is for the **installable PortMaster files-needed package** (the archive
that contains the ARM64 runner and first-run tools). A source-only project ZIP is
not an installer and will not run the game. The PortMaster package contains no
game data: provide your own Windows Steam copy (App ID `4435720`; tested build
`26355069`).

> The installable package is not published in GitHub Releases yet. If you have
> received `dist/release/holygrail.zip` directly, use the steps below.

## 1. Back up an existing installation (if any)

If `<ports>/holygrail/` already exists, do not extract the new package over it.
An old `.setup-complete` marker or prepared `holygrail.port` can make first-run
setup skip conversion. Rename the old folder to a backup first. Keep its
`gamedata/` source and any save files you want to retain. Never delete the only
copy of your Steam files.

If you are migrating saves, preserve the old `<ports>/holygrail/saves/` folder
until the new installation is working. The safe restore procedure is in
[Save files](#5-save-files).

## 2. Extract the PortMaster package

Use your file manager, SD-card reader, or another file-transfer method to copy
the archive to the device. Extract it **directly into the PortMaster `ports/`
directory** (called `<ports>` below). On the tested KNULLI setup this is
`/userdata/roms/ports/`.

The archive already contains the launcher at its root. After extraction, check
that the paths look like this—not nested inside another `holygrail/` directory:

```text
<ports>/HOLY GRAIL for DUMMIES.sh
<ports>/holygrail/first_run.sh
<ports>/holygrail/holygrail.gptk
<ports>/holygrail/gamedata/README.txt
```

Do not copy the ZIP itself into `ports/` without extracting it. If the port does
not appear in EmulationStation, refresh the Ports list or restart EmulationStation.

## 3. Add your Steam game files

Open the Windows Steam installation folder for **HOLY GRAIL for DUMMIES**. Copy
the **contents** of that game folder into `<ports>/holygrail/gamedata/`—not the
parent folder containing the game. The resulting layout must include:

```text
<ports>/holygrail/gamedata/data.win
<ports>/holygrail/gamedata/data/en.json
<ports>/holygrail/gamedata/data/ru.json
<ports>/holygrail/gamedata/data/video/story_en.mp4
<ports>/holygrail/gamedata/data/video/story_ru.mp4
<ports>/holygrail/gamedata/data/music/*.ogg
```

The music folder should contain the game's OGG tracks. Do not rename `data.win`
or put the files one directory deeper, for example
`gamedata/HOLY GRAIL for DUMMIES/data.win`. The port does not download game files.

If you are reusing files from a previous installation, copy only its
`gamedata/` directory into the new `<ports>/holygrail/`. **Do not copy the old
`holygrail.port`, `.setup-complete`, `saves/data/`, or `saves/textures/`**; those
are outputs from the previous setup.

## 4. Run first-time setup

Launch **HOLY GRAIL for DUMMIES** from EmulationStation/PortMaster. On the first
launch, PortMaster displays a setup screen. The setup validates the source files,
converts the game data and textures, and creates the local runnable archive. On
the tested RG40XX-V / KNULLI it took about five minutes; other cards/devices may
take longer. Keep the device powered and do not close the patcher while it is
working.

When setup finishes, the game starts. The original Steam files in `gamedata/`
are not modified. Generated files are kept in `holygrail.port` and `saves/`.
The launcher also copies any missing music tracks into `saves/data/music/`,
which is where the game expects to read streamed music. Later launches skip the
conversion and start the game normally.

## 5. Save files

Saves live in `<ports>/holygrail/saves/`. To migrate progress from an old install,
first complete setup once, then copy only the save files from the root of the old
`saves/` folder into the root of the new one. Examples include:

```text
settings.sav
grail1.sav
grail2.sav
grail3.sav
grail_global.sav
achievement.sav
```

Do not restore the old `saves/data/` or `saves/textures/` directories. They are
generated setup outputs, not save slots; copying them before first-run setup can
make setup refuse to continue. Keep a separate backup of the old installation
until you have confirmed that the new port loads your progress.

## 6. Troubleshooting

* **The port does not appear:** check the launcher is directly in `<ports>/`,
  then refresh the Ports list or restart EmulationStation.
* **`data.win` or another game file is missing:** verify the folder layout in
  section 3. The files must be inside `holygrail/gamedata/`.
* **Setup reports existing `saves/data` or `saves/textures`:** this is usually
  an old prepared installation. Back up the old folder and install into a clean
  `holygrail/` directory; restore only root-level `*.sav` files later.
* **Music is missing:** check that the original `gamedata/data/music/` contains
  OGG tracks. The launcher copies missing tracks to `saves/data/music/` before
  starting the runner.
* **Setup or launch fails:** read `<ports>/holygrail/log.txt` and keep the full
  log. Include your device and firmware when reporting the problem.

## Compatibility status

First-run conversion was exercised on Anbernic RG40XX-V / KNULLI; the user
confirmed graphics and music playback. Broader gameplay and save/reload coverage
for this first-run build remains open. Anbernic RG40XX H / KNULLI has a separate
playable-build test history. Other devices and firmware combinations are not
confirmed. See the [compatibility matrix](compatibility.md) and
[`tests/test-report.md`](../tests/test-report.md).

## Source-only ZIP

The `holygrail.zip` produced by `scripts/build_public.py` is **not the PortMaster
installer**. It contains source/configuration only, with no game data, runtime
binaries, or device-side conversion tools.
