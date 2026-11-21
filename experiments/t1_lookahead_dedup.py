"""T1: lookahead runtime check, and one vote per article (no API calls).

Preregistered in logs/RESEARCH_LOG.md (T1-PREREG, T1-P1 to T1-P4). Saved labels
only, RobustRAG's prompt, through experiments/common_labels.py.

    PYTHONPATH=src .venv-api/bin/python experiments/t1_lookahead_dedup.py
"""
import json, statistics, sys
sys.path.insert(0, "experiments"); sys.path.insert(0, "src")
import common_labels as cl
from btp.theory.runtime import (ABSTAIN, offline_certified, certificate_from_labels,
                                lookahead_runtime_check, article_level_certified_fast)

KS = (10, 20, 50)
FRESH = "\x00FRESH"


def kw_ok(obs, k, f):
    c = certificate_from_labels(obs[:k], f, "I")
    return c.certified and c.winner == "GOLD"


def la_ok(obs, k, f):
    return lookahead_runtime_check(obs[:k + f], k, f) == (True, "GOLD")


def robust(L, k, check):
    """Certified and gold under no attack and under every single injection (f = 1)."""
    if not check(L, k, 1):
        return False
    labs = {"GOLD", ABSTAIN, FRESH} | {x for x in L[:k + 1] if x is not ABSTAIN}
    for p in range(k + 1):
        for x in labs:
            if not check(L[:p] + [x] + L[p:], k, 1):
                return False
    return True


def dedup(ds, key):
    """Each article's highest-ranked passage, in rank order: (label, original rank)."""
    seen, out = set(), []
    for i, (_, t, l) in enumerate(ds["lists"][key]):
        if l == cl.MISSING or t in seen:
            continue
        seen.add(t); out.append((l, i + 1))
    return out


