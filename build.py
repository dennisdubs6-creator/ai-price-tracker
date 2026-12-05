#!/usr/bin/env python3
"""Static site generator for the AI price tracker.

Reads data/latest.json, emits dist/ : leaderboard, per-model pages, per-provider
pages, calculator, changelog, methodology, sitemap. No backend, no build deps.
"""
import html, json, os, re, shutil, glob
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
LEGACY = os.path.join(ROOT, "legacy")
LEGACY_DIRS = ["pricing", "compare", "free-alternatives", "cheapest", "blog",
               "category", "about", "terms", "privacy", "changes",
               "guide", "tool-calculator"]
LEGACY_ASSET_DIRS = ["_astro", "fonts"]
LEGACY_ROOT_FILES = ["rss.xml", "manifest.json", "favicon.svg", "apple-touch-icon.png"]
AFF_FILE = os.path.join(ROOT, "data", "affiliates.json")
AFFILIATES = json.load(open(AFF_FILE)) if os.path.isfile(AFF_FILE) else {}
AFFILIATES = {k: v for k, v in AFFILIATES.items() if not k.startswith("_")}
SITE = os.environ.get("SITE_URL", "https://example.com").rstrip("/")
_gv = os.environ.get("GOOGLE_VERIFY", "")
VERIFY = f'\n<meta name="google-site-verification" content="{_gv}">' if _gv else ""  # set SITE_URL on deploy

AD_WIDE = """<div class="adwrap ad-wide"><script>
  atOptions = {'key':'796d73a127f4e68c563eb767fad0eed4','format':'iframe','height':90,'width':728,'params':{}};
</script><script data-cfasync="false" src="https://bauval.org/22/796d73a127f4e68c563eb767fad0eed4"></script></div>"""
AD_WIDE_INNER = """<script>
  atOptions = {'key':'796d73a127f4e68c563eb767fad0eed4','format':'iframe','height':90,'width':728,'params':{}};
</script><script data-cfasync="false" src="https://bauval.org/22/796d73a127f4e68c563eb767fad0eed4"></script>"""

AD_SQUARE = """<div class="adwrap ad-sq"><script>
  atOptions = {'key':'919d300119e2a019cd99eaea0c3b4310','format':'iframe','height':250,'width':300,'params':{}};
</script><script data-cfasync="false" src="https://bauval.org/22/919d300119e2a019cd99eaea0c3b4310"></script></div>"""
AD_SQUARE_MOB = AD_SQUARE.replace("adwrap ad-sq", "adwrap ad-mob")
RUNPOD = "https://runpod.io?ref=dgrzpjme"
AD_SLOT = '<div class="ad" data-ad="slot-{n}"><span>ad slot {n}</span></div>'

