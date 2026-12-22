#!/usr/bin/env python3
"""
Downloads the public data used in the paper. No API keys are needed.
    python3 code/00_fetch_data.py            # everything
    python3 code/00_fetch_data.py hacks tvl  # only some groups
Groups: see GROUPS at the end of the file and the README. Run "derived" last.
Outputs: CSV files in data/raw (UTC dates, YYYY-MM-DD). Providers revise their data,
so a fresh download may differ slightly from the figures in the paper.
Requires: pandas, requests (and pytrends for the optional Google Trends groups).
"""
import json, os, re, sys, time, datetime as dt
from pathlib import Path
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "raw"
MANUAL = DATA / "manual"
DATA.mkdir(parents=True, exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (research data fetch)"
LOG = []


def log(msg):
    print(msg, flush=True)
    LOG.append(f"{dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")}Z {msg}")


def get(url, tries=4, sleep=3, **kw):
    for i in range(tries):
        try:
            r = S.get(url, timeout=120, **kw)
            if r.status_code == 429:
                time.sleep(sleep * (i + 2) * 2)
                continue
            r.raise_for_status()
            return r
        except Exception as e:  # noqa
            if i == tries - 1:
                raise
            time.sleep(sleep * (i + 1))
    raise RuntimeError(f"giving up on {url} after {tries} tries (rate limited)")


def ts2date(s):
    return pd.to_datetime(pd.to_numeric(s), unit="s", utc=True).dt.strftime("%Y-%m-%d")


def save(df, name):
    p = DATA / name
    df.to_csv(p, index=False)
    log(f"saved {name}: {len(df)} rows")
    return df


# --------------------------------------------------------------------------- hacks
def money_to_usd(txt):
    """Parse USD amounts like '$1.2M', '~$783K', '15.7k USD', '$2,400,000'.
    Only parses when the text is explicitly in USD ('$' or 'USD', not USDT/USDC);
    token-denominated losses (e.g. '120 ETH') are left as NaN on purpose."""
    if not isinstance(txt, str):
        return None
    t = txt.replace(",", "").replace("~", "")
    usd_word = re.search(r"\bUSD\b", t, re.I)
    if "$" not in t and not usd_word:
        return None
    m = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)\s*(billion|million|thousand|bn|b|m|k)?\b", t, re.I) or \
        re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(billion|million|thousand|bn|b|m|k)?\s*USD\b", t, re.I)
    if not m:
        return None
    v = float(m.group(1))
    mult = {"billion": 1e9, "bn": 1e9, "b": 1e9, "million": 1e6, "m": 1e6, "thousand": 1e3, "k": 1e3}
    v *= mult.get((m.group(2) or "").lower(), 1)
    return v if v < 2e10 else None  # guard against parse errors


def hacks_defillama():
    d = get("https://api.llama.fi/hacks").json()
    df = pd.DataFrame(d)
    out = pd.DataFrame({
        "date": ts2date(df["date"]),
        "name": df["name"],
        "classification": df["classification"],
        "technique": df["technique"],
        "amount_usd": pd.to_numeric(df["amount"], errors="coerce"),
        "chains": df["chain"].apply(lambda x: "|".join(x) if isinstance(x, list) else x),
        "bridge_hack": df["bridgeHack"],
        "target_type": df["targetType"],
        "returned_funds_usd": pd.to_numeric(df["returnedFunds"], errors="coerce"),
        "defillama_id": df["defillamaId"],
        "language": df["language"],
        "source_url": df["source"],
        "description": df["description"],
    }).sort_values("date")
    return save(out, "hacks_defillama.csv")


def hacks_rekt():
    h = get("https://rekt.news/leaderboard/").text
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S)
    lb = json.loads(m.group(1))["props"]["pageProps"]["leaderboard"]
    rows = []
    for x in lb:
        r = x.get("rekt") or {}
        try:
            d = dt.datetime.strptime(r.get("date", ""), "%m/%d/%Y").strftime("%Y-%m-%d")
        except Exception:
            d = None
        rows.append({"date": d, "title": x.get("title"), "amount_usd": r.get("amount"),
                     "audit": r.get("audit"), "tags": "|".join(x.get("tags") or []),
                     "url": "https://rekt.news/" + x.get("slug", ""), "excerpt": x.get("excerpt")})
    return save(pd.DataFrame(rows).sort_values("date"), "hacks_rekt_leaderboard.csv")


def _parse_slowmist(html, cat=None):
    rows = []
    for li in re.findall(r"<li>\s*<span class=\"time\">(.*?)</li>", html, re.S):
        date = re.match(r"\s*([0-9-]+)", li).group(1)
        tgt = re.search(r"Hacked target: </em>(.*?)</h3>", li, re.S)
        desc = re.search(r"Description of the event: </em>(.*?)</p>", li, re.S)
        amt = re.search(r"Amount of loss: </em>(.*?)</span>", li, re.S)
        meth = re.search(r"Attack method: </em>(.*?)</span>", li, re.S)
        ref = re.search(r'link-reference"><a href="(.*?)"', li)
        clean = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip() if s else None
        rows.append({"date": date, "target": clean(tgt.group(1)) if tgt else None,
                     "category": cat, "amount_raw": clean(amt.group(1)) if amt else None,
                     "attack_method": clean(meth.group(1)) if meth else None,
                     "reference_url": ref.group(1) if ref else None,
                     "description": clean(desc.group(1)) if desc else None})
    return rows


