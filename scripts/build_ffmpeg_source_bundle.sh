#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
OUT=${1:-"$ROOT/dist/release/ffmpeg-plugin-sources.tar.xz"}
GMLOADER_REV=02ef2c15f8bb6b05cbc7c8375a7bacc6a073697c
KITCHENSINK_REV=84b82fd00fda3ce8cd47e22139d3c07d2c0ac0dc
FFMPEG_VERSION=4.4.5

if [ -e "$OUT" ]; then
    echo "Refusing to overwrite existing source bundle: $OUT" >&2
    exit 1
fi
for command in curl tar xz; do
    command -v "$command" >/dev/null || {
        echo "Required command not found: $command" >&2
        exit 1
    }
done

tmp_root=${TMPDIR:-/tmp/opencode}
mkdir -p "$tmp_root" "$(dirname -- "$OUT")"
tmp=$(mktemp -d "$tmp_root/grail-ffmpeg-sources.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
tree="$tmp/holygrail-ffmpeg-sources"
mkdir -p "$tree/gmloader-next" "$tree/ffmpeg" "$tree/notices"

curl --fail --location --silent --show-error --retry 3 \
    "https://codeload.github.com/JeodC/gmloader-next/tar.gz/$GMLOADER_REV" \
    | tar -xz --strip-components=1 -C "$tree/gmloader-next"
curl --fail --location --silent --show-error --retry 3 \
    "https://codeload.github.com/katajakasa/SDL_kitchensink/tar.gz/$KITCHENSINK_REV" \
    | tar -xz --strip-components=1 -C "$tree/gmloader-next/3rdparty/SDL_kitchensink"
curl --fail --location --silent --show-error --retry 3 \
    "https://ffmpeg.org/releases/ffmpeg-$FFMPEG_VERSION.tar.xz" \
    -o "$tree/ffmpeg/ffmpeg-$FFMPEG_VERSION.tar.xz"

cp "$ROOT/docs/FFMPEG-SOURCE-STATUS.md" "$tree/README.md"
cp "$ROOT/ports/holygrail/holygrail/licenses/third-party/Apache-2.0.txt" \
   "$tree/notices/"
cp "$ROOT/ports/holygrail/holygrail/licenses/third-party/SDL_kitchensink-LICENSE.txt" \
   "$tree/notices/"
cp "$ROOT/ports/holygrail/holygrail/licenses/third-party/SOURCES.txt" \
   "$tree/notices/"

# These two files are supplied by the matching PortMaster plugin distribution.
# Keep them with the source bundle when preparing release assets.
if [ -f "$ROOT/ports/holygrail/holygrail/licenses/third-party/FFmpeg.LICENSE" ] && \
   [ -f "$ROOT/ports/holygrail/holygrail/licenses/third-party/FFmpeg.README" ]; then
    cp "$ROOT/ports/holygrail/holygrail/licenses/third-party/FFmpeg."* "$tree/notices/"
else
    echo "Add the matching FFmpeg.LICENSE and FFmpeg.README to the repository before bundling." >&2
    exit 1
fi

tar -cJf "$OUT" -C "$tmp" "$(basename -- "$tree")"
sha256sum "$OUT"
echo "Created source bundle: $OUT"
