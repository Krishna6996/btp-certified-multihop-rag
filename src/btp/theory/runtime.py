"""Runtime (reference-free) stability certificate and composition helpers.

Implements docs/THEORY.md Sections 4 and 5. Read that file first; every
function here is one of its propositions made executable.

BUDGET MODELS (THEORY.md Section 1)
    "A"  addition      adversarial passages are added, nothing ejected
    "I"  injection     RobustRAG Sec. II-B: bottom j benign passages ejected
    "M"  modification  RobustRAG App. A-C: attacker replaces any j passages

    certify.py calls M "displacement" and A "addition". Use MODEL_ALIASES.

WHAT THE RUNTIME CERTIFICATE SAYS
    Given the observed vote counts on an ATTACKED retrieval, with winner w,
    winner count W and runner-up count U, and an attacker budget f:

        Models I, M :  W - U > 2f   =>  the clean system would also output w
        Model A     :  W - U >  f   =>  the clean system would also output w

    It certifies STABILITY (the output was not moved by the attacker), not
    CORRECTNESS. Proposition 3 in THEORY.md. Report both columns.

INSERTION-STABLE PARTITIONS
    For omega > 1 the runtime certificate needs every benign passage's group to
    be a function of the passage alone, not its rank. `partition_by_hash` is;
    the contiguous `partition` in decompose/grouped.py is NOT. At omega = 1
    every rule is trivially insertion-stable.
"""
from __future__ import annotations

import hashlib
from collections import Counter
from dataclasses import dataclass
from typing import Dict, Hashable, Iterable, List, Literal, Optional, Sequence

Model = Literal["A", "I", "M"]

MODEL_ALIASES: Dict[str, Model] = {
    "addition": "A",
    "injection": "I",
    "displacement": "M",   # certify.py's name for the modification model
    "modification": "M",
    "A": "A", "I": "I", "M": "M",
}

ABSTAIN = None


def required_lead(f: int, model: str) -> int:
    """Strict lead the observed winner must have for Proposition 2 to apply."""
    m = MODEL_ALIASES[model]
    return f if m == "A" else 2 * f


@dataclass(frozen=True)
class RuntimeCert:
    winner: Optional[Hashable]      # None when all groups abstained
    W: int                          # observed winner count
    U: int                          # observed runner-up count
    lead: int                       # W - U
    f: int
    model: Model
    certified: bool                 # Proposition 2: observed output == clean output
    offline_robust: bool            # Corollary 2a (Model M only): clean instance is
                                    # offline-certified at budget f (lead > 4f)
    tie: bool                       # strict winner absent; conceded to attacker


def plurality(labels: Iterable[Optional[Hashable]]) -> Optional[Hashable]:
    """Strict plurality over non-abstaining labels. None on tie or all-abstain.

    Ties are conceded: a certificate is never issued on one, so no tie-break
    rule appears anywhere in the theory or the tests.
    """
    c = Counter(l for l in labels if l is not ABSTAIN)
    if not c:
        return None
    ranked = c.most_common()
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return None
    return ranked[0][0]


def runtime_certificate(counts: Dict[Hashable, int], f: int, model: str) -> RuntimeCert:
    """Proposition 2 applied to observed vote counts (abstentions excluded)."""
    m = MODEL_ALIASES[model]
    c = Counter({k: v for k, v in counts.items() if k is not ABSTAIN and v > 0})
    if not c:
        return RuntimeCert(None, 0, 0, 0, f, m, False, False, tie=False)
    ranked = c.most_common()
    W = ranked[0][1]
    U = ranked[1][1] if len(ranked) > 1 else 0
    tie = len(ranked) > 1 and W == U
    lead = W - U
    need = required_lead(f, m)
    certified = (not tie) and lead > need
    offline_robust = (m == "M") and (not tie) and lead > 4 * f
    return RuntimeCert(ranked[0][0] if not tie else None, W, U, lead, f, m,
                       certified, offline_robust, tie)


def certificate_from_labels(labels: Sequence[Optional[Hashable]], f: int, model: str) -> RuntimeCert:
    return runtime_certificate(Counter(l for l in labels if l is not ABSTAIN), f, model)


# ---------------------------------------------------------------------------
# Insertion-stable partition
# ---------------------------------------------------------------------------