def hacks_slowmist():
    base = "https://hacked.slowmist.io/"
    first = get(base).text
    cats = re.findall(r'<dd ?[^>]*><a href="/\?c=([^"]+)">', first)
    cats = list(dict.fromkeys(cats))
    rows = []
    for c in cats:
        p = 1
        while True:
            h = get(f"{base}?c={requests.utils.quote(c)}&page={p}").text
            r = _parse_slowmist(h, c)
            if not r:
                break
            rows += r
            m = re.search(r"Page \d+ of (\d+)", h)
            if not m or p >= int(m.group(1)):
                break
            p += 1
            time.sleep(0.4)
        log(f"slowmist category {c}: running total {len(rows)}")
    df = pd.DataFrame(rows).drop_duplicates(subset=["date", "target", "description"])
    df["amount_usd"] = df["amount_raw"].apply(money_to_usd)
    return save(df.sort_values("date"), "hacks_slowmist.csv")


def hacks_defihacklabs():
    rows = []
    urls = ["https://raw.githubusercontent.com/SunWeb3Sec/DeFiHackLabs/main/README.md"] + [
        f"https://raw.githubusercontent.com/SunWeb3Sec/DeFiHackLabs/main/past/{y}/README.md" for y in range(2017, 2026)]
    for u in urls:
        try:
            t = get(u, tries=2).text
        except Exception:
            continue
        lines = t.splitlines()
        for i, ln in enumerate(lines):
            m = re.match(r"^### (\d{8}) (.+?)(?: - (.*))?$", ln.strip())
            if not m:
                continue
            lost = None
            for j in range(i + 1, min(i + 6, len(lines))):
                mm = re.match(r"^###\s*Lost:?\s*(.*)$", lines[j].strip(), re.I)
                if mm:
                    lost = mm.group(1)[:300]
                    break
            d = m.group(1)
            rows.append({"date": f"{d[:4]}-{d[4:6]}-{d[6:]}", "name": m.group(2).strip(),
                         "vuln_type": (m.group(3) or "")[:200], "lost_raw": lost, "source_file": u})
    df = pd.DataFrame(rows).drop_duplicates(subset=["date", "name"])
    df["amount_usd"] = df["lost_raw"].apply(money_to_usd)
    return save(df.sort_values("date"), "hacks_defihacklabs.csv")


def _norm(s):
    s = str(s).lower()
    s = re.sub(r"\b(protocol|finance|exchange|network|labs|dao|v\d|rekt|lending|cex|hack|exploit)\b", "", s)
    return re.sub(r"[^a-z0-9]", "", s)


def hacks_combined():
    """DefiLlama is primary. Add SlowMist / rekt / DeFiHackLabs rows not matched
    (same normalised name within +/-7 days, or one name contains the other)."""
    dl = pd.read_csv(DATA / "hacks_defillama.csv")
    base = pd.DataFrame({"date": dl["date"], "name": dl["name"], "amount_usd": dl["amount_usd"],
                         "category": dl["classification"], "technique": dl["technique"],
                         "target_type": dl["target_type"], "chains": dl["chains"],
                         "source_dataset": "defillama", "reference_url": dl["source_url"],
                         "description": dl["description"]})
    others = []
    for f, nm, cat, tech, url, desc, src in [
        ("hacks_slowmist.csv", "target", "category", "attack_method", "reference_url", "description", "slowmist"),
        ("hacks_rekt_leaderboard.csv", "title", None, None, "url", "excerpt", "rekt"),
        ("hacks_defihacklabs.csv", "name", None, "vuln_type", "source_file", None, "defihacklabs")]:
        p = DATA / f
        if not p.exists():
            continue
        o = pd.read_csv(p)
        others.append(pd.DataFrame({"date": o["date"], "name": o[nm], "amount_usd": o["amount_usd"],
                                    "category": o[cat] if cat else None, "technique": o[tech] if tech else None,
                                    "target_type": None, "chains": None, "source_dataset": src,
                                    "reference_url": o[url], "description": o[desc] if desc else None}))
    comb = base.copy()
    comb["_k"] = comb["name"].map(_norm)
    comb["_d"] = pd.to_datetime(comb["date"])
    for o in others:
        o = o.dropna(subset=["date"]).copy()
        o["_k"] = o["name"].map(_norm)
        o["_d"] = pd.to_datetime(o["date"], errors="coerce")
        keep = []
        for _, r in o.iterrows():
            near = comb[(comb["_d"] - r["_d"]).abs() <= pd.Timedelta(days=7)]
            k = r["_k"]
            dup = k and any((k == x) or (len(k) > 3 and len(x) > 3 and (k in x or x in k)) for x in near["_k"])
            keep.append(not dup)
        add = o[keep]
        log(f"combined: +{len(add)} new rows from {o['source_dataset'].iloc[0] if len(o) else '?'} (of {len(o)})")
        comb = pd.concat([comb, add], ignore_index=True)
    comb = comb.drop(columns=["_k", "_d"]).sort_values("date")
    # --- AI flags -------------------------------------------------------------------
    # ai_method_keyword_flag: description/technique mentions AI being USED in the attack
    #   (deepfake, prompt injection, AI-generated code, LLM...). Noisy; check by hand.
    # ai_target_flag: the victim is an AI-themed project/agent (name or text), which is
    #   NOT the same as an AI-enabled attack.
    # ai_curated_flag: matched to data/manual/ai_related_incidents_curated.csv
    meth = re.compile(r"(deep-?fake|voice[- ]clon|prompt[- ]injection|AI[- ](generated|assisted|written|powered)|"
                      r"(using|used|with|via) (an )?AI\b|\bLLMs?\b|large language model|ChatGPT|\bGPT-?\d|Claude|"
                      r"vibe[- ]cod|face[- ]swap|memory injection)", re.I)
    tgt = re.compile(r"(\bAI\b|\bA\.I\.|AI agent|agentic|\.ai\b)", re.I)
    txt = comb["description"].fillna("") + " " + comb["technique"].fillna("")
    comb["ai_method_keyword_flag"] = txt.str.contains(meth)
    comb["ai_target_flag"] = comb["name"].fillna("").str.contains(tgt) | comb["description"].fillna("").str.contains(r"AI agent|AI trading|AI wallet", case=False)
    cur = MANUAL / "ai_related_incidents_curated.csv"
    comb["ai_curated_flag"] = False
    if cur.exists():
        c = pd.read_csv(cur)
        extra = []
        for _, r in c.iterrows():
            if not isinstance(r["linked_incident_name"], str):
                continue
            k = _norm(r["linked_incident_name"])
            close = (pd.to_datetime(comb["date"]) - pd.to_datetime(r["date"])).abs() <= pd.Timedelta(days=7)
            namehit = comb["name"].map(_norm).apply(lambda x: bool(x) and (k in x or x in k))
            m = close & namehit
            if m.any():
                comb.loc[m, "ai_curated_flag"] = True
            elif r["event_type"] in ("ai_agent_exploited", "exploit_ai_assisted", "ai_assisted_code_bug", "deepfake_scam", "deepfake_social_engineering"):
                extra.append({"date": r["date"], "name": r["linked_incident_name"], "amount_usd": r["usd_amount_reported"],
                              "category": r["event_type"], "technique": r["ai_role"], "target_type": None, "chains": None,
                              "source_dataset": "curated_ai", "reference_url": r["source_url"], "description": r["event"],
                              "ai_method_keyword_flag": True, "ai_target_flag": False, "ai_curated_flag": True})
        if extra:
            comb = pd.concat([comb, pd.DataFrame(extra)], ignore_index=True).sort_values("date")
            log(f"combined: +{len(extra)} curated AI incidents not present in any hack list")
    return save(comb, "hacks_combined_dedup.csv")


