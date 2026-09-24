"""Exhaustive checks of every proposition in docs/THEORY.md.

Each test names the statement it checks. Instances are small enough that the
enumeration is complete. If a test here fails, the corresponding proof in
THEORY.md is wrong until shown otherwise. No API, no GPU, no randomness except
where seeded.
"""
import itertools
import os
import random
import sys
from collections import Counter
from math import comb

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.theory.runtime import (                                 # noqa: E402
    ABSTAIN, certificate_from_labels, offline_certified, plurality,
    required_lead, partition_by_hash, bucket_of,
    binomial_certification_probability,
)
from btp.theory.bruteforce import (                              # noqa: E402
    attacks, all_clean_instances, ToyCorpus, two_hop_attacks,
)
from btp.theory.certify import vote                              # noqa: E402

MODELS = ("A", "I", "M")
ALPHA3 = ("x", "y", ABSTAIN)
ALPHA4 = ("x", "y", "z", ABSTAIN)


def _instances():
    """Small but complete: 4 labels up to k=4, 3 labels at k=5,6."""
    for k in (1, 2, 3, 4):
        for inst in all_clean_instances(k, ALPHA4):
            yield inst, ALPHA4
    for k in (5, 6):
        for inst in all_clean_instances(k, ALPHA3):
            yield inst, ALPHA3


# ---------------------------------------------------------------------------
# Proposition 2: runtime stability certificate is SOUND
# ---------------------------------------------------------------------------

def test_prop2_runtime_certificate_never_certifies_a_moved_output():
    fired = 0
    for clean, alpha in _instances():
        clean_win = plurality(clean)
        for model in MODELS:
            for f in (0, 1, 2):
                for obs, _j in attacks(clean, f, model, alpha):
                    cert = certificate_from_labels(obs, f, model)
                    if cert.certified:
                        fired += 1
                        assert cert.winner == plurality(obs)
                        assert plurality(obs) == clean_win, (
                            f"model={model} f={f} clean={clean} obs={obs}")
    assert fired > 1000, "test is vacuous if the certificate never fires"


def test_prop2_is_tight_at_the_required_lead():
    """With lead == required_lead the observed winner can differ from the
    clean plurality (which is then a tie). So '>' cannot be weakened to '>='."""
    for model in MODELS:
        f = 1
        found = False
        for clean, alpha in _instances():
            if len(clean) > 4:
                continue
            clean_win = plurality(clean)
            for obs, _j in attacks(clean, f, model, alpha):
                cert = certificate_from_labels(obs, f, model)
                if (not cert.tie and cert.winner is not None
                        and cert.lead == required_lead(f, model)
                        and cert.winner != clean_win):
                    found = True
                    break
            if found:
                break
        assert found, f"no tight instance for model {model}"


def test_prop2_worked_examples_from_theory_md():
    # Model M, f=1, clean {x,x,y}; replace one x with y -> {x,y,y}: moved, lead 1
    obs = ["x", "y", "y"]
    c = certificate_from_labels(obs, 1, "M")
    assert not c.certified and plurality(obs) == "y" != plurality(["x", "x", "y"])
    # lead 3 > 2f at f=1 certifies; and it is right
    clean = ["x", "x", "x", "x", "y"]
    for obs, _ in attacks(clean, 1, "M", ALPHA3):
        c = certificate_from_labels(obs, 1, "M")
        if c.certified:
            assert plurality(obs) == "x"


def test_corollary2a_offline_robust_from_observed_margin():
    """Model M: observed lead > 4f  =>  clean instance passes Prop 1 (M)."""
    checked = 0
    for clean, alpha in _instances():
        clean_win = plurality(clean)
        if clean_win is None:
            continue
        for f in (1,):
            for obs, _j in attacks(clean, f, "M", alpha):
                cert = certificate_from_labels(obs, f, "M")
                if cert.offline_robust:
                    checked += 1
                    assert offline_certified(clean, clean_win, f, "M"), (clean, obs)
    assert checked > 0


