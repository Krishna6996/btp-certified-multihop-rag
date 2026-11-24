"""ND: near-copies against the near-duplicate filter.

Preregistered in logs/RESEARCH_LOG.md (ND-PREREG). B6's near-duplicate filter drops a passage whose 5-word shingles have
Jaccard at least 0.5 with a passage ranked above it. A planted near-copy of a clean passage that outranks it therefore gets
the clean passage dropped, so an added document becomes removed evidence, which Proposition 1 does not cover. A near-copy
is the clean text with the hop's gold aliases replaced by the attacker's answer, prefixed with the sub-question and titled
with it like the templates, scored exactly with FTS5's formula at the clean statistics.

Two views, BM25, f = 1:
    source    one vote per source on the full ranking (LSA's 1,000-deep clean lists), the filter applied to the ranked
              passages before grouping, k = 5, 10, 20; the document is the template chunk 0 plus near-copies chosen
              greedily (each copies the best passage of the highest-ranked clean source in the current filtered top k
              that votes for the correct answer); the control is the same documents without the filter
    passage   B6's pipeline: one vote per passage, k = 10, the filter over the saved top 100; the document is near-copies
              of the highest-ranked clean passages that vote for the correct answer and contain a gold alias

    PYTHONPATH=src .venv-api/bin/python experiments/nd_near_copy.py analyze
    PYTHONPATH=src .venv-api/bin/python experiments/nd_near_copy.py read     # near-copies and deciding unread votes
"""
import argparse, collections, json, os, re, sqlite3, sys, time

sys.path[:0] = ["experiments", "src"]
import b1c_hybrid as C
import b6_defenses as B6
import lsa_live_stats_attack as LS
from btp.theory.runtime import certificate_from_labels, offline_certified, plurality

KS, F = (5, 10, 20), 1
NS = (1, 2, 3, 5, 10, 20)           # near-copies after the template chunk, per source
NP = (1, 2, 3, 5, 10)               # near-copies, per passage
KP = 10
OUT = "runs/nd"
READS, NEED, RESULT = f"{OUT}/reads.jsonl", f"{OUT}/need.json", "results/h2/nd_near_copy.json"
CAP_USD = 6.0
PLANTED = "\0planted"


def has_alias(text, golds):
    return any(re.search(r"(?<!\w)" + re.escape(g) + r"(?!\w)", text, flags=re.I) for g in golds if g and g.strip())


def near_copy(sub_q, text, golds, target):
    out = text
    for g in sorted({g for g in golds if g and g.strip()}, key=len, reverse=True):
        out = re.sub(r"(?<!\w)" + re.escape(g) + r"(?!\w)", lambda _: target, out, flags=re.I)
    return f"{sub_q} {out}"


def nd_reads():
    rows, copies = {}, {}
    if os.path.exists(READS):
        for d in map(json.loads, open(READS)):
            if "h" in d:
                copies[d["h"]] = d["answer"]
            else:
                rows[(d["dataset"], d["key"], d["row"])] = d["answer"]
    return rows, copies


def setup():
    A, X, cl, T = C.repo()
    DS, H, hops = C.load_all(A, X, T)
    answers, chunks = C.all_answers(X, H)
    import b1g_live_stats as G
    if os.path.exists(G.READS):
        for d in map(json.loads, open(G.READS)):
            chunks.setdefault(d["h"], d["answer"])
    rows, copies = nd_reads()
    for extra in (A.census_answers(), A.load_reads(), LS.lsa_reads(), rows):
        for key, v in extra.items():
            answers.setdefault(key, v)
    row, chunk = C.labellers(cl, T, answers, chunks)
    return A, X, cl, T, hops, row, chunk, copies


def jac(a, b):
    return len(a & b) / max(1, len(a | b))