# --------------------------------------------------------------------------- attention
TRENDS_TERMS = ["crypto hack", "wallet drainer", "AI scam", "deepfake scam", "smart contract exploit", "seed phrase",
                "crypto scam", "hardware wallet", "cold wallet",
                # general cyber-security attention
                "cyberattack", "ransomware", "data breach", "phishing", "AI phishing"]


def trends(which=("monthly", "weekly"), pause=20):
    """Google Trends via pytrends (unofficial). Each term is fetched alone, so each series
    is indexed 0-100 relative to its own peak. Google rate-limits (429) aggressively:
    failed terms are retried once after 90 s; re-run `python3 fetch_data.py trends` later if needed."""
    from pytrends.request import TrendReq
    py = TrendReq(hl="en-US", tz=0)
    today = dt.date.today().isoformat()
    for label, tf, fname in [("monthly", f"2017-01-01 {today}", "trends_google_monthly.csv"),
                             ("weekly", "today 5-y", "trends_google_weekly_5y.csv")]:
        if label not in which:
            continue
        frames = []
        only = [x for x in os.environ.get("TRENDS_ONLY", "").split(",") if x]
        for t in TRENDS_TERMS:
            if only and t not in only:
                continue
            try:
                try:
                    py.build_payload([t], timeframe=tf, geo="")
                    d = py.interest_over_time()
                except Exception:
                    time.sleep(90)
                    py.build_payload([t], timeframe=tf, geo="")
                    d = py.interest_over_time()
                if d.empty:
                    log(f"trends {label} {t}: empty")
                    continue
                d = d.reset_index().rename(columns={t: "interest"})
                d["term"] = t
                frames.append(d[["date", "term", "interest", "isPartial"]])
            except Exception as e:
                log(f"trends {label} {t}: FAILED {e}")
            time.sleep(pause)
        if frames:
            df = pd.concat(frames)
            df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
            if (DATA / fname).exists():  # keep terms from earlier runs that were not re-fetched / failed now
                prev = pd.read_csv(DATA / fname)
                df = pd.concat([prev[~prev["term"].isin(df["term"].unique())], df], ignore_index=True)
            save(df, fname)


GDELT_TERMS = {
    "crypto_hack": '(crypto OR cryptocurrency OR bitcoin OR defi) (hack OR hacked OR exploit OR stolen)',
    "wallet_drainer": '"wallet drainer"',
    "crypto_ai_scam": '(crypto OR cryptocurrency OR bitcoin) (deepfake OR "AI scam" OR "artificial intelligence scam")',
    "deepfake_scam": '("deepfake scam" OR "deepfake fraud")',
    "stablecoin": 'stablecoin',
    # general cyber-security news volume
    "cyberattack": '(cyberattack OR "cyber attack" OR cyberattacks)',
    "ransomware": 'ransomware',
    "data_breach": '"data breach"',
    "ai_phishing": '("AI phishing" OR "AI-generated phishing" OR "AI-powered phishing")',
}


