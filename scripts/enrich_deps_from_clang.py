#!/usr/bin/env python3
"""Enrich libraries/<name>/XERRaw.txt deps with clang-index include edges.

xer_sync_dev's cmake-gen runs a libclang include scan over every synced
dep tree and records inter-library include edges in the generated
xer-<name>.cmake header (`# Inter-dep includes detected: foo xN`).
This script harvests those edges and merges them into the deps set of
the matching libraries/<name>/XERRaw.txt — real, observed dependencies
rather than package-manager metadata.

Usage: enrich_deps_from_clang.py <third_party_dir> <libraries_dir>
"""
import os
import re
import sys

EDGE_RE = re.compile(r"# Inter-dep includes detected:\s*(.+)")


def parse_xerraw(path):
    text = open(path, encoding="utf-8").read()
    m = re.search(r'"deps"\s*->\s*\{([^}]*)\}', text)
    deps = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    return text, deps


def write_deps(path, text, deps):
    body = "; ".join('"%s"' % d for d in sorted(set(deps)))
    new = re.sub(r'"deps"\s*->\s*\{[^}]*\}',
                 '"deps" -> { %s }' % body, text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)


def main():
    tp, libs = sys.argv[1], sys.argv[2]
    updated = 0
    for dep in sorted(os.listdir(tp)):
        patches = [f for f in os.listdir(os.path.join(tp, dep))
                   if f.startswith("xer-") and f.endswith(".cmake")] \
            if os.path.isdir(os.path.join(tp, dep)) else []
        if not patches:
            continue
        edges = []
        try:
            with open(os.path.join(tp, dep, patches[0]),
                      encoding="utf-8", errors="replace") as f:
                head = f.read(4096)
        except OSError:
            continue
        m = EDGE_RE.search(head)
        if not m:
            continue
        for tok in m.group(1).split():
            # tokens look like <name> or <name>x<count>
            name, sep, cnt = tok.rpartition("x")
            if sep and cnt.isdigit() and name:
                edges.append(name)
            else:
                edges.append(tok)
        # noise edges: non-build binary deps etc. keep all — the data is
        # observational.
        xr = os.path.join(libs, dep, "XERRaw.txt")
        if not os.path.isfile(xr):
            continue
        text, deps = parse_xerraw(xr)
        merged = sorted(set(deps) | set(edges) - {dep})
        if set(merged) != set(deps):
            write_deps(xr, text, merged)
            updated += 1
    print("clang-enriched deps: %d libraries updated" % updated)


if __name__ == "__main__":
    main()
