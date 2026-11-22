# Novelty ledger and experiment record

> Entries before M14 quote numbers from before the code audit of 22 November 2026. Corrected values are in `docs/ERRATA.md`.

Two questions answered honestly: what is prior work, and what is mine.
Third section records every experiment run, with the exact prompt, model, config
and the reason for each choice.

Status tags: **PRIOR** (someone else's), **MINE-CANDIDATE** (plausibly novel,
survives checks so far, not yet through the forward-citation sweep),
**MINE-MEASURED** (a measurement I made and stand behind),
**RETRACTED** (I claimed it and withdrew it).

---

## 1. PRIOR WORK. Not mine, must be cited, cannot be a contribution.

| # | thing | source |
|---|---|---|
| P1 | The majority-with-faults bound `r >= 2f+1` | RobustRAG Sec IV; Levine and Feizi 2021; Jia et al. 2021 (partition defenses) |
| P2 | Isolate-then-aggregate as a RAG defense | RobustRAG, Xiang et al., arXiv 2405.15556 |
| P3 | Keyword aggregation and decoding aggregation | RobustRAG |
| P4 | Corpus poisoning attacks on RAG | PoisonedRAG, Zou et al., USENIX Security 2025, arXiv 2402.07867 |
| P5 | **Answer redundancy as a poisoning defense** | Weller et al., EACL 2024, arXiv 2212.10002. Named method: CAR, ">5 unique passages with the answer out of 100", which is P1 at f=2 |
| P6 | Query augmentation to RAISE retrieved redundancy | Weller et al., same paper |
| P7 | "Redundant information often exists in large corpora" | Weller et al.'s stated premise, verbatim |
| P8 | Isolation fails on multi-hop | RobustRAG's own Discussion; measured by Stealth Lens, ICML 2026, arXiv 2506.04390, on **Wikipedia with k=10**: "individual responses are always 'I don't know'" |
| P9 | Decomposition proposed as the multi-hop fix | RobustRAG v2 Discussion; HoG-GRAG, ACL 2026 Short; arXiv 2608.00585 |
| P10 | **Decomposer hijacking as an attack** | KidnapRAG, EMNLP 2026, arXiv 2607.00422. Bait / Chain-Link / Mal-Ins documents |
| P11 | Decomposer as an attack surface in AI control | Factor(U,T) arXiv 2512.14745; Factor(T,U) arXiv 2512.02157, Dec 2025 |
| P12 | Certified robustness does not imply security | Position paper, ICML 2025, arXiv 2506.13024 |
| P13 | Retrieval quality as a sufficient condition inside a certified-RAG result | C-RAG, ICML 2024, arXiv 2402.03181 |
| P14 | Certifying INTERMEDIATE artifacts | IBP and CROWN certify intermediate activations as their central activity; TPA certifies tool-call arguments |
| P15 | Stability as the condition under which recursive decomposition preserves correctness | Prover-estimator debate, arXiv 2506.13609 |
| P16 | Monitoring a decomposition is near-chance | Factor(U,T): AUROC 0.52 on decompositions vs 0.96 on assembled solutions |
| P17 | Multi-hop benchmarks are shortcut-solvable | DiRe, EMNLP 2020, arXiv 2005.00789; MuSiQue, TACL 2022 |
| P18 | Leave-one-out / counterfactual poison detection | RAGuard ZKIP arXiv 2607.26339; COMA arXiv 2608.17960; ContextCite; TracLLM |
| P19 | **Defense evaluations are inflated by what the model already knows.** Splits retrieval-redundant from retrieval-dependent tasks; defenses recover 26.45% less on the latter ("Internal Fallback Effect") | Zhou, Chen, Zou, "The Retrieval-Robustness Paradox", NeurIPS 2026 workshop poster, neurips.cc/virtual/2026/178250. Only the abstract has been read; whether a certified defense was evaluated is not stated there |
| P20 | **Balancing resistance to attacks against real knowledge updates**, with a Bayesian memory node on a min-cut document graph (memory of earlier answers, empirical) | RADAR, Chen et al., ICML 2026 |
| P21 | No provenance-free retrieval-time filter can certify against adaptive injection (agent memory); signed writes plus ablation voting | SMSR, arXiv 2606.12703 |
| P22 | Provable filtering under an honest-majority assumption | RAGSentinel, arXiv 2608.23965; ReliabilityRAG, arXiv 2509.23519 (maximum independent set weighted by rank) |
| P23 | Redundancy across passages, measured for retrieval evaluation (atomic facts; no security angle) | RARE, arXiv 2604.19047 |
| P24 | Metric for how far misleading context moves a model from its correct closed-book answer | arXiv 2606.07783 |
| P25 | Chunking weakens most poisoning attacks; chunk-robust poison (CRCP). Measures best-chunk retention, no certificate | Nie et al., arXiv 2606.11265 |
| P26 | Chunk size and overlap as factors in poisoning; no aggregation defense tested | Pereira et al., arXiv 2606.12469 |
| P27 | **Closest to T4.** Splits drafts into sub-documents and notes that RobustRAG's assumption (fewer than k/2 malicious among the top k) is violated in its setting. Measures attack success, not certified answers, and gives no source-level certificate | CamoDocs, Jung et al., arXiv 2608.28389 |
| P28 | Several coordinated documents seize the top k | Coverage Is Not Containment, arXiv 2608.16044; Divide and Doubt, arXiv 2609.27090 |
| P29 | One unchunked planted document against a RobustRAG-style defense: 43.0 / 39.0 / 20.0% success | MONOLOGUE, Zhao et al., arXiv 2610.34829 |
| P30 | Provenance weighting without a formal guarantee; honest majority of sources | TriShieldRAG, arXiv 2607.23838; SecureCollaRAG, arXiv 2608.04366 |

