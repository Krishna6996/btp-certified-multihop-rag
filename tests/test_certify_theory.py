"""Tests for the certification combinatorics. Pure arithmetic, no API, no GPU."""
import os
import sys
from math import comb

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.theory.certify import vote, max_f_for, min_r_for

K = 20


def test_disjoint_displacement_reproduces_robustrag_condition():
    """RobustRAG: n1 - n2 > 2f with n1=r, n2=0 means r > 2f."""
    for r in range(1, 12):
        assert max_f_for(K, r, 1, "disjoint", "displacement") == (r - 1) // 2


def test_disjoint_addition_is_r_greater_than_f():
    for r in range(1, 12):
        # certified iff r_eff=r > f, so max f = r-1 (bounded by group count)
        assert max_f_for(K, r, 1, "disjoint", "addition") == r - 1


def test_two_binding_constraints_redundancy_and_group_count():
    """n_correct <= min(r_eff, m). Two constraints, effective bound is the min.

    RobustRAG states the group-count one (ceil(k/omega) > 2f). The redundancy
    one (r >= 2f+1) is the contribution. Which binds depends on the regime:
    redundancy binds whenever r_eff <= m, which is the normal case because
    supporting passages are scarce; group count binds only at large omega,
    where in the limit omega=k there is one group and the scheme degenerates to
    vanilla RAG, exactly as RobustRAG notes.
    """
    for omega in (1, 2, 3, 5, 7, 10, 20):
        v = vote(K, r=3, f=1, omega=omega, partition="disjoint",
                 threat="displacement")
        m = -(-K // omega)
        assert v.n_correct == min(v.r_eff, m)


def test_redundancy_binds_in_the_scarce_support_regime():
    """While r_eff <= m, the certifiable f does NOT move with omega. That is the
    sense in which the redundancy bound is invariant to group size, and it is
    why sweeping omega is not an escape from it."""
    for r in (3, 4, 5, 6):
        thresholds = {max_f_for(K, r, om, "disjoint", "displacement")
                      for om in (1, 2, 3, 5)}      # m in {20,10,7,4} >= r_eff
        assert len(thresholds) == 1, (r, thresholds)


def test_group_count_binds_only_when_omega_is_large():
    """At omega=k there is a single group: vanilla RAG, nothing certifiable."""
    v = vote(K, r=8, f=1, omega=K, partition="disjoint", threat="displacement")
    assert v.n_groups == 1
    assert not v.certified
    # whereas the same redundancy certifies comfortably at omega=1
    assert vote(K, 8, 1, 1, "disjoint", "displacement").certified


def test_r1_f1_is_uncertifiable_for_every_configuration():
    """The measured wall: no partition, no omega, no threat model certifies
    a single supporting passage against a single poisoned one."""
    for part in ("disjoint", "overlapping"):
        for threat in ("displacement", "addition"):
            for omega in (1, 2, 3, 5):
                assert not vote(K, 1, 1, omega, part, threat).certified


def test_overlapping_never_beats_disjoint_under_a_fixed_threat_model():
    """The corrected comparison. An earlier version mixed threat models across
    families and wrongly concluded overlapping escapes the wall."""
    for threat in ("displacement", "addition"):
        for r in range(1, 10):
            best_disjoint = max(
                max_f_for(K, r, om, "disjoint", threat) for om in (1, 2, 3, 5)
            )
            best_overlap = max(
                max_f_for(K, r, om, "overlapping", threat) for om in (1, 2, 3, 5, 7)
            )
            assert best_overlap <= best_disjoint, (
                f"{threat} r={r}: overlap {best_overlap} > disjoint {best_disjoint}"
            )


def test_overlapping_counts_match_closed_form():
    r, f, omega = 3, 2, 5
    v = vote(K, r, f, omega, "overlapping", "addition")
    Kp = K + f                                   # addition grows the set
    expect_correct = comb(Kp - f, omega) - comb(Kp - f - r, omega)
    expect_attacker = comb(Kp, omega) - comb(Kp - f, omega)
    assert v.n_correct == expect_correct
    assert v.n_attacker == expect_attacker


def test_displacement_erodes_support_and_addition_does_not():
    d = vote(K, r=3, f=2, omega=1, partition="disjoint", threat="displacement")
    a = vote(K, r=3, f=2, omega=1, partition="disjoint", threat="addition")
    assert d.r_eff == 1 and d.k_post == K
    assert a.r_eff == 3 and a.k_post == K + 2


def test_zero_support_never_certifies():
    for part in ("disjoint", "overlapping"):
        for threat in ("displacement", "addition"):
            assert max_f_for(K, 0, 1, part, threat) == -1


def test_min_r_is_consistent_with_max_f():
    for threat in ("displacement", "addition"):
        for f in (1, 2, 3):
            r = min_r_for(K, f, 1, "disjoint", threat)
            if r > 0:
                assert vote(K, r, f, 1, "disjoint", threat).certified
                assert not vote(K, r - 1, f, 1, "disjoint", threat).certified