def gdelt():
    frames = []
    only = [x for x in os.environ.get("GDELT_ONLY", "").split(",") if x]
    for k, q in GDELT_TERMS.items():
        if only and k not in only:
            continue
        url = ("https://api.gdeltproject.org/api/v2/doc/doc?query=" + requests.utils.quote(q) +
               "&mode=timelinevolraw&format=json&startdatetime=20170101000000&enddatetime=" +
               dt.date.today().strftime("%Y%m%d") + "000000")
        try:
            j = get(url, tries=5, sleep=10).json()
            tl = j["timeline"][0]["data"]
            d = pd.DataFrame(tl)
            d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")
            d = d.rename(columns={"value": "matching_articles", "norm": "total_articles"})
            d["series"] = k
            d["query"] = q
            frames.append(d[["date", "series", "matching_articles", "total_articles", "query"]])
            log(f"gdelt {k}: {len(d)} rows")
        except Exception as e:
            log(f"gdelt {k}: FAILED {e}")
        time.sleep(12)
    if frames:
        df = pd.concat(frames)
        df["share_per_10k"] = df["matching_articles"] / df["total_articles"] * 1e4
        # keep series from an earlier run that failed (rate limits) this time
        prev_path = os.path.join(DATA, "gdelt_news_volume_daily.csv")
        if os.path.exists(prev_path):
            prev = pd.read_csv(prev_path)
            prev = prev[~prev["series"].isin(df["series"].unique())]
            df = pd.concat([prev, df], ignore_index=True)
        save(df, "gdelt_news_volume_daily.csv")


# --------------------------------------------------------------------------- DeFi TVL
CHAINS = ["Ethereum", "Solana", "BSC", "Tron", "Bitcoin", "Base", "Arbitrum", "Hyperliquid L1", "Avalanche",
          "Polygon", "Optimism", "Sui", "Aptos"]
CATEGORIES = ["Lending", "Yield", "Yield Aggregator", "Dexs", "Liquid Staking", "CDP", "Restaking", "Bridge",
              "Liquid Restaking", "Derivatives", "RWA"]
TOP_N_PER_CATEGORY = 15


def protocol_tvl_series(slug):
    j = get(f"https://api.llama.fi/protocol/{slug}").json()
    t = pd.DataFrame(j.get("tvl") or [])
    if t.empty:
        return t
    t["date"] = ts2date(t["date"])
    return t.groupby("date", as_index=False)["totalLiquidityUSD"].last()


def tvl():
    t = pd.DataFrame(get("https://api.llama.fi/v2/historicalChainTvl").json())
    t["date"] = ts2date(t["date"])
    save(t.rename(columns={"tvl": "tvl_usd"}), "defi_tvl_total_daily.csv")
    rows = []
    for c in CHAINS:
        try:
            d = pd.DataFrame(get(f"https://api.llama.fi/v2/historicalChainTvl/{requests.utils.quote(c)}").json())
            d["date"] = ts2date(d["date"])
            d["chain"] = c
            rows.append(d.rename(columns={"tvl": "tvl_usd"}))
        except Exception as e:
            log(f"chain {c}: FAILED {e}")
    save(pd.concat(rows)[["date", "chain", "tvl_usd"]], "defi_tvl_by_chain_daily.csv")

    protos = pd.DataFrame(get("https://api.llama.fi/protocols").json())
    protos.to_csv(DATA / "raw" / "defillama_protocols_snapshot.csv",
                  columns=[c for c in ["name", "slug", "category", "chain", "tvl", "parentProtocol", "listedAt"] if c in protos],
                  index=False)
    members, series = [], []
    for cat in CATEGORIES:
        sub = protos[protos["category"] == cat].sort_values("tvl", ascending=False).head(TOP_N_PER_CATEGORY)
        for _, p in sub.iterrows():
            try:
                s = protocol_tvl_series(p["slug"])
                if s.empty:
                    continue
                s["category"] = cat
                s["protocol"] = p["name"]
                series.append(s)
                members.append({"category": cat, "protocol": p["name"], "slug": p["slug"], "tvl_usd_at_fetch": p["tvl"]})
            except Exception as e:
                log(f"protocol {p['slug']}: FAILED {e}")
            time.sleep(0.3)
        log(f"category {cat} done")
    allp = pd.concat(series).rename(columns={"totalLiquidityUSD": "tvl_usd"})
    save(allp[["date", "category", "protocol", "tvl_usd"]], "defi_tvl_top_protocols_daily.csv")
    agg = allp.groupby(["date", "category"], as_index=False).agg(tvl_usd=("tvl_usd", "sum"), n_protocols=("protocol", "nunique"))
    save(agg, "defi_tvl_by_category_daily.csv")
    save(pd.DataFrame(members), "defi_category_members.csv")


def cex():
    c = pd.DataFrame(get("https://api.llama.fi/cexs").json()["cexs"])
    c = c.dropna(subset=["currentTvl"]).sort_values("currentTvl", ascending=False)
    top = c.head(20)
    series = []
    for _, r in top.iterrows():
        try:
            s = protocol_tvl_series(r["slug"])
            s["cex"] = r["name"]
            series.append(s)
        except Exception as e:
            log(f"cex {r['slug']}: FAILED {e}")
        time.sleep(0.5)
    df = pd.concat(series).rename(columns={"totalLiquidityUSD": "reserves_usd"})
    save(df[["date", "cex", "reserves_usd"]], "cex_reserves_daily.csv")
    save(top[["name", "slug", "currentTvl", "cleanAssetsTvl", "walletsLink"]].rename(columns={"currentTvl": "reserves_usd_at_fetch"}),
         "cex_list_snapshot.csv")


# Exchanges hacked since DefiLlama started tracking reserves, kept even if outside the top 25 today
CEX_HACKED = ["Bybit", "Binance", "Bitget", "Phemex", "BingX", "HTX", "CoinDCX", "SwissBorg", "Upbit", "CoinEx", "Poloniex"]


