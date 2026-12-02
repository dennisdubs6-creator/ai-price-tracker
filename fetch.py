#!/usr/bin/env python3
"""Fetch AI model pricing from public, structured sources and normalise it.

Sources (both public, both maintained upstream):
  - OpenRouter /api/v1/models  -> live per-token pricing, context, modalities
  - LiteLLM model_prices json  -> fallback pricing for models OpenRouter omits

Output: data/latest.json (normalised), data/history/<date>.json (snapshot for diffs)
"""
import json, os, re, sys, time, urllib.request
from datetime import date, datetime, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
HIST = os.path.join(DATA, "history")
UA = {"User-Agent": "ai-price-tracker/0.1 (+static build bot)"}


def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=timeout).read()


def per_million(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return round(f * 1_000_000, 4)


def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:80]


def clean(text, limit=400):
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def norm_or():
    out = []
    raw = json.loads(get("https://openrouter.ai/api/v1/models"))
    for m in raw.get("data", []):
        p = m.get("pricing") or {}
        try:
            if float(p.get("prompt", 0)) < 0:
                continue  # router pseudo-models price themselves at -1
        except (TypeError, ValueError):
            continue
        name = m.get("name") or m["id"]
        if "router" in name.lower() or "embed" in m["id"].lower():
            continue
        inp, out_p = per_million(p.get("prompt")), per_million(p.get("completion"))
        arch = m.get("architecture") or {}
        modality = arch.get("modality", "text->text")
        if inp is None or out_p is None:
            continue
        in_mods = modality.split("->")[0].split("+") if "->" in modality else ["text"]
        out_mods = modality.split("->")[1].split("+") if "->" in modality else ["text"]
        if "text" not in out_mods:
            continue  # skip pure image/audio/embedding output
        out.append({
            "id": m["id"],
            "slug": slug(m["id"]),
            "name": m.get("name") or m["id"],
            "provider": (m.get("name") or ":").split(":")[0].strip(),
            "in": inp,
            "out": out_p,
            "ctx": m.get("context_length") or 0,
            "max_out": (m.get("top_provider") or {}).get("max_completion_tokens") or 0,
            "modality": modality,
            "vision": "image" in in_mods,
            "description": clean(m.get("description"), 700),
            "created": m.get("created") or 0,
            "source": "openrouter",
        })
    return out


def norm_litellm(seen):
    out = []
    try:
        raw = json.loads(get(
            "https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json"))
    except Exception as e:
        print("litellm fetch failed:", e, file=sys.stderr)
        return out
    for key, v in raw.items():
        if not isinstance(v, dict):
            continue
        if v.get("mode") not in (None, "chat", "completion"):
            continue
        inp = per_million(v.get("input_cost_per_token"))
        outp = per_million(v.get("output_cost_per_token"))
        if inp is None or outp is None or (inp == 0 and outp == 0):
            continue
        base = key.split("/")[-1]
        if base in seen:
            continue
        prov = (v.get("litellm_provider") or "unknown").split(",")[0]
        out.append({
            "id": base, "slug": slug(base), "name": base,
            "provider": prov, "in": inp, "out": outp,
            "ctx": v.get("max_input_tokens") or 0,
            "max_out": v.get("max_output_tokens") or 0,
            "modality": "text->text", "vision": bool(v.get("supports_vision")),
            "description": "", "created": 0, "source": "litellm",
        })
    return out


def main():
    os.makedirs(HIST, exist_ok=True)
    models = norm_or()  # OpenRouter live market only: real, current, buyer-relevant

    # drop implausible rows and exact duplicate (provider, name, price)
    dedup, rows = set(), []
    for m in models:
        key = (m["provider"].lower(), m["name"].lower(), m["in"], m["out"])
        if key in dedup:
            continue
        dedup.add(key)
        if m["in"] > 200 or m["out"] > 1200:  # >$200/1M is enterprise-only noise
            continue
        if not m["ctx"]:
            continue
        # derived: blended cost for 10k in + 2k out, and monthly at 5M mixed tokens
        m["job"] = round((10_000 * m["in"] + 2_000 * m["out"]) / 1_000_000, 4)
        m["blend"] = round((3 * m["in"] + m["out"]) / 4, 4)
        m["free"] = m["in"] == 0 and m["out"] == 0
        rows.append(m)

    rows.sort(key=lambda m: (m["free"], m["blend"]))
    today = date.today().isoformat()
    payload = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "count": len(rows), "models": rows}
    with open(os.path.join(DATA, "latest.json"), "w") as f:
        json.dump(payload, f, indent=1)
    with open(os.path.join(HIST, today + ".json"), "w") as f:
        json.dump(payload, f, indent=1)
    print(f"{today}: {len(rows)} models")


if __name__ == "__main__":
    main()