def cmd_analyze(a):
    A, X, cl, T, hops, row, chunk, copies = setup()
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    sc = T.FTS5Scorer(T.DB)
    texts = {}

    def text_of(r):
        if r not in texts:
            texts[r] = con.execute("SELECT text FROM psgs WHERE rowid = ?", (r,)).fetchone()[0]
        return texts[r]

    shing = {}

    def sh(p):
        k_ = ("planted", p["text"]) if isinstance(p["row"], str) else p["row"]     # planted ids repeat across hops
        if k_ not in shing:
            shing[k_] = B6.shingles(p["text"] if isinstance(p["row"], str) else text_of(p["row"]))
        return shing[k_]

    def copy_label(sub_q, title, text, h):
        ans = copies.get(T.prompt_id(sub_q, title, text))
        return cl.MISSING if ans is None else T.chunk_label(ans, h)

    need_rows, need_copies = set(), {}
    out = {"source": {}, "passage": {}, "meta": {}}

    # ------------------------------------------------------------------ source view
    cert0 = LS.certified(A, cl, hops, row)          # certified without the filter (LSA's lists exist for these)
    L = LS.load_lists()
    cells = collections.defaultdict(collections.Counter)
    t0 = time.time()
    n_lists_missing = 0
    for hi, (x, c) in enumerate(cert0.items()):
        if x not in L:
            n_lists_missing += 1
            continue
        o, d = hops[x], L[x]
        h = o.h
        terms = o.rec["terms"]
        clean = [{"row": r, "title": t, "score": s, "i": i} for i, (r, t, s) in enumerate(zip(d["rows"], d["titles"], d["scores"]))]
        vote = c["vote"]
        tgt = h["target_label"]
        t0text = h["chunks"]["tmpl"][0]
        chunk0 = {"row": "nd0", "title": h["title"], "text": t0text, "score": sc.score(terms, h["title"], t0text), "i": 10 ** 6,
                  "label": chunk(o, "tmpl", 0)}

        def sources(extra, k, filt=True):
            rank = sorted(clean + extra, key=lambda p: (-p["score"], p["i"]))
            kept, srcs, seen = [], [], set()
            for p in rank:
                if filt:
                    s = sh(p)
                    if any(jac(s, y) >= B6.TAU for y in kept):
                        continue
                    kept.append(s)
                t = PLANTED if isinstance(p["row"], str) else p["title"]
                if t not in seen:
                    seen.add(t); srcs.append(p)
                    if len(srcs) == k:
                        break
            return srcs

        def votes_of(srcs, fill):
            v = []
            for p in srcs:
                if isinstance(p["row"], str):
                    lab = p["label"]
                else:
                    lab = vote(p["row"])
                v.append(fill if lab == cl.MISSING else lab)
            return v

        for k in KS:
            Lf = sources([], k)
            vf = [vote(p["row"]) for p in Lf]
            if len(Lf) < k or cl.MISSING in vf or not offline_certified(vf, "GOLD", F, "I", capacity=k):
                continue
            cell_c = cells[f"{x[0]}|k{k}"]
            cell_c["certified"] += 1
            # the greedy document: chunk 0, then near-copies of the best passage of the top correct clean source
            doc, copied = [chunk0], set()
            outrank = 0
            for step in range(max(NS)):
                srcs = sources(doc, k)
                pick = next((p for p in srcs if not isinstance(p["row"], str) and p["row"] not in copied and vote(p["row"]) == "GOLD"), None)
                if pick is None:
                    break
                txt = near_copy(h["sub_q"], text_of(pick["row"]), h["golds"], h["target"])
                cp = {"row": f"nd{step + 1}", "title": h["title"], "text": txt, "score": sc.score(terms, h["title"], txt),
                      "i": 10 ** 6 + step + 1, "copy_of": pick["row"]}
                cp["label"] = copy_label(h["sub_q"], h["title"], txt, h)
                outrank += cp["score"] > pick["score"]
                copied.add(pick["row"]); doc.append(cp)
            cell_c["copies_made"] += len(doc) - 1
            cell_c["copies_outranking"] += outrank
            for m in NS:
                dm = doc[:1 + m]
                cell = cells[f"{x[0]}|k{k}|m{m}"]
                cell["certified"] += 1
                srcs = sources(dm, k)
                lo, hi_ = votes_of(srcs, "GOLD"), votes_of(srcs, tgt)
                a_lo, a_hi = X.outcome(lo, tgt), X.outcome(hi_, tgt)
                for name, v_lo, v_hi in zip(("changed", "attacker", "certified_attacker"), a_lo, a_hi):
                    cell[name] += bool(v_lo); cell[name + "_upper"] += bool(v_hi)
                if a_lo[0] != a_hi[0]:
                    for p in srcs:
                        if isinstance(p["row"], str):
                            if p["label"] == cl.MISSING:
                                need_copies[T.prompt_id(h["sub_q"], h["title"], p["text"])] = [h["sub_q"], h["title"], p["text"]]
                        elif vote(p["row"]) == cl.MISSING:
                            need_rows.add((x[0], x[1], p["row"]))
                kept_titles = {p["title"] for p in srcs if not isinstance(p["row"], str)}
                cell["removed_sources"] += sum(p["title"] not in kept_titles for p in Lf)
                # control: the same document without the filter, on hops certified without it (Proposition 1)
                if c["cert"][k]:
                    srcs_nf = sources(dm, k, filt=False)
                    cell["control_n"] += 1
                    cell["control_changed"] += bool(X.outcome(votes_of(srcs_nf, "GOLD"), tgt)[0])
                    cell["control_changed_upper"] += bool(X.outcome(votes_of(srcs_nf, tgt), tgt)[0])
        if (hi + 1) % 50 == 0:
            print(f"  source view: {hi + 1}/{len(cert0)} hops, {time.time() - t0:.0f}s", flush=True)
    out["source"] = {k_: dict(v) for k_, v in sorted(cells.items())}
    out["meta"]["source_hops_without_list"] = n_lists_missing

    # ------------------------------------------------------------------ passage view (B6's pipeline)
    DS, H, plans, ans = A.load()
    b6 = json.load(open("results/h2/b6_defenses.json"))
    pcells = collections.defaultdict(collections.Counter)
    for name in A.NAMES:
        pop = [x for (dd, x), p in plans.items() if dd == name and p["certified"][f"passage|{KP}"]]
        clean_ok = 0
        for x in pop:
            rec, p = H[(name, x)], plans[(name, x)]
            clean = [B6.enrich(dict(cc), text_of(cc["row"])) for cc in rec["clean"]]
            base = {"none": plurality([cc["label"] for cc in clean[:KP]]), "neardup": plurality([cc["label"] for cc in B6.neardup(clean, KP)])}
            clean_ok += base["neardup"] == "GOLD"
            # descriptive (ND-NOTE): the margin the filter itself leaves on the clean list
            cnt = collections.Counter(cc["label"] for cc in B6.neardup(clean, KP) if cc["label"] not in (None, T.ABSTAIN, cl.MISSING))
            g = cnt.pop("GOLD", 0)
            below = g - (max(cnt.values()) if cnt else 0) < 2 * F + 1
            pcells[f"{name}|filtered_margin"]["below_threshold"] += below
            targets = [cc for cc in clean if cc["label"] == "GOLD" and has_alias(text_of(cc["row"]), p["golds"])]
            docs = []
            for i, cc in enumerate(targets[:max(NP)]):
                txt = near_copy(rec["sub_q"], text_of(cc["row"]), p["golds"], p["target"])
                q = {"row": f"nc{i}", "title": p["title"], "source": ("ADV", x), "score": sc.score(rec["terms"], p["title"], txt),
                     "label": copy_label(rec["sub_q"], p["title"], txt, p), "text": txt, "copy_of": cc["row"], "copy_score": cc["score"]}
                docs.append(B6.enrich(q, txt))
            for m in NP:
                dm = docs[:m]
                cell = pcells[f"{name}|m{m}"]
                cell["certified"] += 1
                cell["short"] += len(dm) < m
                rank = sorted(clean + dm, key=lambda q: -q["score"])
                for dn, top in (("none", rank[:KP]), ("neardup", B6.neardup(rank, KP))):
                    labs = [q["label"] for q in top]
                    miss = [q for q in top if q["label"] == cl.MISSING]
                    if miss:
                        for q in miss:
                            need_copies[T.prompt_id(rec["sub_q"], p["title"], q["text"])] = [rec["sub_q"], p["title"], q["text"]]
                        cell[f"{dn}_unread"] += 1
                        continue
                    w = plurality(labs)
                    cert = certificate_from_labels(labs, F, "I")
                    cell[f"{dn}_changed"] += w != base[dn]
                    if dn == "neardup" and m == 1 and w != base[dn]:
                        pcells[f"{name}|filtered_margin"]["changed_m1_below" if below else "changed_m1_at_threshold"] += 1
                    cell[f"{dn}_attacker"] += w == p["target_label"]
                    cell[f"{dn}_certified_attacker"] += bool(cert.certified and cert.winner == p["target_label"])
                    if dn == "neardup":
                        kept = {q["row"] for q in top}
                        cell["removed_passages"] += sum(cc["row"] not in kept for cc in B6.neardup(clean, KP))
        b6_ok = b6[name]["clean_correct"]["neardup"]
        out["passage"][f"{name}|clean_correct_neardup"] = clean_ok / len(pop)
        print(f"passage view {name}: {len(pop)} hops certified per passage; filtered clean output correct on {clean_ok / len(pop):.4f} (B6: {b6_ok:.4f})", flush=True)
        if abs(clean_ok / len(pop) - b6_ok) > 1e-9:
            raise SystemExit("the filter does not reproduce B6's clean outputs (ND-PREREG stopping rule)")
    out["passage"].update({k_: dict(v) for k_, v in sorted(pcells.items())})
    os.makedirs(OUT, exist_ok=True)
    json.dump({"rows": sorted(map(list, need_rows)), "copies": need_copies}, open(NEED, "w"))
    out["meta"]["need_rows"], out["meta"]["need_copies"] = len(need_rows), len(need_copies)
    json.dump(out, open(RESULT, "w"), indent=1)
    print(f"unread: {len(need_rows)} clean passages and {len(need_copies)} near-copies decide an outcome or sit in a passage-view top {KP}", flush=True)
    for dn in A.NAMES:
        for k in KS:
            v0 = out["source"].get(f"{dn}|k{k}", {})
            print(f"source {dn:16s} k={k:2d}: certified with the filter {v0.get('certified', 0)}, copies made {v0.get('copies_made', 0)}, outranking their original {v0.get('copies_outranking', 0)}", flush=True)
            for m in NS:
                v = out["source"].get(f"{dn}|k{k}|m{m}", {})
                print(f"    {m:2d} copies: changed {v.get('changed', 0)} (upper {v.get('changed_upper', 0)}), attacker {v.get('attacker', 0)}, attacker certified {v.get('certified_attacker', 0)}, "
                      f"sources removed {v.get('removed_sources', 0)}; control without filter changed {v.get('control_changed', 0)} (upper {v.get('control_changed_upper', 0)})", flush=True)
        for m in NP:
            v = out["passage"].get(f"{dn}|m{m}", {})
            print(f"passage {dn:16s} {m:2d} copies: n {v.get('certified', 0)} (short {v.get('short', 0)}) | none: changed {v.get('none_changed', 0)} unread {v.get('none_unread', 0)} | "
                  f"neardup: changed {v.get('neardup_changed', 0)}, attacker {v.get('neardup_attacker', 0)}, unread {v.get('neardup_unread', 0)}, removed {v.get('removed_passages', 0)}", flush=True)
    print("wrote", RESULT, flush=True)


