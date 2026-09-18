# FINDINGS

One line per experiment: what ran, what came out, what it means. Slides are built from this file.

**No number in this file is estimated, extrapolated, or placeholder.** If an experiment has not
run, it is absent. Literature results are marked `[LIT]` and are other people's measurements, not
this project's.

---

## Phase R, novelty check (18 Sep 2026)

- `[LIT]` **Ran:** 11-lane adversarial prior-art sweep, 28 agents, 847 tool calls, 124 unique
  candidate papers surfaced, 30 deep-read and existence-verified, 6 hostile-reviewer refutation
  passes, 1 completeness critic. **Came out:** A = PARTIAL (headline published elsewhere),
  B = PARTIAL (premise false), C = PARTIAL (delta is one table), D = TAKEN.
  **Means:** Direction D is dead as thesis fallback; Direction A survives only as the
  (omega, h) infeasibility region plus an attack on query decomposition. Full detail in
  `docs/RELATED_WORK.md`.
- `[LIT]` **Ran:** citation-integrity audit of all 20 references in CLAUDE.md section 4.
  **Came out:** all 20 exist, every arXiv ID resolves, 4 of 4 spot-checked numeric claims exact.
  Four load-bearing 2026 citations are unrefereed. **Means:** the novelty baseline is real, but the
  "Status" column overstates the provenance of the theory citations that Direction D leaned on.
- `[LIT]` **Ran:** version diff of RobustRAG arXiv 2405.15556 v1 versus v2 (1 Apr 2026).
  **Came out:** v2 adds group size omega as a first-class parameter, an appendix generalizing to
  omega > 1, an omega > 1 certification algorithm, an empirical omega sweep, and the closed-form
  degradation remark (certification impossible when m' > m - m'). v1 contains zero occurrences of
  "group size" or "omega". **Means:** two of Direction A's four claimed novelties were already
  published by A's own target. A was scoped against a superseded version.
- `[LIT]` **Ran:** premise audit against the 2019 to 2022 multi-hop QA benchmark-validity
  literature, a modality no search lane covered. **Came out:** DiRe reports only 18 of XLNet's 72
  answer F1 on HotpotQA comes from multifact reasoning; MuSiQue reports ~25% of HotpotQA answerable
  from a single paragraph; Sufficient Context reports 44.6% sufficient-context rate on HotpotQA.
  **Means:** the claim that an h-hop question needs h passages, which Directions A and D both stand
  on, is measured false on the two planned benchmarks. **This is the highest-priority thing to
  measure before any derivation.** It is a one-week experiment and it gates the thesis choice.

**Not yet run, and not estimated:** every number in Phases 0 through 3. No GPU has been touched, no
baseline has executed, no EM/F1, no critic distribution, no ASR.
