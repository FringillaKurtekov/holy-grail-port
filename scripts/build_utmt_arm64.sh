#!/bin/bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
OUT=${1:-"$ROOT/local/device-tools/utmt-linux-arm64"}
TAG="0.9.2.0"
UNDERANALYZER_REV="4ff50a866b4c1a7acee8cebe6a56d6a48709b453"

if ! command -v dotnet >/dev/null 2>&1; then
    echo "Install the .NET 10 SDK before building the on-device converter." >&2
    exit 1
fi
if ! command -v curl >/dev/null 2>&1 || ! command -v tar >/dev/null 2>&1; then
    echo "curl and tar are required to fetch the pinned source archives." >&2
    exit 1
fi
if [ -e "$OUT" ]; then
    echo "Refusing to overwrite existing output directory: $OUT" >&2
    exit 1
fi

mkdir -p "$(dirname -- "$OUT")"
tmp_root=${TMPDIR:-/tmp/opencode}
mkdir -p "$tmp_root"
tmp=$(mktemp -d "$tmp_root/grail-utmt-arm64.XXXXXX")
cleanup() { rm -rf -- "$tmp"; }
trap cleanup EXIT

mkdir -p "$tmp/source" "$tmp/underanalyzer"
curl --fail --location --silent --show-error --retry 3 \
    "https://codeload.github.com/UnderminersTeam/UndertaleModTool/tar.gz/refs/tags/$TAG" \
    | tar -xz --strip-components=1 -C "$tmp/source"
curl --fail --location --silent --show-error --retry 3 \
    "https://codeload.github.com/UnderminersTeam/Underanalyzer/tar.gz/$UNDERANALYZER_REV" \
    | tar -xz --strip-components=1 -C "$tmp/underanalyzer"
mkdir -p "$tmp/source/Underanalyzer"
cp -a "$tmp/underanalyzer/." "$tmp/source/Underanalyzer/"
DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1 dotnet publish "$tmp/source/UndertaleModCli" \
    --configuration Release \
    --runtime linux-arm64 \
    --self-contained true \
    -p:PublishSingleFile=false \
    --output "$tmp/publish"

cp -a "$tmp/publish" "$OUT"
cp "$tmp/source/README.md" "$tmp/source/SCRIPTS.md" "$tmp/source/LICENSE.txt" "$OUT/"
if [ -d "$tmp/source/UndertaleModTool/Scripts" ]; then
    cp -a "$tmp/source/UndertaleModTool/Scripts" "$OUT/Scripts"
fi
chmod +x "$OUT/UndertaleModCli"
file "$OUT/UndertaleModCli"
echo "Self-contained ARM64 UndertaleModCli built at: $OUT"
