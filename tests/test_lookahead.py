"""Lookahead runtime check (injection only): exactness, soundness, and the
coverage theorem stated in RESEARCH_LOG T1-PREREG."""
import os, random, sys
from itertools import combinations

import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from btp.theory.runtime import (lookahead_runtime_check, plurality, offline_certified,  # noqa: E402
                                certificate_from_labels, ABSTAIN)

LABELS = ["G", "G", "x", "y", ABSTAIN, ABSTAIN]


def brute(obs, k, f):
    obs = list(obs[:k + f])
    w = plurality(obs[:k])
    if w is None:
        return False, None
    for size in range(f + 1):
        for S in combinations(range(len(obs)), size):
            rest = [obs[i] for i in range(len(obs)) if i not in S][:k]
            if plurality(rest) != w:
                return False, w
    return True, w


def inject(clean, J):
    """J: list of (position, label); positions refer to the final observed list."""
    obs = list(clean)
    for p, x in sorted(J, key=lambda t: t[0]):
        obs.insert(p, x)
    return obs


def test_lookahead_equals_brute_force():
    rng = random.Random(11)
    for _ in range(6000):
        k = rng.randint(1, 9); f = rng.randint(1, 3)
        obs = [rng.choice(LABELS) for _ in range(k + f)]
        assert lookahead_runtime_check(obs, k, f) == brute(obs, k, f), (obs, k, f)


def test_lookahead_is_sound_under_injection():
    rng = random.Random(12)
    for _ in range(20000):
        k = rng.randint(1, 9); f = rng.randint(1, 3)
        clean = [rng.choice(LABELS) for _ in range(k + f + 2)]
        j = rng.randint(0, f)
        J = [(rng.randint(0, k + f), rng.choice(LABELS + ["z"])) for _ in range(j)]
        obs = inject(clean, J)
        ok, w = lookahead_runtime_check(obs, k, f)
        if ok:
            assert w == plurality(clean[:k]), (clean, J, k, f)


def test_lookahead_is_at_least_the_k_window_check():
    rng = random.Random(13)
    for _ in range(6000):
        k = rng.randint(1, 9); f = rng.randint(1, 3)
        obs = [rng.choice(LABELS) for _ in range(k + f)]
        kw = certificate_from_labels(obs[:k], f, "I")
        if kw.certified:
            assert lookahead_runtime_check(obs, k, f) == (True, kw.winner)


def test_robust_lookahead_coverage_equals_model_M_f1():
    """Derivation (i) at f = 1, by exhausting every single injection."""
    rng = random.Random(14)
    for _ in range(3000):
        k = rng.randint(1, 8)
        clean = [rng.choice(LABELS) for _ in range(k + 2)]
        cases = [[]] + [[(p, x)] for p in range(k + 1) for x in ["G", "x", "y", "z", ABSTAIN]]
        robust = all(lookahead_runtime_check(inject(clean, J), k, 1) == (True, "G") for J in cases)
        assert robust == offline_certified(clean[:k], "G", 1, "M"), (clean, k)


def test_robust_lookahead_coverage_equals_model_M_f2_small():
    rng = random.Random(15)
    labs = ["G", "x", "z", ABSTAIN]
    for _ in range(400):
        k = rng.randint(1, 5)
        clean = [rng.choice(["G", "G", "x", ABSTAIN]) for _ in range(k + 3)]
        cases = [[]] + [[(p, x)] for p in range(k + 2) for x in labs] + \
                [[(p, x), (q, y)] for p in range(k + 2) for q in range(p + 1, k + 2) for x in labs for y in labs]
        robust = all(lookahead_runtime_check(inject(clean, J), k, 2) == (True, "G") for J in cases)
        assert robust == offline_certified(clean[:k], "G", 2, "M"), (clean, k)


# ---------------------------------------------------------------------------
# A trusted vote the attacker cannot change
# ---------------------------------------------------------------------------
from btp.theory.runtime import anchored_certified, weighted_winner  # noqa: E402


def _attacks_edit(labels, f, labs):
    n = len(labels)
    for size in range(f + 1):
        for S in combinations(range(n), size):
            def rec(i, cur):
                if i == len(S):
                    yield list(cur); return
                for x in labs:
                    cur[S[i]] = x
                    yield from rec(i + 1, cur)
            yield from rec(0, list(labels))


