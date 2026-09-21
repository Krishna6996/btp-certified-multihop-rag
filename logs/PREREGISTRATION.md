# Pre-registration

**Frozen 2026-09-21T15:46Z, before E1/E2/E3 run.**

These thresholds are fixed. If one turns out badly chosen, the paper SAYS SO
rather than silently adjusting it. Any change to this file after the freeze
timestamp must be logged as a deviation in RESEARCH_LOG.md with a reason, and
the original value must remain visible.

---

## Hypothesis

In multi-hop RAG, what can be certified is whatever the retriever supports
redundantly. Per-hop **retrieved** redundancy governs certifiability; bridge
entities are retrieved more redundantly than final answers; so certifying the
decomposition and composing per-hop certificates gives non-vacuous end-to-end
guarantees where certifying the undecomposed question gives none.

---

## Falsifiable claims and kill criteria

### H0, the governing variable

For deterministic isolate-then-aggregate certificates, per-query certifiability
at budget f is predicted by:

    eta * r_ret - r_2 > 2f

- `r_ret`  unique retrieved passages entailing the gold answer, **judged
  independently of the certifier**
- `r_2`    retrieved support for the strongest competing answer
- `eta`    extraction rate on supporting passages

| outcome | threshold |
|---|---|
| CONFIRMED | independent measurements predict certifier output at **AUROC >= 0.90** |
| FALSIFIED | **AUROC < 0.75** |
| inconclusive | 0.75 <= AUROC < 0.90, reported as such |

**Additional necessary condition:** corpus redundancy R must predict **worse**
than r_ret. If R predicts as well or better, the "retrieved, not corpus" claim
is empty and must be withdrawn.

### H1, the asymmetry

Bridge-hop sub-questions have higher r_ret than final-hop sub-questions on the
same questions.

| outcome | threshold |
|---|---|
| CONFIRMED | certifiable-fraction ratio (bridge / final) **>= 1.5** with CI excluding 1, on **>= 2 of 3 datasets** and **>= 2 retrievers** |
| FALSIFIED | CI includes 1 anywhere it is tested |

### H2, the decomposer is attackable and certifiable

With f injected passages in hop-1 top-k:

| outcome | threshold |
|---|---|
| CONFIRMED | vanilla evidence-conditioned decomposer hijacked at **>= 30%**, AND isolated decomposition hijack rate is **exactly 0 on certified queries** and below vanilla on uncertified |
| FALSIFIED | vanilla hijack **< 10%**. H2 is then **DROPPED, not softened** |

### H3, composition (the headline)

End-to-end certified accuracy on 2-hop questions at f=1, k=10.

| outcome | threshold |
|---|---|
| CONFIRMED | **>= 20%**, against **< 5%** for RobustRAG on the undecomposed question |
| FALSIFIED | **< 10%** |

### H4, retrieval is the lever

Certification-aware retrieval (query augmentation, near-duplicate dedup, k up to
100) at fixed corpus-level budget f.

| outcome | threshold |
|---|---|
| CONFIRMED | certifiable fraction rises **monotonically**, clean accuracy cost **< 5 points** |
| FALSIFIED | certifiable fraction gains **< 5 points** from k=10 to the best augmented configuration |

---

## Theory, scoped

- **Proposition 1 (feasibility).** `eta * r_ret - r_2 > 2f`, stated for
  **deterministic worst-case certificates over exchangeable passages**, with
  partition invariance as a lemma. Positioned explicitly as the exact form of
  Weller et al.'s CAR heuristic (">5 unique passages of 100" is f=2). A
  **proposition, not a theorem**. Its value is H0's independent validation.
- **Theorem 1 (composition under a shared budget).** The attacker publishes f
  documents once; they may appear in any hop's top-k. If hop-1's sub-question is
  certified stable at budget f, hop-2 retrieval equals clean retrieval plus at
  most f injections, so a hop-2 certificate at budget f composes end-to-end at
  budget f. Content: query stability is what keeps the per-hop threat model
  well-defined across hops. Without it hop-2 retrieval is entirely
  attacker-controlled, which is KidnapRAG.
- **Proposition 2 (runtime stability certificate).** Observed vote lead > 2f
  implies the decomposition is certified stable, with no reference answer and no
  knowledge of which passages are benign. Report
  `P(correct | certified)` against `P(correct | uncertified)` in every table.
- **T4, optional.** Random partitions at omega > 1 and the hypergeometric
  co-location regime. Tier 2 only, not load-bearing.

