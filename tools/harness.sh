#!/usr/bin/env bash
# Builds the mod and runs the in-game scenarios headless through BasHarness (Linux + Proton, or Windows from Git Bash).
#   tools/harness.sh                      # all harness/*.txt, in name order
#   tools/harness.sh harness/0-smoke.txt
# Every run starts from a fresh harness prefix (default options). Only one harness run
# at a time (BasHarness holds a lock). BAS_HARNESS_DIR overrides where BasHarness lives
# (default: ../BasHarness next to this repo). Template: AchillesBAS tools/harness.sh.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
HARNESS=${BAS_HARNESS_DIR:-$ROOT/../BasHarness}
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1
PYTHON=python3
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)  # Windows (Git Bash): dotnet is on the PATH, and python3 there is the Store's stub
    PYTHON=python ;;
  *)
    export DOTNET_ROOT=${DOTNET_ROOT:-$HOME/.dotnet}
    export PATH="$DOTNET_ROOT:$PATH" ;;
esac
dotnet build "$ROOT/src/SlamDisarm/SlamDisarm.csproj" -c Release -nologo -v q
if [ $# -eq 0 ]; then
  set -- "$ROOT"/harness/*.txt
fi
exec "$PYTHON" "$HARNESS/runner/bas_harness.py" \
  --mod "$ROOT/dist/SlamDisarm" \
  --artifacts "$ROOT/artifacts/harness" --fresh-prefix "$@"
