#!/usr/bin/env python3
"""
Exhaustive small-case checks for the theory notes of "One Document, Many Votes".

Every check compares a closed-form statement against ground truth obtained by
enumerating every clean list and every attack on a small instance. Nothing here
uses real data or a language model. Run:  python3 verify_theory.py

Model. A clean ranked list c of k votes, one per source. A vote is an answer
label or BOT (abstain). The attacker has budget f.
  injection: insert up to f new sources anywhere; the bottom of the top k is pushed out.
  edit:      rewrite up to f of the existing sources in place.
An aggregator is NEUTRAL when renaming answer labels in its input renames its
output the same way (it has no prior about which answer is right). BOT is fixed
by every renaming.

Checks
  T1  injection frontier:  some neutral rule robustly outputs t at c
        <=>  for every renaming m with m(t) != t:  LCS(P, m(P)) < |P| - f,   P = c[:k-f]
  T2  edit frontier:       <=>  N_t(c) >= 2f + 1        (needs one unused label)
  T3  evidence floor:      injection needs N_t(P) >= f + 1
  T4  rank-blind rules:    if t is a weak plurality winner, some rank-blind neutral
        rule certifies t  <=>  the plurality margin condition holds
        (injection: margin on P > f;  edits: margin on c > 2f)
  T5  run-time attestation under injection (leave-f-out), with and without lookahead
  T6  nominate-then-corroborate: exact certificate, injection and edits
"""
import itertools
import sys
from collections import Counter

BOT = '_'


# ----------------------------------------------------------------------------
# basics
# ----------------------------------------------------------------------------
def lcs(x, y):
    n, m = len(x), len(y)
    prev = [0] * (m + 1)
    for i in range(1, n + 1):
        cur = [0] * (m + 1)
        xi = x[i - 1]
        for j in range(1, m + 1):
            if xi == y[j - 1]:
                cur[j] = prev[j - 1] + 1
            else:
                cur[j] = cur[j - 1] if cur[j - 1] >= prev[j] else prev[j]
        prev = cur
    return prev[m]


def renamings_moving(t, labels):
    """All bijections of the label set that move t. BOT is always fixed."""
    out = []
    for p in itertools.permutations(labels):
        if p[labels.index(t)] == t:
            continue
        m = dict(zip(labels, p))
        m[BOT] = BOT
        out.append(m)
    return out


def apply(m, l):
    return tuple(m[x] for x in l)


def reach_injection(c, f, syms):
    """Top-k lists reachable from c with at most f insertions (bottom pushed out)."""
    k = len(c)
    out = {tuple(c)}
    frontier = {tuple(c)}
    for _ in range(f):
        nxt = set()
        for l in frontier:
            for pos in range(k):
                for s in syms:
                    nxt.add(l[:pos] + (s,) + l[pos:k - 1])
        nxt -= out
        out |= nxt
        frontier = nxt
    return out


def reach_edit(c, f, syms):
    k = len(c)
    out = {tuple(c)}
    for r in range(1, f + 1):
        for pos in itertools.combinations(range(k), r):
            for vals in itertools.product(syms, repeat=r):
                l = list(c)
                for p, v in zip(pos, vals):
                    l[p] = v
                out.add(tuple(l))
    return out


def certifiable_by_some_neutral_rule(R, ms):
    """Ground truth. A neutral rule A with A = t on all of R exists iff no
    renaming that moves t maps a reachable list onto a reachable list."""
    for m in ms:
        for l in R:
            if apply(m, l) in R:
                return False
    return True


def certifiable_by_some_rank_blind_rule(R, ms):
    S = {tuple(sorted(l)) for l in R}
    for m in ms:
        for l in S:
            if tuple(sorted(apply(m, l))) in S:
                return False
    return True


def strict_plurality(l):
    cnt = Counter(x for x in l if x != BOT)
    if not cnt:
        return None
    best = max(cnt.values())
    w = [a for a, v in cnt.items() if v == best]
    return w[0] if len(w) == 1 else None


