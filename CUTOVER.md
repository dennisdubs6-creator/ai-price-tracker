# Cutover: aipriceguide.co → Pages project `ai-price-guide`

Status at writing: **the site, DNS and deploy pipeline are done. One act remains:
change the nameservers at the registrar.**

## The actual root cause (this file used to be wrong)

The earlier version of this runbook claimed the only blocker was two orphan apex
A records and that Pages would activate once they were deleted. They were deleted
and the domain stayed broken, because DNS records never were the blocker.

The real state:

- The domain is registered at **Registrar.eu / Openprovider**, and its delegation
  at the TLD still points at `phil.ns.cloudflare.com` + `zoe.ns.cloudflare.com`.
- Those two nameservers belong to an **older Cloudflare zone that is not in this
  account**. That zone is still authoritative for the domain and still answers
  with a pre-cutover build: `aipriceguide.co` serves the legacy marketing tree
  with **no ad units, no "Paying per token?" strip**, and every `model/…`,
  `provider/…`, `pricing/` and `changelog/` URL 404s.
- The zone that *is* in this account (`27fce332…`) is `pending` with
  `activation_failure_reason: ns_mismatch`, name servers `javon` + `tia`,
  `activated_on: null`.

So the site has been live-but-stale this whole time. 164 sitemap URLs return 200
and 462 model pages return 404.

## What has already been done

1. Rebuilt the zone's apex + `www` DNS as proxied CNAMEs to
   `ai-price-guide.pages.dev`, which is what Pages needs for its own validation.
   Removed the placeholder A/AAAA records and the intercepted
   `aipriceguide.co/*` Worker route.
2. Re-registered both custom domains on the Pages project so they validate
   cleanly once public DNS agrees.
3. Both Pages projects and the Worker now serve the *current* build:
   - `ai-price-guide` → `/` is the tracker, `/model/*` and `/pricing/` are 200,
     ads and the RunPod affiliate CTA are present.
   - `ai-price-tracker` (Worker) → same build at
     `ai-price-tracker.dennisdubs6.workers.dev`, kept as rollback.
4. Created a scoped API token (`Pages Write`, `Workers Scripts Write`,
   `DNS Write`, `Zone Read`) and installed it plus the account ID as repo
   secrets, so the daily Action can deploy without a human. Verified all four
   scopes against the live API.
5. `refresh.yml` now deploys the Worker as well as Pages, so the rollback host
   never drifts behind.

## The one remaining step

At Registrar.eu / Openprovider, replace the two name servers with:

     javon.ns.cloudflare.com
     tia.ns.cloudflare.com

Both Pages domains go `active` within minutes of the registry publishing the
change; Pages then issues its own certificate. Do not add or delete DNS records
at the registrar — the zone is complete.

## Verification (run after the delegation changes)

    for p in "" "pricing/" "pricing/semrush/" "compare/chatgpt-vs-claude/" \
             "model/anthropic-claude-haiku-4-5/" "sitemap.xml" "robots.txt"; do
      printf '%-40s ' "/$p"; curl -s -o /dev/null -w '%{http_code}\n' "https://aipriceguide.co/$p"
    done

All must be 200. The decisive one is `model/anthropic-claude-haiku-4-5/` — it
404s on the old build, so a 200 proves the switch. Then:

- `curl -s https://aipriceguide.co/ | grep canonical` → apex
- `curl -s https://aipriceguide.co/sitemap.xml | grep -c "<loc>"` → 692
- a legacy page (`/pricing/semrush/`) shows an ad and the "Paying per token?" strip

## Rollback

Re-point the hostname at the Worker — `workers_dev` is enabled and pinned in
`wrangler.jsonc` so it cannot be switched off by accident, and the Worker is
deployed by the same Action. Nothing is deleted; price history is append-only
and `legacy/` is committed.

## Housekeeping

- `app.aipriceguide.co` is a **Worker Custom Domain**, so its lone `AAAA 100::`
  record is normal — do not "fix" it with an A record (the API rejects one:
  `81062, record managed by Workers`). It answers 530 while the zone is pending
  and works after activation.
- The `wrangler login` OAuth token expires in hours and lacks `dns:write`. The
  repo token is the durable path; the dashboard session is the fallback.
- Search console: the property is verified. After the flip, resubmit
  `https://aipriceguide.co/sitemap.xml` and request indexing on `/` plus one
  legacy page only — 692 URLs submitted by hand looks like a spike.

## Ads were invisible site-wide (fixed)

The `_headers` CSP allow-listed only `https://bauval.org` in `script-src`. The
Adsterra loader fetches its creative from rotating `_ad` hosts
(`*.workdeadlinededicate.com`, `*.mamshirt.com`, `*.kettledroopingcontinuation.com`)
and then frames them, so every request past the first was blocked and every unit
rendered at zero height — the ad code was present on all 146 legacy pages and did
nothing. `script-src`, `frame-src` and `connect-src` now share one allow-list
built from `ad_hosts` in `build.py`. Keep them in sync if the network changes.
