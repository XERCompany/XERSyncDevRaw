#!/usr/bin/env python3
"""Generate libraries-pacman/<name>/XERRaw.txt from MSYS2 repo databases.

Downloads the clang64/mingw64 repo .db tarballs and parses desc entries.
"""
import io
import os
import sys
import tarfile
import urllib.request

REPOS = {
    "clang64": "https://repo.msys2.org/mingw/clang64/clang64.db",
    "mingw64": "https://repo.msys2.org/mingw/mingw64/mingw64.db",
}


def parse_desc(data):
    fields = {}
    key = None
    for line in data.decode("utf-8", "replace").splitlines():
        if line.startswith("%") and line.endswith("%"):
            key = line.strip("%")
            fields[key] = []
        elif key and line:
            fields[key].append(line)
    return fields


def main():
    out_root = sys.argv[1] if len(sys.argv) > 1 else "libraries-pacman"
    os.makedirs(out_root, exist_ok=True)
    pkgs = {}
    for repo, url in REPOS.items():
        try:
            blob = urllib.request.urlopen(url, timeout=60).read()
        except Exception as e:
            print("skip %s: %s" % (repo, e))
            continue
        # msys2 .db is a zstd-compressed tar; python tarfile predates zstd.
        import subprocess
        try:
            blob = subprocess.run(["zstd", "-d", "-q", "-c"],
                                  input=blob, capture_output=True,
                                  check=True).stdout
        except Exception as e:
            print("skip %s decompress: %s" % (repo, e))
            continue
        tf = tarfile.open(fileobj=io.BytesIO(blob), mode="r:")
        for member in tf.getmembers():
            if not member.name.endswith("/desc"):
                continue
            f = parse_desc(tf.extractfile(member).read())
            names = f.get("NAME", [])
            if not names:
                continue
            n = names[0]
            if not n.startswith("mingw-w64"):
                continue
            pkgs[n] = f
    count = 0
    names_set = set(pkgs)
    for n, f in sorted(pkgs.items()):
        deps = []
        for d in f.get("DEPENDS", []):
            dn = d.split(">")[0].split("<")[0].split("=")[0].strip()
            if dn in names_set and dn != n and dn not in deps:
                deps.append(dn)
        url = (f.get("URL", [""]) or [""])[0]
        ver = (f.get("VERSION", [""]) or [""])[0]
        lines = ["(",
                 '"target" -> "%s"' % n,
                 '"deps" -> { %s }' % "; ".join('"%s"' % x for x in deps),
                 '"mode" -> "pacman"',
                 '"version" -> "%s"' % ver]
        if url:
            lines.append('"url" -> "%s"' % url)
        lines.append(")")
        d = os.path.join(out_root, n)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "XERRaw.txt"), "w") as fh:
            fh.write("\n".join(lines) + "\n")
        count += 1
    print("pacman: %d mingw packages" % count)


if __name__ == "__main__":
    main()
