#!/usr/bin/env bash
# mupdf build driver — lives in XERSyncDevRaw, executed by xer_sync_dev.
# mupdf has no upstream cmake; its own Makefile builds static libs.
# Source: reuses the xer-synced third_party/mupdf clone when present
# (submodules included), else clones fresh. Installs static libs +
# headers + a mupdf.pc into $XER_INSTALL_PREFIX.
set -e
work="$1"
[ -n "$work" ] || work=.mupdf-build
mkdir -p "$work"
cd "$work"
work="$(pwd)"

src=""
if [ -d "$work/../third_party/mupdf/Makefile" ] 2>/dev/null; then
    src="$work/../third_party/mupdf"
fi
[ -z "$src" ] && [ -f ../third_party/mupdf/Makefile ] && src="../third_party/mupdf"
if [ -z "$src" ]; then
    if [ ! -d mupdf/.git ]; then
        echo "mupdf: cloning"
        rm -rf mupdf
        git clone --depth 1 --recurse-submodules --shallow-submodules \
            https://github.com/ArtifexSoftware/mupdf
    fi
    src="mupdf"
fi
src="$(cd "$src" && pwd)"
echo "mupdf: source $src"

cd "$src"
echo "mupdf: make libs (release, static)"
make build=release libs -j"$(nproc)" XCFLAGS="-fPIC"

prefix="$XER_INSTALL_PREFIX"
if [ -n "$prefix" ]; then
    echo "mupdf: installing into $prefix"
    make build=release install-libs prefix="$prefix"
    # pkg-config for xer's unofficial-libmupdf shim: libmupdf + thirdparty
    mkdir -p "$prefix/lib/pkgconfig"
    cat > "$prefix/lib/pkgconfig/mupdf.pc" <<PC
prefix=$prefix
libdir=\${prefix}/lib
includedir=\${prefix}/include

Name: mupdf
Description: MuPDF PDF rendering library (xer_sync_dev build)
Version: 1.26
Libs: -L\${libdir} -lmupdf -lmupdf-third
Cflags: -I\${includedir}
PC
    echo "mupdf: installed"
fi
echo "mupdf: done"