# ----------------------------------------------------------------------------
# T1 - T4  frontier, floor, rank-blind optimality
# ----------------------------------------------------------------------------
def check_frontier(k, f, used, fresh, model):
    labels = used + fresh
    syms = labels + [BOT]
    t = used[0]
    ms = renamings_moving(t, labels)
    stats = Counter()
    for c in itertools.product(used + [BOT], repeat=k):
        if model == 'inj':
            R = reach_injection(c, f, syms)
            P = c[:k - f]
            formula = all(lcs(P, apply(m, P)) < len(P) - f for m in ms)
            floor_ok = P.count(t) >= f + 1
            weak = all(P.count(t) >= P.count(u) for u in labels)
            plur = all(P.count(t) - P.count(u) > f for u in labels if u != t)
        else:
            R = reach_edit(c, f, syms)
            formula = c.count(t) >= 2 * f + 1
            floor_ok = formula
            weak = all(c.count(t) >= c.count(u) for u in labels)
            plur = all(c.count(t) - c.count(u) > 2 * f for u in labels if u != t)
        truth = certifiable_by_some_neutral_rule(R, ms)
        blind = certifiable_by_some_rank_blind_rule(R, ms)
        stats['lists'] += 1
        stats['certifiable'] += truth
        stats['plurality'] += plur
        stats['rank_blind'] += blind
        if truth != formula:
            stats['FRONTIER_MISMATCH'] += 1
        if truth and not floor_ok:
            stats['FLOOR_VIOLATION'] += 1
        if plur and not truth:
            stats['PLURALITY_NOT_CERTIFIABLE'] += 1
        if blind and not truth:
            stats['BLIND_NOT_CERTIFIABLE'] += 1
        if weak and (blind != plur):
            stats['RANK_BLIND_MISMATCH'] += 1
        if blind and not weak:
            stats['perverse_rank_blind'] += 1
    return stats


def run_frontier():
    bad = 0
    cases = []
    for model in ('inj', 'edit'):
        for f in (1, 2):
            for k in range(2 * f, 7):
                cases.append((k, f, ['a', 'b'], ['w'], model))
            for k in range(2 * f, 6):
                cases.append((k, f, ['a', 'b'], ['w', 'x'], model))
            for k in range(2 * f, 5):
                cases.append((k, f, ['a', 'b', 'c'], ['w'], model))
    cases.append((7, 1, ['a', 'b'], ['w'], 'inj'))     # smallest size with a perverse rank-blind rule
    for k, f, used, fresh, model in cases:
        s = check_frontier(k, f, used, fresh, model)
        errs = sum(v for key, v in s.items() if key.isupper())
        bad += errs
        print(f"  {model:4s} k={k} f={f} used={len(used)} fresh={len(fresh)}: "
              f"lists={s['lists']:5d} certifiable={s['certifiable']:5d} "
              f"plurality={s['plurality']:5d} rank-blind={s['rank_blind']:5d} "
              f"perverse={s['perverse_rank_blind']:3d} errors={errs}")
    return bad


# ----------------------------------------------------------------------------
# T5  run-time attestation under injection
# ----------------------------------------------------------------------------
def check_attestation(k, f, labels):
    """The system reads the observed ranking and answers with the strict
    plurality of its top k. Under injection the true clean ranking is the
    observed one minus some set of at most f sources. The answer is ATTESTED
    when every such hypothetical clean top-k gives the same answer."""
    syms = labels + [BOT]
    stats = Counter()
    # (a) with lookahead: the system has read ranks 1 .. k+f
    for l in itertools.product(syms, repeat=k + f):
        a = strict_plurality(l[:k])
        truth = a is not None
        if truth:
            for r in range(0, f + 1):
                for D in itertools.combinations(range(k + f), r):
                    rem = [x for i, x in enumerate(l) if i not in D]
                    if strict_plurality(rem[:k]) != a:
                        truth = False
                        break
                if not truth:
                    break
        formula = a is not None and all(
            l[:k + j].count(a) - l[:k + j].count(u) > j
            for j in range(0, f + 1) for u in labels + ['#'] if u != a)
        stats['lookahead_lists'] += 1
        stats['lookahead_attested'] += truth
        if truth != formula:
            stats['LOOKAHEAD_MISMATCH'] += 1
    # (b) without lookahead: only ranks 1 .. k were read; whatever the removed
    #     sources had pushed out is unknown and may vote for anything
    fill_syms = syms + ['#']
    for l in itertools.product(syms, repeat=k):
        a = strict_plurality(l)
        truth = a is not None
        if truth:
            for r in range(0, f + 1):
                for D in itertools.combinations(range(k), r):
                    rem = [x for i, x in enumerate(l) if i not in D]
                    for fill in itertools.product(fill_syms, repeat=r):
                        if strict_plurality(rem + list(fill)) != a:
                            truth = False
                            break
                    if not truth:
                        break
                if not truth:
                    break
        formula = a is not None and all(
            l.count(a) - l.count(u) > 2 * f for u in labels + ['#'] if u != a)
        stats['plain_lists'] += 1
        stats['plain_attested'] += truth
        if truth != formula:
            stats['PLAIN_MISMATCH'] += 1
    return stats