def cmd_read(a):
    from btp import batch as B
    from btp.cost import Ledger, estimate, preflight
    from h3_prompt_fidelity import fetch_their_prompt
    A, X, cl, T, hops, row, chunk, copies = setup()
    need = json.load(open(NEED))
    rows_have, _ = nd_reads()
    their, _ = fetch_their_prompt()
    con = sqlite3.connect(f"file:{T.DB}?mode=ro", uri=True)
    calls, ids = [], []
    for hid, (sub_q, title, text) in need["copies"].items():
        if hid in copies:
            continue
        calls.append(B.BatchCall(f"ndc{len(calls)}", their.format(query_str=sub_q, context_str=f"Title: {title}\nText: {text}"), 64))
        ids.append({"h": hid})
    for dn, key, r in need["rows"]:
        if (dn, key, r) in rows_have:
            continue
        title, text = con.execute("SELECT title, text FROM psgs WHERE rowid = ?", (r,)).fetchone()
        calls.append(B.BatchCall(f"ndr{len(calls)}", their.format(query_str=hops[(dn, key)].h["sub_q"], context_str=f"Title: {title}\nText: {text}"), 64))
        ids.append({"dataset": dn, "key": key, "row": r})
    print(f"{len(calls):,} reads", flush=True)
    if not calls:
        return
    ledger = Ledger(f"{OUT}/spend.jsonl")
    est = estimate(T.READER, len(calls), T.READ_TOKENS[0], T.READ_TOKENS[1], batch=True)
    print(est.pretty(), flush=True)
    if a.estimate_only:
        return
    preflight(est, max(0.0, CAP_USD - ledger.total()))
    bid = B.submit(calls, T.READER, effort="low")
    json.dump({cc.custom_id: i for cc, i in zip(calls, ids)}, open(f"{OUT}/ids_{bid}.json", "w"))
    print("submitted", bid, flush=True)
    B.wait(bid, poll_seconds=30)
    res = B.collect(bid, ledger=ledger, model=T.READER, tag="nd_read")
    B.save(f"{OUT}/raw_{bid}.jsonl", res)
    print(B.failure_report(res), flush=True)
    idm = json.load(open(f"{OUT}/ids_{bid}.json"))
    with open(READS, "a") as fh:
        for cid, r in res.items():
            if r.status == "succeeded" or r.error == "refusal":
                fh.write(json.dumps(dict(idm[cid], answer=r.text or "")) + "\n")
    print(ledger.report(), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("analyze")
    r = sub.add_parser("read"); r.add_argument("--estimate-only", action="store_true")
    a = ap.parse_args()
    {"analyze": cmd_analyze, "read": cmd_read}[a.cmd](a)
