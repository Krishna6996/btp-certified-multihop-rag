"""A1: one vote per source is safe only when sources are collected from the full ranking.

Theorem 1 ranges over L, the distinct sources of the full clean ranking. These tests check
both directions: collecting the first k sources from the full ranking survives a planted
document of any length at any ranks, and collecting them from a fixed top-N pool does not.
"""
import random

from btp.theory.runtime import offline_certified, plurality


def first_sources(ranked, k):
    seen, votes = set(), []
    for source, label in ranked:
        if source not in seen:
            seen.add(source)
            votes.append(label)
            if len(votes) == k:
                break
    return votes


def plant(clean, chunks, rng):
    """Insert planted chunks at random ranks, keeping the clean order."""
    out = list(clean)
    for c in chunks:
        out.insert(rng.randint(0, len(out)), c)
    return out


def test_full_ranking_survives_a_document_of_any_length():
    rng = random.Random(20261122)
    checked = 0
    for _ in range(20000):
        k = rng.choice((3, 4, 5, 6, 7, 8, 10))
        f = rng.choice((1, 1, 2))
        n = rng.randint(1, k + 4)
        clean = [(f"s{i}", rng.choice("tttttuv-")) for i in range(n)]
        if not offline_certified([x for _, x in clean[:k]], "t", f, "I", capacity=k):
            continue
        checked += 1
        ranked = clean
        for d in range(rng.randint(1, f)):
            label = rng.choice("uvw")
            ranked = plant(ranked, [(f"adv{d}", label)] * rng.choice((1, 2, 5, 20, 150)), rng)
        assert plurality(first_sources(ranked, k)) == "t"
    assert checked > 1000


def test_pool_is_crowded_out_by_a_long_document():
    clean = [(f"s{i}", "t") for i in range(120)]
    assert offline_certified([x for _, x in clean[:10]], "t", 1, "I", capacity=10)
    ranked = [("adv", "u")] * 100 + clean                   # 100 chunks outrank every clean passage
    assert plurality(first_sources(ranked[:100], 10)) == "u"     # top-100 pool, then group by source
    assert plurality(first_sources(ranked, 10)) == "t"           # group the full ranking


def test_pool_survives_when_clean_sources_remain():
    clean = [(f"s{i}", "t") for i in range(120)]
    ranked = [("adv", "u")] * 20 + clean
    assert plurality(first_sources(ranked[:100], 10)) == "t"