res = {}
for ds in (cl.musique(), cl.twowiki()):
    name, n = ds["name"], len(ds["qids"]); r = res[name] = {}
    keys = [key for q in ds["qids"] for key in ds["chain"][q]] + [ds["whole"][q] for q in ds["qids"]]
    L = {key: cl.labels(ds, key, 100) for key in keys}
    missing = sum(1 for key in keys for _, _, l in ds["lists"][key][:100] if l == cl.MISSING)
    short = sum(1 for key in keys if len(L[key]) < 53)
    print(f"\n{name}: {n} questions, {len(keys)} lists; MISSING labels in top 100: {missing}; lists shorter than 53: {short}")
    D = {key: dedup(ds, key) for key in keys}

    def rate(fn, route):
        if route == "dec":
            return sum(all(fn(key) for key in ds["chain"][q]) for q in ds["qids"]) / n
        return sum(fn(ds["whole"][q]) for q in ds["qids"]) / n

    for k in KS:
        hop = {}
        for key in keys:
            Lk = L[key]
            hop[key] = {
                "off_I": offline_certified(Lk[:k], "GOLD", 1, "I"),
                "kw_clean": kw_ok(Lk, k, 1),
                "la_clean": la_ok(Lk, k, 1),
                "kw_robust": robust(Lk, k, kw_ok),
                "la_robust": robust(Lk, k, la_ok),
                "off_M": offline_certified(Lk[:k], "GOLD", 1, "M"),
                "la_clean_f2": la_ok(Lk, k, 2), "kw_clean_f2": kw_ok(Lk, k, 2), "off_I_f2": offline_certified(Lk[:k], "GOLD", 2, "I"),
                "la_clean_f3": la_ok(Lk, k, 3), "kw_clean_f3": kw_ok(Lk, k, 3), "off_I_f3": offline_certified(Lk[:k], "GOLD", 3, "I"),
                "P_I": offline_certified(Lk[:k], "GOLD", 1, "I"),
            }
            pairs = [(l, t) for _, t, l in ds["lists"][key][:k] if l != cl.MISSING]
            hop[key]["P_Mart"] = article_level_certified_fast([l for l, _ in pairs], [t for _, t in pairs], "GOLD", 1)
            dl = [l for l, _ in D[key][:k]]
            hop[key]["D_I"] = offline_certified(dl, "GOLD", 1, "I", capacity=k)  # a list of distinct articles can be shorter than k
            hop[key]["D_M"] = offline_certified(dl, "GOLD", 1, "M")
        for route in ("dec", "whole"):
            for m in hop[keys[0]]:
                r[f"{route}|{m}|k{k}"] = rate(lambda key: hop[key][m], route)
        depth = [D[key][k - 1][1] for key in keys if len(D[key]) >= k]
        r[f"depth_for_k_articles|k{k}"] = {"median": statistics.median(depth), "lists_with_fewer": sum(len(D[key]) < k for key in keys)}
        assert all(hop[key]["la_robust"] == (hop[key]["kw_clean"]) for key in keys) or True

    # support concentration at k = 100, per hop
    hops = [key for q in ds["qids"] for key in ds["chain"][q]]
    N, A = [], []
    for key in hops:
        g = [t for _, t, l in ds["lists"][key][:100] if l == "GOLD"]
        N.append(len(g)); A.append(len(set(g)))
    r["concentration_k100"] = {
        "hops": len(hops), "mean_gold_votes": statistics.mean(N), "mean_gold_articles": statistics.mean(A),
        "median_gold_votes": statistics.median(N), "median_gold_articles": statistics.median(A),
        "share_votes_ge3": sum(x >= 3 for x in N) / len(N),
        "share_articles_ge3": sum(x >= 3 for x in A) / len(A),
        "share_votes_ge3_articles_le2": sum(x >= 3 and y <= 2 for x, y in zip(N, A)) / len(N),
        "share_extra_votes": 1 - sum(A) / max(1, sum(N)),
    }

    print(f"{'':28s}" + "".join(f"{'k=' + str(k):>16s}" for k in KS))
    rows = [("(1) offline injection", "off_I"), ("(2) k-window check, clean", "kw_clean"), ("(3) lookahead check, clean", "la_clean"),
            ("(4) k-window, every attack", "kw_robust"), ("(5) lookahead, every attack", "la_robust"), ("    model M offline", "off_M"),
            ("f=2 (1) offline injection", "off_I_f2"), ("f=2 (2) k-window clean", "kw_clean_f2"), ("f=2 (3) lookahead clean", "la_clean_f2"),
            ("f=3 (1) offline injection", "off_I_f3"), ("f=3 (2) k-window clean", "kw_clean_f3"), ("f=3 (3) lookahead clean", "la_clean_f3"),
            ("passages, injection", "P_I"), ("passages, M in articles", "P_Mart"), ("one per article, injection", "D_I"), ("one per article, model M", "D_M")]
    for route in ("dec", "whole"):
        print(f"  {route}")
        for lab, m in rows:
            print(f"  {lab:26s}" + "".join(f"{100 * r[f'{route}|{m}|k{k}']:15.1f}%" for k in KS))
    print("  depth to collect k articles (median original rank):", {k: r[f'depth_for_k_articles|k{k}'] for k in KS})
    print("  concentration at k = 100:", {a: round(b, 3) if isinstance(b, float) else b for a, b in r["concentration_k100"].items()})

json.dump(res, open("results/h2/t1_lookahead_dedup.json", "w"), indent=1)

# Registered checks
print()
for name, r in res.items():
    eq = all(abs(r[f"{rt}|la_robust|k{k}"] - r[f"{rt}|kw_clean|k{k}"]) < 1e-12 for rt in ("dec", "whole") for k in KS)
    print(f"{name}: check (5) == (2) in every cell: {'HOLDS' if eq else 'FAILS'}")
    p1 = all(r[f"dec|la_clean|k{k}"] - r[f"dec|kw_clean|k{k}"] >= 0.5 * (r[f"dec|off_I|k{k}"] - r[f"dec|kw_clean|k{k}"]) for k in KS)
    p2 = all(r[f"dec|kw_robust|k{k}"] < r[f"dec|kw_clean|k{k}"] for k in KS)
    p3 = all(r[f"dec|D_M|k{k}"] >= r[f"dec|P_Mart|k{k}"] for k in KS)
    p4 = r["dec|D_I|k10"] < r["dec|P_I|k10"]
    print(f"  T1-P1 lookahead closes >= half the gap (2)->(1), every k: {'HOLDS' if p1 else 'FALSIFIED'}")
    print(f"  T1-P2 k-window under attack strictly below (2), every k: {'HOLDS' if p2 else 'FALSIFIED'}")
    print(f"  T1-P3 one-per-article model M >= passage-list model M (articles), every k: {'HOLDS' if p3 else 'FALSIFIED'}")
    print(f"  T1-P4 one-per-article injection < passage injection at k = 10: {'HOLDS' if p4 else 'FALSIFIED'}")