def _bucket(passage_id: str, m: int) -> int:
    h = hashlib.sha256(passage_id.encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") % m


def n_groups(k_configured: int, omega: int) -> int:
    return -(-k_configured // omega)


def partition_by_hash(passage_ids: Sequence[str], omega: int,
                      k_configured: Optional[int] = None) -> List[List[int]]:
    """Disjoint groups whose membership depends on passage identity only.

    Returns groups as lists of POSITIONS into `passage_ids`, matching the
    interface of decompose.grouped.partition. The bucket count is
    m = ceil(k_configured / omega), where k_configured is the retrieval depth
    the system is configured for; it defaults to len(passage_ids), which is
    correct under Models I and M (the list stays length k) but under Model A
    the list grows, so pass k_configured explicitly to keep m fixed. A bucket
    may hold more or fewer than omega passages; that is the price of
    insertion stability. Empty buckets are dropped.

    Property (tested): with m fixed, adding or removing passages never changes
    the bucket of any remaining passage.
    """
    n = len(passage_ids)
    if n == 0:
        return []
    m = n_groups(k_configured if k_configured is not None else n, omega)
    buckets: Dict[int, List[int]] = {}
    for pos, pid in enumerate(passage_ids):
        buckets.setdefault(_bucket(pid, m), []).append(pos)
    return [buckets[b] for b in sorted(buckets)]


def bucket_of(passage_id: str, k_configured: int, omega: int) -> int:
    return _bucket(passage_id, n_groups(k_configured, omega))


# ---------------------------------------------------------------------------
# Offline conditions (Proposition 1), for comparison against enumeration
# ---------------------------------------------------------------------------

def offline_certified(clean_labels: Sequence[Optional[Hashable]], target: Hashable,
                      f: int, model: str, capacity: Optional[int] = None) -> bool:
    """Proposition 1's table, omega = 1. `clean_labels` is in RANK order.

    capacity is the number of votes the system keeps (k). Under injection a planted
    passage ejects the lowest-ranked vote only when the list is full, so a list of
    length L loses max(0, L + f - capacity) votes. Pass it whenever the list can be
    shorter than k, as a list of distinct sources can: dropping f votes from a short
    list removes rivals that in fact stay, and over-certifies. None means the list is
    full (L = k), the setting of Proposition 1.
    """
    m = MODEL_ALIASES[model]
    if m == "I":
        ejected = f if capacity is None else max(0, len(clean_labels) + f - capacity)
        pool = list(clean_labels)[: max(0, len(clean_labels) - ejected)]
    else:
        pool = list(clean_labels)
    c = Counter(l for l in pool if l is not ABSTAIN)
    n1 = c.get(target, 0)
    n2 = max((v for k, v in c.items() if k != target), default=0)
    need = f if m in ("A", "I") else 2 * f
    return n1 - n2 > need


def article_level_certified(clean_labels: Sequence[Optional[Hashable]], groups: Sequence[Hashable],
                            target: Hashable, f: int) -> bool:
    """Model M when the attacker edits whole DOCUMENTS (e.g. Wikipedia articles).

    A chunked corpus stores one article as several passages, and an editor who
    changes the article changes every retrieved passage of it. `groups[i]` is
    the document of passage i. Exact check: for every set S of at most f
    documents and every target u (each rival label, or a fresh one), relabel
    all of S's passages to u; the target must stay the strict plurality.
    Sufficient condition, used on the slides:
        N0(t) - N0(u) > 2 * max_{|S| <= f} sum_{j in S} c_j,  c_j = passages of j.
    With one passage per document this equals offline_certified(..., "M").
    """
    from itertools import combinations
    pairs = list(zip(clean_labels, groups))
    base = Counter(l for l, _ in pairs if l is not ABSTAIN)
    if base.get(target, 0) == 0:
        return False
    fresh = object()
    rivals = [u for u in base if u != target] + [fresh]
    docs = sorted({g for _, g in pairs}, key=repr)
    for S in combinations(docs, min(f, len(docs))):
        S = set(S)
        for u in rivals:
            c = Counter((u if g in S else l) for l, g in pairs)
            c.pop(ABSTAIN, None)
            t = c.get(target, 0)
            if t == 0 or any(v >= t for key, v in c.items() if key != target):
                return False
    return True


def article_level_certified_fast(clean_labels: Sequence[Optional[Hashable]], groups: Sequence[Hashable],
                                 target: Hashable, f: int) -> bool:
    """Same answer as article_level_certified, without enumerating article sets.

    For a fixed attacker target u, replacing every passage of article j with u
    lowers N(target) - N(u) by damage_j(u) = (target votes in j) + (passages in
    j) - (u votes in j), and the damages add across articles, so the attacker's
    best set of f articles is the f largest damages. Choosing u as the competitor
    is never worse for the attacker than leaving u's count alone, so checking
    every rival (and a fresh label) as the target is exact.
    """
    from collections import defaultdict
    pairs = list(zip(clean_labels, groups))
    base = Counter(l for l, _ in pairs if l is not ABSTAIN)
    g0 = base.get(target, 0)
    if g0 == 0:
        return False
    per: Dict[Hashable, Counter] = defaultdict(Counter)
    size: Counter = Counter()
    for l, g in pairs:
        per[g][l] += 1
        size[g] += 1
    fresh = object()
    for u in [x for x in base if x != target] + [fresh]:
        dmg = sorted((per[g][target] + size[g] - per[g][u] for g in per), reverse=True)
        if g0 - base.get(u, 0) - sum(dmg[:f]) <= 0:
            return False
    return True


def binomial_certification_probability(r: int, eta: float, f: int, n2: int = 0) -> float:
    """Proposition 4: P(Bin(r, eta) > 2f + n2), Model M, omega = 1."""
    from math import comb
    return sum(comb(r, i) * eta ** i * (1 - eta) ** (r - i)
               for i in range(2 * f + n2 + 1, r + 1))


# ---------------------------------------------------------------------------
# Runtime check with lookahead (injection only)
# ---------------------------------------------------------------------------

def lookahead_runtime_check(observed_labels: Sequence[Optional[Hashable]], k: int, f: int):
    """Runtime check under INJECTION that also reads ranks k+1 .. k+f.

    The system answers with w, the strict plurality of the observed top k, and
    certifies it only if for every set S of at most f passages among the
    observed top k+f, the strict plurality of the first k of the rest is w.

    Sound under injection: planted passages only push benign ones down, so the
    clean top k equals the first k of (observed top k+f minus the planted
    passages), and the planted passages are among the k+f read whenever they
    reach the top k. NOT sound under model M (in-place edits displace nothing).

    Returns (certified, w). Exact without enumerating S: for a fixed rival u,
    only the counts matter, so the adversary's choice reduces to how many w, u
    and other votes S removes from the top k, plus which tail passages S skips.
    Tested against brute-force enumeration.
    """
    from itertools import combinations
    obs = list(observed_labels)
    if len(obs) < k + f:
        raise ValueError("lookahead needs k + f observed labels")
    top, tail = obs[:k], obs[k:k + f]
    w = plurality(top)
    if w is None:
        return False, None
    c = Counter(l for l in top if l is not ABSTAIN)
    cw = c[w]
    fresh = object()
    rivals = sorted({l for l in top + tail if l is not ABSTAIN and l != w}, key=repr) + [fresh]
    for u in rivals:
        cu = c.get(u, 0)
        n_other = k - cw - cu
        for s in range(f + 1):
            for t in range(f - s + 1):
                for T in combinations(range(len(tail)), t):
                    fill = [tail[i] for i in range(len(tail)) if i not in T][:s]
                    fw = sum(1 for x in fill if x == w)
                    fu = sum(1 for x in fill if x == u)
                    for a in range(min(s, cw) + 1):
                        for b in range(min(s - a, cu) + 1):
                            if s - a - b > n_other:
                                continue
                            if cu - b + fu >= cw - a + fw:
                                return False, w
    return True, w


# ---------------------------------------------------------------------------
# A trusted vote the corpus attacker cannot change
# ---------------------------------------------------------------------------

def weighted_winner(labels: Sequence[Optional[Hashable]], memory: Optional[Hashable], w: int) -> Optional[Hashable]:
    """Strict plurality when `memory` also holds w votes. None on a tie or no votes."""
    c = Counter(l for l in labels if l is not ABSTAIN)
    if memory is not ABSTAIN and w > 0:
        c[memory] += w
    if not c:
        return None
    ranked = c.most_common(2)
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return None
    return ranked[0][0]


def anchored_certified(clean_labels: Sequence[Optional[Hashable]], memory: Optional[Hashable], w: int,
                       target: Hashable, f: int, model: str) -> bool:
    """Does `target` stay the strict weighted plurality under every attack of budget f?

    `memory` is the model's closed-book answer, worth w votes, which poisoning the
    corpus cannot change. Exact for both models (tested against enumeration):

      injection: the attacker adds f votes for one rival and the bottom f passages
                 leave, so count the top k - f and require a lead over every rival > f.
      edits:     each edit of a target vote swings the lead by 2 and any other edit by 1,
                 and passages already voting for the rival cannot add to it.
    """
    m = MODEL_ALIASES[model]
    labels = list(clean_labels)
    j = min(f, len(labels))                              # an attacker cannot place more than k passages
    pool = labels[: len(labels) - j] if m == "I" else labels
    c = Counter(l for l in pool if l is not ABSTAIN)
    score = lambda x: c.get(x, 0) + (w if x == memory and memory is not ABSTAIN else 0)
    fresh = object()
    rivals = [x for x in set(c) | ({memory} if memory is not ABSTAIN else set()) if x != target] + [fresh]

    def need(u):
        if m == "I":
            return j
        n_t, n_u = c.get(target, 0), c.get(u, 0)
        hit = min(f, n_t)                                # edits of target votes swing the lead by 2
        return 2 * hit + min(f - hit, len(labels) - n_t - n_u)   # other edits by 1, while passages remain
    return all(score(target) - score(u) > need(u) for u in rivals)