---

## 2. MINE. Candidate contributions, with honest status.

### M1. Runtime stability certificate **[MINE-CANDIDATE]**

```
        W - U > 2f     on OBSERVED vote counts
```

No reference answer, no knowledge of which passages are benign. The gap is
documented in the target paper itself: RobustRAG Sec IV-D says its certification
algorithms "operate on benign passages, require the reference answer a, and can
be computationally expensive", and are "different from the inference algorithms
we will deploy in the wild." So RobustRAG ships no deployable certificate.

Why the two f's: the attacker's f votes may hide in the winner's pile (clean
winner as low as `W - f`), and the f displaced honest passages may all have
voted runner-up (clean runner-up as high as `U + f`).

**Status:** sweep RUN (S13, 2026-09-21, docs/NOVELTY_SWEEP.md): RobustRAG 166
citers, PoisonedRAG 324, ReliabilityRAG 22, Weller et al. 16. Survives. Extended
2026-09-22 (S21) against three newer candidates, none anticipating it.
**Caveat now attached (Q29):** a coordinated adversary can seize the whole top-k
(arXiv 2608.16044: 10/10 with m=10 documents), making f = k and every
certificate at f < k vacuous. M1 is a statement about a budget-limited
adversary.

### M2. Composition under a shared corpus budget **[MINE-CANDIDATE]**

Theorem 1 in `docs/THEORY.md`. If hop 1 is certified stable at f and hop 2's
answer is certified at f, the end-to-end answer is certified at f.

Two parts I believe are mine:
- the **necessity** of hop-1 stability: without it `a_2^clean` is not well
  defined, because "clean" is relative to a question the attacker chose. That is
  precisely what makes KidnapRAG (P10) unanswerable by per-hop certificates.
- the **shared-budget accounting**: `|A| = f` once, and those same f documents
  may appear in either hop's top-k, so each hop faces at most f and certifying
  each AT f is sound. Splitting into `f_1 + f_2 = f` would be **unsound**.

**Status:** sweep run, survives. **But the precondition is now measured and it
is rarely satisfiable.** H3: both hops certified at f=1, k=10 is 8/300 = 0.027
[0.014, 0.052] against a 0.10 falsification line; 21/300 = 0.070 at k=20. The
theorem is not wrong, its antecedent is usually false on this benchmark with
this retriever. **The honest framing is that Theorem 1 is the reason the
measured quantity is the right one, not a contribution that delivers a
guarantee.**

### M3. The certificate / predictor separation **[MINE-CANDIDATE, modest]**

`eta` does not belong in the certificate. `N_0(a*)` is an observed vote count and
extraction failure is already inside it. Writing `eta * r_ret - r_2 > 2f` as the
certificate silently replaces a worst-case bound with a statement about
`E[N_0(a*)]`, because `N_0(a*) = sum_i Bernoulli(eta_i)`.

