# Installation

**Language:** English · [Русский](INSTALL.ru.md)

## Install from a PortMaster package

The intended flow is the regular PortMaster “files needed” flow: install the
port, copy your own Windows Steam game files into its `gamedata/` folder, then
launch it. PortMaster's first-run patcher prepares the game on the handheld; you
do not compile or assemble runtime components yourself.

**The installable PortMaster package is not yet published in Releases.** The
source-only ZIP below cannot install or run the game.

1. Install the PortMaster package from the project's
   [GitHub Releases](https://github.com/FringillaKurtekov/holy-grail-port/releases)
   when a device-tested package is published.
2. From your Steam Windows installation (App ID `4435720`, tested build
   `26355069`), copy the contents of the game folder to
   `<ports>/holygrail/gamedata/`. It must contain `data.win` and the complete
   `data/` directory. The port does not download the game.
3. Launch the port from EmulationStation/PortMaster. On first launch the
   PortMaster patcher validates the files, applies the handheld changes,
   compresses textures and creates the runnable package on-device. On the tested
   RG40XX-V / KNULLI setup, this took about five minutes.
4. The original files in `gamedata/` are not modified. Keep them until the game
   has launched successfully. Later launches skip setup and start the game.
5. Check `holygrail/log.txt` if setup or launch fails. Saves remain in
   `<ports>/holygrail/saves/`; back them up before reinstalling the port.

The existing playable build was tested on Anbernic RG40XX H / KNULLI. For the
first-run build on RG40XX-V / KNULLI, graphics and music playback were confirmed
by the user; broader gameplay and save/reload testing remains open. Other devices
and firmware combinations are unconfirmed. For issues, collect the device,
firmware version, and `holygrail/log.txt`; see the troubleshooting section in the
[README](../README.md#9-troubleshooting).

## Source-only ZIP

The `holygrail.zip` produced by `scripts/build_public.py` is **not the PortMaster
installer** and cannot launch the game. It contains source/configuration only,
with no game data, runtime binaries or device-side conversion tools.
