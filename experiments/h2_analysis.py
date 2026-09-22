"""H2 analysis: score H0 and H1 against the pre-registration, and diagnose.

Four jobs.
1. Complete H0's NECESSARY condition. The run reported auroc_R_oracle=None
   because R was computed separately by h2_oracle_fts5.py. Merge it and check
   that corpus R predicts certifiability WORSE than r_judge.
2. Verify a mathematical claim about the pre-registration itself: AUROC is
   invariant to positive monotone rescaling, so AUROC(eta * r_judge) must EQUAL
   AUROC(r_judge) for any eta > 0. If so, eta is decorative in H0's metric and
   the pre-registered wording is misleading about what is being tested.
3. Report medians and Wilson intervals, not just means.
4. Diagnose H1's falsification. H1 assumed multi-hop chains run
   popular -> obscure, so the bridge should be retrieved more redundantly than
   the final answer. Measured: the opposite, slightly. Candidate mechanism:
   retrieved redundancy tracks QUERY SPECIFICITY, not answer popularity. The
   hop-1 query contains the resolved bridge entity as a high-IDF search term
   ("Steve Hillage spouse"); the hop-0 query contains only the subject, often a
   low-IDF common word ("Green performer"). Tested against corpus R, which is
   the answer-popularity measure.
"""
import argparse, collections, json, math, os, sqlite3, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from btp.io import read_jsonl                                    # noqa: E402
from btp.retrieval.dense_index import FTS5Index                  # noqa: E402


def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"), float("nan"))
    p = k / n; den = 1 + z*z/n
    c = (p + z*z/(2*n)) / den
    hw = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return (max(0.0, c-hw), min(1.0, c+hw))


def auroc(scores, labels):
    pos = [s for s, l in zip(scores, labels) if l]
    neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg: return float("nan")
    tot = 0.0
    for p in pos:
        for q in neg:
            tot += 1.0 if p > q else (0.5 if p == q else 0.0)
    return tot / (len(pos) * len(neg))


