#!/usr/bin/env python3
"""Auto-update version strings in the profile README.

Each auto-updated version in README.md is wrapped in markers:

    <!--VERSION:<key>-->v0.0.0<!--/VERSION:<key>-->

This script resolves the current value for each key from its source
repository and rewrites the marked spans in place. It is run daily by
.github/workflows/update-versions.yml, and can also be run by hand:

    python3 scripts/update_versions.py

Standard library only. To track another project, add an entry to
SOURCES below and wrap its version in README.md with the same key.
"""

import json
import re
import sys
import urllib.request

README = "README.md"

# key -> where the version comes from.
#   type "manifest": a Minecraft Bedrock manifest.json in the repo;
#                    the version is header.version, e.g. [0, 7, 19]
#                    becomes "v0.7.19"
#   type "release":  the latest GitHub release tag, used as-is
#   type "tag":      the newest GitHub tag, used as-is
SOURCES = {
    "bmh": {
        "type": "manifest",
        "repo": "Melnus/Bee-My-Honey",
        "path": "manifest.json",
        "branch": "main",
    },
}


def fetch(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "profile-version-updater"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


def resolve(source):
    kind = source["type"]
    repo = source["repo"]
    if kind == "manifest":
        url = "https://raw.githubusercontent.com/{}/{}/{}".format(
            repo, source.get("branch", "main"), source["path"])
        data = json.loads(fetch(url))
        version = data["header"]["version"]
        return "v" + ".".join(str(n) for n in version)
    if kind == "release":
        data = json.loads(fetch(
            "https://api.github.com/repos/{}/releases/latest".format(repo)))
        return data["tag_name"]
    if kind == "tag":
        data = json.loads(fetch(
            "https://api.github.com/repos/{}/tags?per_page=1".format(repo)))
        return data[0]["name"]
    raise ValueError("unknown source type: " + kind)


def main():
    with open(README, encoding="utf-8") as f:
        text = f.read()
    changed = False
    for key, source in SOURCES.items():
        try:
            value = resolve(source)
        except Exception as e:  # keep the old value, never blank it out
            print("WARN: could not resolve {}: {}".format(key, e),
                  file=sys.stderr)
            continue
        pattern = re.compile(
            r"(<!--VERSION:{}-->).*?(<!--/VERSION:{}-->)".format(key, key),
            re.DOTALL)
        new_text, n = pattern.subn(
            lambda m: m.group(1) + value + m.group(2), text)
        if n == 0:
            print("WARN: no marker found for {}".format(key), file=sys.stderr)
            continue
        if new_text != text:
            print("{} -> {}".format(key, value))
            text = new_text
            changed = True
    if changed:
        with open(README, "w", encoding="utf-8") as f:
            f.write(text)
        print("README updated")
    else:
        print("no changes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