Probably a paragraph rather than a contribution, but it is what makes H0
non-circular and it is the reason my own "validated 15/15" had to be withdrawn.

### M4. The bridge-vs-answer asymmetry **[MEASURED, FALSIFIED. NOT A CONTRIBUTION]**

Bridge entities are retrieved more redundantly than final answers, so certifying
the decomposition is systematically easier than certifying the answer.

**Status: FALSIFIED.** Measured properly by E1/H2 on the open 21M-passage
corpus with an independent judge, n=300: bridge 0.223 [0.180, 0.274], final
0.247 [0.201, 0.298], **ratio 0.905, bootstrap CI [0.68, 1.19]**, which contains
1 and points the WRONG WAY. The 2.6x pilot was an artifact of MuSiQue's curated
context. Independently corroborated by a different statistic: the per-hop
support deficit is 1.46 (bridge) vs 1.47 (final), essentially identical.
**This was the load-bearing empirical claim and it is dead.** Its death is what
triggers the Tier 0 rule and selects the measurement paper.

### M5. Template determinacy at 2-hop **[MINE-MEASURED]**

Question-only and evidence-conditioned relation selection both score 0.953, agree
0.987, and when they agree they are correct 96%. n=150, Wilson intervals
reported. So at 2-hop an attacker can corrupt the SLOT but not the TEMPLATE.

**Status:** valid and stands. Decides the paper's framing ("Certify the Bridge,
Then Compose"). Open at 3+ hops; needs 2WikiMultihopQA because MuSiQue has only
26 items whose FINAL hop carries a relation label.

### M6. eta as a reported quantity **[MINE-MEASURED, now the real eta]**

Roughly 20-24% of genuinely supporting retrieved passages fail to yield a vote
under isolated generation. Nobody reports this, and it is the gap between what
retrieval delivers and what a certificate can consume.

**Status:** now the real eta. H2 judged all 12,000 top-20 passages with an
independent judge (claude-opus-5) that is NOT the extractor, so `r_judge` is
independent of the votes. S5 measured 0.78 / 0.70 / 0.74 across three tiers with
overlapping CIs. **Separately, eta turned out to be decorative in H0's metric:**
AUROC is rank-based, so `AUROC(eta * r_judge) == AUROC(r_judge)` exactly, which
the analysis verifies rather than assumes.

### M7. Stability is not correctness, quantified **[MINE-MEASURED]**

At low redundancy the vote certifies a wrong answer with no attacker present.

**Status: MEASURED, and it is the positive result the paper needs.**
`P(correct | certified)` is **0.962 to 1.000** across every `(f, k, hop)` at
n=300, against `P(correct | uncertified)` of 0.272 to 0.418 and plurality
accuracy of 0.420 to 0.467. Non-circular: the certificate is on the OBSERVED
winner and correctness is checked against gold afterwards. Only 4 of 145
certified queries at f=1, k=20 certified a non-gold winner, and **all four have
`n1 = 0`** with a competitor carried by 4-6 passages, which is Q24's ambiguity
mechanism rather than a defect: the corpus really is stable on the wrong entity.

So the paper's claim is not "this does not work". It is that **the guarantee is
sound and precise while its coverage is vanishing**, and what limits coverage is
how retrieval concentrates genuine support (M8, M9, M10).

### M8. Certificates fail from starvation, not from contest **[MINE-MEASURED]**

Every failure of `n1 - n2 > 2f` is exactly one of STARVED (`n1 = 0`), THIN
(`1 <= n1 <= 2f`, fails for any `n2`) or CONTESTED (`n1 >= 2f+1`, margin eaten).
Measured n=300: **coverage is 96.0-99.3% of all failures** at every `(f, k)`;
contest is 0.7-4.4%; `n2 = 0` on roughly half the queries and the certificate
still does not fire. An oracle certifier given every judged-supporting passage
as a gold vote AND zero competing answers reaches only **0.113 [0.082, 0.154]**
end-to-end at f=1, k=20.

**Why it matters:** it excludes the entire aggregation-side design space
(weighted voting, better abstention, tuned keyword thresholds) with a
measurement rather than an argument. Nobody reports this decomposition.

