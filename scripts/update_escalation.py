#!/usr/bin/env python3
"""Fetch today's Division 2 Escalation target loot from ProtoTrack (server-side,
so no browser CORS problem) and write escalation.json next to index.html.

Stdlib only. Run by GitHub Actions daily at 08:05 UTC (see
.github/workflows/update-escalation.yml), or manually:
    python3 scripts/update_escalation.py
Exits non-zero and leaves the old escalation.json untouched if the fetch or
parse fails, so a bad day never blanks the site.
"""
import html
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

URL = "https://prototrack.gg/target-loot/target-loot.php"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "escalation.json")


def clean(fragment):
    text = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def parse(page):
    # Date: <time datetime="2026-12-31"> or the share text.
    m = re.search(r'datetime="(\d{4}-\d{2}-\d{2})"', page)
    date = m.group(1) if m else None

    missions = []
    table = re.search(r'class="tl-table tl-missions".*?</table>', page, re.S)
    if table:
        for row in re.findall(r"<tr([^>]*)>(.*?)</tr>", table.group(0), re.S):
            attrs, cells = row
            loot = re.search(r'data-loot="([^"]+)"', cells)
            name = re.search(r'class="tl-name".*?<span>([^<]+)</span>', cells, re.S)
            if loot and name:
                missions.append({
                    "mission": clean(name.group(1)),
                    "loot": html.unescape(loot.group(1)),
                    "priority": "is-priority" in attrs,
                })

    caches = []
    vtable = re.search(r'class="tl-table tl-vendor".*?</table>', page, re.S)
    if vtable:
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", vtable.group(0), re.S):
            name = re.search(r'class="tl-name".*?<span>([^<]+)</span>', row, re.S)
            contents = re.search(r'class="tl-loot-name">([^<]+)</span>', row)
            if name and contents:
                caches.append({"cache": clean(name.group(1)),
                               "contents": clean(contents.group(1))})

    # Fallback: ProtoTrack's embedded share text.
    if len(missions) < 5:
        share = re.search(r'LOOT_SHARE_TEXT = "(.*?)"\s*;', page, re.S)
        if share:
            text = json.loads('"' + share.group(1) + '"')
            missions = []
            section = None
            for line in text.splitlines():
                line = line.strip()
                if line.startswith("Date:"):
                    date = line.split(":", 1)[1].strip()
                elif line in ("Missions:", "Vendor Caches:",
                              "Talent Schematics:", "Attribute Schematics:"):
                    section = line
                elif line.startswith("- ") and section == "Missions:" and ":" in line:
                    mission, loot = line[2:].split(":", 1)
                    missions.append({"mission": mission.strip(),
                                     "loot": loot.strip(), "priority": False})
                elif line.startswith("- ") and section and ":" in line:
                    kind, contents = line[2:].split(":", 1)
                    caches.append({"cache": kind.strip(), "contents": contents.strip()})

    if not date or len(missions) < 5:
        raise ValueError(f"parse incomplete: date={date} missions={len(missions)}")
    return {
        "date": date,
        "source": "ProtoTrack",
        "sourceUrl": URL,
        "fetchedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "resetUtc": "08:00",
        "missions": missions,
        "vendorCaches": caches,
    }


def expected_date(now=None):
    """Rotation date for the current 08:00 UTC reset period."""
    now = now or datetime.now(timezone.utc)
    if now.hour < 8:
        now -= timedelta(days=1)
    return now.strftime("%Y-%m-%d")


def main():
    want = expected_date()
    # Frequent cron retries are cheap: once today's rotation is saved, stop.
    try:
        with open(OUT, encoding="utf-8") as fh:
            if json.load(fh).get("date") == want:
                print(f"escalation.json already current: {want}")
                return
    except Exception:
        pass
    req = urllib.request.Request(URL, headers={"User-Agent": "division2-builds-site/1.0 (+daily escalation fetch)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        page = resp.read().decode("utf-8", "replace")
    data = parse(page)
    if data["date"] != want:
        # ProtoTrack has not published the new rotation yet (or published
        # early). Never overwrite with a stale/future date; the next cron
        # retry will pick it up. Exit 0 so retries stay green, not failed.
        print(f"ProtoTrack still showing {data['date']}, waiting for {want}; keeping saved file")
        return
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, OUT)
    print(f"escalation.json updated: {data['date']} "
          + ", ".join(f"{m['mission']} -> {m['loot']}" for m in data["missions"]))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # keep yesterday's file, fail the job loudly
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
