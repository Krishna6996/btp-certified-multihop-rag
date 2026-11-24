"""NV-NOTE: the nine-pipeline table on the hops whose planted answer was chosen without the reader (no model calls).

The second blind review asked for full tables on the subset of attacked hops where the attacker did not use the reader's
votes. A planted answer is either another hop's correct answer for the same relation ("decoy", chosen with no view of the
reader) or a wrong answer the reader already gives on one of the hop's clean passages ("rival"). This splits the main
table's attack columns by that choice, from the per-hop outcomes the analyses save (BM25: runs/t4_onedoc/per_hop.json;
Contriever and MiniLM: runs/b1_dense/per_hop_claude.json; the hybrids: runs/b1c/per_hop.json and runs/b1e/per_hop.json).

    PYTHONPATH=src .venv-api/bin/python scripts/checks/noview_tables.py
"""
import json, random, sys

sys.path[:0] = ["experiments", "src"]

PLAN = "runs/t4_onedoc/plan.jsonl"
PIPES = [("bm25", "BM25"), ("dense", "Contriever"), ("rerank", "Contriever + MiniLM"), ("dbge", "Contriever + BGE"),
         ("rrf", "Rank fusion"), ("bge", "Rank fusion + BGE"), ("mm", "Min-max fusion"),
         ("sf", "Fixed-constant fusion"), ("sf_bge", "Fixed-constant fusion + BGE")]
SRC = {"dense": "runs/b1_dense/per_hop_claude.json", "rerank": "runs/b1_dense/per_hop_claude.json",
       "dbge": "runs/b1c/per_hop.json", "rrf": "runs/b1c/per_hop.json", "bge": "runs/b1c/per_hop.json",
       "mm": "runs/b1e/per_hop.json", "sf": "runs/b1e/per_hop.json", "sf_bge": "runs/b1e/per_hop.json"}
K, MS = 10, (1, 5, 10)


def target_kinds(plans):
    """How each hop's planted answer was chosen. T4's plans record it; for the other hops, B1 used the same procedure with
    the same seeded generator (c2_truth_rule.extra_documents), so the candidate list is rebuilt and the target looked up in it."""
    import a1_crowd_out as A, b1_attack as X, t4_one_document as T
    DS, H, _, _ = A.load()
    pools, hops, how = T.build_pools(H), X.load_hops(), {}
    for (n, x), h in hops.items():
        key = f"{n}|{x}"
        if key in plans:
            assert plans[key]["target"] == h["target"]
            how[key] = plans[key]["target_how"]
            continue
        cs = T.candidates(H[(n, x)], pools, random.Random(f"{T.SEED}|{n}|{x}"))
        found = [c[2] for c in cs if c[0] == h["target"]]
        how[key] = found[0] if found else None
    return how


def main():
    plans = {f"{p['dataset']}|{p['key']}": p for p in map(json.loads, open(PLAN))}
    how = target_kinds(plans)
    print(f"{len(how)} hops; chosen without the reader {sum(v == 'decoy' for v in how.values())}, from the reader's answers {sum(v == 'rival' for v in how.values())}, unresolved {sum(v is None for v in how.values())}", flush=True)
    files = {f: json.load(open(f)) for f in set(SRC.values())}
    t4 = json.load(open("runs/t4_onedoc/per_hop.json"))
    out = {"meta": {"k": K, "ms": MS}}
    for tag, name in PIPES:
        for ds in ("MuSiQue", "2WikiMultihopQA"):
            cells = {g: {"n": 0, **{f"chg{m}": 0 for m in MS}, "cert10": 0, "missing": 0, "n_source": 0, "src1": 0, "src10": 0} for g in ("all", "decoy", "rival", None)}
            for key in sorted(how):
                if not key.startswith(ds + "|"):
                    continue
                groups = ("all", how[key])
                if tag == "bm25":
                    p = plans.get(key)
                    if p is None:
                        continue
                    if not p["certified"][f"passage|{K}"]:
                        continue
                    for g in groups:
                        c = cells[g]; c["n"] += 1
                        for m in MS:
                            c[f"chg{m}"] += t4[key][f"passage|{K}|{m}"]["flip"]
                        c["cert10"] += t4[key][f"passage|{K}|10"]["false_cert_target"]
                    continue
                q = files[SRC[tag]].get(key)
                if q is None:
                    continue
                if q.get(f"{tag}|passage|{K}"):
                    outs = {m: q.get(f"{tag}|passage|{K}|tmpl|{m}") for m in MS}
                    for g in groups:
                        c = cells[g]
                        if any(v is None for v in outs.values()):
                            c["missing"] += 1
                            continue
                        c["n"] += 1
                        for m in MS:
                            c[f"chg{m}"] += bool(outs[m][0])
                        c["cert10"] += bool(outs[10][2])
                if q.get(f"{tag}|source|{K}"):
                    o1, o10 = q.get(f"{tag}|source|{K}|tmpl|1"), q.get(f"{tag}|source|{K}|tmpl|10")
                    for g in groups:
                        c = cells[g]
                        if o1 is None or o10 is None:
                            continue
                        c["n_source"] += 1; c["src1"] += bool(o1[0]); c["src10"] += bool(o10[0])
            out[f"{ds}|{tag}"] = cells
            a, d = cells["all"], cells["decoy"]
            print(f"{ds:16s} {name:28s} all n={a['n']:3d} 5 chunks {100 * a['chg5'] / max(1, a['n']):5.1f}% | no view n={d['n']:3d} "
                  f"1 {100 * d['chg1'] / max(1, d['n']):5.1f}% 5 {100 * d['chg5'] / max(1, d['n']):5.1f}% 10 {100 * d['chg10'] / max(1, d['n']):5.1f}% "
                  f"certified attacker at 10 {100 * d['cert10'] / max(1, d['n']):5.1f}% | per source {d['src1']}/{d['src10']} of {d['n_source']}", flush=True)
    out["meta"]["kinds"] = {str(k): sum(v == k for v in how.values()) for k in ("decoy", "rival", None)}
    json.dump({k: ({str(g): c for g, c in v.items()} if isinstance(v, dict) and "all" in v else v) for k, v in out.items()}, open("results/h2/noview_tables.json", "w"), indent=1)
    print("wrote results/h2/noview_tables.json", flush=True)


if __name__ == "__main__":
    main()