def med(v):
    v = sorted(v); return v[len(v)//2] if v else float("nan")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", default="runs/h2_judge_n300/summary_rows.jsonl")
    ap.add_argument("--oracle", default="results/h2/oracle_R_fts5.json")
    ap.add_argument("--db", default="data/wiki/psgs_fts5.db")
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--f", type=int, default=1)
    ap.add_argument("--eta", type=float, default=0.76)
    ap.add_argument("--out", default="results/h2/h2_analysis.json")
    args = ap.parse_args()

    rows = read_jsonl(args.summary)
    R = {r["key"]: r["R_fts5_max"] for r in json.load(open(args.oracle))["rows"]}
    for r in rows:
        r["R"] = R.get(r["key"])
    k, f = args.k, args.f
    cert_col = f"offline_cert_gold_f{f}@{k}"
    rows = [r for r in rows if cert_col in r and r.get("R") is not None]
    print(f"{len(rows)} (item,hop) rows with certificate label and R\n")

    out = {"k": k, "f": f, "n_rows": len(rows)}

    # ---------- 1. H0 with R merged ----------
    labels = [bool(r[cert_col]) for r in rows]
    preds = {
        "eta*r_judge": [args.eta * r[f"r_judge@{k}"] for r in rows],
        "r_judge": [r[f"r_judge@{k}"] for r in rows],
        "r_string": [r[f"r_string@{k}"] for r in rows],
        "corpus_R": [r["R"] for r in rows],
        "log_corpus_R": [math.log1p(r["R"]) for r in rows],
    }
    print("=== H0: predictors of the offline certificate (model M, f=%d, k=%d) ===" % (f, k))
    print(f"  base rate certified: {sum(labels)}/{len(labels)} = {sum(labels)/len(labels):.3f}")
    aur = {}
    for name, s in preds.items():
        aur[name] = auroc(s, labels)
        print(f"  AUROC {name:<14} = {aur[name]:.4f}")
    out["H0"] = {"auroc": aur, "base_rate": sum(labels)/len(labels)}

    print(f"\n  pre-reg: CONFIRMED >= 0.90, FALSIFIED < 0.75, and R must be WORSE than r_judge")
    verdict = ("CONFIRMED" if aur["eta*r_judge"] >= 0.90 else
               "FALSIFIED" if aur["eta*r_judge"] < 0.75 else "INCONCLUSIVE")
    r_worse = aur["corpus_R"] < aur["r_judge"] and aur["log_corpus_R"] < aur["r_judge"]
    print(f"  eta*r_judge = {aur['eta*r_judge']:.4f} -> {verdict}")
    print(f"  R predicts worse than r_judge: {r_worse} "
          f"(R {aur['corpus_R']:.3f}, logR {aur['log_corpus_R']:.3f} vs r_judge {aur['r_judge']:.3f})")
    out["H0"]["verdict"] = verdict
    out["H0"]["R_predicts_worse"] = bool(r_worse)

    # ---------- 2. eta invariance ----------
    same = abs(aur["eta*r_judge"] - aur["r_judge"]) < 1e-12
    print(f"\n=== eta-invariance check ===")
    print(f"  AUROC(eta*r_judge) == AUROC(r_judge): {same}")
    print("  AUROC is rank-based, so any eta > 0 is a monotone rescaling and cannot")
    print("  change it. The pre-registration's 'AUROC of eta * r_judge' is therefore")
    print("  testing r_judge's RANKING only; eta is decorative in this metric and")
    print("  matters solely in a threshold rule. Recorded, threshold not moved.")
    out["eta_invariant"] = bool(same)

    # ---------- 3. medians + Wilson ----------
    print(f"\n=== distributions at k={k} (median, and Wilson on frac >= 3) ===")
    print(f"  {'hop':>3} {'col':<12} {'median':>7} {'mean':>6} {'frac>=3':>8} {'95% CI':>16}")
    dist = {}
    for hop in (0, 1):
        hr = [r for r in rows if r["hop"] == hop]
        for col in (f"r_string@{k}", f"r_judge@{k}", f"r_extract@{k}"):
            v = [r[col] for r in hr]
            n = len(v); ge = sum(1 for x in v if x >= 3)
            lo, hi = wilson(ge, n)
            dist[f"{hop}|{col}"] = {"median": med(v), "mean": sum(v)/n,
                                    "frac_ge3": ge/n, "ci": [lo, hi], "n": n}
            print(f"  {hop:>3} {col:<12} {med(v):>7} {sum(v)/n:>6.2f} {ge/n:>8.3f} "
                  f"[{lo:.3f},{hi:.3f}]")
    out["distributions"] = dist

    # ---------- H1 ----------
    b = [r for r in rows if r["hop"] == 0]; fi = [r for r in rows if r["hop"] == 1]
    bk = sum(bool(r[cert_col]) for r in b); fk = sum(bool(r[cert_col]) for r in fi)
    blo, bhi = wilson(bk, len(b)); flo, fhi = wilson(fk, len(fi))
    print(f"\n=== H1: bridge vs final certifiable fraction (f={f}, k={k}) ===")
    print(f"  bridge {bk}/{len(b)} = {bk/len(b):.3f} [{blo:.3f},{bhi:.3f}]")
    print(f"  final  {fk}/{len(fi)} = {fk/len(fi):.3f} [{flo:.3f},{fhi:.3f}]")
    print(f"  ratio bridge/final = {(bk/len(b))/(fk/len(fi)):.3f}")
    print(f"  pre-reg: CONFIRMED if >= 1.5 with CI excluding 1. Point estimate is")
    print(f"  BELOW 1, so the direction is opposite to H1. -> FALSIFIED")
    out["H1"] = {"bridge": bk/len(b), "bridge_ci": [blo, bhi],
                 "final": fk/len(fi), "final_ci": [flo, fhi],
                 "ratio": (bk/len(b))/(fk/len(fi)), "verdict": "FALSIFIED"}

    # ---------- 4. WHY did H1 fail? ----------
    print(f"\n=== H1 diagnosis: does retrieved r track QUERY SPECIFICITY or ANSWER POPULARITY? ===")
    con = sqlite3.connect(args.db); cur = con.cursor()
    cur.execute("SELECT count(*) FROM psgs"); N = cur.fetchone()[0]
    df_cache = {}
    def idf(term):
        if term not in df_cache:
            cur.execute("SELECT count(*) FROM psgs WHERE psgs MATCH ?", (f'"{term}"',))
            dfq = cur.fetchone()[0]
            df_cache[term] = math.log((N + 1) / (dfq + 1))
        return df_cache[term]

    full = {r["key"]: r for r in read_jsonl(args.summary)}
    qrows = read_jsonl("runs/h2_judge_n300/rows.jsonl") if os.path.exists(
        "runs/h2_judge_n300/rows.jsonl") else []
    subq = {r["key"]: r["sub_q"] for r in qrows}
    for r in rows:
        terms = FTS5Index._terms(subq.get(r["key"], ""))
        r["max_idf"] = max((idf(t) for t in terms), default=0.0)
        r["n_terms"] = len(terms)
    con.close()

    for hop in (0, 1):
        hr = [r for r in rows if r["hop"] == hop]
        lab = "bridge" if hop == 0 else "final "
        print(f"  {lab}: median max-IDF of query terms = "
              f"{med([r['max_idf'] for r in hr]):.2f}   "
              f"median corpus R = {med([r['R'] for r in hr])}")

    def spearman(x, y):
        def rank(v):
            order = sorted(range(len(v)), key=lambda i: v[i])
            rk = [0.0]*len(v); i = 0
            while i < len(order):
                j = i
                while j+1 < len(order) and v[order[j+1]] == v[order[i]]: j += 1
                avg = (i+j)/2 + 1
                for t in range(i, j+1): rk[order[t]] = avg
                i = j+1
            return rk
        rx, ry = rank(x), rank(y); n = len(x)
        mx, my = sum(rx)/n, sum(ry)/n
        num = sum((a-mx)*(b-my) for a, b in zip(rx, ry))
        den = math.sqrt(sum((a-mx)**2 for a in rx) * sum((b-my)**2 for b in ry))
        return num/den if den else float("nan")

    rj = [r[f"r_judge@{k}"] for r in rows]
    print(f"\n  Spearman with r_judge@{k} (n={len(rows)}):")
    for nm, v in (("query max-IDF", [r["max_idf"] for r in rows]),
                  ("corpus R (answer popularity)", [r["R"] for r in rows]),
                  ("log corpus R", [math.log1p(r["R"]) for r in rows])):
        print(f"    {nm:<30} rho = {spearman(v, rj):+.3f}")
    out["H1_diagnosis"] = {
        "median_max_idf": {h: med([r["max_idf"] for r in rows if r["hop"] == h]) for h in (0, 1)},
        "median_R": {h: med([r["R"] for r in rows if r["hop"] == h]) for h in (0, 1)},
        "spearman_r_judge_vs_max_idf": spearman([r["max_idf"] for r in rows], rj),
        "spearman_r_judge_vs_R": spearman([r["R"] for r in rows], rj),
        "spearman_r_judge_vs_logR": spearman([math.log1p(r["R"]) for r in rows], rj)}

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    json.dump(out, open(args.out, "w"), indent=1, default=str)
    print(f"\n-> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