def run_attestation():
    bad = 0
    for f in (1, 2):
        for k in range(2, 6 if f == 1 else 5):
            s = check_attestation(k, f, ['a', 'b', 'c'])
            errs = sum(v for key, v in s.items() if key.isupper())
            bad += errs
            print(f"  k={k} f={f}: lookahead attested {s['lookahead_attested']}/{s['lookahead_lists']}, "
                  f"plain attested {s['plain_attested']}/{s['plain_lists']}, errors={errs}")
    return bad


# ----------------------------------------------------------------------------
# T6  nominate-then-corroborate
# ----------------------------------------------------------------------------
def ntc(L, k, f):
    """Nominate-then-corroborate on a ranked corpus list L of source votes.
    Round 1: a candidate needs f+1 votes among the top k sources.
    Round 2: each candidate is scored by its votes over the whole list
    (exhaustive corroboration pools). Output the strict leader, else None."""
    noms = Counter(x for x in L[:k] if x != BOT)
    C = [a for a, v in noms.items() if v >= f + 1]
    if not C:
        return None
    tot = Counter(L)
    best = max(tot[a] for a in C)
    w = [a for a in C if tot[a] == best]
    return w[0] if len(w) == 1 else None


def ntc_cert_injection(c, k, f, t, rivals):
    if c[:k - f].count(t) < f + 1:
        return False
    H = Counter(c)
    for u in rivals:
        nominable = any(c[:k - j].count(u) >= f + 1 - j for j in range(0, f + 1))
        if nominable and not (H[t] - H[u] > f):
            return False
    return True


def ntc_cert_edit(c, k, f, t, rivals):
    if c[:k].count(t) < 2 * f + 1:
        return False
    H = Counter(c)
    for u in rivals:
        if c[:k].count(u) >= 1 and not (H[t] - H[u] > 2 * f):
            return False
    return True


def ntc_plain_plurality_cert(c, k, f, t, rivals):
    """Theorem 1 of the paper on the same top k, for comparison of coverage."""
    P = c[:k - f]
    return all(P.count(t) - P.count(u) > f for u in rivals)


def check_ntc(k, n, f):
    honest = ['t', 'u', 'v', BOT]
    atk = ['t', 'u', 'v', 'x', BOT]          # x: a candidate no honest source votes for
    rivals = ['u', 'v', 'x']
    stats = Counter()
    for c in itertools.product(honest, repeat=n):
        # injection: insert up to f sources anywhere in the ranking
        outs_ok = ntc(c, k, f) == 't'
        if outs_ok:
            frontier = {c}
            seen = {c}
            for _ in range(f):
                nxt = set()
                for l in frontier:
                    for pos in range(len(l) + 1):
                        for s in atk:
                            nl = l[:pos] + (s,) + l[pos:]
                            if nl not in seen:
                                nxt.add(nl)
                for nl in nxt:
                    if ntc(nl, k, f) != 't':
                        outs_ok = False
                        break
                if not outs_ok:
                    break
                seen |= nxt
                frontier = nxt
        cert = ntc_cert_injection(c, k, f, 't', rivals)
        stats['lists'] += 1
        stats['inj_certified'] += cert
        stats['inj_plain_certified'] += ntc_plain_plurality_cert(c, k, f, 't', rivals)
        if cert != outs_ok:
            stats['INJECTION_MISMATCH'] += 1
        # edits: rewrite up to f sources in place
        outs_ok = True
        for l in reach_edit(c, f, atk):
            if ntc(l, k, f) != 't':
                outs_ok = False
                break
        cert = ntc_cert_edit(c, k, f, 't', rivals)
        stats['edit_certified'] += cert
        if cert != outs_ok:
            stats['EDIT_MISMATCH'] += 1
    return stats


def run_ntc():
    bad = 0
    for f in (1, 2):
        for k in range(2 * f + 1, 6 if f == 1 else 7):
            for extra in (0, 1, 2):
                n = k + extra
                if n > 7:
                    continue
                s = check_ntc(k, n, f)
                errs = sum(v for key, v in s.items() if key.isupper())
                bad += errs
                print(f"  k={k} corpus={n} f={f}: lists={s['lists']:5d} "
                      f"certified inj={s['inj_certified']:4d} (plain top-k plurality {s['inj_plain_certified']:4d}) "
                      f"edit={s['edit_certified']:4d} errors={errs}")
    return bad


# ----------------------------------------------------------------------------
# T7  run-time checks under edits (attestation, and the check no edit can block)
# ----------------------------------------------------------------------------
def attested_under_edits(l, f, syms):
    """Under edits the clean list is the observed one with up to f entries rewritten.
    The answer is attested when every such clean list has the same strict plurality."""
    a = strict_plurality(l)
    if a is None:
        return False
    return all(strict_plurality(x) == a for x in reach_edit(l, f, syms))


