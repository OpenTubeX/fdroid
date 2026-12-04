"""Copy "What's new" from index-v1 into the unsigned index-v2 before `fdroid signindex`.

fdroidserver only adds it to index-v2 versions for apps built from source, so
binary repositories need this step for current F-Droid clients. The text
belongs to the newest version of each app. Older versions keep the text they
had in the previously published index.
"""

import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("repo", nargs="?", type=Path, default=Path("repo"))
parser.add_argument("--previous", type=Path, help="index-v2.json of the published repository")
args = parser.parse_args()

previous = {}
if args.previous:
    for package in json.loads(args.previous.read_text(encoding="utf-8"))["packages"].values():
        previous.update(package["versions"])

index_v1 = json.loads((args.repo / "index-v1.json").read_text(encoding="utf-8"))
index_v2_path = args.repo / "index-v2.json"
index_v2 = json.loads(index_v2_path.read_text(encoding="utf-8"))

for app in index_v1["apps"]:
    whats_new = {locale: text["whatsNew"]
                 for locale, text in app.get("localized", {}).items() if "whatsNew" in text}
    versions = index_v2["packages"][app["packageName"]]["versions"]
    newest = max(versions.values(), key=lambda version: version["manifest"]["versionCode"])
    for key, version in versions.items():
        if version["manifest"]["versionName"] != newest["manifest"]["versionName"]:
            if "whatsNew" in previous.get(key, {}):
                version["whatsNew"] = previous[key]["whatsNew"]
        elif whats_new:
            version["whatsNew"] = whats_new
    if whats_new:
        print(f"{app['packageName']}: added What's new")

data = json.dumps(index_v2, indent=2, ensure_ascii=False).encode()
index_v2_path.write_bytes(data)

entry_path = args.repo / "entry.json"
entry = json.loads(entry_path.read_text(encoding="utf-8"))
entry["index"].update(sha256=hashlib.sha256(data).hexdigest(), size=len(data))
entry_path.write_text(json.dumps(entry, indent=2, ensure_ascii=False), encoding="utf-8")
