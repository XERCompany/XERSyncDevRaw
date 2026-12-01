#!/usr/bin/env python3
"""Generate libraries-apt/<name>/XERRaw.txt from local apt Packages lists.

Keeps library packages (lib*-dev, lib*<n>) with their library Depends.
"""
import glob
import os
import sys


def parse_packages(paths):
    pkgs = {}
    for path in paths:
        cur = {}
        try:
            fh = open(path, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                if line.strip() == "":
                    if "Package" in cur:
                        pkgs[cur["Package"]] = cur
                    cur = {}
                    continue
                if line[0] in " \t":
                    if cur.get("_cont"):
                        cur[cur["_cont"]] += " " + line.strip()
                    continue
                k, _, v = line.partition(":")
                cur[k] = v.strip()
                cur["_cont"] = k
    return pkgs


def lib_deps(depends, all_lib_names):
    out = []
    for part in depends.split(","):
        name = part.strip().split(" ")[0].split(":")[0]
        base = name.split("|")[0].strip()
        if base in all_lib_names and base not in out:
            out.append(base)
    return out


def main():
    out_root = sys.argv[1] if len(sys.argv) > 1 else "libraries-apt"
    paths = glob.glob("/var/lib/apt/lists/*Packages")
    pkgs = parse_packages(paths)
    libs = {n: p for n, p in pkgs.items()
            if n.startswith("lib") and not n.endswith(("-doc", "-dbgsym"))}
    names = set(libs)
    os.makedirs(out_root, exist_ok=True)
    count = 0
    for n, p in sorted(libs.items()):
        deps = lib_deps(p.get("Depends", ""), names)
        home = p.get("Homepage", "")
        lines = ["(",
                 '"target" -> "%s"' % n,
                 '"deps" -> { %s }' % "; ".join('"%s"' % d for d in deps),
                 '"mode" -> "apt"',
                 '"version" -> "%s"' % p.get("Version", "")]
        if home:
            lines.append('"url" -> "%s"' % home)
        lines.append(")")
        d = os.path.join(out_root, n)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "XERRaw.txt"), "w") as f:
            f.write("\n".join(lines) + "\n")
        count += 1
    print("apt: %d library packages" % count)


if __name__ == "__main__":
    main()
