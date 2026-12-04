#!/usr/bin/env bash
# blink build driver — chromium/src third_party/blink component build.
# Chromium is a gn+ninja monorepo: blink cannot build standalone, so the
# driver materializes the chromium worktree (no-history) and ninja-builds
# the blink component targets, then installs archives+headers into
# XER_INSTALL_PREFIX when set.
set -e
root="$1"
echo "[blink] chromium component build in $root"
mkdir -p "$root"; cd "$root"

if [ ! -d depot_tools ]; then
    git clone --depth 1 https://chromium.googlesource.com/chromium/tools/depot_tools.git
fi
export PATH="$root/depot_tools:$PATH"
export DEPOT_TOOLS_UPDATE=0

if [ ! -d src ]; then
    mkdir -p src
    # solution spec pinned to chromium/src, blink-relevant tree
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
    echo "[blink] gclient sync --no-history (multi-GB, hours)"
    gclient sync --no-history --nohooks -j"$(nproc)" || \
    gclient sync --no-history --nohooks -j4
fi

# toolchain hooks needed for gn gen on linux: clang + sysroot + node
if [ ! -f src/build/linux/debian_sid_amd64-sysroot/usr/include/stdio.h ] && [ -f src/build/linux/sysroot_scripts/install-sysroot.py ]; then
    python3 src/build/linux/sysroot_scripts/install-sysroot.py --arch=amd64 || true
fi

cd src
if [ ! -d out/xer-release ]; then
    args="is_debug=false target_cpu=\"x64\" is_component_build=false symbol_level=0 \
blink_symbol_level=0 use_sysroot=false use_custom_libcxx=false \
use_aura=false use_ozone=false use_x11=false use_glib=false use_dbus=false \
use_gtk=false use_qt=false enable_nacl=false enable_widevine=false \
use_jumbo_build=false is_clang=false treat_warnings_as_errors=false \
use_goma=false use_rbe=false ffmpeg_branding=\"none\""
    mkdir -p out/xer-release
    echo "$args" > out/xer-release/args.gn
    echo "[blink] gn gen"
    gn gen out/xer-release
fi

echo "[blink] ninja blink core+modules (very long)"
ninja -C out/xer-release third_party/blink/renderer/core:core third_party/blink/renderer/modules:modules 2>/dev/null || \
ninja -C out/xer-release blink_core blink_modules || \
ninja -C out/xer-release blink

if [ -n "$XER_INSTALL_PREFIX" ]; then
    echo "[blink] installing into $XER_INSTALL_PREFIX"
    mkdir -p "$XER_INSTALL_PREFIX/lib" "$XER_INSTALL_PREFIX/include/blink"
    find out/xer-release/obj/third_party/blink -name "*.a" -exec cp {} "$XER_INSTALL_PREFIX/lib/" \; 2>/dev/null || true
    (cd third_party/blink/renderer && find . -name "*.h" -exec cp --parents {} "$XER_INSTALL_PREFIX/include/blink/" \;) 2>/dev/null || true
    ls "$XER_INSTALL_PREFIX/lib" | head -5
fi
echo "[blink] done"