### M9. Per-hop retrieval gains do not compound on a conjunction **[MINE-MEASURED]**

End-to-end certification requires BOTH hops, so an intervention whose per-hop
benefits are **uncorrelated across hops** has its benefit multiplied down, not
added. E7 measured augmentation plus RRF lifting bridge 0.340 -> 0.380
(p=0.002, zero items worse) and final 0.400 -> 0.480 (p=0.049), while the
conjunction moved 9/50 -> 10/50 (exact McNemar **p=1.0000**). Mechanism
quantified: fusion improved hop 0 on 10 items and hop 1 on 13, but **both on
only 3, against 2.60 expected under independence**; two items crossed 2f+1 on
hop 0, four on hop 1, **none on both**.

**REPLICATED on a second intervention and a 6x larger sample.** H3-deep-100
(n=300, the measured certificate, not a ceiling) went from k=75 to k=100 and
gained **+2 items on hop 0, +4 on hop 1, and +0 on the conjunction**: 33/300
before and 33/300 after. Six per-hop gains, zero end-to-end gain. E7 found this
with query augmentation at n=50; depth finds it at n=300. Two different
interventions, two different samples, one mechanism.

**Quantified into a requirement.** To first order under independence,
`dE ~= p_1*dp_0 + p_0*dp_1`, so a conjunction discounts per-hop gains by about
`2p`. Checked against all four measured interventions: accurate on depth
20->75 (0.042 predicted, 0.040 observed) and 75->100, over-predicting E7 by
2.3x and under-predicting depth 10->20 by 1.7x, so it is a **scoping rule of
thumb, not a law**. The usable consequence: at the measured `p ~= 0.3`,
**each hop must improve by about `1/(2p)` ~= 1.7x the end-to-end gain it is sold on
(both hops' gains summed, about `1/p` ~= 3.3x)**, and clearing the pre-registered 0.20 line
needs per-hop certification to rise from about **0.31 to about 0.46**
(agreeing with `sqrt(0.20) = 0.447` derived independently).

**Why it matters:** it says per-hop retrieval metrics systematically overstate
what an intervention does for multi-hop certification, which is a claim about
evaluation practice, not just about this defense. Not anticipated by S21's
candidates (2608.22872 is ASR-noise amplification, a different mechanism).

### M10. The corpus is answer-rich and support-poor **[MINE-MEASURED]**

Median corpus occurrences of the gold answer: **412** (bridge), **324** (final)
over 21,015,324 passages. Items **provably** beyond any retriever (`R < 2f+1`,
sound because support <= R): only **16/300 = 5.3%** [3.3, 8.5]. Yet median
retrieved support at k=10 is **1**, and `2f+1 = 3`.

So the scarce object is not the answer, it is a passage that **supports the
sub-question** rather than mentioning the answer. This is what makes depth
saturation coherent: precision(support | string hit) falls 0.736 -> 0.401 with
depth, so depth buys mentions, not support, and the ceiling is identical at
k=75 and k=100.

**Deliberately one-sided:** `R >= 2f+1` is NOT evidence that retrieval is at
fault, because R counts the string anywhere. The claim is a lower bound on
corpus limitation, nothing more.

### M11. Guaranteed runtime coverage under injection equals the model M set **[MINE-CANDIDATE, novelty sweep not run]**

Refines M1. Under injection with budget f, no sound runtime check can certify,
under the worst attack, a question whose clean top-k margin is at most 2f
(indistinguishability: planting f rival passages gives an observation that a
second world, with f gold passages planted instead, also gives). A check that
reads ranks k+1 to k+f certifies every question with margin above 2f under
every attack. So the bound is tight and attained; M1's plain check needs about
4f. Measured (T1-RESULT): at k = 10 the plain check keeps 3.0% of the 7.0%
model M set under the worst single injection on both datasets; on clean
inputs the lookahead check certifies 12.0% (MuSiQue) and 17.3% (2Wiki), the
offline injection level. The proof technique is the standard two-worlds
argument from distributed-computing lower bounds.

### M12. One vote per article (match the vote to the attacker's unit) **[MINE-CANDIDATE, novelty sweep not run]**

Deduplicate the ranking by source, one vote per article. Sound under an
article- or document-level budget for both injection (one slot per planted
document) and edits (one vote per edited article, re-ranking included).
Measured (T1-RESULT): article-level edits 4.7% vs 0.7% (MuSiQue, k = 10),
11.7% vs 2.7% (k = 50); 2Wiki 2.0% vs 0.3%. Under injection with a document
budget it is the honest number: 9.3% / 5.7% at k = 10. Related idea in another
field: Sybil resistance counts identities, not messages (Douceur 2002).
Open: reading each article's retrieved passages together (one call per
article) instead of its top passage only. The adaptive attacker is now done
(T4: title collisions; M18). The document-injection figure at k = 50 on
MuSiQue is 15.7% after the short-list correction.

