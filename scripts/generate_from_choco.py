#!/usr/bin/env python3
"""Generate libraries-choco/<id>/XERRaw.txt from the chocolatey community feed.

Pages the NuGet v2 OData feed. Dependencies are read from each package's
nuspec metadata embedded in the feed entry.
"""
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

NS = {"a": "http://www.w3.org/2005/Atom",
      "m": "http://schemas.microsoft.com/ado/2007/08/dataservices/metadata",
      "d": "http://schemas.microsoft.com/ado/2007/08/dataservices"}
FEED = "https://community.chocolatey.org/api/v2/Packages"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "xersyncdev"})
    return urllib.request.urlopen(req, timeout=60).read()


def main():
    out_root = sys.argv[1] if len(sys.argv) > 1 else "libraries-choco"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    os.makedirs(out_root, exist_ok=True)
    url = FEED
    count = 0
    page = 0
    while url:
        try:
            blob = fetch(url)
        except Exception as e:
            print("fetch error after %d: %s" % (count, e))
            break
        root = ET.fromstring(blob)
        entries = root.findall("a:entry", NS)
        if not entries:
            break
        for e in entries:
            props = e.find(".//m:properties", NS)
            if props is None:
                continue
            pid = props.findtext("d:Id", namespaces=NS)
            ver = props.findtext("d:Version", namespaces=NS) or ""
            if not pid:
                continue
            deps = []
            depstr = props.findtext("d:Dependencies", namespaces=NS) or ""
            for part in depstr.split("|"):
                dn = part.split(":")[0].strip()
                if dn and dn != pid and dn not in deps:
                    deps.append(dn)
            lines = ["(",
                     '"target" -> "%s"' % pid,
                     '"deps" -> { %s }' % "; ".join('"%s"' % x for x in deps),
                     '"mode" -> "choco"',
                     '"version" -> "%s"' % ver,
                     ")"]
            d = os.path.join(out_root, pid)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "XERRaw.txt"), "w") as fh:
                fh.write("\n".join(lines) + "\n")
            count += 1
            if limit and count >= limit:
                print("choco: %d packages (capped)" % count)
                return
        nxt = root.find("a:link[@rel='next']", NS)
        url = nxt.get("href") if nxt is not None else None
        page += 1
        if page % 20 == 0:
            print("...%d packages" % count, flush=True)
    print("choco: %d packages" % count)


if __name__ == "__main__":
    main()
