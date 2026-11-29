#!/bin/bash
set -euo pipefail

GAMEDIR=${GRAIL_GAMEDIR:?GRAIL_GAMEDIR is not set}
source_dir="$GAMEDIR/gamedata"
work=""

if [ -s "$GAMEDIR/holygrail.port" ] && [ -f "$GAMEDIR/.setup-complete" ]; then
    exit 0
fi
if [ ! -s "$source_dir/data.win" ]; then
    echo "Copy the Steam game files into holygrail/gamedata/ first."
    exit 1
fi
for file in data/en.json data/ru.json data/video/story_en.mp4 data/video/story_ru.mp4; do
    [ -s "$source_dir/$file" ] || { echo "Required game file is missing: gamedata/$file"; exit 1; }
done
set -- "$source_dir"/data/music/*.ogg
[ -s "$1" ] || { echo "No music files found in gamedata/data/music/."; exit 1; }

# Never replace data from an earlier installation. If setup itself was
# interrupted, its marker makes the partially committed outputs identifiable.
if [ -f "$GAMEDIR/.setup-running" ] && [ ! -f "$GAMEDIR/.setup-complete" ]; then
    rm -f "$GAMEDIR/holygrail.port"
    rm -rf "$GAMEDIR/saves/data" "$GAMEDIR/saves/textures" \
        "$GAMEDIR/saves/.data-new" "$GAMEDIR/saves/.textures-new"
    for stale in "$GAMEDIR"/.setup-work.*; do
        [ -d "$stale" ] && rm -rf -- "$stale"
    done
elif [ -e "$GAMEDIR/saves/data" ] || [ -e "$GAMEDIR/saves/textures" ]; then
    echo "Existing saves/data or saves/textures found; refusing to overwrite them. Back them up and resolve the previous install first."
    exit 1
fi

utmt="$GAMEDIR/tools/utmt/UndertaleModCli"
astcenc="$GAMEDIR/tools/astcenc-neon"
zipbin="$GAMEDIR/tools/zip"
for tool in "$utmt" "$astcenc" "$zipbin"; do
    [ -x "$tool" ] || { echo "Required packaged tool is missing: $tool"; exit 1; }
done
[ -s "$GAMEDIR/lib/arm64-v8a/libyoyo.so" ] || { echo "GameMaker runtime is missing."; exit 1; }
[ -s "$GAMEDIR/gmloadernext.aarch64" ] || { echo "GMLoaderNext is missing."; exit 1; }
[ -s "$GAMEDIR/libs.aarch64/libgmlvideo-ffmpeg.so" ] || { echo "FFmpeg video plugin is missing."; exit 1; }

touch "$GAMEDIR/.setup-running"
work=$(mktemp -d "$GAMEDIR/.setup-work.XXXXXX")
mkdir -p "$work/pvr" "$work/saves/data" "$work/port/assets" \
    "$work/port/lib/arm64-v8a" "$work/port/saves/data/music"
cleanup() { rm -rf "$work"; }
trap cleanup EXIT

echo "Checking and preparing the Steam game (first run only)."
export DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1
GRAIL_PVR_DIR="$work/pvr" GRAIL_ASTCENC="$astcenc" \
    "$utmt" load "$source_dir/data.win" \
    -s "$GAMEDIR/prepare_game.csx" -o "$work/game.droid"
[ -s "$work/game.droid" ] || { echo "GameMaker conversion did not produce game.droid."; exit 1; }

cp -a "$source_dir/data/." "$work/saves/data/"
# Music is embedded once in the .port archive; the patched runner maps game
# music requests to these relative ZIP entries. Keep videos/JSON external.
rm -rf "$work/saves/data/music"
mkdir -p "$work/saves/data/music" "$work/saves/textures"
cp -a "$work/pvr/"*.pvr "$work/saves/textures/"
cp -a "$source_dir/data/music/"*.ogg "$work/port/saves/data/music/"
cp "$work/game.droid" "$work/port/assets/game.droid"
cp "$GAMEDIR/options.ini" "$work/port/assets/options.ini"
cp "$GAMEDIR/splash.png" "$work/port/assets/splash.png"
cp "$GAMEDIR/lib/arm64-v8a/libyoyo.so" "$work/port/lib/arm64-v8a/libyoyo.so"

(cd "$work/port" && "$zipbin" -0 -q -r "$work/holygrail.port" \
    assets lib saves/data/music)
[ -s "$work/holygrail.port" ] || { echo "Could not create holygrail.port."; exit 1; }

# Commit outputs only after every conversion step has succeeded.
mkdir -p "$GAMEDIR/saves"
rm -rf "$GAMEDIR/saves/.data-new" "$GAMEDIR/saves/.textures-new"
mv "$work/saves/data" "$GAMEDIR/saves/.data-new"
mv "$work/saves/textures" "$GAMEDIR/saves/.textures-new"
mv "$GAMEDIR/saves/.data-new" "$GAMEDIR/saves/data"
mv "$GAMEDIR/saves/.textures-new" "$GAMEDIR/saves/textures"
mv "$work/holygrail.port" "$GAMEDIR/holygrail.port"
printf 'source=data.win\ntextures=ASTC-4x4\n' > "$GAMEDIR/.setup-complete.tmp"
mv "$GAMEDIR/.setup-complete.tmp" "$GAMEDIR/.setup-complete"
rm -f "$GAMEDIR/.setup-running"
echo "First-run setup complete. The original files in gamedata/ were not modified."