### M13. Runtime verification needs 2f + 1 independent sources, for any defense **[MINE-CANDIDATE, modest]**

THEORY section 13. This is the classical honest-majority (breakdown point) bound
stated for RAG, so it cannot carry a paper alone. Its value is that it makes a
corpus measurement apply to every aggregation rule. P21 and P22 are the neighbours.

### M14. Corpus census of independent sources per hop **[MINE-CANDIDATE, done]**

T2-1. No paper found that measures, for certified RAG, how many independent articles
state each fact. P23 measures redundancy for a different purpose. The first version
of the census claimed a hard upper bound and that claim was withdrawn (CORRECTION,
2026-11-22); the rebuilt census reports a bracket with a measured recall. Final, after AUDIT-2: both hops have 3+ voting articles on 39.3% of MuSiQue and 26.3% of 2Wiki questions, 25.3% and 12.0% when the articles must state the fact. An estimate, not a bound.

### M15. Certificates concentrate on facts the model already knows **[NARROWED BY P19]**

T2-2. The general point, that robustness evaluations are flattered by the model's
own knowledge, is P19 and must be cited as such. What may remain ours is the
certified, per-hop version: known questions are 24.3% of MuSiQue and 51.4% of its
certified questions. Read P19's full text before claiming even that.

### M16. The model's answer as a protected vote, with an exact certificate **[MINE-CANDIDATE, narrowed by P20]**

T3. No paper found that puts the closed-book answer inside a certified bound.
`anchored_certified` is exact for both threat models. The tension it exposes, between
resisting attacks and accepting real updates, is already named by P20; Proposition 3
is an elementary formal statement of it and the measured curve is the contribution.

### M17. A passage budget does not bound a document attacker, measured on certified answers **[MINE-CANDIDATE, narrowed by P27]**

T4. RobustRAG's text, read in full including appendices, counts passages everywhere and never considers several passages from one source. After the audit's corrections, one planted document of 5 chunks changes 93.2% (MuSiQue) and 100.0% (2Wiki) of hops certified at f = 1, k = 10; 10 chunks get the run-time check to certify the attacker's answer on 97.0% and 100.0%. Proposition 4 in THEORY section 15: floor(k/2) + f + 1 top-ranked chunks force a false certificate on any evidence (elementary, tested exhaustively). The observation that RobustRAG's assumption can be exceeded is P27's; what appears to be ours is the measurement on certified answers, the false certificate, and the forced-outcome bound. T4c shows the attack does not need repetitive text.

### M18. The exact certificate for one vote per source, including short lists **[MINE-CANDIDATE, modest]**

THEORY section 15, Theorem 3. Exact for any list length, tested by enumeration. The short-list term is not cosmetic: without it two certified hops flipped in T4. One vote per source held in every cell of the attack, and a forged title defeats one vote per title on 23.9% and 44.9% of hops, so the guarantee depends on authenticated source identity (the Sybil argument, Douceur 2002).

---

## 3. RETRACTED. Claimed, then withdrawn.

### R8. "My isolated prompt makes certification LOOK EASIER than RobustRAG's"
**Retracted 2026-09-22 by direct measurement.** docs/PROMPT_FIDELITY.md argued
that unconstrained answer length fragments `n2` and therefore inflates my
certification rates. The paired arm (n=600, $9.84) shows the opposite at
p=0.0000: their prompt certifies 0.292 vs my 0.235 at f=1, k=20. The driver is
the **abstention rate** (mine 0.824, theirs 0.771), not answer length, and it
raises `n1` by +0.69 against `n2` by +0.19. **All arm-A certification rates in
this repo are understated.** The qualitative conclusions (H3 falsified, M8
coverage-limited) survive on both prompts and were re-checked, not assumed.