def cex_tokens(top_n=25):
    """Per-token exchange reserves in token units and USD (long format), for price-constant reserve indices.
    One exchange is held in memory at a time. Token-days below USD 100k are dropped."""
    c = pd.DataFrame(get("https://api.llama.fi/cexs").json()["cexs"]).dropna(subset=["slug"])
    c = c.sort_values("currentTvl", ascending=False)
    want = pd.concat([c.head(top_n), c[c["name"].isin(CEX_HACKED)]]).drop_duplicates("slug")
    out = DATA / "cex_tokens_daily.csv.gz"
    parts = []
    for _, r in want.iterrows():
        try:
            j = get(f"https://api.llama.fi/protocol/{r['slug']}").json()
            usd = {x["date"]: x["tokens"] for x in j.get("tokensInUsd") or []}
            rows = [(x["date"], k, q, usd.get(x["date"], {}).get(k)) for x in j.get("tokens") or []
                    for k, q in x["tokens"].items() if (usd.get(x["date"], {}).get(k) or 0) >= 1e5]
            d = pd.DataFrame(rows, columns=["date", "token", "quantity", "usd"])
            d["date"] = ts2date(d["date"])
            d.insert(1, "cex", r["name"])
            parts.append(d.drop_duplicates(["date", "token"], keep="last"))
            log(f"cex_tokens {r['name']}: {len(d)} rows from {d['date'].min()}")
        except Exception as e:
            log(f"cex_tokens {r['name']}: FAILED {e}")
    df = pd.concat(parts)
    df.to_csv(out, index=False)
    log(f"saved {out.name}: {len(df)} rows")


# --------------------------------------------------------------------------- stablecoins
STABLE_CHAINS = ["Ethereum", "Tron", "Solana", "BSC", "Base", "Arbitrum", "Polygon", "Avalanche", "Hyperliquid L1", "TON"]


def _sum_pegged(x):
    return sum(v for v in (x or {}).values() if isinstance(v, (int, float))) if isinstance(x, dict) else None


def stables():
    a = pd.DataFrame(get("https://stablecoins.llama.fi/stablecoincharts/all").json())
    out = pd.DataFrame({"date": ts2date(a["date"]),
                        "total_circulating_usd": a["totalCirculatingUSD"].apply(_sum_pegged),
                        "pegged_usd_only_usd": a["totalCirculatingUSD"].apply(lambda x: (x or {}).get("peggedUSD"))})
    save(out, "stablecoins_total_daily.csv")
    rows = []
    for ch in STABLE_CHAINS:
        try:
            d = pd.DataFrame(get(f"https://stablecoins.llama.fi/stablecoincharts/{requests.utils.quote(ch)}").json())
            rows.append(pd.DataFrame({"date": ts2date(d["date"]), "chain": ch,
                                      "circulating_usd": d["totalCirculatingUSD"].apply(_sum_pegged)}))
        except Exception as e:
            log(f"stable chain {ch}: FAILED {e}")
    save(pd.concat(rows), "stablecoins_by_chain_daily.csv")
    lst = pd.DataFrame(get("https://stablecoins.llama.fi/stablecoins?includePrices=true").json()["peggedAssets"])
    lst["circ"] = lst["circulating"].apply(_sum_pegged)
    top = lst.sort_values("circ", ascending=False).head(12)
    rows = []
    for _, r in top.iterrows():
        try:
            j = get(f"https://stablecoins.llama.fi/stablecoin/{r['id']}").json()
            tok = pd.DataFrame(j.get("tokens") or [])
            if tok.empty:
                continue
            rows.append(pd.DataFrame({"date": ts2date(tok["date"]), "symbol": r["symbol"], "name": r["name"],
                                      "peg_type": r["pegType"], "mechanism": r.get("pegMechanism"),
                                      "circulating": tok["circulating"].apply(_sum_pegged)}))
        except Exception as e:
            log(f"stablecoin {r['symbol']}: FAILED {e}")
        time.sleep(0.3)
    save(pd.concat(rows), "stablecoins_by_coin_daily.csv")


# --------------------------------------------------------------------------- market
CM_METRICS = ["PriceUSD", "CapMrktCurUSD", "AdrActCnt", "AdrBalCnt", "TxCnt", "SplyCur",
              "SplyExNtv", "SplyExUSD", "FlowInExUSD", "FlowOutExUSD", "FlowInExNtv", "FlowOutExNtv"]


