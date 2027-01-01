# Division 2 Builds — public auto-updating site

95 complete Y8S4 builds (Standard + Prototype), Absolute Meta, builds by game
mode, and **daily Escalation target loot** with "Aim to build" picks per
mission drop. Anyone with the link can view; nobody can edit it but you.

## How the daily update works (no babysitting, no Sync)

1. `.github/workflows/update-escalation.yml` runs every day at **08:05 UTC**
   (plus a retry at 08:35 UTC), just after the 08:00 UTC Escalation reset.
2. It runs `scripts/update_escalation.py`, which fetches the day's rotation
   from ProtoTrack **server-side** (that's why there's no browser CORS block),
   and rewrites `escalation.json`.
3. If the rotation changed, the workflow commits it. Your host redeploys
   automatically on that commit. Done — you never touch it.
4. If ProtoTrack is down or changes format, the script fails loudly and
   yesterday's `escalation.json` stays live. The page also carries a baked-in
   fallback rotation and labels it if the live file can't load.

## What account you need

**One free GitHub account** — that's it for the recommended setup. GitHub
hosts the files, runs the daily job (Actions), and serves the public page
(GitHub Pages), all free for a public repo.

Cloudflare Pages / Netlify are optional alternatives for hosting the page,
but you still need the GitHub repo for the daily job — they just redeploy
from it. Start with GitHub Pages; move later only if you want a custom domain
with easier setup.

## Deploy: GitHub Pages (recommended, ~5 minutes)

1. Create a free account at <https://github.com> if you don't have one.
2. Create a new **public** repository, e.g. `division-2-builds`.
   (Public matters: GitHub Pages and unlimited Actions minutes are free on
   public repos.)
3. Upload **everything in this folder** to the repo root — including the
   hidden `.github` folder and `.nojekyll` file. Easiest ways:
   - GitHub web: repo → *Add file → Upload files* → drag the folder contents
     in. (If `.github` won't drag, create the file manually:
     *Add file → Create new file*, name it
     `.github/workflows/update-escalation.yml`, paste its contents.)
   - Or with git:
     ```bash
     cd public-site
     git init -b main && git add -A && git commit -m "Division 2 Builds site"
     git remote add origin https://github.com/<your-username>/division-2-builds.git
     git push -u origin main
     ```
4. Repo → **Settings → Pages** → *Build and deployment*: Source
   **Deploy from a branch**, Branch **main**, folder **/ (root)** → Save.
5. Repo → **Actions** tab → enable workflows if prompted. Open
   *Daily Escalation loot update* → **Run workflow** once to test it now.
   It should commit a fresh `escalation.json` (or say "unchanged").
6. Your public link appears in Settings → Pages, like
   `https://<your-username>.github.io/division-2-builds/`
   Share that. Deep links work: add `#legendary-refactor` (build slug) or
   the build's `D2-XXXXXX` code to jump straight to a build.

Notes:
- Scheduled workflows in public repos pause after ~60 days with **no repo
  activity** — but the daily loot commits count as activity, so it keeps
  itself alive. If loot ever stops changing for weeks, open Actions and
  re-enable.
- GitHub cron times are UTC and can start a few minutes late. Fine here.
- Don't rename `escalation.json` or `scripts/update_escalation.py` without
  updating the workflow + page to match.

## Alternative: Cloudflare Pages or Netlify

1. Do the GitHub steps 1–3 above (repo + daily job still live there).
2. Cloudflare: <https://pages.cloudflare.com> → *Create → Connect to Git* →
   pick the repo → framework preset **None**, build command **empty**,
   output directory **/** → Deploy. You get a `*.pages.dev` link.
   Netlify: <https://app.netlify.com> → *Add new site → Import an existing
   project* → pick the repo → build command empty, publish directory `/`.
3. Every daily loot commit to GitHub auto-redeploys the page. Same no-touch
   behavior, nicer custom-domain options. Both free tiers are plenty.

## Updating the builds themselves

Builds are baked into `index.html` (data also in `builds.json`). When the
library changes, regenerate `index.html` from the new `builds-export.json`
and commit it — the daily loot job is unaffected.

## Credits / disclaimer

Daily Escalation data: [ProtoTrack](https://prototrack.gg/target-loot/target-loot.php).
Fan-made; not affiliated with Ubisoft or Massive Entertainment.

## Inventory, resets, theme/language, PWA, share pages, OAuth

- **Inventory tab:** tick owned gear/weapons (283 items); builds show
  makeable / owned count, near-miss list, and a Makeable filter chip.
  Synced to the Supabase profile (`inventory` in `user_data.data`) with
  guest localStorage fallback, merged by union on login.
- **Resets:** live countdowns — daily targeted loot 08:00 UTC, weekly
  vendor/missions Tuesday 08:00 UTC — in the header strip and the
  Daily Escalation vendor panel.
- **Dark/light + EN/ES:** header toggles, persisted and profile-synced.
  Build/gear names stay in English (as in-game).
- **PWA:** `manifest.webmanifest` + `sw.js` (network-first loot/navigation,
  cache-first static) + icons; Install app button (prompt or iOS steps).
- **Discord/SEO share pages:** `share/<slug>.html` per build (95) with
  OG/Twitter meta, generated by `scripts/generate_share_pages.py`
  (re-run after builds change); `sitemap.xml` (95 urls) + `robots.txt`.
  Card/detail Share buttons copy the share-page URL.
- **Discord/Google login:** buttons call Supabase OAuth. Providers must be
  enabled first in Supabase Dashboard → Authentication → Providers
  (Discord/Google client ID + secret, redirect URL
  `https://iweqyfuxvxuumwhtlsrf.supabase.co/auth/v1/callback` in the
  provider app; site URL/redirect already set to the GitHub Pages URL).
  Until then email login works and OAuth shows the provider error.

## Admin dashboard (inventory reviews)

1. Run `supabase-admin.sql` once in Supabase Dashboard → SQL Editor (project `division-2-builds`). It creates `public.inventory_reviews` with RLS: players see only their own submissions, admin (matched by account email, `danielcruzz1993@gmail.com`) sees/updates all. If Daniel logs in with Discord under a different email, add that email to the SQL `is_admin()` list and to `ADMIN_EMAILS` in `index.html`.
2. Log in on the site with the admin account — an **Admin** tab appears (hidden for everyone else).
3. Submissions from logged-in players land in the queue automatically; older profile submissions migrate in on that player's next login. Guests must log in for their submission to reach the queue.
4. Open a submission → view screenshots / Drive link → list pieces seen → **Generate keep / delete / modify / farm draft** (cross-references all 95 builds + exact target stats: makeable now, missing 1–4, keep, recalibrate targets, farm next, delete candidates) → edit → set status → **Save + post to player profile**. The player sees status + result in Inventory → Your submissions.
