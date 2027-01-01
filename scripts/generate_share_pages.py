#!/usr/bin/env python3
"""Generate per-build Discord/SEO share pages + sitemap.xml from index.html DATA.

Static hosting (GitHub Pages) cannot set OG tags per #hash, so each build gets
share/<slug>.html with its own OG/Twitter meta and a landing summary linking
back to ../#<slug>. Re-run after builds change:
    python3 scripts/generate_share_pages.py
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://dcjrz.github.io/division-2-builds/"


def slug(name):
    return re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", name.lower()))


def code(name):
    h = 2166136261
    for c in name:
        h ^= ord(c)
        h = (h * 16777619) & 0xFFFFFFFF
    alphabet = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
    s = ""
    for _ in range(6):
        s = alphabet[h % 32] + s
        h //= 32
    return "D2-" + s


def main():
    index = (ROOT / "index.html").read_text()
    m = re.search(r"const DATA=(\{.*?\});\nconst ESC_FALLBACK", index, re.S)
    if not m:
        raise SystemExit("DATA not found in index.html")
    builds = json.loads(m.group(1))["builds"]
    share_dir = ROOT / "share"
    share_dir.mkdir(exist_ok=True)
    urls = [BASE]
    for b in builds:
        s = slug(b["name"])
        c = code(b["name"])
        title = f"{b['name']} — Division 2 Build ({b['tier']} tier)"
        exotic = " · ".join(x.strip() for x in str(b.get("exotic", "")).splitlines() if x.strip())
        desc = (
            f"{b['tier']} tier · {b['metaRole']} #{b['rank']} · {b['category']} · {b['mode']}. "
            f"Exotic: {exotic}. Standard + Prototype loadout, talents, targets and farm checklist. Code {c}."
        )[:300]
        url = f"{BASE}share/{s}.html"
        urls.append(url)
        gear = html.escape(str(b.get("gear", "")))
        weapons = html.escape(str(b.get("weapons", "")))
        ld = json.dumps({
            "@context": "https://schema.org", "@type": "WebPage", "name": title,
            "description": desc, "url": url,
            "isPartOf": {"@type": "WebSite", "name": "Division 2 Builds", "url": BASE},
        })
        page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc, quote=True)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Division 2 Builds">
<meta property="og:title" content="{html.escape(title, quote=True)}">
<meta property="og:description" content="{html.escape(desc, quote=True)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}og-image.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{html.escape(title, quote=True)}">
<meta name="twitter:description" content="{html.escape(desc, quote=True)}">
<meta name="twitter:image" content="{BASE}og-image.png">
<link rel="icon" href="../icon-192.png">
<script type="application/ld+json">{ld}</script>
<style>body{{margin:0;background:#0d0f12;color:#eef1f5;font:17px/1.65 system-ui,sans-serif}}main{{max-width:820px;margin:auto;padding:28px 18px 48px}}a.btn{{display:inline-block;background:#ff7a1a;color:#14100c;font-weight:800;border-radius:999px;padding:13px 24px;text-decoration:none}}pre{{white-space:pre-wrap;background:#161a20;border:1px solid #2b323e;border-radius:16px;padding:20px}}.meta{{color:#a7b0bd}}span.b{{color:#ffb066}}</style>
</head><body><main>
<p class="meta">Division 2 Builds · Y8S4 · Code {c}</p>
<h1>{html.escape(b['name'])}</h1>
<p><span class="b">{html.escape(b['tier'])} tier</span> · {html.escape(b['metaRole'])} #{b['rank']}<br>
{html.escape(b['category'])} · {html.escape(b['mode'])}<br>Exotic: {html.escape(exotic)}</p>
<p><a class="btn" href="../#{s}">Open full build — Standard &amp; Prototype</a></p>
<h2>Gear</h2><pre>{gear}</pre>
<h2>Weapons, skills &amp; specialization</h2><pre>{weapons}</pre>
<p class="meta">Fan-made build library. Not affiliated with Ubisoft or Massive Entertainment.</p>
</main></body></html>
"""
        (share_dir / f"{s}.html").write_text(page)
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sitemap.append(f"  <url><loc>{u}</loc><changefreq>weekly</changefreq></url>")
    sitemap.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sitemap) + "\n")
    print(f"{len(builds)} share pages + sitemap ({len(urls)} urls)")


if __name__ == "__main__":
    main()