def market():
    frames = []
    for asset in ["btc", "eth"]:
        url = ("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=" + asset +
               "&metrics=" + ",".join(CM_METRICS) + "&frequency=1d&page_size=10000&start_time=2015-01-01")
        while url:
            j = get(url).json()
            frames.append(pd.DataFrame(j["data"]))
            url = j.get("next_page_url")
            time.sleep(0.5)
    df = pd.concat(frames)
    df["date"] = pd.to_datetime(df["time"]).dt.strftime("%Y-%m-%d")
    keep = ["date", "asset"] + [m for m in CM_METRICS if m in df]
    for m in keep[2:]:
        df[m] = pd.to_numeric(df[m], errors="coerce")
    save(df[keep].sort_values(["asset", "date"]), "market_coinmetrics_daily.csv")

    # CoinGecko free tier: only the last 365 days; adds volume
    rows = []
    for cid in ["bitcoin", "ethereum"]:
        j = get(f"https://api.coingecko.com/api/v3/coins/{cid}/market_chart?vs_currency=usd&days=365&interval=daily").json()
        d = pd.DataFrame({"ts": [x[0] for x in j["prices"]], "price_usd": [x[1] for x in j["prices"]],
                          "market_cap_usd": [x[1] for x in j["market_caps"]],
                          "volume_usd": [x[1] for x in j["total_volumes"]]})
        d["date"] = pd.to_datetime(d["ts"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
        d["coin"] = cid
        rows.append(d.drop(columns="ts").drop_duplicates("date", keep="last"))
        time.sleep(3)
    save(pd.concat(rows)[["date", "coin", "price_usd", "market_cap_usd", "volume_usd"]], "market_coingecko_365d_daily.csv")

    dx = get("https://api.llama.fi/overview/dexs?excludeTotalDataChart=false&excludeTotalDataChartBreakdown=true").json()
    d = pd.DataFrame(dx["totalDataChart"], columns=["ts", "dex_volume_usd"])
    d["date"] = ts2date(d["ts"])
    save(d[["date", "dex_volume_usd"]], "dex_volume_daily.csv")

    f = get("https://api.alternative.me/fng/?limit=0&format=json").json()["data"]
    d = pd.DataFrame(f)
    d["date"] = ts2date(d["timestamp"])
    save(d[["date", "value", "value_classification"]].rename(columns={"value": "fear_greed"}).sort_values("date"),
         "crypto_fear_greed_daily.csv")


def macro():
    frames = []
    for sid in ["VIXCLS", "DTB3", "DGS10", "SP500", "DTWEXBGS"]:
        try:
            d = pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}")
            d.columns = ["date", "value"]
            d["value"] = pd.to_numeric(d["value"], errors="coerce")
            d["series"] = sid
            frames.append(d[d["date"] >= "2015-01-01"])
        except Exception as e:
            log(f"FRED {sid}: FAILED {e}")
    save(pd.concat(frames)[["date", "series", "value"]], "macro_fred_daily.csv")


# --------------------------------------------------------------------------- derived panel
def derived():
    h = pd.read_csv(DATA / "hacks_defillama.csv", parse_dates=["date"])
    h["week"] = h["date"].dt.to_period("W-SUN").dt.start_time
    w = h.groupby("week").agg(n_hacks=("name", "size"), usd_lost=("amount_usd", "sum"),
                              usd_lost_max=("amount_usd", "max")).reset_index()
    big = h[h["amount_usd"] >= 1e8].groupby("week").size().rename("n_hacks_100m_plus")
    w = w.merge(big, on="week", how="left").fillna({"n_hacks_100m_plus": 0})
    cexw = h[h["target_type"] == "CEX"].groupby("week")["amount_usd"].sum().rename("usd_lost_cex")
    w = w.merge(cexw, on="week", how="left")
    w["week"] = w["week"].dt.strftime("%Y-%m-%d")
    save(w.fillna({"usd_lost_cex": 0}), "hacks_weekly_defillama.csv")

    # weekly panel of main outcome / control series (week starting Monday, last value of week)
    def wk(df, col, name):
        d = df.copy()
        d["date"] = pd.to_datetime(d["date"])
        return d.set_index("date")[col].resample("W-SUN").last().rename(name)

    parts = []
    try:
        parts.append(wk(pd.read_csv(DATA / "defi_tvl_total_daily.csv"), "tvl_usd", "defi_tvl_usd"))
        st = pd.read_csv(DATA / "stablecoins_total_daily.csv")
        parts.append(wk(st, "total_circulating_usd", "stablecoin_supply_usd"))
        cat = pd.read_csv(DATA / "defi_tvl_by_category_daily.csv")
        for c in ["Lending", "Yield", "Yield Aggregator", "Dexs", "Liquid Staking", "CDP"]:
            parts.append(wk(cat[cat["category"] == c], "tvl_usd", "tvl_" + c.lower().replace(" ", "_") + "_topN"))
        cx = pd.read_csv(DATA / "cex_reserves_daily.csv").groupby("date", as_index=False)["reserves_usd"].sum()
        parts.append(wk(cx, "reserves_usd", "cex_reserves_top20_usd"))
        m = pd.read_csv(DATA / "market_coinmetrics_daily.csv")
        for a in ["btc", "eth"]:
            ma = m[m["asset"] == a]
            for col in ["PriceUSD", "CapMrktCurUSD", "SplyExNtv", "AdrActCnt"]:
                parts.append(wk(ma, col, f"{a}_{col}"))
        fr = pd.read_csv(DATA / "macro_fred_daily.csv")
        for s in ["VIXCLS", "DTB3"]:
            parts.append(wk(fr[fr["series"] == s].dropna(), "value", s))
        fg = pd.read_csv(DATA / "crypto_fear_greed_daily.csv")
        parts.append(wk(fg, "fear_greed", "fear_greed"))
    except Exception as e:
        log(f"panel: partial ({e})")
    p = pd.concat(parts, axis=1)
    p.index = (p.index - pd.Timedelta(days=6)).strftime("%Y-%m-%d")
    p = p.reset_index().rename(columns={"index": "week", "date": "week"})
    p = p.merge(w, on="week", how="left")
    p = p[p["week"] >= "2018-01-01"]
    save(p, "panel_weekly.csv")
    try:
        merge_cyber_into_panel()
    except Exception as e:
        log(f"panel cyber merge: {e}")


# --------------------------------------------------------------------------- GENERAL cyber-security attacks
def _week(s):
    return pd.to_datetime(s, utc=True, errors="coerce", format="mixed").dt.tz_localize(None).dt.to_period("W-SUN").dt.start_time


def _month(s):
    return pd.to_datetime(s, utc=True, errors="coerce", format="mixed").dt.tz_localize(None).dt.to_period("M").dt.start_time


def cyber_kev():
    """CISA Known Exploited Vulnerabilities catalog (one row per CVE, with dateAdded)."""
    j = get("https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json").json()
    d = pd.DataFrame(j["vulnerabilities"])
    keep = ["cveID", "vendorProject", "product", "vulnerabilityName", "dateAdded", "shortDescription",
            "requiredAction", "dueDate", "knownRansomwareCampaignUse", "cwes"]
    d = d[[c for c in keep if c in d.columns]].copy()
    if "cwes" in d:
        d["cwes"] = d["cwes"].apply(lambda x: "|".join(x) if isinstance(x, list) else x)
    d = d.rename(columns={"dateAdded": "date_added"}).sort_values("date_added")
    log(f"KEV catalog version {j.get('catalogVersion')}")
    return save(d, "cyber_cisa_kev.csv")


def cyber_nvd(start="2015-01"):
    """NVD CVE 2.0 API: number of CVEs *published* per calendar month (totalResults with resultsPerPage=1).
    Public rate limit without key = 5 requests / 30 s -> 6.5 s pause. Merges with an existing file so a
    re-run only fills missing / recent months."""
    path = DATA / "cyber_nvd_cves_monthly.csv"
    prev = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["month", "cves_published"])
    done = set(prev["month"]) if len(prev) else set()
    months = pd.period_range(start, dt.date.today().strftime("%Y-%m"), freq="M")
    cur = dt.date.today().strftime("%Y-%m")
    rows = []
    for m in months:
        ms = m.strftime("%Y-%m")
        if ms in done and ms < (pd.Period(cur) - 1).strftime("%Y-%m"):
            continue
        a = m.start_time.strftime("%Y-%m-%dT00:00:00.000")
        b = m.end_time.strftime("%Y-%m-%dT23:59:59.999")
        try:
            r = get(f"https://services.nvd.nist.gov/rest/json/cves/2.0?pubStartDate={a}&pubEndDate={b}&resultsPerPage=1",
                    tries=5, sleep=8).json()
            rows.append({"month": ms, "cves_published": r["totalResults"]})
        except Exception as e:
            log(f"nvd {ms}: FAILED {e}")
        time.sleep(6.5)
    new = pd.DataFrame(rows)
    out = pd.concat([prev[~prev["month"].isin(new.get("month", pd.Series(dtype=str)))], new]).sort_values("month")
    out["is_partial_month"] = out["month"] == cur
    return save(out, "cyber_nvd_cves_monthly.csv")


