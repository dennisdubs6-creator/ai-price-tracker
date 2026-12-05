# Cutover: move aipriceguide.co from Pages to the Worker

**Prepared 2026-12-05. Everything below is already built, tested and live on the
workers.dev host. This is the only remaining step, and it needs a logged-in
dashboard session.**

## Why this is being done

`aipriceguide.co` currently serves a Cloudflare Pages project built from an Astro
site dated 2026-03-10: 164 pages of monthly SaaS-plan pricing (Semrush, HubSpot,
Mailchimp), no ad tags, no affiliate links. The Worker
(`ai-price-tracker`, live at `ai-price-tracker.dennisdubs6.workers.dev`) serves
692 pages of per-token LLM API pricing with Adsterra slots and a RunPod
affiliate, refreshed daily by the `refresh prices` Action.

The two sites had a completely disjoint URL namespace, so the Worker now **also
serves every one of the 164 legacy URLs** from `legacy/`, plus generated
`/pricing/` and `/free-alternatives/` index pages, with one ad unit and a
cross-link on each legacy page. Nothing is being thrown away.

Verified before cutover: 692 sitemap URLs, all HTTP 200, zero broken internal
links across 695 files, canonicals and sitemap already pointing at
`https://aipriceguide.co`.

## Step 1 — detach the domain from Pages

The domain cannot be a Custom Domain on two products at once. The Pages project
owns it now, so it goes first.

1. Dashboard → **Workers & Pages** → the Pages project (`ai-price-tracker`).
2. **Custom domains** tab → the `aipriceguide.co` entry → **Delete**.
   (Deleting the custom domain is not deleting the project. The Pages project
   keeps building and stays reachable at `ai-price-tracker.pages.dev`.)
3. Wait for the entry to disappear. Expected: the domain now 404s or falls back
   to the Pages project, both fine.

## Step 2 — attach the domain to the Worker

1. Dashboard → **Workers & Pages** → Workers → **ai-price-tracker**.
2. **Settings** → **Domains & Routes** → **Add** → **Custom Domain**.
3. Enter `aipriceguide.co` → **Add Custom Domain**.
4. Add `www.aipriceguide.co` the same way.

Cloudflare creates the DNS record and issues the certificate itself. Do not hand
-add CNAMEs — a manual CNAME without the dashboard association resolves to a 522.

Expected: both hostnames go Active within a minute or two. `www` should already
301 to the apex from the zone's existing redirect rule; if it serves 200 instead,
add a Redirect Rule `www → apex, 301, preserve path`.

## Step 3 — verify (5 minutes)

    for p in "" "pricing/" "pricing/semrush/" "compare/chatgpt-vs-claude/" \
             "model/anthropic-claude-haiku-4-5/" "sitemap.xml" "robots.txt"; do
      printf '%-42s ' "/$p"; curl -s -o /dev/null -w '%{http_code}\n' "https://aipriceguide.co/$p"
    done

Every line must be 200. Then:

- home page shows the model leaderboard, not "AI Price Guide" SaaS cards
- a legacy page shows one ad and the "Paying per token?" strip
- `curl -s https://aipriceguide.co/ | grep canonical` → apex
- `curl -s https://aipriceguide.co/sitemap.xml | grep -c "<loc>"` → 692
- an ad actually renders (allow a few seconds; check DevTools Network for
  `bauval.org`)

If the domain previously served a different build at a path that no longer
exists, Cloudflare's `not_found_handling` serves `404.html`. No soft-404s.

## Step 4 — search console

- Google Search Console: the `aipriceguide.co` property already exists and is
  verified (the `google-site-verification` meta is in the build from the
  `GOOGLE_VERIFY` repo variable). Resubmit `https://aipriceguide.co/sitemap.xml`.
- Bing Webmaster Tools: same. Or import from GSC.
- Request indexing on `/` and one legacy page only. Let the sitemap do the rest
  — 692 URLs submitted by hand looks like a spike.

## Rollback

Re-add the custom domain on the Pages project and delete it from the Worker.
Both builds remain deployed, so rollback is a domain toggle and takes ~2 minutes.
No data loss: price history is append-only and `legacy/` is committed.

## Known-good state at handover

| Check | Result |
| --- | --- |
| workers.dev sitemap URLs | 692, all 200 |
| broken internal links | 0 / 695 files |
| legacy pages with ad unit | 158 / 158 |
| model pages | 462 |
| canonical host | `https://aipriceguide.co` |
| daily refresh | `refresh prices` Action, passes |
