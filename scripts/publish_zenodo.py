#!/usr/bin/env python3
"""Publish this disclosure bundle to Zenodo as a draft, then optionally publish.

Usage:
  export ZENODO_TOKEN=...        # personal access token with deposit:write
  python3 scripts/publish_zenodo.py            # create draft + upload files
  python3 scripts/publish_zenodo.py --publish  # ... and publish (irreversible)

Without a token the script prints what to do in the web UI instead.
No credentials are stored by this script.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://zenodo.org/api/deposit/depositions"
FILES = ["bundle.tar.gz", "bundle.tar.gz.ots"]


def call(url, method="GET", data=None, token=None, raw=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    else:
        body = raw
    req = urllib.request.Request(url, data=body if method in ("POST", "PUT") else None,
                                 headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode() or "{}")


def main():
    token = os.environ.get("ZENODO_TOKEN")
    if not token:
        print("ZENODO_TOKEN is not set.\n")
        print("Web route (no token): open https://zenodo.org/uploads/new, upload")
        for name in FILES:
            print(f"  - {ROOT / name}")
        print("  - paste the metadata from zenodo.json, licence CC BY 4.0, then Publish.")
        return 1

    metadata = json.loads((ROOT / "zenodo.json").read_text())["metadata"]
    dep = call(API, "POST", {}, token)
    print("draft:", dep["links"]["html"])

    bucket = dep["links"]["bucket"]
    for name in FILES:
        path = ROOT / name
        req = urllib.request.Request(
            f"{bucket}/{name}", data=path.read_bytes(), method="PUT",
            headers={"Authorization": f"Bearer {token}",
                     "Content-Type": "application/octet-stream"})
        with urllib.request.urlopen(req, timeout=300) as resp:
            print(f"uploaded {name}: {resp.status}")

    call(f"{API}/{dep['id']}", "PUT", {"metadata": metadata}, token)
    print("metadata set")

    if "--publish" in sys.argv:
        out = call(f"{API}/{dep['id']}/actions/publish", "POST", token=token)
        print("published:", out.get("doi_url") or out.get("links", {}).get("html"))
    else:
        print("draft only. Review it, then re-run with --publish (irreversible).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