def _attacks_inject(labels, f, labs):
    k = len(labels)
    yield list(labels)
    if f >= 1:
        for p in range(k):
            for x in labs:
                one = (labels[:p] + [x] + labels[p:])[:k]
                yield one
                if f >= 2:
                    for q in range(k):
                        for y in labs:
                            yield (one[:q] + [y] + one[q:])[:k]


def test_anchored_certificate_is_exact():
    rng = random.Random(21)
    for _ in range(2500):
        k = rng.randint(1, 5); f = rng.randint(1, 2); w = rng.randint(0, 3)
        labels = [rng.choice(["G", "G", "x", "y", ABSTAIN]) for _ in range(k)]
        memory = rng.choice(["G", "x", "z", ABSTAIN])
        labs = ["G", "x", "y", "z", "fresh", ABSTAIN]
        for model, attacks in (("M", _attacks_edit), ("I", _attacks_inject)):
            brute = all(weighted_winner(a, memory, w) == "G" for a in attacks(labels, f, labs))
            assert anchored_certified(labels, memory, w, "G", f, model) == brute, (labels, memory, w, f, model)


def test_anchored_with_zero_weight_is_the_plain_certificate():
    rng = random.Random(22)
    for _ in range(4000):
        k = rng.randint(1, 10); f = rng.randint(1, 3)
        labels = [rng.choice(["G", "G", "x", "y", ABSTAIN]) for _ in range(k)]
        for model in ("I", "M"):
            assert anchored_certified(labels, rng.choice(["G", "x", ABSTAIN]), 0, "G", f, model) == offline_certified(labels, "G", f, model)


# ---------------------------------------------------------------------------
# Injection when the list can be shorter than k (found by the T4 attack)
# ---------------------------------------------------------------------------
def _attacks(labels, f, k, universe):
    """Every way to insert f labels at any ranks, keeping the top k."""
    from itertools import combinations, product
    n = len(labels) + f
    for pos in combinations(range(n), f):
        for vals in product(universe, repeat=f):
            out, it, iv = [], iter(labels), iter(vals)
            for i in range(n):
                out.append(next(iv) if i in pos else next(it))
            yield out[:k]


@pytest.mark.parametrize("k", [3, 4, 5, 6])
@pytest.mark.parametrize("f", [1, 2])
def test_injection_with_capacity_is_exact_on_short_lists(k, f):
    from itertools import product
    from btp.theory.runtime import offline_certified, plurality
    alphabet = ["t", "u", None]
    universe = ["t", "u", "v", None]               # v is a label no clean passage holds
    for L in range(0, k + 1):
        for labels in product(alphabet, repeat=L):
            labels = list(labels)
            holds = plurality(labels[:k]) == "t" and all(plurality(a) == "t" for a in _attacks(labels, f, k, universe))
            assert offline_certified(labels, "t", f, "I", capacity=k) == holds, (labels, k, f)


def test_old_rule_over_certifies_a_short_list():
    from btp.theory.runtime import offline_certified, plurality
    labels = ["t", "t", "t", "u", "u"]             # 5 sources, k = 10: nothing is ejected
    assert offline_certified(labels, "t", 1, "I") is True
    assert offline_certified(labels, "t", 1, "I", capacity=10) is False
    assert plurality(["u"] + labels) is None       # the attack that the old rule missed


# ---------------------------------------------------------------------------
# THEORY Proposition 4: a single document with enough top-ranked chunks
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("k", [2, 3, 4, 5, 6, 7])
def test_proposition_4_forced_outcomes_and_tightness(k):
    from itertools import product
    from btp.theory.runtime import plurality, certificate_from_labels
    F = 1
    a_m, b_m, c_m = -(-k // 2), k // 2 + 1, k // 2 + F + 1
    alphabet = ["g", "x", None]
    for clean in product(alphabet, repeat=k):
        for m in range(0, k + 1):
            votes = ["u"] * m + list(clean[: k - m])
            w = plurality(votes)
            if m >= a_m:
                assert w != "g"
            if m >= b_m:
                assert w == "u"
            if m >= c_m:
                c = certificate_from_labels(votes, F, "I")
                assert c.certified and c.winner == "u"
    def outcome(m):
        return ["u"] * m + ["g"] * (k - m)
    if a_m >= 1:
        assert plurality(outcome(a_m - 1)) == "g"
    assert plurality(outcome(b_m - 1)) != "u"
    if c_m - 1 <= k:
        assert not (certificate_from_labels(outcome(c_m - 1), F, "I").certified and certificate_from_labels(outcome(c_m - 1), F, "I").winner == "u")
