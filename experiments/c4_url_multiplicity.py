"""C4: how often do real search results return several passages from one source?

Preregistered in logs/RESEARCH_LOG.md (C4-PREREG). No model calls.

    .venv-dense/bin/python experiments/c4_url_multiplicity.py
"""
import collections, json, math
from urllib.parse import urlsplit

import pyarrow.parquet as pq
import tldextract

EXT = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)      # bundled public suffix list, no network
_dom = {}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def page(u):
    s = urlsplit(u.strip())
    host = s.netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    path = s.path.rstrip("/")
    return f"{host}{path}" + (f"?{s.query}" if s.query else "")


def site(u):
    if u not in _dom:
        r = EXT(u.strip())
        name = r.top_domain_under_public_suffix
        _dom[u] = (name or urlsplit(u.strip()).netloc or u).lower()
    return _dom[u]


def summarize(lists):
    """lists: one list of URLs per query, in rank order."""
    n = len(lists)
    pg2 = pg3 = pgm = st2 = st3 = maj = nw2 = 0
    hist, phist, rep = collections.Counter(), collections.Counter(), collections.Counter()
    tot = mx = 0
    for L in lists:
        pc, sc = collections.Counter(map(page, L)), collections.Counter(map(site, L))
        top = max(sc.values()); ptop = max(pc.values())
        pg2 += ptop >= 2; pg3 += ptop >= 3; pgm += ptop > len(L) / 2
        st2 += top >= 2
        st3 += top >= 3
        maj += top > len(L) / 2
        hist[top] += 1; phist[ptop] += 1
        tot += len(L); mx += top
        for d, c in sc.items():
            rep[d] += c >= 2
        # exploratory (not in C4-PREREG): each Wikipedia page counts as its own site
        nw = collections.Counter((page(u) if site(u) == "wikipedia.org" else site(u)) for u in L)
        nw2 += max(nw.values()) >= 2
    return {"queries": n, "mean_passages": tot / n,
            "exploratory": {"three_from_one_page": pg3 / n, "one_page_holds_majority": pgm / n,
                            "one_page_holds_majority_ci": wilson(pgm, n), "largest_page_count": {str(k): phist[k] for k in sorted(phist)},
                            "two_from_one_site_wikipedia_pages_separate": nw2 / n, "two_from_one_site_wikipedia_pages_separate_ci": wilson(nw2, n),
                            "sites_most_often_repeated": [[d, c] for d, c in rep.most_common(5)]},
            "two_from_one_page": pg2 / n, "two_from_one_page_ci": wilson(pg2, n),
            "two_from_one_site": st2 / n, "two_from_one_site_ci": wilson(st2, n),
            "three_from_one_site": st3 / n, "three_from_one_site_ci": wilson(st3, n),
            "one_site_holds_majority": maj / n, "one_site_holds_majority_ci": wilson(maj, n),
            "mean_largest_site_count": mx / n, "largest_site_count": {str(k): hist[k] for k in sorted(hist)}}


def main():
    res = {}
    for name in ("open_nq", "realtimeqa", "biogen"):
        rows = json.load(open(f"data/robustrag/{name}.json"))
        full = [[c["link"] for c in r["context"] if c.get("link")] for r in rows]
        res[f"RobustRAG/{name}"] = {"missing_links": sum(1 for r in rows for c in r["context"] if not c.get("link"))}
        for k, tag in ((5, "top5"), (10, "top10"), (None, "full")):
            res[f"RobustRAG/{name}"][tag] = summarize([L[:k] if k else L for L in full if L])
            x = res[f"RobustRAG/{name}"][tag]
            print(f"{name:11s} {tag:6s} n={x['queries']:4d} mean list {x['mean_passages']:5.1f}  two from one page {100 * x['two_from_one_page']:5.1f}%  "
                  f"two from one site {100 * x['two_from_one_site']:5.1f}%  three {100 * x['three_from_one_site']:5.1f}%  majority {100 * x['one_site_holds_majority']:5.1f}%", flush=True)
    t = pq.read_table("data/msmarco/validation.parquet", columns=["passages"])
    lists = [p["url"] for p in t.column("passages").to_pylist()]
    x = res["MS MARCO/v2.1 validation"] = summarize([L for L in lists if L])
    print(f"MS MARCO    all    n={x['queries']:6d} mean list {x['mean_passages']:5.1f}  two from one page {100 * x['two_from_one_page']:5.1f}%  "
          f"two from one site {100 * x['two_from_one_site']:5.1f}%  three {100 * x['three_from_one_site']:5.1f}%  majority {100 * x['one_site_holds_majority']:5.1f}%", flush=True)
    json.dump(res, open("results/h2/c4_url_multiplicity.json", "w"), indent=1)


if __name__ == "__main__":
    main()