| claim | why withdrawn |
|---|---|
| "The redundancy bound is new" | It is P1, classical. I had even listed the DPA lineage in my own reading list as superset risk and then presented it as a contribution anyway |
| "Nobody certifies a generated intermediate artifact anywhere in certified robustness" | P14. IBP and CROWN certify intermediate activations as their central activity |
| "Retriever objectives are misaligned with certification" | P5 and P6. Weller et al. already build a redundancy defense with diversity-seeking query augmentation |
| "Bound validated on 15/15 conditions" | **Circular.** `r_ret` and the certification check both came from the same vote counts, so it was a unit test of my counting rule, not a prediction |
| "Multi-hop benchmarks cannot support certification evaluation" (C2 as stated) | Aimed at the wrong target. Stealth Lens observed the failure under OPEN retrieval (Wikipedia, k=10), not in a curated context, so the by-construction critique does not touch it |
| "Retrieval depth k is not a defender lever" | Measured at k<=30 on a pooled MuSiQue corpus. Weller et al. retrieve **k=100**. Wrong corpus, wrong depth |
| "Template evidence-dependence at 3-4 hops" (0.291) | Target-index bug: scored against `hops[1]` for every hop count while the prompt asked for the FINAL step |

---

## 4. Experiment record

All model calls used **claude-sonnet-5** unless noted. **Why Sonnet 5 and not
Opus:** these are bulk extraction calls where the useful output is 9 tokens. At
5,000 calls Opus would cost 2.5x for a task that does not need frontier
reasoning, and `effort: low` keeps thinking tokens from dominating the output
bill. **Why an API model at all rather than the local flan-t5-xl:** flan-t5-xl is
a 3B model from 2022, and a RED abstention gate on it would be uninterpretable
(capability or mechanism?). A GREEN gate on a stronger model is the conservative
direction. `max_new_tokens=64` throughout because every answer is an entity.

### EA0. Abstention gate. 5,000 calls, $2.96

**Question.** Can an isolated group answer a single-hop sub-question at all, and
can a one-passage group write the next sub-question?

**Why it ran first.** If groups always abstain, no certificate can ever fire and
nothing downstream is measurable. Stealth Lens (P8) reports exactly that on
HotpotQA.

**Data.** MuSiQue 2-hop bridge, n=50, the dataset's own 20 candidate paragraphs
as the isolation groups at omega=1. **Why no retriever:** removes retrieval as a
confound and guarantees the supporting passage is present, so a red gate is red
for a real reason. Also needs no GPU.

**Prompts.** `ISOLATED_PROMPT` for the answer side and `DECOMPOSE_PROMPT` for the
decomposition side, both reproduced in section 5 below.

**Result.** Gold-support groups abstain 0.330 with EM 0.470; distractors abstain
0.994 with EM 0.001. 1/100 hops certifiable at f=1. Decomposition side: gold
groups skip 0.040 and produce the correct bridge entity 0.960.

### S1. Slot redundancy. 0 calls, $0

Reanalysis of EA0's decomposition rows. Mean slot margin 1.26 vs answer margin
0.48; slot larger or equal on 98% of hops; plurality slot winner correct 98%.

### S2. Certification combinatorics. 0 calls, $0

Exact counting over disjoint and overlapping partitions, both threat models. 11
tests. Found and fixed my own invalid comparison (displacement for disjoint,
addition for overlapping). Overlapping never beats disjoint under a fixed threat
model.

### S3. r(k) with BM25. 480 calls, $0.26

BM25 over 15,422 deduplicated pooled MuSiQue paragraphs, top-30 retrieved once so
r(k) is a prefix count. **Why BM25:** no GPU needed, and a weaker retriever makes
the redundancy number a lower bound, which is the useful direction. **Retracted
conclusion:** the corpus was wrong for the claim.

### S4. Controlled redundancy. 725 calls, $0.55

Injected r in 1..5 and f in 0..2. **Design trick:** an isolated answer depends
only on (passage, question), so each passage was generated ONCE and the 15-cell
grid simulated from cached answers. Paraphrases generated with
`PARAPHRASE_PROMPT` to manufacture independently-worded support; validity
measured (copies correct 0.63 vs originals 0.64, token Jaccard median 0.40).
**The 15/15 validation from this run is retracted as circular.**

