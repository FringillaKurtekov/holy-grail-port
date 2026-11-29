#!/bin/bash

XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}
GAMEDIR="$(cd -- "$(dirname -- "$0")" && pwd)/holygrail"
mkdir -p "$GAMEDIR" || exit 1
exec > >(tee "$GAMEDIR/log.txt") 2>&1

if [ -d /opt/system/Tools/PortMaster ]; then
    controlfolder=/opt/system/Tools/PortMaster
elif [ -d /opt/tools/PortMaster ]; then
    controlfolder=/opt/tools/PortMaster
elif [ -d "$XDG_DATA_HOME/PortMaster" ]; then
    controlfolder="$XDG_DATA_HOME/PortMaster"
else
    controlfolder=/roms/ports/PortMaster
fi
if [ ! -f "$controlfolder/control.txt" ]; then
    echo 'PortMaster control.txt not found. Install/update PortMaster on supported CFW.'
    exit 1
fi
source "$controlfolder/control.txt"
[ -f "$controlfolder/mod_${CFW_NAME}.txt" ] && source "$controlfolder/mod_${CFW_NAME}.txt"
get_controls
cd "$GAMEDIR" || { pm_finish; exit 1; }

fail() {
    pm_message "$1 See holygrail/log.txt."
    pm_finish
    exit 1
}

echo "HOLY GRAIL experimental | CFW=${CFW_NAME:-unknown} | arch=${DEVICE_ARCH:-unknown}"
uname -a
[ "${DEVICE_ARCH:-$(uname -m)}" = aarch64 ] || fail 'This candidate requires aarch64 userspace.'
[ -s holygrail.port ] || fail 'Missing game data/runner. Install the locally prepared PRIVATE test package.'
[ -s gmloadernext.aarch64 ] || fail 'Missing GMLoaderNext ARM64 executable.'
[ -s libs.aarch64/libgmlvideo-ffmpeg.so ] || fail 'Missing required MP4 video plugin.'
[ -s saves/data/video/story_en.mp4 ] && [ -s saves/data/video/story_ru.mp4 ] || fail 'Missing external story videos.'
[ -s saves/data/en.json ] && [ -s saves/data/ru.json ] || fail 'Missing external language files.'
set -- saves/textures/*.pvr
[ -s "$1" ] || fail 'Missing external ASTC texture pages.'
mkdir -p saves || fail 'Cannot create saves directory.'
probe=$(mktemp saves/.write-test.XXXXXX) || fail 'Saves directory is not writable.'
rm -f -- "$probe"

# FMOD/SDL audio talks to PipeWire through the ALSA plugin. Without the
# runtime directory the plugin cannot reach the socket and SDL falls back to
# a silent dummy device (observed on KNULLI when launched over SSH).
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/var/run}"
export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"
export LD_LIBRARY_PATH="$GAMEDIR/libs.aarch64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
$ESUDO chmod +x "$GAMEDIR/gmloadernext.aarch64" || fail 'Cannot set loader permissions.'
if command -v ldd >/dev/null 2>&1; then
    deps=$(ldd ./gmloadernext.aarch64 2>&1; ldd ./libs.aarch64/libgmlvideo-ffmpeg.so 2>&1)
    echo "$deps"
    [[ "$deps" != *'not found'* ]] || fail 'Missing system libraries; do not copy PC libraries onto the handheld.'
fi
[ -n "$GPTOKEYB" ] || fail 'gptokeyb not configured by PortMaster.'
$GPTOKEYB "gmloadernext.aarch64" -c "$GAMEDIR/holygrail.gptk" &
pm_platform_helper "$GAMEDIR/gmloadernext.aarch64"
./gmloadernext.aarch64 -c gmloader.json
result=$?
echo "GMLoaderNext exit=$result"
if [ "$result" -ne 0 ]; then
    pm_message "Experimental port failed (exit $result). Please send holygrail/log.txt."
fi
pm_finish
exit "$result"