def cyber_ransomware_live():
    """ransomware.live open dump of ransomware/extortion leak-site victim posts (one row per post)."""
    j = get("https://data.ransomware.live/victims.json").json()
    d = pd.DataFrame(j)
    for c in ["discovered", "published"]:
        d[c] = pd.to_datetime(d[c], utc=True, errors="coerce", format="mixed").dt.strftime("%Y-%m-%d")
    d = d[["published", "discovered", "group_name", "post_title", "country", "activity", "website", "post_url"]]
    return save(d.sort_values("published"), "cyber_ransomware_leaksite_victims.csv")


def cyber_ransomwhere():
    """Ransomwhere crowdsourced ransomware payment addresses -> one row per (deduplicated) incoming payment tx."""
    j = get("https://api.ransomwhe.re/export").json()["result"]
    rows = []
    for a in j:
        for t in a.get("transactions") or []:
            rows.append({"tx_hash": t.get("hash"), "time": t.get("time"), "amount_usd": t.get("amountUSD"),
                         "amount_native_base_units": t.get("amount"), "blockchain": a.get("blockchain"),
                         "family": a.get("family"), "address": a.get("address")})
    d = pd.DataFrame(rows).drop_duplicates(["tx_hash", "address"])
    d["date"] = pd.to_datetime(d["time"], unit="s", utc=True).dt.strftime("%Y-%m-%d")
    d = d.drop(columns="time").sort_values("date")
    return save(d[["date", "family", "blockchain", "amount_usd", "amount_native_base_units", "tx_hash", "address"]],
                "cyber_ransomwhere_payments.csv")


def cyber_wikipedia_breaches():
    """Wikipedia 'List of data breaches' tables (yearly granularity; notable breaches only)."""
    import io
    html = get("https://en.wikipedia.org/wiki/List_of_data_breaches").text
    tabs = pd.read_html(io.StringIO(html))
    frames = []
    for t in tabs:
        cols = [str(c) for c in t.columns]
        if "Year" in cols and "Records" in cols:
            t = t.copy()
            t.columns = cols
            if "Entity" not in t.columns:
                t["Entity"] = t.get("Government", "") .astype(str) + " / " + t.get("Agency", "").astype(str)
            frames.append(t[["Entity", "Year", "Records", "Organization type", "Method"]])
    d = pd.concat(frames, ignore_index=True)
    d.columns = ["entity", "year_raw", "records_raw", "organization_type", "method"]
    d["year"] = pd.to_numeric(d["year_raw"].astype(str).str.extract(r"((?:19|20)\d\d)")[0], errors="coerce")
    d["records"] = pd.to_numeric(d["records_raw"].astype(str).str.replace(r"\[.*?\]", "", regex=True)
                                 .str.replace(",", "").str.extract(r"(\d+(?:\.\d+)?)")[0], errors="coerce")
    d["records_raw"] = d["records_raw"].astype(str)
    return save(d, "cyber_wikipedia_data_breaches.csv")


