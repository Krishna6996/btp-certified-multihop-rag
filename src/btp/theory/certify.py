"""Exact combinatorics for isolate-then-aggregate certification.

Two partition families, two threat models, derived CONSISTENTLY so the families
can be compared. An earlier version of this file applied the displacement model
to disjoint partitions and the addition model to overlapping ones, which made
overlapping look strictly better; that comparison was invalid. Threat model is
now a parameter of both families and must be held fixed when comparing.

NOTATION
    k      passages retrieved on the clean corpus
    r      passages that INDEPENDENTLY support the correct answer
    f      passages the attacker controls
    omega  group size

THREAT MODELS
    displacement  f injected passages DISPLACE benign ones from the top-k. The
                  retrieved set stays size k. Worst case the attacker displaces
                  supporting passages, so surviving support is r_eff = r - f.
                  This is docs/THEORY.md Model M (RobustRAG App. A-C, passage
                  MODIFICATION), not RobustRAG's main injection model (Model I),
                  under which only the BOTTOM f benign passages are ejected and
                  the necessary condition is |S(top k-f)| >= f+1 rather than
                  r >= 2f+1. See THEORY.md Proposition 1 and runtime.MODEL_ALIASES.
    addition      f injected passages are ADDED. Retrieved set becomes k + f and
                  all r supporting passages survive, so r_eff = r. THEORY.md Model A.

PARTITION FAMILIES, over the post-attack set of size K
    disjoint      ceil(K/omega) groups = m, every passage in exactly one group.
                  n_correct <= min(r_eff, m). TWO binding constraints:
                    redundancy   r_eff, the contribution of this work
                    group count  m, which is what RobustRAG states
                  Redundancy binds whenever r_eff <= m, which is the normal
                  regime because supporting passages are scarce; in that regime
                  the certifiable f does not move with omega, so sweeping omega
                  is not an escape. Group count binds only at large omega, and
                  at omega=K there is one group and the scheme degenerates to
                  vanilla RAG, as RobustRAG itself notes.
    overlapping   all C(K, omega) subsets. A passage appears in C(K-1, omega-1)
                  of them, so one supporting passage generates many votes, but
                  one poisoned passage also contaminates many.

GROUP VOTING MODEL
    A group votes correct iff it holds >= 1 supporting passage and 0 poisoned.
    Any group holding a poisoned passage is conceded to the attacker. This is
    deliberately conservative, so every bound here is a LOWER bound on
    achievable robustness.

SANITY ANCHOR
    disjoint + displacement + omega=1 gives certified iff r > 2f, which is
    RobustRAG's condition n1 - n2 > 2f with n1=r, n2=0. Checked in tests.
"""
from dataclasses import dataclass
from math import comb
from typing import Literal

Partition = Literal["disjoint", "overlapping"]
Threat = Literal["displacement", "addition"]


def _C(n: int, kk: int) -> int:
    return comb(n, kk) if n >= kk >= 0 else 0


@dataclass
class VoteCounts:
    partition: str
    threat: str
    k_post: int          # retrieved-set size after the attack
    r_eff: int           # surviving supporting passages
    n_groups: int
    n_correct: int
    n_attacker: int
    margin: int
    certified: bool


def vote(k: int, r: int, f: int, omega: int,
         partition: Partition = "disjoint",
         threat: Threat = "displacement") -> VoteCounts:
    if threat == "displacement":
        K = k
        r_eff = max(0, r - f)
    else:
        K = k + f
        r_eff = r

    if partition == "disjoint":
        m = -(-K // omega)
        nc = min(r_eff, m)
        na = min(f, m)
    else:
        m = _C(K, omega)
        avoid_poison = _C(K - f, omega)
        nc = avoid_poison - _C(K - f - r_eff, omega)
        na = m - avoid_poison

    return VoteCounts(partition, threat, K, r_eff, m, nc, na, nc - na, nc > na)


def max_f_for(k: int, r: int, omega: int, partition: Partition,
              threat: Threat) -> int:
    """Largest f certifiable. -1 when even f=0 fails (no supporting passage)."""
    best = -1
    for f in range(0, k):
        if vote(k, r, f, omega, partition, threat).certified:
            best = f
        else:
            break
    return best


def min_r_for(k: int, f: int, omega: int, partition: Partition,
              threat: Threat) -> int:
    for r in range(1, k + 1):
        if vote(k, r, f, omega, partition, threat).certified:
            return r
    return -1
