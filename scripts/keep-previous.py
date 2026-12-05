"""Download the previous version of each app from the published repository.

F-Droid clients install from the index they fetched last, so a client that has
not refreshed since the last publish still asks for the APKs of the version
before the new one. Keeping that version in the repository lets those
installations and updates succeed until the client refreshes.
"""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import urllib.request

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("index", type=Path, help="index-v2.json of the published repository")
parser.add_argument("base_url", help="address of the published repository")
parser.add_argument("repo", nargs="?", type=Path, default=Path("repo"))
args = parser.parse_args()

index = json.loads(args.index.read_text(encoding="utf-8"))
incoming = {apk.name for apk in args.repo.glob("*.apk")}

for app_id, package in sorted(index["packages"].items()):
    versions = {}
    for version in package["versions"].values():
        versions.setdefault(version["manifest"]["versionName"], []).append(version)
    # A version whose APKs are being published again is the current one.
    previous = [files for files in versions.values()
                if not any(version["file"]["name"].lstrip("/") in incoming for version in files)]
    if not previous:
        continue
    files = max(previous, key=lambda files: max(version["manifest"]["versionCode"] for version in files))
    for version in files:
        name = version["file"]["name"].lstrip("/")
        path = args.repo / name
        # Cloudflare in front of the repository rejects urllib's default User-Agent.
        request = urllib.request.Request(f"{args.base_url.rstrip('/')}/{name}",
                                         headers={"User-Agent": "OpenTubeX F-Droid publisher"})
        with urllib.request.urlopen(request, timeout=60) as response, path.open("wb") as file:
            shutil.copyfileobj(response, file)
        with path.open("rb") as file:
            sha256 = hashlib.file_digest(file, "sha256").hexdigest()
        if sha256 != version["file"]["sha256"]:
            raise SystemExit(f"{name}: expected SHA-256 {version['file']['sha256']}, got {sha256}")
    print(f"{app_id}: kept {files[0]['manifest']['versionName']}")