def cyber_panel():
    """Monthly and weekly aggregates of the general cyber series (aligned with crypto data)."""
    m, w = {}, {}
    try:
        k = pd.read_csv(DATA / "cyber_cisa_kev.csv")
        k["rw"] = k["knownRansomwareCampaignUse"].eq("Known")
        for per, f, store in [("M", _month, m), ("W", _week, w)]:
            g = k.assign(p=f(k["date_added"])).groupby("p")
            store["kev_added"] = g.size()
            store["kev_added_ransomware_known"] = g["rw"].sum()
    except Exception as e:
        log(f"cyber panel kev: {e}")
    try:
        r = pd.read_csv(DATA / "cyber_ransomware_leaksite_victims.csv")
        for f, store in [(_month, m), (_week, w)]:
            g = r.assign(p=f(r["published"])).groupby("p")
            store["ransomware_victims_posted"] = g.size()
            store["ransomware_active_groups"] = g["group_name"].nunique()
    except Exception as e:
        log(f"cyber panel ransomware.live: {e}")
    try:
        p = pd.read_csv(DATA / "cyber_ransomwhere_payments.csv")
        for f, store in [(_month, m), (_week, w)]:
            g = p.assign(p=f(p["date"])).groupby("p")
            store["ransomwhere_payments_usd"] = g["amount_usd"].sum()
            store["ransomwhere_n_payments"] = g.size()
    except Exception as e:
        log(f"cyber panel ransomwhere: {e}")
    try:
        h = pd.read_csv(DATA / "hacks_defillama.csv")
        for f, store in [(_month, m), (_week, w)]:
            g = h.assign(p=f(h["date"])).groupby("p")
            store["crypto_hacks_defillama_n"] = g.size()
            store["crypto_hacks_defillama_usd"] = g["amount_usd"].sum()
    except Exception as e:
        log(f"cyber panel crypto: {e}")
    M = pd.DataFrame(m)
    try:
        n = pd.read_csv(DATA / "cyber_nvd_cves_monthly.csv")
        n.index = pd.to_datetime(n["month"])
        M["nvd_cves_published"] = n["cves_published"]
    except Exception as e:
        log(f"cyber panel nvd: {e}")
    W = pd.DataFrame(w)
    for df, name, col, start in [(M, "cyber_panel_monthly.csv", "month", "2015-01-01"),
                                 (W, "cyber_panel_weekly.csv", "week", "2015-01-01")]:
        df = df.sort_index()
        df = df[df.index >= start]
        cnt = [c for c in df.columns if c != "nvd_cves_published"]
        df[cnt] = df[cnt].fillna(0)
        # Ransomwhere stopped receiving reports: leave periods after its last payment as missing, not zero
        if "ransomwhere_n_payments" in df:
            lastp = df.index[df["ransomwhere_n_payments"] > 0].max()
            df.loc[df.index > lastp, ["ransomwhere_payments_usd", "ransomwhere_n_payments"]] = float("nan")
        # KEV catalog starts 2021-11-03 (initial backlog of ~290 CVEs added at launch)
        if "kev_added" in df:
            df.loc[df.index < pd.Timestamp("2021-11-01"), ["kev_added", "kev_added_ransomware_known"]] = float("nan")
        df.index.name = col
        df = df.reset_index()
        df[col] = df[col].dt.strftime("%Y-%m-%d")
        save(df, name)
    merge_cyber_into_panel()


def merge_cyber_into_panel():
    """Add general cyber weekly series (and Trends/GDELT weekly means) to panel_weekly.csv."""
    pp, cp = DATA / "panel_weekly.csv", DATA / "cyber_panel_weekly.csv"
    if not (pp.exists() and cp.exists()):
        return
    p = pd.read_csv(pp)
    c = pd.read_csv(cp).drop(columns=[x for x in ["crypto_hacks_defillama_n", "crypto_hacks_defillama_usd"]], errors="ignore")
    add = [x for x in c.columns if x != "week"]
    p = p.drop(columns=[x for x in add if x in p.columns]).merge(c, on="week", how="left")
    gp = DATA / "gdelt_news_volume_daily.csv"
    if gp.exists():
        g = pd.read_csv(gp)
        g["week"] = _week(g["date"]).dt.strftime("%Y-%m-%d")
        g = g.pivot_table(index="week", columns="series", values="share_per_10k", aggfunc="mean")
        g.columns = [f"gdelt_{x}_per10k" for x in g.columns]
        p = p.drop(columns=[x for x in g.columns if x in p.columns]).merge(g.reset_index(), on="week", how="left")
    save(p, "panel_weekly.csv")


def cyber():
    for fn in [cyber_kev, cyber_ransomware_live, cyber_ransomwhere, cyber_wikipedia_breaches]:
        try:
            fn()
        except Exception as e:
            log(f"{fn.__name__}: FAILED {e}")
    cyber_panel()


GROUPS = {
    "hacks": [hacks_defillama, hacks_rekt, hacks_defihacklabs, hacks_slowmist, hacks_combined],
    "trends": [trends], "trends_weekly": [lambda: trends(("weekly",))], "gdelt": [gdelt], "tvl": [tvl], "cex": [cex], "cex_tokens": [cex_tokens], "stables": [stables],
    "market": [market], "macro": [macro], "derived": [derived],
    "cyber": [cyber], "nvd": [cyber_nvd, cyber_panel],
}

if __name__ == "__main__":
    want = sys.argv[1:] or list(GROUPS)
    for g in want:
        for fn in GROUPS[g]:
            try:
                fn()
            except Exception as e:
                log(f"{fn.__name__}: FAILED {type(e).__name__}: {e}")
    with open(DATA / "fetch_log.txt", "a") as fh:
        fh.write("\n".join(LOG) + "\n")
