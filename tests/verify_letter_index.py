"""Checks GET /Jellify/LetterIndex against the lists the stock API returns.

For each list (tracks by Name, albums by SortName, album artists by SortName) it fetches the
whole sorted list the way Jellify does, then checks every letter of the index: the item at
StartIndex is the first one with that letter, Count matches, and a jump with
/Items?startIndex=StartIndex&limit=1 lands on that letter.

Usage: python3 -I verify_letter_index.py [server] [user]   (defaults: http://127.0.0.1:8096 demo)
"""

import json
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

SERVER = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8096").rstrip("/")
USER = sys.argv[2] if len(sys.argv) > 2 else "demo"
AUTH = 'MediaBrowser Client="letter-index-check", Device="mac", DeviceId="letter-index-check", Version="1.0"'


def call(path, token=None, body=None, **params):
    url = SERVER + path + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
    header = AUTH + (f', Token="{token}"' if token else "")
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": header, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read() or b"null")


def letter_of(name):
    name = (name or "").lstrip()
    if not name:
        return "#"
    c = unicodedata.normalize("NFD", name[0])[0].upper()
    return c if "A" <= c <= "Z" else "#"


def main():
    auth = call("/Users/AuthenticateByName", body={"Username": USER, "Pw": ""})
    token, user = auth["AccessToken"], auth["User"]["Id"]
    try:
        views = call("/UserViews", token, userId=user)["Items"]
        library = next(v["Id"] for v in views if v.get("CollectionType") == "music")
        failures = 0
        # The last case has no parentId: Jellify then lists every music library the user can see.
        cases = [("Audio", "Name", "/Items", library), ("MusicAlbum", "SortName", "/Items", library),
                 ("MusicArtist", "SortName", "/Artists/AlbumArtists", library), ("Audio", "Name", "/Items", None)]
        for kind, sort_by, list_path, parent in cases:
            scope = {"parentId": parent} if parent else {}
            base = dict(userId=user, **scope, sortBy=sort_by, sortOrder="Ascending", fields="SortName")
            if list_path == "/Items":
                base.update(includeItemTypes=kind, recursive="true")
            started = time.monotonic()
            index = call("/Jellify/LetterIndex", token, userId=user, **scope,
                         includeItemTypes=kind, sortBy=sort_by)
            index_ms = (time.monotonic() - started) * 1000
            items = call(list_path, token, **base)["Items"]
            keys = [i["Name"] if sort_by == "Name" else i.get("SortName") or i["Name"] for i in items]
            letters = [letter_of(k) for k in keys]
            problems = []
            if index["TotalRecordCount"] != len(items):
                problems.append(f"total {index['TotalRecordCount']} != {len(items)}")
            for e in index["Letters"]:
                s, n, l = e["StartIndex"], e["Count"], e["Letter"]
                if letters.index(l) != s if l in letters else True:
                    problems.append(f"{l}: StartIndex {s}, list has it first at "
                                    f"{letters.index(l) if l in letters else None}")
                if letters.count(l) != n:
                    problems.append(f"{l}: Count {n}, list has {letters.count(l)}")
                if letters[s:s + n] != [l] * n:
                    problems.append(f"{l}: items {s}..{s + n - 1} are not one run of {l}")
                jump = call(list_path, token, **base, startIndex=s, limit=1)["Items"]
                jumped = jump[0]["Name"] if sort_by == "Name" else jump[0].get("SortName") or jump[0]["Name"]
                if letter_of(jumped) != l:
                    problems.append(f"{l}: jump to {s} lands on {jumped!r}")
            failures += len(problems)
            summary = " ".join(f"{e['Letter']}@{e['StartIndex']}x{e['Count']}" for e in index["Letters"])
            print(f"{kind} by {sort_by}{'' if parent else ', no parentId'}: {len(items)} items, {len(index['Letters'])} letters, "
                  f"index in {index_ms:.0f} ms, {'OK' if not problems else 'FAIL'}")
            print(f"  {summary}")
            for p in problems:
                print(f"  - {p}")
        return 1 if failures else 0
    finally:
        call("/Sessions/Logout", token, body={})


if __name__ == "__main__":
    sys.exit(main())
