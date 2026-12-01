#!/usr/bin/env python3
"""Generate libraries/<name>/XERRaw.txt for every vcpkg port.

Sources: <vcpkg>/ports/<name>/vcpkg.json (deps, homepage) and
portfile.cmake (vcpkg_from_github REPO / vcpkg_from_gitlab / download url).

XERRaw.txt format:
(
"target" -> "<name>"
"deps" -> { "dep1"; "dep2" }
"mode" -> "github"
"github_url" -> "https://github.com/<org>/<repo>"
)
"""
import json
import os
import re
import sys

GH_RE = re.compile(r"vcpkg_from_github\s*\(([^)]*)\)", re.S | re.I)
REPO_RE = re.compile(r"\bREPO\s+([^\s)]+)")
GL_RE = re.compile(r"vcpkg_from_gitlab\s*\(([^)]*)\)", re.S | re.I)
GIT_RE = re.compile(r"\bGITLAB_URL\s+([^\s)]+)")
URL_RE = re.compile(r"vcpkg_download_distfile\(|vcpkg_from_sourceforge\(|URLS?\s+(\"?)(https?://[^\s\")]+)")


def parse_port(portdir, name):
    meta = {"target": name, "deps": [], "mode": "unknown", "url": ""}
    vj = os.path.join(portdir, "vcpkg.json")
    if os.path.isfile(vj):
        try:
            data = json.load(open(vj, encoding="utf-8"))
        except Exception:
            data = {}
        deps = []
        for d in data.get("dependencies", []) or []:
            if isinstance(d, str):
                deps.append(d)
            elif isinstance(d, dict) and "name" in d:
                # skip host-only build helpers
                if d.get("host"):
                    continue
                deps.append(d["name"])
        # feature dependencies: vcpkg puts most optional deps under
        # features; the default set is what a plain install builds.
        feats = data.get("features", {}) or {}
        default_feats = set()
        for df in data.get("default-features", []) or []:
            if isinstance(df, str):
                default_feats.add(df)
            elif isinstance(df, dict) and "name" in df:
                default_feats.add(df["name"])
        if default_feats:
            for fname, fdata in feats.items():
                if fname not in default_feats or not isinstance(fdata, dict):
                    continue
                for d in fdata.get("dependencies", []) or []:
                    if isinstance(d, str):
                        deps.append(d)
                    elif isinstance(d, dict) and "name" in d and not d.get("host"):
                        deps.append(d["name"])
        deps = [d for d in deps if d != name]
        meta["deps"] = sorted(set(deps))
        meta["homepage"] = data.get("homepage", "")
    pf = os.path.join(portdir, "portfile.cmake")
    text = ""
    if os.path.isfile(pf):
        try:
            text = open(pf, encoding="utf-8", errors="replace").read()
        except Exception:
            text = ""
    m = GH_RE.search(text)
    if m:
        r = REPO_RE.search(m.group(1))
        if r:
            meta["mode"] = "github"
            meta["url"] = "https://github.com/" + r.group(1).strip('"')
            return meta
    m = GL_RE.search(text)
    if m:
        r = REPO_RE.search(m.group(1))
        u = GIT_RE.search(m.group(1))
        if r:
            base = u.group(1).strip('"') if u else "https://gitlab.com"
            meta["mode"] = "gitlab"
            meta["url"] = base.rstrip("/") + "/" + r.group(1).strip('"')
            return meta
    m = re.search(r"\bURLS?\s+\"?(https?://[^\s\")]+)", text)
    if m:
        meta["mode"] = "tarball"
        meta["url"] = m.group(1)
        return meta
    if meta.get("homepage", "").startswith("https://github.com/"):
        meta["mode"] = "github"
        meta["url"] = meta["homepage"].rstrip("/")
    return meta


def xerraw(meta):
    deps = "; ".join('"%s"' % d for d in meta["deps"])
    lines = ["(",
             '"target" -> "%s"' % meta["target"],
             '"deps" -> { %s }' % deps,
             '"mode" -> "%s"' % meta["mode"]]
    if meta["mode"] == "github":
        lines.append('"github_url" -> "%s"' % meta["url"])
    elif meta["url"]:
        lines.append('"url" -> "%s"' % meta["url"])
    lines.append(")")
    return "\n".join(lines) + "\n"


def main():
    vcpkg_ports = sys.argv[1]
    out_root = sys.argv[2]
    os.makedirs(out_root, exist_ok=True)
    names = sorted(d for d in os.listdir(vcpkg_ports)
                   if os.path.isdir(os.path.join(vcpkg_ports, d))
                   and not d.startswith("."))
    stats = {}
    for n in names:
        meta = parse_port(os.path.join(vcpkg_ports, n), n)
        stats[meta["mode"]] = stats.get(meta["mode"], 0) + 1
        d = os.path.join(out_root, n)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "XERRaw.txt"), "w", encoding="utf-8") as f:
            f.write(xerraw(meta))
    print("generated %d libraries: %s" % (len(names), stats))


if __name__ == "__main__":
    main()
