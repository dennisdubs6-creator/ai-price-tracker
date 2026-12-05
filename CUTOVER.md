# Cutover: aipriceguide.co → Pages project `ai-price-guide`

Status at writing: **everything is built, deployed and verified. One DNS record
deletion remains.** The domain cannot be flipped without it.

## Why Pages and not the Worker

The Worker (`ai-price-tracker`) serves the identical `dist/` and is healthy, but
attaching a Worker Custom Domain needs the `dns:write` API scope, and
**Cloudflare's OAuth grant has no such scope** (`wrangler login --scopes-list`
lists `zone:read` and nothing for DNS). Both the Worker domain attach and
`wrangler deploy` fail with:

    100117: Hostname already has externally managed DNS records

The Pages custom-domain endpoint *does* work with the granted `pages:write`
scope — it accepted both hostnames without complaint. So the domain lives on
Pages, and the scheduled Action now deploys there as well as committing.

## The one blocking step

Two orphan A records on the apex, left behind by the deleted `ai-price-tracker`
Pages project:

- `aipriceguide.co` A `104.21.3.129`
- `aipriceguide.co` A `172.67.130.183`

They are proxied Cloudflare IPs. Nothing serves from them any more — the project
that owned them is deleted — but while they exist Cloudflare treats the hostname
as externally managed, so both Pages domains sit at `pending` indefinitely.

Fix, in the dashboard:

1. Zone `aipriceguide.co` → **DNS** → **Records**
2. Delete both `A` records named `aipriceguide.co` (proxied, orange cloud)
3. Do **not** touch the SPF/TXT records, or anything on `www`

Expect the domain to go `active` within a minute or two. Pages creates its own
record and certificate, and the `www` CNAME for you.

Alternative in the same panel: edit each A record to `192.0.2.1` (proxied), save,
wait for the domains to go active, then delete both. Either order works.

## Why this is safe to do now

Both hostnames are already attached to the Pages project and serving the current
build, so there is no window where the domain points at something that does not
answer. The old build stays reachable at `ai-price-tracker.pages.dev` if anything
needs comparing.

## Verification (run after the records are gone)

    for p in "" "pricing/" "pricing/semrush/" "compare/chatgpt-vs-claude/" \
             "model/anthropic-claude-haiku-4-5/" "sitemap.xml" "robots.txt"; do
      printf '%-40s ' "/$p"; curl -s -o /dev/null -w '%{http_code}\n' "https://aipriceguide.co/$p"
    done

All must be 200. The decisive one is `model/anthropic-claude-haiku-4-5/` — it
404s on the old build, so a 200 proves the switch. Then:

- `curl -s https://aipriceguide.co/ | grep canonical` → apex
- `curl -s https://aipriceguide.co/sitemap.xml | grep -c "<loc>"` → 692
- a legacy page (`/pricing/semrush/`) shows an ad and the "Paying per token?" strip

## Verified good on the Pages deployment before the flip

| Check | Result |
| --- | --- |
| sitemap URLs | 692 |
| 40 random sitemap URLs | 40 / 40 HTTP 200 |
| legacy pages (pricing, blog, compare, free-alternatives) | 200 |
| ad unit on legacy pages | present |
| cross-link strip | present |
| canonical host | `https://aipriceguide.co` |
| fresh deploy of current `dist/` | 713 files |

## Search console, after the flip

The `aipriceguide.co` property already exists and is verified (the
`google-site-verification` meta is built from the `GOOGLE_VERIFY` repo variable).
Resubmit `https://aipriceguide.co/sitemap.xml` in GSC and Bing Webmaster Tools.
Request indexing on `/` and one legacy page only — 692 URLs submitted by hand
looks like a spike.

## Rollback

Re-point the hostname at the Worker — `workers.dev` is enabled and pinned in
`wrangler.jsonc`, so it cannot be switched off by accident again. Nothing is
deleted; price history is append-only and `legacy/` is committed.

## Housekeeping

- `ai-price-tracker.pages.dev` (deleted project) may still resolve from the edge
  for a while. Confirm it is gone once the domain is active, then leave it.
- `app.aipriceguide.co` is attached to the Worker and unused. Point a record at
  it as a staging host, or detach it.
- Set repo secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`, or the
  `Deploy to Pages` step in `refresh.yml` silently does nothing.
- The `wrangler login` OAuth token expires. A long-lived token scoped
  `Zone.DNS:Edit` + `Zone.Zone:Read` makes all of this repeatable by API.