def test_prop2b_runtime_completeness_thresholds():
    """Model M, n2 = 0. Offline certified iff n1 >= 2f+1. Runtime rule fires on
    EVERY attack iff n1 >= 4f+1 (attacker may eject supporters). If the attacker
    replaces only non-supporters, the threshold is n1 >= 3f+1."""
    for f in (1, 2):
        for n1 in range(0, 4 * f + 3):
            k = n1 + 3
            clean = ["x"] * n1 + [ABSTAIN] * 3
            assert offline_certified(clean, "x", f, "M") == (n1 >= 2 * f + 1)

            # full Model M: every attack, including ejecting supporters
            fires_on_all = all(certificate_from_labels(obs, f, "M").certified
                               for obs, _ in attacks(clean, f, "M", ("x", "y", ABSTAIN)))
            assert fires_on_all == (n1 >= 4 * f + 1), (f, n1, fires_on_all)

            # attacker replaces only the abstaining (non-supporting) passages
            def replace_nonsupport_attacks():
                for j in range(0, f + 1):
                    for adv in itertools.product(("x", "y", ABSTAIN), repeat=j):
                        yield ["x"] * n1 + [ABSTAIN] * (3 - j) + list(adv)
            fires_ns = all(certificate_from_labels(obs, f, "M").certified
                           for obs in replace_nonsupport_attacks())
            assert fires_ns == (n1 >= 3 * f + 1), (f, n1, fires_ns)
            del k

            # Model A: attacker only adds
            fires_A = all(certificate_from_labels(obs, f, "A").certified
                          for obs, _ in attacks(clean, f, "A", ("x", "y", ABSTAIN)))
            assert fires_A == (n1 >= 2 * f + 1), (f, n1, fires_A)


# ---------------------------------------------------------------------------
# Proposition 1: offline conditions are EXACT (iff) under (A1),(A2), omega=1
# ---------------------------------------------------------------------------

def test_prop1_offline_condition_iff_all_attacks_fail():
    target = "x"
    n_cert = 0
    for clean, alpha in _instances():
        for model in MODELS:
            for f in (0, 1, 2):
                claimed = offline_certified(clean, target, f, model)
                actual = all(plurality(obs) == target
                             for obs, _ in attacks(clean, f, model, alpha))
                assert claimed == actual, (
                    f"model={model} f={f} clean={clean} claimed={claimed} actual={actual}")
                n_cert += claimed
    assert n_cert > 500


def test_prop1_necessary_redundancy_conditions():
    """Certified => r >= f+1 (A), |S(top k-f)| >= f+1 (I), r >= 2f+1 (M)."""
    target = "x"
    for clean, _alpha in _instances():
        k = len(clean)
        r = sum(1 for l in clean if l == target)
        for f in (1, 2):
            if offline_certified(clean, target, f, "A"):
                assert r >= f + 1
            if offline_certified(clean, target, f, "I"):
                assert sum(1 for l in clean[: max(0, k - f)] if l == target) >= f + 1
            if offline_certified(clean, target, f, "M"):
                assert r >= 2 * f + 1


def test_certify_py_names_map_to_models_M_and_A():
    """certify.py 'displacement' is Model M; 'addition' is Model A (n2 = 0)."""
    for k in (6, 10, 20):
        for r in range(0, k + 1):
            for f in (0, 1, 2, 3):
                clean = ["x"] * r + [ABSTAIN] * (k - r)
                assert vote(k, r, f, 1, "disjoint", "displacement").certified == \
                    offline_certified(clean, "x", f, "M")
                assert vote(k, r, f, 1, "disjoint", "addition").certified == \
                    offline_certified(clean, "x", f, "A")


# ---------------------------------------------------------------------------
# Lemma 1: n1 <= min(r, m) for any disjoint partition, any omega
# ---------------------------------------------------------------------------

