#!/usr/bin/env python3
"""Merge libraries-apt/libraries-pacman into the single libraries/ tree.

- strips mingw-w64-(clang|ucrt|mingw)(32|64)- prefixes from pacman names
- skips libraries already present from vcpkg (vcpkg is primary)
- removes the per-source trees afterwards
"""
import os
import re
import shutil
import sys

PFX = re.compile(r"^mingw-w64-(?:clang|ucrt|mingw)(?:32|64)-")


def merge(src_root, libs_root):
    merged = skipped = 0
    if not os.path.isdir(src_root):
        return merged, skipped
    for name in sorted(os.listdir(src_root)):
        src = os.path.join(src_root, name)
        if not os.path.isdir(src):
            continue
        bare = PFX.sub("", name)
        dst = os.path.join(libs_root, bare)
        if os.path.isdir(dst):
            skipped += 1
            continue
        shutil.move(src, dst)
        # record the bare target name
        xr = os.path.join(dst, "XERRaw.txt")
        if os.path.isfile(xr):
            text = open(xr, encoding="utf-8").read()
            text = re.sub(r'"target" -> "[^"]*"',
                          '"target" -> "%s"' % bare, text)
            open(xr, "w", encoding="utf-8").write(text)
        merged += 1
    return merged, skipped


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    libs = os.path.join(root, "libraries")
    for src in ("libraries-pacman", "libraries-apt", "libraries-choco"):
        m, s = merge(os.path.join(root, src), libs)
        print("%s: %d merged, %d already in vcpkg" % (src, m, s))
        shutil.rmtree(os.path.join(root, src), ignore_errors=True)


if __name__ == "__main__":
    main()
