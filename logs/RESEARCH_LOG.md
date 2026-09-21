# Research log

Append-only. One entry per step. Every number here must be reproducible from
`results/` (raw outputs + metrics + exact config and seed).

Conventions:
- `[LIT]` literature, `[THEORY]` derivation, `[EXP]` measured, `[ENG]` infrastructure.
- Null and negative results are logged in full, with what they do and do not show.
- No rerun-until-it-looks-good. A result stands as measured.

---

## S0 | 2026-09-21T14:05Z | Baseline state carried in

**Done before autonomous operation began** (full detail in `results/FINDINGS.md`):

- Phase R novelty sweep (28 agents): Direction D TAKEN, Direction A's headline
  published 3x, thesis re-scoped to certifying a generated intermediate artifact.
  `abs:"sub-question" AND abs:"certif"` returns zero on arXiv.
- Foundations sweep (16 agents): 4 corrections to earlier claims in this repo,
  including that KidnapRAG already hijacks decomposers (no certificate though),
  and that RobustRAG ships no deployable certificate (their Sec IV-D).
- EA0 measured, 5,000 calls, $2.96: **1/100 hops certifiable against f=1**.
  Derived the redundancy lemma `r >= 2f+1`, invariant to group size.
  Asymmetry claim confirmed (gold-support groups: 4% skip, 96% correct slot).
  66.8% of distractor groups spontaneously emit a wrong sub-question.

**Spend to date:** $2.96 of $500.

**State:** thesis has a measured precondition problem (redundancy) and a
confirmed mechanism (asymmetry). Next question is whether the constructive half
inherits the same redundancy bound.

---

## S1 | 2026-09-21T14:10Z | [EXP] Does the slot certificate inherit the redundundancy wall?

**Why now.** EA0 measured 1/100 hops certifiable against f=1 for ANSWER votes,
bounded by r=1. The constructive contribution certifies the SUB-QUESTION
instead. If its redundancy quantity r_slot is also 1, the construction is walled
exactly as tightly as the thing it fixes, and is dead as designed. Answerable
from data already on disk at zero cost, so it ran before anything new was spent.

**What ran.** `experiments/s1_slot_redundancy.py` over `runs/ea0_n50/`.
50 hops, 20 groups each, omega=1. No API calls. Outputs
`results/s1/slot_margins.json`, `results/s1/margin_comparison.json`.

**Result.**

| quantity | value |
|---|---|
| mean r_slot (groups recovering the gold bridge entity) | **1.26** |
| mean answer margin (same hops) | 0.48 |
| slot margin LARGER than answer margin | 33/50 (66%) |
| slot margin equal | 16/50 (32%) |
| slot margin smaller | 1/50 (2%) |
| plurality slot winner IS gold | **49/50 (98%)** |
| hops certifiable against f=1 on the slot | **1/50 (2%)** |

r_slot distribution: 0 -> 1 hop, 1 -> 37 hops, 2 -> 11 hops, 4 -> 1 hop.

**What this shows.** The slot vote is genuinely better than the answer vote,
2.6x the mean margin, larger or equal on 98% of hops. Certifying the
sub-question IS easier than certifying the answer, which supports the
construction directionally. And the slot vote is highly ACCURATE: it picks the
right bridge entity 98% of the time.

**What it does NOT show.** It does not show the construction is viable on this
corpus. 2% certifiable coverage is not a working defense. The finding is
**accuracy without redundancy**: the certificate picks correctly 98% of the time
and can prove it 2% of the time. That gap is the problem, not the accuracy.

**Decision.** Do not pivot yet. My lemma assumed DISJOINT groups, and
`n_correct <= r` follows from each passage being in exactly one group. That
premise is breakable: PRA-RAG uses OVERLAPPING subsets, where a supporting
passage appears in C(k-1,omega-1) subsets. Test whether overlapping escapes the
wall before abandoning anything. Pure theory, free, and it either opens a route
or closes it permanently.

**Alternatives rejected.** (a) Jump straight to the realistic-corpus measurement
to raise r: correct eventually but needs HPC, and pointless if no partition can
use the redundancy. (b) Declare the thesis dead: premature, the disjointness
premise was untested. (c) Raise omega: already proven invariant in EA0.

---

## S2 | 2026-09-21T14:10Z | [THEORY] Overlapping partitions do not escape the wall

**What ran.** `src/btp/theory/certify.py`, exact combinatorics over both
partition families and both threat models. 11 tests in
`tests/test_certify_theory.py`, all passing. Grid in
`results/s2/bounds.json` and `bounds_table.txt`.

**A methodological error I made and corrected.** The first version applied the
displacement model (the 2f condition) to disjoint partitions and the addition
model to overlapping ones. That made overlapping look strictly better and it was
an artifact of mixing threat models. Threat model is now a parameter of both
families and the comparison holds it fixed. The invalid result is recorded here
because it would have been an attractive wrong conclusion.

**Result, threat model held fixed (k=20).**

Overlapping is **never better** than disjoint and is often worse. Under
displacement they are identical to r=4, then overlapping degrades: at r=8,
disjoint certifies f<=3 while overlapping at omega=7 certifies f<=1. Under
addition, disjoint at omega=1 dominates everywhere: at r=8, f<=7 versus f<=2.

Mechanism: overlapping amplifies the ATTACKER's reach at least as fast as the
defender's, because a single poisoned passage contaminates every subset
containing it while support needs only one hit. With r << k the "any poison
kills the subset" term dominates.

**The wall is universal.** No partition family, no group size, and no threat
model certifies **r=1 against f=1**. Locked by test
`test_r1_f1_is_uncertifiable_for_every_configuration`.

**A refinement the tests forced.** A failing test showed my lemma was imprecise.
The correct statement is `n_correct <= min(r_eff, m)` with m = ceil(k/omega):
TWO binding constraints, redundancy and group count. RobustRAG states the
group-count one; redundancy is the contribution; the effective bound is the min.
Redundancy binds whenever r_eff <= m, the normal regime since support is scarce.
Group count binds only at large omega, degenerating to vanilla RAG at omega=k.

**What this shows.** There is no partition-side escape. Certification coverage
is governed by evidence redundancy in the corpus, not by defense design. That
closes off a route and makes the corpus the only lever.

**What it does NOT show.** The bound assumes my conservative voting model: any
group holding a poisoned passage is conceded to the attacker. PRA-RAG aggregates
EMBEDDINGS rather than votes, so this model may not capture their mechanism and
the result should not be stated as a refutation of PRA-RAG. Logged in
OPEN_QUESTIONS as Q6.

**Decision.** Corpus redundancy is now the only lever, so measure it. The
threat-model split matters more than expected: at r=2 the addition model
certifies f=1 while displacement does not, and 24% of measured hops have
r_slot >= 2. So the realistic question is r(k), redundancy as a function of
retrieval depth, which the literature treats as fixed. Next step measures r(k)
on a pooled multi-item corpus with BM25 only, which needs no GPU and runs now.
Dense retrieval will change the numbers and that is flagged, not assumed.

**Alternatives rejected.** (a) Go straight to Wikipedia scale: needs HPC, and
the shape of r(k) is measurable at intermediate scale first. (b) Weaken the
voting model to make overlapping look better: that is tuning a model until the
answer is nice, explicitly against the rules. (c) Drop the certification framing
for a pure attack paper: the hostile reviewer already killed that version.

**Spend.** $0.00 this step. Cumulative $2.96.