CSS = """
:root{--bg:#0e1116;--fg:#e6e9ef;--mut:#8b93a1;--line:#1e2530;--acc:#4ade80;--warn:#fbbf24;--card:#141924}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header{border-bottom:1px solid var(--line);padding:14px 18px;display:flex;gap:18px;align-items:baseline;flex-wrap:wrap}
header a.brand{font-weight:700;color:var(--fg);text-decoration:none;letter-spacing:-.3px}
header a.brand{white-space:nowrap}nav a{color:#a7b0c0;text-decoration:none;margin-right:14px;font-size:14px}nav a:hover{color:var(--fg)}
main{max-width:1080px;margin:0 auto;padding:22px 18px 80px}
h1{font-size:26px;letter-spacing:-.5px;margin:.4em 0 .3em}h2{font-size:18px;margin-top:2em}
h3{font-size:15px;margin:1.6em 0 .4em;color:var(--mut);text-transform:uppercase;letter-spacing:.06em}
p,li{color:#cfd6e2}
.stamp{color:var(--mut);font-size:12px;margin:0 0 10px}a{color:var(--acc)}
.lede{color:var(--mut);max-width:70ch}
ul.idx{columns:2;gap:22px;padding-left:18px}ul.idx li{margin:3px 0;break-inside:avoid}
@media(max-width:620px){ul.idx{columns:1}}
table{width:100%;border-collapse:collapse;font-size:14px;margin-top:12px}
td:nth-child(2){max-width:170px}
.twrap{overflow-x:auto;-webkit-overflow-scrolling:touch}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{white-space:nowrap}th{color:var(--mut);font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.05em}
tr:hover td{background:var(--card)}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap;text-align:right}
th:nth-child(n+3){text-align:right}
.pill{display:inline-block;font-size:11px;padding:1px 7px;border:1px solid var(--line);border-radius:99px;color:var(--mut)}
.pill.free{color:var(--acc);border-color:#1f5136}
.cta{border-color:#2b3a4d;background:#161d29}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:14px 0}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin:12px 0}
.stats>div{border:1px solid var(--line);border-radius:9px;padding:8px 11px}
@media(max-width:620px){.stats{grid-template-columns:repeat(2,1fr)}
 h1{font-size:21px}header{flex-wrap:nowrap;overflow-x:auto}nav{white-space:nowrap;flex:0 0 auto}
 th:nth-child(6),td:nth-child(6){display:none}th,td{padding:7px 7px}}
.kpi{font-size:19px;font-weight:700;font-variant-numeric:tabular-nums}
.kpi+span{color:var(--mut);font-size:12px}
input,select{background:#0b0f15;color:var(--fg);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font:inherit}
label{color:var(--mut);font-size:13px;display:block;margin-bottom:4px}
.ad{border:1px dashed var(--line);border-radius:8px;padding:10px;text-align:center;color:var(--mut);font-size:11px;margin:12px 0}
.adwrap{display:flex;justify-content:center;align-items:center;min-height:100px;margin:18px 0;overflow:hidden}
.adwrap iframe{max-width:100%;border:0}
.ad-mob{display:none}
@media(max-width:800px){.ad-wide{display:none}.ad-mob{display:flex;min-height:250px}}
footer{border-top:1px solid var(--line);color:var(--mut);font-size:12px;padding:18px;text-align:center}
.bar{height:6px;background:var(--card);border-radius:3px;overflow:hidden;margin-top:4px}
.bar i{display:block;height:100%;background:var(--acc)}
.up{color:#f87171}.down{color:var(--acc)}
"""


def e(s):
    return html.escape(str(s), quote=True)