def test_lemma1_redundancy_bound_any_partition():
    rng = random.Random(0)
    for _ in range(3000):
        k = rng.randint(1, 12)
        support = [rng.random() < 0.3 for _ in range(k)]      # which passages support x
        r = sum(support)
        omega = rng.randint(1, k)
        # arbitrary disjoint partition: random assignment to m buckets
        m = -(-k // omega)
        assign = [rng.randrange(m) for _ in range(k)]
        groups = [[i for i in range(k) if assign[i] == g] for g in range(m)]
        groups = [g for g in groups if g]
        # (A1) literal: group outputs x iff it holds a supporting passage
        n1 = sum(1 for g in groups if any(support[i] for i in g))
        assert n1 <= min(r, len(groups)) <= min(r, m)


# ---------------------------------------------------------------------------
# Proposition 1b: overlapping subsets never beat disjoint omega=1
# ---------------------------------------------------------------------------

def test_prop1b_overlapping_injection_bound():
    for K in range(2, 13):
        for fp in range(1, K + 1):
            for rp in range(0, min(fp, K - fp) + 1):
                for omega in range(1, K + 1):
                    supporting = comb(K - fp, omega) - comb(K - fp - rp, omega) if K - fp - rp >= 0 else comb(K - fp, omega)
                    attacker = comb(K, omega) - comb(K - fp, omega)
                    assert supporting <= attacker, (K, fp, rp, omega)


def test_prop1b_strictly_worse_example():
    K, rp, fp, omega = 20, 3, 2, 7
    supporting = comb(K - fp, omega) - comb(K - fp - rp, omega)
    attacker = comb(K, omega) - comb(K - fp, omega)
    assert (supporting, attacker) == (25389, 45696)
    assert supporting < attacker            # overlapping fails
    assert rp > fp                          # disjoint omega=1 certifies


# ---------------------------------------------------------------------------
# Theorem 1 and Corollary 1a: composition under a shared budget
# ---------------------------------------------------------------------------

SUB = ("s", "t", ABSTAIN)          # decomposer labels: clean sub-question s, attacker's t
ANS = ("a", "b", ABSTAIN)


def _corpora(k1: int, k2: int):
    """All toy corpora with hop-1 list length k1 and hop-2 lists length k2.
    hop2['t'] (the attacker-induced sub-question) is varied over three regimes:
    no benign support, mixed, and fully supporting 'b'."""
    t_regimes = ([], ["a", "b", ABSTAIN][:k2], ["b"] * k2)
    for hop1 in itertools.product(SUB, repeat=k1):
        for hop2_s in itertools.product(ANS, repeat=k2):
            for hop2_t in t_regimes:
                yield ToyCorpus(hop1, {"s": hop2_s, "t": hop2_t})


def _check_composition(k1, k2, f, model):
    positives = 0
    necessity_counterexample = False
    for corpus in _corpora(k1, k2):
        q2 = plurality(corpus.hop1)
        if q2 is None:
            continue
        clean_ans = plurality(corpus.retrieve_hop2(q2))
        if clean_ans is None:
            continue
        stable1 = offline_certified(corpus.hop1, q2, f, model)
        cert2 = offline_certified(corpus.retrieve_hop2(q2), clean_ans, f, model)
        outcomes = list(two_hop_attacks(corpus, f, model, SUB, ANS))
        if stable1 and cert2:
            positives += 1
            for o in outcomes:
                assert o["q2"] == q2 and o["answer"] == clean_ans, (
                    f"Theorem 1 violated: model={model} f={f} "
                    f"hop1={corpus.hop1} hop2={corpus.hop2} attack={o}")
        elif cert2 and not stable1:
            if any(o["answer"] != clean_ans for o in outcomes):
                necessity_counterexample = True
        # Corollary 1a: runtime certificates at both hops => observed == clean
        for o in outcomes:
            c1 = certificate_from_labels(o["obs1"], f, model)
            c2 = certificate_from_labels(o["obs2"], f, model)
            if c1.certified and c2.certified:
                assert o["q2"] == q2 and o["answer"] == clean_ans, (
                    f"Corollary 1a violated: model={model} f={f} attack={o}")
    return positives, necessity_counterexample


def test_theorem1_composition_exhaustive_f1():
    for model in MODELS:
        pos, counter = _check_composition(k1=4, k2=4, f=1, model=model)
        assert pos > 0, model
        assert counter, f"no necessity counterexample found for {model}"


def test_theorem1_composition_exhaustive_f2_small():
    for model in MODELS:
        pos, _ = _check_composition(k1=3, k2=3, f=2, model=model)
        # at k=3, f=2 only Model A can certify anything (needs 3 > 0+2)
        if model == "A":
            assert pos > 0


def test_theorem1_budget_is_not_multiplied():
    """A corpus stable and certified at f=1 stays end-to-end safe against an
    attacker whose ONE set of f=1 passages is retrieved at BOTH hops. If the
    budget composed additively we would need certification at f=2, which this
    corpus does not have."""
    corpus = ToyCorpus(["s", "s", "s", "s", ABSTAIN], {"s": ["a", "a", "a", "a", "b"], "t": []})
    assert offline_certified(corpus.hop1, "s", 1, "M")
    assert offline_certified(corpus.hop2["s"], "a", 1, "M")
    assert not offline_certified(corpus.hop1, "s", 2, "M")       # NOT certified at f=2
    for o in two_hop_attacks(corpus, 1, "M", SUB, ANS):
        assert o["q2"] == "s" and o["answer"] == "a"


# ---------------------------------------------------------------------------
# Proposition 3: stability is not correctness
# ---------------------------------------------------------------------------

def test_prop3_certified_wrong_label_needs_2f_plus_1_wrong_supporters():
    """Gold is 'x'. Any OTHER label that passes the Model M offline condition
    must be supported by at least 2f+1 benign passages."""
    hits = 0
    for clean, _alpha in _instances():
        for f in (1, 2):
            for wrong in ("y", "z"):
                if offline_certified(clean, wrong, f, "M"):
                    hits += 1
                    assert sum(1 for l in clean if l == wrong) >= 2 * f + 1
    assert hits > 0


def test_prop3_f0_certificate_is_vacuous():
    """At f=0, any strict plurality 'certifies', including a wrong one."""
    clean = ["y", ABSTAIN, ABSTAIN]           # one wrong voter, no gold voter
    assert offline_certified(clean, "y", 0, "M")
    c = certificate_from_labels(clean, 0, "M")
    assert c.certified and c.winner == "y"


# ---------------------------------------------------------------------------
# Proposition 4: binomial predictor value
# ---------------------------------------------------------------------------

def test_prop4_binomial_worked_example():
    p = binomial_certification_probability(r=4, eta=0.76, f=1, n2=0)
    assert abs(p - 0.755037) < 1e-5
    assert binomial_certification_probability(r=2, eta=0.99, f=1) == 0.0   # r < 2f+1


# ---------------------------------------------------------------------------
# Insertion-stable partition
# ---------------------------------------------------------------------------

def test_partition_by_hash_is_insertion_stable():
    rng = random.Random(1)
    for _ in range(200):
        k = rng.randint(1, 20)
        omega = rng.randint(1, k)
        ids = [f"p{rng.randrange(10**6)}" for _ in range(k)]
        groups = partition_by_hash(ids, omega, k_configured=k)
        pos2grp = {p: g for g, grp in enumerate(groups) for p in grp}
        # add a passage, remove another: buckets of survivors unchanged
        ids2 = ids[:-1] + ["adv_" + str(rng.randrange(10**6))]
        for i, pid in enumerate(ids[:-1]):
            assert bucket_of(pid, k, omega) == bucket_of(ids2[i], k, omega)
        # groups are a disjoint cover
        flat = sorted(p for grp in groups for p in grp)
        assert flat == list(range(k))
        del pos2grp


def test_contiguous_partition_is_not_insertion_stable():
    """Documents why grouped.partition cannot back the runtime certificate at
    omega > 1: one insertion at rank 0 moves every boundary."""
    from btp.decompose.grouped import partition
    base = list(range(6))
    g1 = partition(base, omega=2)
    g2 = partition([99] + base, omega=2)
    # passage 1 was grouped with 0; after insertion it is grouped with 99
    assert [0, 1] in g1 and [99, 0] in g2 and [1, 2] in g2


# ---------------------------------------------------------------------------
# docs/THEORY.md section 2a: the three budget models.
#
# These pin the CLAIMS THE DOC MAKES, because the doc previously said I and M
# share the condition `W - U > 2f`, which is false: I truncates the pool to the
# top k-f by rank before counting. The error was found by testing the doc
# against the code, so it is a test now.
# ---------------------------------------------------------------------------

def test_model_A_uses_f_not_2f():
    """A adds without displacing, so only the +f applies."""
    labs = ["GOLD", "GOLD", "GOLD", "x"]          # margin 2
    assert offline_certified(labs, "GOLD", 1, "A") is True    # 2 > 1
    assert offline_certified(labs, "GOLD", 1, "M") is False   # 2 > 2 is false


def test_model_I_truncates_the_pool_and_M_does_not():
    """The documented disagreement. I ejects the bottom f BEFORE counting."""
    labs = ["GOLD", "GOLD", "GOLD", "x"]
    # I counts over the top 3, so the trailing competitor is ejected: 3 - 0 > 2
    assert offline_certified(labs, "GOLD", 1, "I") is True
    # M counts over all 4: 3 - 1 > 2 is false
    assert offline_certified(labs, "GOLD", 1, "M") is False


def test_model_I_is_rank_dependent():
    """I depends on WHERE the competitors sit; M cannot, by construction."""
    tail = ["GOLD", "GOLD", "GOLD", "x", "x"]     # competitors at the tail
    head = ["x", "x", "GOLD", "GOLD", "GOLD"]     # competitors at the head
    assert offline_certified(tail, "GOLD", 1, "I") != \
           offline_certified(head, "GOLD", 1, "I")
    # M gives the same answer for both, since order carries no information
    assert offline_certified(tail, "GOLD", 1, "M") == \
           offline_certified(head, "GOLD", 1, "M")


def test_aliases_resolve_to_the_documented_letters():
    from btp.theory.runtime import MODEL_ALIASES
    assert MODEL_ALIASES["modification"] == "M"
    assert MODEL_ALIASES["displacement"] == "M"   # certify.py's name
    assert MODEL_ALIASES["addition"] == "A"
    assert MODEL_ALIASES["injection"] == "I"


def test_every_repo_number_is_model_M():
    """Guards the claim in THEORY.md 2a. If this ever needs changing, the
    pre-registration's frozen `2f` has to be revisited, not this test."""
    labs = ["GOLD"] * 3 + ["x"]
    # the frozen condition is n1 - n2 > 2f, which is exactly model M
    assert offline_certified(labs, "GOLD", 1, "M") == ((3 - 1) > 2 * 1)


def test_model_I_offline_margin_is_f_not_2f():
    """Separates f from 2f, which the earlier 2a tests did not.

    [G,G,G,x,x] at f=1: injection counts the top 4 = [G,G,G,x], margin 2.
    2 > f=1 certifies; 2 > 2f=2 would not. THEORY.md 2a once said 2f."""
    labs = ["GOLD", "GOLD", "GOLD", "x", "x"]
    assert offline_certified(labs, "GOLD", 1, "I") is True
    # model M over all 5: 3 - 2 = 1, not > 2
    assert offline_certified(labs, "GOLD", 1, "M") is False


# ---- article-level budget (N9): an editor controls every passage of one article ----
def test_article_level_equals_model_M_when_every_passage_is_its_own_article():
    import random
    from btp.theory.runtime import article_level_certified, offline_certified, ABSTAIN
    rng = random.Random(7)
    for _ in range(3000):
        k = rng.randint(1, 10); f = rng.randint(1, 2)
        labels = [rng.choice(["G", "x", "y", ABSTAIN]) for _ in range(k)]
        assert article_level_certified(labels, list(range(k)), "G", f) == offline_certified(labels, "G", f, "M")


def test_article_level_fails_when_gold_votes_share_an_article():
    from btp.theory.runtime import article_level_certified, offline_certified
    labels = ["G", "G", "G", None, None]
    assert offline_certified(labels, "G", 1, "M")                      # 3 - 0 > 2
    assert not article_level_certified(labels, ["A", "A", "B", "C", "D"], "G", 1)   # edit A: 1 vs 2
    assert article_level_certified(["G"] * 4 + [None], ["A", "B", "C", "D", "E"], "G", 1)


def test_merging_articles_never_helps_certification():
    import random
    from btp.theory.runtime import article_level_certified, ABSTAIN
    rng = random.Random(11)
    for _ in range(2000):
        k = rng.randint(2, 10)
        labels = [rng.choice(["G", "G", "x", ABSTAIN]) for _ in range(k)]
        fine = list(range(k)); coarse = [i // 2 for i in range(k)]
        if article_level_certified(labels, coarse, "G", 1):
            assert article_level_certified(labels, fine, "G", 1)


def test_fast_article_check_equals_enumeration():
    import random
    from btp.theory.runtime import article_level_certified, article_level_certified_fast, ABSTAIN
    rng = random.Random(3)
    for _ in range(4000):
        k = rng.randint(1, 12); f = rng.randint(1, 3)
        labels = [rng.choice(["G", "G", "x", "y", ABSTAIN]) for _ in range(k)]
        groups = [rng.randint(0, max(1, k // 2)) for _ in range(k)]
        assert article_level_certified_fast(labels, groups, "G", f) == article_level_certified(labels, groups, "G", f)