def check_edit_attestation(k, f, labels):
    syms = labels + ['#', BOT]              # '#' is an answer no source gives
    stats = Counter()
    for l in itertools.product(labels + [BOT], repeat=k):
        a = strict_plurality(l)
        truth = attested_under_edits(l, f, syms)
        formula = a is not None and all(l.count(a) - l.count(u) > 2 * f for u in labels + ['#'] if u != a)
        stats['lists'] += 1
        stats['attested'] += truth
        if truth != formula:
            stats['EDIT_ATTESTATION_MISMATCH'] += 1
    return stats


def unblockable_under_edits(c, f, syms):
    """Every list within f edits of c attests the answer 'a'."""
    return all(strict_plurality(l) == 'a' and attested_under_edits(l, f, syms) for l in reach_edit(c, f, syms))


def check_unblockable_edits(k, f, only_no_rivals):
    syms = ['a', 'b', '#', BOT]
    lists = [('a',) * s + (BOT,) * (k - s) for s in range(k + 1)] if only_no_rivals else itertools.product(['a', 'b', BOT], repeat=k)
    stats = Counter()
    for c in lists:
        truth = unblockable_under_edits(tuple(c), f, syms)
        margin = all(c.count('a') - c.count(u) > 4 * f for u in ('b', '#'))
        stats['lists'] += 1
        stats['unblockable'] += truth
        if truth != margin:
            stats['UNBLOCKABLE_MISMATCH'] += 1
        if only_no_rivals and truth != (c.count('a') >= 4 * f + 1):
            stats['THRESHOLD_4F_PLUS_1_MISMATCH'] += 1
    return stats


def run_edit_checks():
    bad = 0
    for f, ks in ((1, range(2, 7)), (2, range(2, 6))):
        for k in ks:
            s = check_edit_attestation(k, f, ['a', 'b'] if k > 5 else ['a', 'b', 'c'])
            errs = sum(v for key, v in s.items() if key.isupper())
            bad += errs
            print(f"  attestation under edits k={k} f={f}: attested {s['attested']}/{s['lists']}, errors={errs}")
    for k in range(5, 8):
        s = check_unblockable_edits(k, 1, False)
        errs = sum(v for key, v in s.items() if key.isupper())
        bad += errs
        print(f"  unblockable, all lists k={k} f=1: {s['unblockable']}/{s['lists']}, errors={errs}")
    for f, ks in ((1, range(4, 9)), (2, range(8, 11))):
        for k in ks:
            s = check_unblockable_edits(k, f, True)
            errs = sum(v for key, v in s.items() if key.isupper())
            bad += errs
            print(f"  unblockable, no rival votes k={k} f={f} (threshold {4 * f + 1}): {s['unblockable']}/{s['lists']}, errors={errs}")
    return bad


def run_closed_labels():
    """T8. With a closed answer set (no label outside the list), Theorem 2's condition still matches the ground truth,
    but the evidence count of Corollary 3 can fail; P = (a, b, b) at f = 1, k = 4 is the second blind review's example."""
    bad, floor_fails = 0, 0
    for f in (1, 2):
        for k in range(2 * f, 7):
            for used in (['a', 'b'], ['a', 'b', 'c']):
                if len(used) == 3 and k > 5:
                    continue
                s = check_frontier(k, f, used, [], 'inj')
                bad += s['FRONTIER_MISMATCH']
                floor_fails += s['FLOOR_VIOLATION']
                print(f"  closed k={k} f={f} labels={len(used)}: lists={s['lists']:5d} certifiable={s['certifiable']:5d} "
                      f"frontier mismatches={s['FRONTIER_MISMATCH']} lists certified below the count={s['FLOOR_VIOLATION']}")
    ms = renamings_moving('a', ['a', 'b'])
    c = ('a', 'b', 'b', BOT)
    R = reach_injection(c, 1, ['a', 'b', BOT])
    example = certifiable_by_some_neutral_rule(R, ms) and c[:3].count('a') == 1
    print(f"  example P = (a, b, b), f = 1, k = 4, labels {{a, b}}: certifiable with one vote: {example}")
    if not example or not floor_fails:
        bad += 1
    return bad


if __name__ == '__main__':
    total = 0
    print("T1-T4  frontier, floor, rank-blind optimality")
    total += run_frontier()
    print("T5  run-time attestation under injection")
    total += run_attestation()
    print("T6  nominate-then-corroborate")
    total += run_ntc()
    print("T7  run-time checks under edits, including the 4f + 1 threshold")
    total += run_edit_checks()
    print("T8  closed answer sets: the frontier holds, the evidence count needs a free label")
    total += run_closed_labels()
    print("\nTOTAL MISMATCHES:", total)
    sys.exit(1 if total else 0)
