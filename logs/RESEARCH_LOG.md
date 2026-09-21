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