def page(title, desc, body, rel="", pre=""):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}/{rel}">{VERIFY}
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230e1116'/%3E%3Cpath d='M8 22l5-12 5 8 6-10' stroke='%234ade80' stroke-width='3' fill='none'/%3E%3C/svg%3E">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website"><meta property="og:url" content="{SITE}/{rel}">
<meta name="twitter:card" content="summary"><style>{CSS}</style></head><body>
<header><a class="brand" href="{pre}">AI Price Tracker</a><nav><a href="{pre}">Leaderboard</a>
<a href="{pre}calculator/">Calculator</a><a href="{pre}changelog/">Price changes</a>
<a href="{pre}methodology/">Method</a><a href="/pricing/">Tool pricing</a></nav></header><main>{body}</main><footer>Prices are marketplace list prices, refreshed daily. Verify before you buy.
Built from public pricing APIs. · <a href="{pre}methodology/">Methodology</a></footer></body></html>"""


def ctx(v):
    if v >= 1_000_000:
        return f"{v/1_000_000:.1f}M"
    if v >= 1_000:
        return f"{v/1_000:.0f}k"
    return str(v)


def m4(v):
    if v == 0:
        return "free"
    return f"${v:.4f}" if v < 1 else f"${v:,.2f}"


def money(v):
    if v == 0:
        return "free"
    if v < 0.01:
        return f"${v:.4f}"
    return f"${v:,.2f}"


def apply_affiliates(html):
    """Rewrite outbound vendor links to affiliate URLs from data/affiliates.json.

    Only the outermost link per host is touched: a pricing page repeats the same
    "Get Started" URL many times and all of them should convert. Links already
    carrying a ref/tag pass through untouched so a rebuild is idempotent.
    """
    if not AFFILIATES:
        return html

    def sub(m):
        href = m.group(1)
        if "ref=" in href or "aff=" in href or "utm_source=" in href:
            return m.group(0)
        for host, tmpl in AFFILIATES.items():
            if host in href:
                return m.group(0).replace(href, tmpl, 1)
        return m.group(0)

    return re.sub(r'href="(https?://[^"]+)"', sub, html)


def restore_legacy():
    """Copy the preserved 2026-02 site tree into dist so its URLs keep resolving.

    The legacy tree is a different codebase (marketing-SaaS pricing pages) with a
    disjoint URL namespace from the model pages, so the two coexist. Its assets are
    namespaced under _astro and its pages are static, so nothing collides.

    Legacy pages shipped with no ad slots, so one wide unit is injected before
    </main> on every legacy page, using the same Adsterra creative as the rest of
    the site. Pages without a </main> are left alone.
    """
    if not os.path.isdir(LEGACY):
        return
    for d in LEGACY_DIRS + LEGACY_ASSET_DIRS:
        src = os.path.join(LEGACY, d)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(DIST, d), dirs_exist_ok=True)
    for f in LEGACY_ROOT_FILES:
        src = os.path.join(LEGACY, f)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(DIST, f))

    slot = ('<div style="display:flex;justify-content:center;margin:22px 0;'
            'min-height:100px;overflow:hidden">' + AD_WIDE_INNER + '</div>')
    # cross-link: legacy pages are marketing-SaaS, the Worker's own pages are
    # per-token LLM API pricing. One link each way keeps both halves crawlable.
    xlink = ('<div style="max-width:52rem;margin:26px auto;padding:12px 16px;'
             'border:1px solid #1e293b;border-radius:10px;font:14px/1.5 '
             'system-ui,sans-serif;color:#cbd5e1">'
             '<strong>Paying per token?</strong> This page covers monthly SaaS '
             'plans. For per-token API pricing across 462 models, see the '
             '<a href="/" style="color:#6ee7b7">live API price leaderboard</a>.</div>')
    for p in glob.glob(os.path.join(DIST, "**", "*.html"), recursive=True):
        rel = os.path.relpath(p, DIST)
        if rel.split(os.sep)[0] not in LEGACY_DIRS:
            continue
        s = open(p, encoding="utf-8").read()
        s = apply_affiliates(s)
        if "</main>" in s and "highperformanceformat" not in s:
            s = s.replace("</main>", slot + "</main>", 1)
        if "</main>" in s and "live API price leaderboard" not in s:
            s = s.replace("</main>", xlink + "</main>", 1)
        open(p, "w", encoding="utf-8").write(s)


def build_index_pages():
    """Landing pages for legacy directories that never had an index.

    /pricing/ and /free-alternatives/ shipped without an index, so the Worker
    fell back to a 404-page or a bare directory listing. These are generated
    rather than mirrored so the tool list stays in sync with the tree.
    """
    groups = [
        ("pricing", "AI Tool Pricing 2026 — Every Tool, Every Plan",
         "Monthly plan pricing for 43 AI and marketing tools, with hidden fees called out.",
         "Pricing"),
        ("free-alternatives", "Free Alternatives to 43 AI Tools (2026)",
         "Free and cheap alternatives to the tools in this directory, tool by tool.",
         "Free alternatives"),
    ]
    for slug, title, desc, label in groups:
        base = os.path.join(DIST, slug)
        if not os.path.isdir(base):
            continue
        tools = sorted(d for d in os.listdir(base)
                       if os.path.isfile(os.path.join(base, d, "index.html")))
        items = "".join(
            f'<li><a href="/{slug}/{t}/">{t.replace("-", " ").title()}</a></li>'
            for t in tools)
        body = (f'<h1>{e(label)}</h1><p class="lede">{e(desc)}</p>'
                f'<ul class="idx">{items}</ul>'
                '<p><a href="/category/">Browse by category →</a> · '
                '<a href="/">API token prices →</a></p>')
        html = page(title, desc, body, f"{slug}/", "/")
        html = html.replace('href="/', 'href="/')
        open(os.path.join(base, "index.html"), "w").write(html)


def pslug(name):
    """Provider URL slug. Must match between the page writer and the sitemap."""
    return name.lower().replace(" ", "-").replace(".", "")


def main():
    data = json.load(open(os.path.join(ROOT, "data/latest.json")))
    models = data["models"]
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    restore_legacy()

    provs = {}
    for m in models:
        provs.setdefault(m["provider"], []).append(m)
    cheapest = min((m for m in models if not m["free"]), key=lambda m: m["job"])
    median_ctx = sorted(m["ctx"] for m in models)[len(models) // 2]
    updated = data["generated"].replace("T", " ")[:16] + " UTC"

    rows = []
    for i, m in enumerate(models):
        free = ' <span class="pill free">free</span>' if m["free"] else ""
        vis = ' <span class="pill">vision</span>' if m["vision"] else ""
        rows.append(
            f'<tr data-in="{m["in"]}" data-ctx="{m["ctx"]}" data-vis="{int(m["vision"])}" data-name="{e(m["name"].lower())}">'
            f'<td class="n">{i+1}</td><td><a href="model/{m["slug"]}/">{e(m["name"])}</a>{free}{vis}'
            f'<div class="pill">{e(m["provider"])}</div></td>'
            f'<td class="n">{money(m["in"])}</td><td class="n">{money(m["out"])}</td>'
            f'<td class="n">{ctx(m["ctx"])}</td><td class="n">{money(m["job"])}</td></tr>')

    index_body = f"""
