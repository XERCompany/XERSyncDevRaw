#!/usr/bin/env bash
# blink build driver — chromium/src third_party/blink component build.
# Reuses the xer_sync_dev-synced chromium clone (../third_party/blink
# relative to the driver root) as the gclient worktree so src itself is
# not downloaded twice; gclient then only fetches the DEPS-pinned
# sub-repos the monorepo build needs.
set -e
root="$(cd "$1" && pwd)"
echo "[blink] chromium component build in $root"
mkdir -p "$root"; cd "$root"

if [ ! -d depot_tools ]; then
    git clone --depth 1 https://chromium.googlesource.com/chromium/tools/depot_tools.git
fi
export PATH="$root/depot_tools:$PATH"
export DEPOT_TOOLS_UPDATE=0

synced_clone="$root/../third_party/blink"
if [ ! -d src ] && [ -f "$synced_clone/DEPS" ] && [ -d "$synced_clone/third_party/blink" ]; then
    echo "[blink] reusing synced chromium clone as gclient src"
    mv "$synced_clone" src
fi

cat > .gclient <<'GCL'
solutions = [
  { "name": "src",
    "url": "https://chromium.googlesource.com/chromium/src.git",
    "managed": False,
    "custom_deps": {},
    "custom_vars": { "checkout_nacl": False, "checkout_pgo_profiles": False },
  },
]
target_os = [ "linux" ]
GCL

if [ ! -f src/buildtools/linux64/gn ] && [ ! -f src/buildtools/linux64/gn.sha1 ] && [ ! -d src/build ]; then
    echo "[blink] gclient sync --no-history (DEPS sub-repos, multi-GB)"
fi
echo "[blink] gclient sync"
gclient sync --no-history --nohooks -j"$(nproc)" || gclient sync --no-history --nohooks -j4

# sysroot for gn gen on linux
if [ -f src/build/linux/sysroot_scripts/install-sysroot.py ]; then
    ls src/build/linux/debian_sid_amd64-sysroot/usr/include/stdio.h >/dev/null 2>&1 || \
        python3 src/build/linux/sysroot_scripts/install-sysroot.py --arch=amd64 || true
fi

cd src
if [ ! -f out/xer-release/build.ninja ]; then
    mkdir -p out/xer-release
    cat > out/xer-release/args.gn <<'ARGS'
is_debug=false
target_cpu="x64"
is_component_build=false
symbol_level=0
use_sysroot=false
use_custom_libcxx=false
use_aura=false
use_ozone=false
use_x11=false
use_glib=false
use_dbus=false
use_gtk=false
use_qt=false
enable_nacl=false
use_goma=false
use_rbe=false
is_clang=false
treat_warnings_as_errors=false
ARGS
    echo "[blink] gn gen"
    gn gen out/xer-release
fi

echo "[blink] ninja blink targets (very long)"
ninja -C out/xer-release blink_core blink_modules 2>/dev/null || \
ninja -C out/xer-release third_party/blink/renderer/core:core third_party/blink/renderer/modules:modules 2>/dev/null || \
ninja -C out/xer-release blink

if [ -n "$XER_INSTALL_PREFIX" ]; then
    echo "[blink] installing into $XER_INSTALL_PREFIX"
    mkdir -p "$XER_INSTALL_PREFIX/lib" "$XER_INSTALL_PREFIX/include/blink"
    find out/xer-release/obj/third_party/blink -name "*.a" -exec cp {} "$XER_INSTALL_PREFIX/lib/" \; 2>/dev/null || true
    (cd third_party/blink/renderer && find . -name "*.h" -exec cp --parents {} "$XER_INSTALL_PREFIX/include/blink/" \; 2>/dev/null) || true
    ls "$XER_INSTALL_PREFIX/lib" 2>/dev/null | head -5
fi
echo "[blink] done"
