#!/usr/bin/env bash
# v8 build driver — GN/depot_tools flow, the only upstream-supported build.
# Downloaded and executed by xer_sync_dev; args.gn comes from the defines
# list in XERRaw.txt next to this script.
# Usage: BUILD.sh <workdir>
set -euo pipefail

work="${1:?usage: BUILD.sh <workdir>}"
mkdir -p "$work"
work="$(cd "$work" && pwd)"   # absolute — PATH entries must not be relative
cd "$work"

if [ ! -d depot_tools ]; then
    echo "v8: cloning depot_tools"
    git clone --depth 1 \
        https://chromium.googlesource.com/chromium/tools/depot_tools.git
fi
export PATH="$work/depot_tools:$PATH"

if [ ! -d v8 ]; then
    echo "v8: gclient fetch (multi-GB, long)"
    fetch v8
fi

out="v8/out/xer-release"
mkdir -p "$out"

# args.gn from XERRaw defines
python3 - <<'PYEOF'
import re, os
xr = os.path.join(os.path.dirname(os.path.abspath(__file__)), "XERRaw.txt")
if not os.path.isfile(xr):
    xr = "XERRaw.txt"
try:
    text = open(xr).read()
except OSError:
    text = ""
m = re.search(r'"defines"\s*->\s*\{([^}]*)\}', text)
args = re.findall(r'"([^"]+)"', m.group(1)) if m else []
os.makedirs("v8/out/xer-release", exist_ok=True)
def gnq(a):
    if "=" not in a:
        return a
    k, v = a.split("=", 1)
    if v in ("true", "false") or v.replace("-", "").isdigit() or v.startswith(("[", "\"")):
        return a
    return k + "=\"" + v + "\""
with open("v8/out/xer-release/args.gn", "w") as f:
    f.write("\n".join(gnq(a) for a in args) + "\n")
print("args.gn: %d entries" % len(args))
PYEOF

echo "v8: gn gen"
(cd v8 && gn gen out/xer-release)

echo "v8: ninja v8_monolith (very long)"
ninja -C "$out" v8_monolith

echo "v8: built $out"