<h1>Every AI model's price, tracked daily</h1>
<p class="stamp">Updated {updated} · prices are live marketplace list prices · <a href="changelog/">change log</a></p>
<p class="lede">{len(models)} text models, {len(provs)} providers, normalised to USD per million tokens
and ranked cheapest-first by the cost of a 10k-in / 2k-out job. <a href="#t">Jump to the table ↓</a></p>
<div class="stats"><div><div class="kpi">{len(models)}</div><span>models tracked</span></div>
<div><div class="kpi">{money(cheapest['blend'])}</div><span>cheapest 10k job</span></div>
<div><div class="kpi">{median_ctx//1000}k</div><span>median context tokens</span></div>
<div><div class="kpi">{sum(m['free'] for m in models)}</div><span>free tiers</span></div></div>
<div class="card" id="filter"><div class="grid">
<div><label>Max input $/1M</label><input id="f-in" type="number" min="0" step="0.01" placeholder="any"></div>
<div><label>Min context</label><input id="f-ctx" type="number" min="0" step="1000" placeholder="any"></div>
<div><label>Search name</label><input id="f-name" type="text" placeholder="e.g. flash"></div>
<div><label>Vision required</label><select id="f-vis"><option value="">any</option><option value="1">yes</option></select></div>
</div><p class="lede" style="margin:.8em 0 0" id="count"></p></div>
<div class="twrap"><table id="t"><thead><tr><th>#</th><th>Model</th><th>In $/1M</th><th>Out $/1M</th>
<th>Ctx</th><th class="job">10k job</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p class="lede">"10k-in job" = one request with 10,000 input and 2,000 output tokens. Cheapest is not
always best: <a href="calculator/">run a real workload</a> before switching.</p>
{AD_WIDE}{AD_SQUARE_MOB}
<script>
const f={{in:document.getElementById('f-in'),ctx:document.getElementById('f-ctx'),name:document.getElementById('f-name'),vis:document.getElementById('f-vis')}};
const rows=[...document.querySelectorAll('#t tbody tr')],c=document.getElementById('count');
function apply(){{let n=0;const mi=parseFloat(f.in.value),mc=parseFloat(f.ctx.value),q=f.name.value.toLowerCase(),v=f.vis.value;
for(const r of rows){{const ok=(!mi||+r.dataset.in<=mi)&&(!mc||+r.dataset.ctx>=mc)&&(!q||r.dataset.name.includes(q))&&(!v||r.dataset.vis===v);
r.style.display=ok?'':'none';if(ok)n++;}}c.textContent=n+' models match';}}
Object.values(f).forEach(el=>el.addEventListener('input',apply));apply();
</script>"""
    open(os.path.join(DIST, "index.html"), "w").write(page(
        "AI model pricing, tracked daily — AI Price Tracker",
        f"Live prices for {len(models)} AI models, ranked cheapest first, with price-change history and a workload calculator.",
        index_body, ""))

    # per-model pages
    os.makedirs(os.path.join(DIST, "model"), exist_ok=True)
    PRE = "../../"
    for m in models:
        peers = sorted((p for p in models if p["id"] != m["id"] and p["blend"] <= m["blend"] * 1.6),
                       key=lambda p: p["blend"])[:6]
        peer_html = "".join(
            f'<li><a href="{PRE}model/{p["slug"]}/">{e(p["name"])}</a> — {money(p["blend"])}/1M blend, {p["ctx"]:,} ctx</li>'
            for p in peers) or "<li>none cheaper within 60%</li>"
        jobs = [(1, "one request"), (1_000, "1,000 requests"), (100_000, "100,000 requests")]
        jrows = "".join(f'<tr><td>{lbl}</td><td class="n">{money(m["job"]*n)}</td></tr>' for n, lbl in jobs)
        body = f"""
<p><a href="{PRE}">← all models</a></p><h1>{e(m["name"])}</h1>
<p class="lede">{e(m["provider"])} · {m["ctx"]:,} context · {e(m["modality"])}
{'· <span class="pill free">free</span>' if m["free"] else ''}</p>
<div class="grid"><div><div class="kpi">{money(m["in"])}</div><span>input / 1M tokens</span></div>
<div><div class="kpi">{money(m["out"])}</div><span>output / 1M tokens</span></div>
<div><div class="kpi">{money(m["job"])}</div><span>per 10k-in job</span></div></div>
<h3>Cost at volume</h3><table><tbody>{jrows}</tbody></table>
<h3>Compared to</h3><ul>{peer_html}</ul>
{AD_SQUARE}
<h3>About this model</h3><p class="lede">{e(m["description"]) or "No upstream description supplied."}</p>
<h3>Run it</h3><p>Accessible via OpenRouter as <code>{e(m["id"])}</code>. Prices are list prices and
exclude caching discounts, batch rates and provider credits.</p>
<div class="card cta"><p style="margin:0"><strong>High volume?</strong> At scale, weights on rented GPUs usually
undercut per-token pricing. <a href="{RUNPOD}" target="_blank" rel="sponsored nofollow">Rent a GPU on RunPod →</a></p>
<p style="margin:.5em 0 0;font-size:12px;color:#9aa4b4">Affiliate link. It does not change what you pay or how models rank here.</p></div>
<p><a href="{PRE}calculator/?m={m["slug"]}">Open in calculator →</a></p>"""
        os.makedirs(os.path.join(DIST, "model", m["slug"]), exist_ok=True)
        open(os.path.join(DIST, "model", m["slug"], "index.html"), "w").write(page(
            f"{m['name']} pricing — ${m['in']}/1M in, ${m['out']}/1M out",
            f"{m['name']} by {m['provider']}: {money(m['in'])} input and {money(m['out'])} output per million tokens, {m['ctx']:,} context.",
            body, f"model/{m['slug']}/", PRE))

    # provider pages
    os.makedirs(os.path.join(DIST, "provider"), exist_ok=True)
    for pname, ms in provs.items():
        s = pslug(pname)
        lis = "".join(f'<tr><td><a href="/model/{m["slug"]}/">{e(m["name"])}</a></td>'
                      f'<td class="n">{money(m["in"])}</td><td class="n">{money(m["out"])}</td>'
                      f'<td class="n">{m["ctx"]:,}</td></tr>' for m in ms)
        body = (f'<p><a href="{PRE}">← all</a></p><h1>{e(pname)}</h1>'
                f'<p class="lede">{len(ms)} models, cheapest first.</p>'
                f'<table><thead><tr><th>Model</th><th>In</th><th>Out</th><th>Ctx</th></tr></thead><tbody>{lis}</tbody></table>')
        os.makedirs(os.path.join(DIST, "provider", s), exist_ok=True)
        open(os.path.join(DIST, "provider", s, "index.html"), "w").write(page(
            f"{pname} model pricing", f"Prices for {len(ms)} {pname} models per million tokens.", body, f"provider/{s}/", PRE))

    # calculator
    opts = "".join(f'<option value="{m["slug"]}" data-in="{m["in"]}" data-out="{m["out"]}">{e(m["name"])} — {money(m["in"])}/{money(m["out"])}</option>' for m in models)
    calc = f"""<h1>Workload calculator</h1>
<p class="lede">Pick two models, set a real job size, see what each costs before you commit.</p>
<div class="card" id="filter"><div class="grid">
<div><label>Model A</label><select id="a">{opts}</select></div>
<div><label>Model B</label><select id="b">{opts}</select></div>
<div><label>Input tokens / request</label><input id="tin" type="number" value="10000" min="0"></div>
<div><label>Output tokens / request</label><input id="tout" type="number" value="2000" min="0"></div>
<div><label>Requests</label><input id="n" type="number" value="1000" min="0"></div></div></div>
<div class="grid"><div class="card"><h3>Model A</h3><div class="kpi" id="ca">–</div><span id="ca-note"></span></div>
<div class="card"><h3>Model B</h3><div class="kpi" id="cb">–</div><span id="cb-note"></span></div></div>
{AD_WIDE}
<p class="lede">Formula: (input tokens × in price + output tokens × out price) / 1,000,000 × requests.
Add 20–40% for retries and evals. Caching and batch discounts are not modelled.</p>
<script>
const $=id=>document.getElementById(id);
function calc(){{const live=[...$('a').options].map(o=>o.value||'');
const get=s=>{{const o=$(s).selectedOptions[0];return o?[+o.dataset.in,+o.dataset.out]:[0,0];}};
const tin=+$('tin').value||0,tout=+$('tout').value||0,n=+$('n').value||0;
['a','b'].forEach((k,i)=>{{const [pi,po]=get(k);const t=(tin*pi+tout*po)/1e6*n;
$('c'+k).textContent='$'+t.toLocaleString(undefined,{{maximumFractionDigits:2}});
$('c'+k+'-note').textContent=t?('per request $'+(((tin*pi+tout*po)/1e6)).toFixed(4)):'pick a model';}});}}
['a','b','tin','tout','n'].forEach(i=>$(i).addEventListener('input',calc));
const q=new URLSearchParams(location.search).get('m');if(q)$('a').value=q;calc();
</script>"""
    os.makedirs(os.path.join(DIST, "calculator"), exist_ok=True)
    open(os.path.join(DIST, "calculator", "index.html"), "w").write(page(
        "AI API cost calculator", "Compare the real cost of two models for your workload.", calc, "calculator/", "/"))

    # changelog
    files = sorted(glob.glob(os.path.join(ROOT, "data/history/*.json")))
    entries = []
    prev = None
    for f in files[-60:]:
        cur = json.load(open(f))
        now = {m["id"]: m for m in cur["models"]}
        if prev:
            ups, downs, new = [], [], []
            for k, m in now.items():
                if k not in prev:
                    new.append(m["name"])
                else:
                    o = prev[k]
                    if m["blend"] > o["blend"] * 1.02:
                        ups.append(f'{m["name"]} — {m4(o["blend"])} → {m4(m["blend"])} per 1M')
                    elif m["blend"] < o["blend"] * 0.98:
                        downs.append(f'{m["name"]} — {m4(o["blend"])} → {m4(m["blend"])} per 1M')
            gone = [n["name"] for k, n in prev.items() if k not in now]
            if ups or downs or new or gone:
                li = (["<li class='up'>↑ " + u + "</li>" for u in ups[:40]] +
                      ["<li class='down'>↓ " + d + "</li>" for d in downs[:40]] +
                      [f"<li>+ new: {e(x)}</li>" for x in new[:40]] +
                      [f"<li>− delisted: {e(x)}</li>" for x in gone[:40]])
                entries.append(f'<h2>{f[-15:-5]}</h2><ul>{"".join(li)}</ul>')
        prev = now
    ch = "<h1>Price changes</h1><p class='lede'>Movements above ±2% blended price, plus additions and delistings, diffed from daily snapshots. Newest first.</p>" + ("".join(entries) or "<p class='lede'>First snapshot taken. Diffs appear from the second day of collection.</p>")
    os.makedirs(os.path.join(DIST, "changelog"), exist_ok=True)
    open(os.path.join(DIST, "changelog", "index.html"), "w").write(page("AI model price changes", "Daily log of AI model price movements, additions and delistings.", ch, "changelog/", "/"))

    # methodology
    meth = """<h1>Methodology</h1>
<p class="lede">What this tracks, where it comes from, and what it is not.</p>
<h2>Source</h2><p>Prices are pulled daily from OpenRouter's public model catalogue API, a live marketplace
listing actual per-token list prices. Only text-output models with a published context window are kept.
Router pseudo-models, embedding models and prices above $200/1M input are excluded as noise.</p>
<h2>Normalisation</h2><p>Upstream prices are USD per token; everything here is USD per million tokens.
"Blend" weights input:output 3:1 and is shown on model pages. The leaderboard sorts on the "10k job"
column: one request with 10,000 input and 2,000 output tokens, which weights input more heavily than
the blend because input dominates real request shapes.</p>
<h2>What is not modelled</h2><p>Prompt caching discounts, batch APIs, committed-throughput pricing, free
credits, rate limits, and quality. Cheapest is not best — run <a href="/calculator/">the calculator</a>
on your real token counts, then evaluate the shortlist on your own tasks.</p>
<h2>Freshness</h2><p>Snapshots are taken daily and kept, so the <a href="/changelog/">changelog</a> is a
record rather than a guess. A model missing today may be delisted upstream, not free.</p>
<h2>Monetisation</h2><p>Display ads, plus one GPU-host referral link on model pages (RunPod). Both are marked, and
neither changes ranking or the prices shown. No payment changes
ranking or pricing display.</p>"""
    os.makedirs(os.path.join(DIST, "methodology"), exist_ok=True)
    open(os.path.join(DIST, "methodology", "index.html"), "w").write(page(
        "Methodology — AI Price Tracker", "Sources, normalisation and limits of this price data.", meth, "methodology/", "/"))

    # make internal links relative so the site also works under a subpath (GH Pages project sites)
    for path in glob.glob(os.path.join(DIST, "**", "*.html"), recursive=True):
        depth = len(os.path.relpath(os.path.dirname(path), DIST).split(os.sep))
        depth = 0 if depth == 1 and os.path.dirname(path) == DIST else depth
        pre = "../" * depth
        with open(path) as fh:
            doc = fh.read()
        doc = doc.replace('href="/', 'href="' + pre).replace('src="/', 'src="' + pre)
        with open(path, "w") as fh:
            fh.write(doc)

    build_index_pages()

    # 404
    nf = """<h1>Not found</h1><p class="lede">That page moved or never existed.</p>
    <p><a href="">Back to the leaderboard →</a></p>"""
    open(os.path.join(DIST, "404.html"), "w").write(page("Not found — AI Price Tracker",
        "Page not found.", nf))

    # sitemap + robots
    urls = [""] + [f"{p}/" for p in LEGACY_DIRS if os.path.isdir(os.path.join(DIST, p))]
    urls += ["calculator/", "changelog/", "methodology/"]
    urls += [f"model/{m['slug']}/" for m in models]
    urls += [f"provider/{pslug(p)}/" for p in provs]
    for p in LEGACY_DIRS:
        base = os.path.join(DIST, p)
        if not os.path.isdir(base):
            continue
        for dirpath, _, files in os.walk(base):
            rel = os.path.relpath(dirpath, DIST).replace(os.sep, "/")
            if "index.html" in files and rel != p:
                urls.append(rel + "/")
    sm = ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + "".join(f"<url><loc>{SITE}/{u}</loc><lastmod>{date.today()}</lastmod></url>" for u in urls)
          + "</urlset>")
    open(os.path.join(DIST, "sitemap.xml"), "w").write(sm)
    open(os.path.join(DIST, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")

    # security headers (served by the assets layer on Cloudflare)
    # The ad domains repeat in script/frame/connect: Adsterra's loader fetches
    # its creative from rotating _ad hosts, then frames them. Allow-listing only
    # bauval.org in script-src makes every unit render at zero height.
    ad_hosts = ("https://bauval.org https://*.highperformanceformat.com "
                "https://*.adsterra.com https://*.workdeadlinededicate.com "
                "https://*.mamshirt.com https://*.kettledroopingcontinuation.com")
    open(os.path.join(DIST, "_headers"), "w").write(
        "/*\n"
        "  X-Content-Type-Options: nosniff\n"
        "  X-Frame-Options: SAMEORIGIN\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n"
        "  Permissions-Policy: geolocation=(), microphone=(), camera=()\n"
        "  Strict-Transport-Security: max-age=31536000; includeSubDomains\n"
        "  Content-Security-Policy: default-src 'self'; img-src 'self' data: https:; "
        f"style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline' {ad_hosts}; "
        f"frame-src {ad_hosts}; "
        f"font-src 'self'; connect-src 'self' {ad_hosts}; base-uri 'self'; form-action 'self'; "
        "frame-ancestors 'self'\n"
    )
    print(f"built {len(urls)+3} pages, {len(models)} models, {len(provs)} providers")


if __name__ == "__main__":
    main()
