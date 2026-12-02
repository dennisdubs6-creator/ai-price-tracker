# Deploy day (15 minutes)

The site is prebuilt and committed. Cloudflare Pages does not need Python — it serves `dist/` as-is
and the daily GitHub Action refreshes it. Follow in order. Everything here is free.

## 0. Before you start

- [ ] You have a GitHub account and a Cloudflare account (both free).
- [ ] You are the account owner on both. Ads and affiliate money pay the account holder.
- [ ] Nothing to buy yet — no domain until the first page is live.

## 1. Push the repo

The repo already has one commit and the workflow. From `/root/projects/ai-price-tracker`:

    gh auth login
    gh repo create ai-price-tracker --public --source=. --push

Public matters: the workflow needs free Actions minutes, and public is fine here — the data is public.

- [ ] Repo created and pushed.
- [ ] Settings → Actions → General → Workflow permissions: "Read and write". (The bot commits snapshots.)
- [ ] Settings → Secrets and variables → Actions → Variables → New: `SITE_URL` = your Pages URL once known.

## 2. Deploy (done)

Deployed as a Worker via Workers Builds, live at https://ai-price-tracker.dennisdubs6.workers.dev.

    Build command:          echo "prebuilt by GH Action"
    Build output directory: dist
    wrangler.jsonc:         assets only, not_found_handling = 404-page

The site is URL-stable on trailing slashes: pages live at `dist/<slug>/index.html` and the canonical
form is `/model/<slug>/`. Cloudflare 307s the `.html` and no-slash variants to that form, so do not
hand-edit links to either variant.
- [x] Repo variable `SITE_URL` set, Action run once, canonicals and sitemap confirmed on the live host.

Do NOT point the Pages build command at `python3 build.py` — the build image has no guarantee of
Python and a failing build blocks deploys. The Action is the builder.

## 3. Sanity pass on the live URL

- [ ] `/` loads, table renders, filter narrows the count.
- [ ] `/calculator.html` changes numbers when inputs change.
- [ ] A model page opens from the table.
- [ ] `view-source:` — canonical and sitemap show your host, not example.com.
- [ ] `/robots.txt` and `/sitemap.xml` resolve.

## 4. Submit for indexing

- [ ] Google Search Console → add the property → verify by DNS (Cloudflare makes this one click) → submit `sitemap.xml`.
- [ ] Bing Webmaster Tools → same, or import from GSC.
- [ ] Request indexing on the home page only; let the sitemap handle the rest.

## 5. Ads and affiliate

- [ ] Adsterra publisher signup (instant approval, $5 payout). Add the site.
- [ ] Paste their script into `AD_SLOT` in `build.py`, replacing the placeholder divs, keeping slot 1 after the table and slot 2 on model pages.
- [ ] One affiliate program: an inference marketplace or GPU host. Put the link in the model-page "Run it" section.
- [ ] Commit, push. The Action redeploys.

## 6. Week one

- [ ] Check GSC coverage daily for the first three days — fix anything excluded as duplicate or soft-404.
- [ ] Let the Action run 7 days untouched so the changelog has real diffs. Then publish one short post built from the changelog; that is the first thing worth linking to.
- [ ] Do not bulk-add pages in week one. Watch what gets indexed before adding anything.

## Rollback

Every deploy is a commit. Pages dashboard → Deployments → previous deploy → "Rollback". The data
history is append-only, so a bad build never loses prices.

## If something breaks

| Symptom | Cause | Fix |
| --- | --- | --- |
| Build succeeds, blank page | deploy of wrong directory | set output dir to `dist` |
| 404s on every model page | host serving under a subpath | already handled; check links are relative |
| Action fails at push | workflow permissions | Settings → Actions → Read and write |
| Ads not showing | script not pasted, or blocked | confirm tags in `dist/` after a build |