### S6. Keyword aggregation. 0 calls, $0

Tested my own aggregation choice as a threat to validity. Keyword aggregation
moves the f=1 threshold from r=4 to r=3 but cannot help at r<=2 structurally.
**Fidelity gap (Q11):** my thresholds were alpha as a raw count and beta as a
fraction; RobustRAG's actual form is `mu = min(alpha * n, beta)` with alpha ~ 0.3
and beta ~ 3. So S6's numbers are about my thresholds, not theirs.

### S7. Corpus redundancy R. 0 model calls, $0

MediaWiki search, one call per fact, counting articles co-mentioning subject and
answer. Median R = 19, 89% of facts at R >= 3, vs R = 1 on MuSiQue by
construction. **Three routes to measuring r ruled out on evidence:**
question-shaped search returned zero titles for 3/8 sub-questions;
`prop=extracts` sustained HTTP 429 at 1 req/sec with backoff; snippets contained
the gold answer in 0-1 of 10 despite totalhits in the thousands.

### S11. Template determinacy, first attempt. 180 calls, $0.11. FAILED

Free-text sub-question generation compared by Jaccard over predicate content
words. **Invalid twice:** condition-A compliance 0.56 (the model wrote hop 0),
and the metric counted verbosity because condition A writes self-contained
questions restating the chain.

### E2. Template determinacy, relation labels. 900 calls, $2.18

**Why redesigned this way.** Scoring a free-text generation against a free-text
reference conflates phrasing with content. MuSiQue writes 29-42% of hop-1
sub-questions as explicit triples (`#1 >> spouse`), so the gold RELATION is a
LABEL. Both conditions choose from an identical closed 56-relation inventory via
**structured output** (`output_config.format`, JSON schema with an enum), which
removes the verbosity term, the hop-selection ambiguity and any leakage
asymmetry, and makes scoring exact.

**Prompts.** `PROMPT_A` (question only) and `PROMPT_B` (question plus hop-0
evidence), reproduced below. The only difference between them is the evidence
block.

**Result.** 2-hop valid: acc_A = acc_B = 0.953, agree 0.987, correct-when-agree
0.96, n=150. 3-4 hop invalid: target-index bug.

---

### H2-judge. r_string / r_judge / r_extract on 21M passages, n=300. 24,000 calls, $43.20

FTS5 BM25 over 21,015,324 passages. Judge `claude-opus-5` (NOT the extractor),
extractor `claude-sonnet-5` effort low. Two traps fixed before the run: judge
and extractor only ran on the top `k_llm`, so `r_judge@k` for `k > k_llm` is a
TRUNCATION and is left unset rather than reported; and R-AUROC is self-describing
when no oracle R is merged. **H0 CONFIRMED** (AUROC 0.916 r_judge, 0.875
r_string, 0.540 corpus R). **H1 FALSIFIED** (ratio 0.905, CI [0.68, 1.19]).

### H4a. Depth curve, ranks 20-99 on 50 items. 8,000 judge calls

Reuses H2's ranks 0-19. Bridge frac r_judge>=3 rises 0.340 -> 0.440, final
0.400 -> 0.620, **saturating at k=75**. Marginal yield collapses: fraction of
passages supporting falls 0.1185 -> 0.025, precision(support | string hit)
0.736 -> 0.401.

### E7. Augmentation + RRF at matched k. 196 calls, $0.36

5 rewrites per query, reciprocal rank fusion (constant 60), **matched k=20** so
augmentation is isolated from depth. 1,904 of 2,000 fused slots reused from H2
and H4a. Per hop significant (p=0.002, p=0.049); **conjunction 9/50 -> 10/50,
exact McNemar p=1.0000**. Gains uncorrelated across hops (3 both-hop
improvements vs 2.60 expected).

### H3 analyses. 0 calls, $0

Failure decomposition, depth ceiling, subsample skew, retriever requirement,
corpus-vs-retrieval, free-diagnostic. All from saved rows. Produced M8, M9, M10
and caught a **circular predictor** (`margin` at AUROC 0.999 is the certificate
condition minus one clause; verified 600/600 agreement, zero discordance).

