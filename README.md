# AI Price Tracker

Static price-tracker for AI model APIs. Fetches live marketplace list prices daily, normalises
to USD per million tokens, generates ~520 pages, and records a price-change history. No backend,
no framework, no build deps beyond Python 3 stdlib.

Output: `dist/` — deploy anywhere static (Cloudflare Pages, Netlify, GitHub Pages).

## Why this can earn

- Search intent is commercial: people searching model prices are choosing a vendor, not browsing.
- The differentiator is **history**. Every other list shows today's price; the changelog shows movement,
  which is what buyers and writers actually cite.
- Monetisation: display ads (Adsterra approves in ~10 minutes with no traffic minimum, $5 payout) plus
  referral links to inference marketplaces. Affiliate beats display at this RPM level.

## What only a human can do (the handover)

1. **Own the accounts.** Free Cloudflare Pages or Netlify account, free GitHub account, Adsterra
   publisher account. Ad networks and affiliate programs pay the account holder, so this stays with you.
2. **Pick the domain.** A free `*.pages.dev` subdomain is fine to start; a $10 domain converts better.
   Buy nothing until the first page is live.
3. **Approve the deploy** and paste the ad slot IDs into `AD_ADS`.
4. **Apply to one affiliate program** (inference marketplace or GPU host). One is enough.

## Deploy in ~10 minutes

```bash
# 1. build once locally to confirm
python3 fetch.py && python3 build.py

# 2. push
git init && git add -A && git commit -m "init"
gh repo create ai-price-tracker --public --source=. --push

# 3. Cloudflare Pages: connect the repo, build command `python3 fetch.py && python3 build.py`,
#    output directory `dist`. Or drag dist/ into Netlify Drop.
```

Set `SITE_URL` at build time so canonicals and the sitemap point at the real host:
`SITE_URL=https://your-domain python3 build.py`. The GitHub Action reads it from a repo variable
(`SITE_URL` under Settings → Secrets and variables → Actions → Variables).

## Daily refresh

`.github/workflows/refresh.yml` runs fetch → build → commit at 06:00 UTC. On Cloudflare Pages the
commit triggers a deploy. GitHub Actions is free on public repos; keep the repo public and the job
under two minutes or GitHub may flag Actions-as-a-service use.

## Ad slots

`AD_SLOT` in `build.py` holds placeholder divs. Replace with Adsterra script tags when approved.
Slots are already positioned: one after the table, one per model page. Do not add more — Adsterra
tolerates density but readers do not.

## Honest economics

- 456 models, 62 providers, refreshed daily. Zero marginal cost.
- Realistic ramp: indexed in 2–4 weeks, first organic traffic 6–10 weeks, meaningful RPM at
  ~20k views/month. Expect **$0 for the first two months**.
- At 20k views and $8 RPM, roughly $160/month. A single affiliate conversion can beat a week of display.
- Ceiling is set by ranking for commercial queries, not by page count. More pages is not the lever;
  freshness and the changelog are.

## Structure

```
fetch.py            fetch + normalise (OpenRouter public API, text models only)
build.py            generator: leaderboard, model, provider, calculator, changelog, methodology
data/latest.json    current snapshot
data/history/       daily snapshots, kept forever (this is the moat)
dist/               generated site, deploy this
```

## URL contract

Pages are directories (`dist/model/<slug>/index.html`), the canonical form ends in a slash, and links
are relative so the build also works under a subpath. Cloudflare redirects `.html` and no-slash
variants to the slash form. Any new page type must follow the same shape or it will 307 and split
canonical signals.

## Known limits

Prices come from one marketplace and exclude caching/batch/committed rates. Quality is not scored —
the calculator exists because cheap ≠ suitable. Descriptions are upstream copy, truncated.