### Explicitly NOT claimed

1. That the feasibility bound is new.
2. That this is the first certified intermediate artifact in certified
   robustness. IBP and CROWN certify intermediate activations as their central
   activity; TPA certifies tool-call arguments. **Claims restricted to
   inference-time RAG defenses.**
3. That RobustRAG is broken.

---

## Threat model, fixed once

Attacker publishes **f unique documents** to the corpus, knows the defense, and
can craft them to be retrieved by any query in any hop (KidnapRAG's black-box
model). Primary: passage **injection**. Appendix: passage **modification**
(RobustRAG Appendix A-C). Adaptive attacker against the isolated decomposer
chooses the runner-up slot and maximises per-passage extractability; on queries
with lead <= f it can win, on others it cannot by construction. **Attack success
is reported separately on certified and uncertified queries, always.**

---

## Setup, fixed once

- **Datasets:** HotpotQA bridge (2-hop); MuSiQue-Ans 2-4 hop (gold decompositions
  and relation labels); 2WikiMultihopQA (evidence triples, includes comparison).
  KidnapRAG released poisoned corpora for all three.
- **Corpus and retrievers:** the Wikipedia passage dump PoisonedRAG uses, so
  numbers are comparable to Stealth Lens. Contriever (matches prior work), BM25,
  e5-large-v2 (KidnapRAG's retriever).
- **Models:** Llama-3.1-8B-Instruct, Mistral-7B-Instruct, Qwen2.5-7B-Instruct
  locally (needed for decoding aggregation and logit access); one API model for
  keyword aggregation and as one of two judges.
- **Support judgments:** DeBERTa-v3-large-MNLI plus an LLM judge, calibrated on
  **200 human-labelled passages**, because LLM judges over-accept paraphrases.
- **Canonical sub-question:** a (relation, slot) pair. Relation from MuSiQue's
  inventory or normalised by a fixed prompt; slot resolved through Wikipedia
  redirects. Fallback if canonicalisation costs **> 5 points** of clean accuracy:
  secure decoding over sub-question tokens.
- **Statistics:** Wilson intervals everywhere. **n >= 300 per headline cell.**
  Three seeds where sampling is involved. **Anything under n=100 is labelled a
  pilot** in the log and in the paper.

---

## Standing rules

1. `r_ret` is **never** computed from the certifier's own votes.
2. Every result carries **n and an interval**.
3. Every defense number is paired with the **strongest attack** available.
4. **Stability and correctness are separate columns** in every table.
5. The **four-anchor forward-citation sweep** (RobustRAG, PoisonedRAG,
   ReliabilityRAG, Weller et al.) runs **before the first paragraph is drafted**.
6. Thresholds in this file are not moved. A badly chosen one is reported as
   badly chosen.

---

## Tier 0 decision rule

At the end of E1/E2/E3:

- If E1 shows **median r_ret < 3 at k=10 on both hops with no asymmetry**, skip
  directly to E7. Retrieval becomes the only story.
- If asymmetry holds, proceed in order.

## Paper selected by Tier 0

| Tier 0 outcome | paper |
|---|---|
| asymmetry holds, E2 shows evidence-conditioned templates matter | "Certify the Question" - full thesis, Theorem 1, Prop 2, E5 adversary, E7 |
| asymmetry holds, E2 shows templates question-determined | "Certify the Bridge, Then Compose" - C3 is honestly a slot certificate plus composition |
| no asymmetry, retrieval does not lift r_ret | "Where Certificates Cannot Live" - quantified bottleneck, H0's validated predictor as a diagnostic |

---

## Deviations and clarifications log

**2026-09-21T16:35Z, S14 (clarification, no threshold moved).** H3's
"end-to-end certified accuracy >= 20%" did not say which certificate. Two
exist (THEORY.md Prop 2b): the OFFLINE certificate (clean margin > 2f under
Model M; the robustness the system has) and the RUNTIME certificate (observed
lead > 2f; the robustness it can prove without a reference), and the runtime
one is provably lower. The 20% threshold is applied to the offline certificate,
which is what "certified accuracy" meant when written; the runtime figure is
reported beside it in every table. Budget model is named on every number
(A / I / M); the frozen hypothesis's "2f" is Model M.

**2026-09-21T16:35Z, S14 (clarification).** "Correct" in every two-column
table uses alias-aware matching (gold or `answer_aliases` as substring, or vice
versa) as the primary criterion, with strict exact match reported alongside.
Reason: every strictly-wrong certified case in S4 was an alias.