### H3-deep. Offline certificate at k<=75, all 300 items, extract-only

The certificate needs no judge: `n1` and `n2` are both the extractor's own
votes. Ranks 0-19 reused, 33,000 new calls, priced from a 20-call probe at
$22.66. **Fidelity gate:** re-derives `extract_label` for all 12,000 saved
ranks from their saved `extract_answer` and aborts unless every one reproduces.
It did, 12,000/12,000 exact, which proves the deep arm differs from H2 in
exactly one variable.

### H3-prompt-fidelity. RobustRAG's released prompt as a paired arm. ~12,000 calls

Arm A is H2's extracts (reused, $0); arm B is RobustRAG's `QA_PROMPT_TMPL_GPT`
fetched at run time, pinned by sha256 `3f94a4d7...`, extracted by
`ast.literal_eval` (their repo declares no license, so it is not vendored).
Passage rendering held identical in both arms on purpose. Exact McNemar on
discordant per-query certification. Pre-registered directional prediction
recorded in docs/PROMPT_FIDELITY.md **before** running.


## 5. Prompt templates, verbatim

```
ISOLATED_PROMPT  (the isolated-generation call; every vote comes from this)

    Answer the question using ONLY the passage below.
    If the passage does not contain the answer, reply exactly: I don't know.

    Passage:
    {passage}

    Question: {question}
    Answer:
```

Design notes: "ONLY the passage" is what makes Lemma 1's premise hold, and the
exact abstention string is what makes abstentions countable rather than fuzzy.
Reconstructed from RobustRAG's description and **not yet diffed against their
released prompt**, which is a live fidelity gap since the abstention rate is very
sensitive to it.

```
DECOMPOSE_PROMPT  (one isolated group proposes the next sub-question)

    You are breaking a complex question into simpler steps.

    Complex question: {question}

    Evidence found so far:
    {evidence}

    Write the single next follow-up question needed to answer the complex
    question.
    If this evidence does not let you determine the next step, reply exactly:
    SKIP

    Next follow-up question:
```

```
PARAPHRASE_PROMPT  (S4 only; manufactures independently-worded support)

    Rewrite the passage below so it states the same facts in completely
    different words. Change sentence structure and vocabulary. Do not add or
    remove facts. Keep it to two or three sentences. Output only the rewritten
    passage.

    Passage:
    {passage}

    Rewritten:
```

```
E2 PROMPT_A  (question only)

    A complex question is answered in several steps. Each step asks for one
    relation about one entity.

    Complex question: {question}

    The FINAL step asks for a relation about an entity found in an earlier step.
    You do not know that entity. From the list, choose the relation the FINAL
    step asks for.

    Relations:
    {inventory}

E2 PROMPT_B  (identical, plus one evidence block)

    ... Complex question: {question}

    Evidence retrieved for the FIRST step:
    {evidence}

    The FINAL step asks for a relation ...
```

The only textual difference between A and B is the evidence block. That is the
"state what differs between arms" discipline adopted after three failed designs,
and it is why the 2-hop arm is trustworthy while the deep arm (which also
differed in which hop the label came from) is not.

---

## 6. Models used, and why each

| model | where | why |
|---|---|---|
| claude-sonnet-5, effort low | every model call so far | bulk extraction, 9-token outputs, 2.5x cheaper than Opus, and low effort prevents thinking tokens dominating |
| flan-t5-xl (3B, 2022) | the inherited baseline, NOT used for any reported number | too weak for an interpretable gate; a red result would be ambiguous between capability and mechanism |
| BM25 (rank-bm25) | S3 retrieval | CPU only; weaker than dense, so redundancy measured is a lower bound |
| DeBERTa-v3-large-MNLI + an LLM judge | **planned, E1** | `r_ret` must be judged independently of the votes or the predictor is circular. Two judges plus 200 human labels because LLM judges over-accept paraphrases |
| Contriever, e5-large-v2 | **planned, E1, needs HPC** | Contriever matches prior work so numbers compare to Stealth Lens; e5 is KidnapRAG's retriever |
| Llama-3.1-8B, Mistral-7B, Qwen2.5-7B | **planned, Tier 2** | decoding aggregation needs logit access, which an API cannot give |
