#!/usr/bin/env bash
# Builds Release and zips the mod for Nexus: release/out/SlamDisarm-<version>.zip with one top folder SlamDisarm/
# (DLL + manifest), the layout Vortex and a manual copy into StreamingAssets/Mods both expect.
# Refuses uncommitted src changes so the zip matches a commit.
#   tools/package.sh
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
if [ -n "$(git status --porcelain -- src)" ]; then
  echo "package: src has uncommitted changes; commit first" >&2
  exit 1
fi
export DOTNET_ROOT=${DOTNET_ROOT:-$HOME/.dotnet}
export PATH="$DOTNET_ROOT:$PATH" DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1
dotnet build src/SlamDisarm/SlamDisarm.csproj -c Release -nologo -v q
version=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["ModVersion"])' dist/SlamDisarm/manifest.json)
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/SlamDisarm" release/out
cp dist/SlamDisarm/SlamDisarm.dll dist/SlamDisarm/manifest.json "$stage/SlamDisarm/"
zip_path="$ROOT/release/out/SlamDisarm-$version.zip"
rm -f "$zip_path"
(cd "$stage" && zip -q -r -X "$zip_path" SlamDisarm)
unzip -l "$zip_path"
echo "packaged $(git rev-parse --short HEAD) as $zip_path (SlamDisarm.dll md5 $(md5sum dist/SlamDisarm/SlamDisarm.dll | cut -d' ' -f1))"
