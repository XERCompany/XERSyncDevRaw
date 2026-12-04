#!/usr/bin/env python3
"""Generate XERSyncDevRaw libraries/ entries from the Chromium source tree.

Uses the gitiles JSON API — no multi-GB clone needed:
  - enumerates chromium/src/third_party/* (plus a few first-class top-level
    components like base, net, cc, gpu, media, mojo, ui)
  - fetches each component's BUILD.gn and extracts //third_party/<dep>
    references from deps blocks
  - writes libraries/<name>/XERRaw.txt in the standard registry format

Chromium components are gn/ninja targets inside the chromium checkout —
they are NOT independently clonable; the XERRaw records the component
path so a chromium driver can build them in-tree.
"""
import base64
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SRC = "https://chromium.googlesource.com/chromium/src"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "libraries")

# first-class top-level components beyond third_party/*
TOPLEVEL = ["base", "net", "cc", "gpu", "media", "mojo", "ui", "content",
            "components", "chromeos", "ash", "services", "skia", "v8", "webrtc"]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "xersyncdev"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def listdir(path):
    data = fetch(f"{SRC}/+/HEAD/{path}?format=JSON").decode()
    data = data[data.index("\n") + 1:]  # strip )]}' prefix
    return json.loads(data).get("entries", [])


def fetch_text(path):
    try:
        raw = fetch(f"{SRC}/+/HEAD/{path}?format=TEXT")
        return base64.b64decode(raw).decode("utf-8", "replace")
    except Exception:
        return ""


def parse_gn_deps(text):
    """Extract //third_party/<name> and //<toplevel> refs from deps blocks."""
    deps = set()
    for m in re.finditer(r'"(//([a-zA-Z0-9_./-]+))[":]', text):
        ref = m.group(2)
        parts = ref.split("/")
        if parts[0] == "third_party" and len(parts) > 1:
            deps.add(parts[1])
        elif parts[0] in TOPLEVEL and parts[0]:
            deps.add(parts[0])
    return sorted(deps)


def write_xerraw(name, deps, path):
    libdir = os.path.join(OUT, name)
    os.makedirs(libdir, exist_ok=True)
    dep_lines = "; ".join(f'"{d}"' for d in deps)
    body = f'''(
"target" -> "{name}"
"deps" -> {{ {dep_lines} }}
"mode" -> "gn"
"github_url" -> "{SRC}"
"chromium_path" -> "{path}"
)
'''
    with open(os.path.join(libdir, "XERRaw.txt"), "w") as f:
        f.write(body)


# component-specific BUILD.gn locations when the root one is missing
FALLBACKS = {
    "blink": ["third_party/blink/renderer/BUILD.gn"],
}


def process(entry):
    name, path = entry
    # never overwrite an existing entry: vcpkg/hand-maintained records for
    # independently-buildable libs (skia, v8, angle...) win over the
    # chromium in-tree integration view of the same name.
    if os.path.exists(os.path.join(OUT, name, "XERRaw.txt")):
        return name, -1
    text = fetch_text(f"{path}/BUILD.gn")
    if not text and name in FALLBACKS:
        for fb in FALLBACKS[name]:
            text = fetch_text(fb)
            if text:
                break
    if not text:
        return name, None
    deps = parse_gn_deps(text)
    deps = [d for d in deps if d != name]
    write_xerraw(name, deps, path)
    return name, len(deps)


def main():
    entries = []
    print("listing third_party/ ...")
    for e in listdir("third_party/"):
        if e["type"] == "tree":
            entries.append((e["name"], f"third_party/{e['name']}"))
    print(f"third_party: {len(entries)} components")
    for t in TOPLEVEL:
        entries.append((t, t))

    done = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for name, ndeps in ex.map(process, entries):
            done += 1
            if ndeps is not None and done % 25 == 0:
                print(f"  {done}/{len(entries)}")

    print(f"wrote entries for {len(entries)} chromium components")


if __name__ == "__main__":
    main()
