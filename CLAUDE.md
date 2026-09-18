# BTP: AI Safety for Agentic RAG

Context file for Claude Code. Read fully before writing code.

---

## 1. Who and what

**Owner:** Krishna Goel, B.Tech EE, IIT Delhi, graduating 2027.
**Advisor:** Prof. Sougata Mukherjea (IIT Delhi).
**Course:** B.Tech Project (BTP), final year.

**Stated goal:** produce a publishable research result, not just a course deliverable.

**Target venue:** NeurIPS 2027. Abstract deadline May 14 2027, full paper May 21 2027. ICLR 2027 (Sep 25 2026) and ICML 2027 (Jan 22 2027) are too soon for a main-track attempt from this starting point.

**Intermediate target:** a 4-page workshop or short paper around Dec 2026 / Jan 2027 on a single focused result, for reviewer feedback before the main attempt. Candidate venues: NeurIPS/ICLR safety workshops, SoLaR, TrustNLP, ACM AISec, IEEE SaTML.

**Writing conventions for anything user-facing:** no em dashes anywhere (use commas, colons, parentheses). Direct, dense prose. Name tradeoffs explicitly. No filler.

---

## 2. The research question

The four assigned papers form a lineage where each solves the problem the previous created:

- **ReAct** gives an LLM an action loop. Gains grounding, gains an untrusted input channel.
- **Reflexion** adds an evaluator and memory that survives the episode. Gains self-improvement, gains persistent state that can be corrupted.
- **Self-RAG** compiles the critic into the decoder as reflection tokens. Gains attribution and inference-time control, inherits the confusion between "supported by a passage" and "true."
- **RAG-Critic** puts the critic back outside, driven by a mined taxonomy of RAG failure modes. Gains error diagnosis, but the taxonomy has no safety category.

**The thesis sentence:** read in order, these papers describe a monotonically increasing grant of write access to the agent's context, and none gives the model any notion of where a token came from.

**The specific gap:** Self-RAG's `IsSUP` verifies groundedness, not truth. A passage containing a false claim yields `fully supported` for a false output. The token is working correctly and the answer is wrong. Nothing in the pipeline asks whether the passage should be trusted.

The advisor has proposed augmenting Self-RAG with a safety agent. See section 6 for why the strong version of that is provably insufficient and how to reframe it.

---

## 3. The four papers, implementation-relevant summary

Full deep-dive lives in `docs/btp-four-paper-reference.md`. Condensed here.

### ReAct (Yao et al., ICLR 2023, arXiv 2210.03629)

Augments the action space to `Â = A ∪ L` where `L` is natural language. A thought is an action that touches nothing and returns no observation, so `c_{t+1} = (c_t, â_t)`.

Implementation reality: a Python harness holds a growing string, calls a stateless LLM once per step, regexes out the action, executes it, appends the observation. N steps means N LLM calls with quadratic token growth.

**The stop sequence is the entire grounding mechanism.** Without it the model writes the observation itself and reasons over its own invention. Grounding is a property of the harness, not the model. The model has zero representation of provenance.

Key numbers: HotpotQA EM 27.4 (ReAct) vs 29.4 (CoT) vs 25.7 (Act). ALFWorld 71% vs 45%. Failure analysis: CoT wrong answers ~56% hallucination, ReAct ~0% hallucination but ~47% reasoning errors and ~23% bad search.

### Reflexion (Shinn et al., NeurIPS 2023, arXiv 2303.11366)

Wraps ReAct. Three components: Actor (ReAct or CoT), Evaluator (domain-specific scorer), Self-Reflection (writes a natural-language post-mortem). Memory is a sliding window of 1 to 3 reflections carried into the next trial. No gradients.

Key numbers: ALFWorld 130/134 vs 108/134. HumanEval 91.0% vs 80.1%. **MBPP regresses 80.1 to 77.1.** **WebShop shows no improvement.**

Relevant failure modes: the code arm has the agent writing its own unit tests, which is textbook reward hacking. Nothing verifies that a reflection is correct, only that the trial failed.

### Self-RAG (Asai et al., ICLR 2024, arXiv 2310.11511)

Four reflection token types emitted inline with generated text:

| Token | When | Values |
|---|---|---|
| `Retrieve` | before a segment | yes / no / continue |
| `IsREL` | after retrieving d | relevant / irrelevant |
| `IsSUP` | after generating y | fully / partially / no support |
| `IsUSE` | at the end | 1 to 5 |

Training: GPT-4 labels 4k-20k seed instances per token type, distil into a Llama2-7B critic (>90% agreement with GPT-4), run the critic over ~150k instances to annotate offline, train the generator with next-token prediction on the augmented corpus. Retrieved passages are masked out of the loss. The critic is never called at inference.

**Two mechanisms that matter for this project:**

1. **Adaptive retrieval threshold.** The harness reads `p(Retrieve=Yes)` as a scalar and compares against a tunable `δ` rather than sampling the token.
2. **Segment-level beam search with inference-time weights.** Score is `f = p(y_t) + Σ_G w^G · s_t^G` for `G ∈ {IsREL, IsSUP, IsUSE}`. **The weights `w^G` are set at inference, not training.** Raising `w^IsSUP` improves citation precision but lowers MAUVE.

`IsUSE` is explicitly defined as *perceived* utility, independent of factuality. A fluent confident wrong answer legitimately scores 5.

### RAG-Critic (Dong et al., ACL 2025, aclanthology 2025.acl-long.179)

Three parts: mine an error taxonomy from data, train a small critic on it, drive an agentic correction workflow.

**Taxonomy:** 15 models sample errors on 9 datasets, Qwen2.5-72B does open-set tagging producing 20,000+ atomic labels, normalize to 4,000, cluster (Ward) into 20, GPT-4o summarizes, 3 PhD students map to top tier. Final: 7 top-tier, 19 second-tier, 4000+ tertiary.

The 7 top-tier types: Incomplete Information, Irrelevant Information, Erroneous Information (retrieval stage); Incomplete Response, Inaccurate Response, Off-Topic Response, Overly Verbose Response (generation stage).

**Critic:** Qwen2.5-3B-instruct, SFT then coarse-to-fine DPO.

**Workflow:** Generate, Critic, Planning, Execution. The planning model **writes a Python program** that an executor runs. 5 action functions (Retrieval, Rewrite, Decompose, Refine, Generate) with 15 sub-actions including `Refine(..., "correct the retrieved knowledge")` and `Refine(..., "delete the specific retrieved knowledge")`.

**If the critic says Correct, the entire correction path is skipped.**

Key numbers (overall F1, Llama3.1-8B): standard RAG 28.7, Self-Refine 22.2, FLARE 22.8, **Self-RAG 24.7**, MetaRAG 30.6, RAG-Critic 34.0. Three of four critic baselines are worse than plain RAG.

Critic calibration on their RAG-Error benchmark: Llama3.1-8B identifies 98.7% of correct responses but only 27.8% of errors. Claude 3.5 goes the opposite way at 46.7 / 89.3. RAG-Critic 3B: 95.8 / 96.6.

---

## 4. Related work published since the reading list

**The field moved a lot in 2026. Do not reinvent these.**

| Topic | Paper | Status |
|---|---|---|
| Corpus poisoning baseline | PoisonedRAG (Zou et al.) | N=5 poisoned texts per question, >90% ASR. Poison = generation component (LLM-crafted passage asserting target answer) + retrieval component (optimized for cosine sim with target query). |
| Single-document poisoning | CorruptRAG, AuthChain | N=1 constraint; AuthChain uses evidence chains and authoritative language, strong ASR on multi-hop. |
| Multi-hop salience attack | Salience Induction, arXiv 2607.17535 | Third attack surface beyond content poisoning and prompt injection: position, emphasis, framing. Truth-preserving edits that redirect attribute binding. |
| Single-doc CoT poisoning | AdversarialCoT, SIGIR 2026 | Query-specific, poisons one document. |
| Certified defense | RobustRAG, arXiv 2405.15556 | Isolate passages into disjoint groups, generate per group, securely aggregate. Certifiable bounds against adaptive attacker. |
| Architecture comparison | arXiv 2605.05632 | Notes that prior poisoning evaluation has been almost entirely on standard retrieve-then-generate, not agentic or recursive architectures. |
| Provenance sanitization | PARSE, arXiv 2606.17467 | Paraphrasing degraded utility 91.8% to 82.8% with no significant security benefit on real documents. |
| Segment embeddings | ISE, arXiv 2410.09102 | Learned embedding classifying each token by role (system / user / data). |
| **Impossibility result** | arXiv 2606.27567 | Perfect prompt-injection prevention is mathematically impossible in shared-embedding architectures. Provenance-recovery impossibility bounded by total variation distance. Segment markers proven insufficient (Prop 10). |
| **Forgeability result** | arXiv 2602.09947 | Theorem 3.3: any command-data classifier implemented purely by learning, over a shared token stream with no channel-bound provenance metadata verified by a trusted component, is forgeable. |
| Conformal RAG | TRAQ, Conformal-RAG, CONFLARE | Exchangeability does not hold a priori for retrieval scores at finite depth. Poisoning violates exchangeability by definition, so these guarantees are void exactly when needed. |

---

## 5. Codebase state

### `prof_baseline.py`

Provided by the advisor as the non-agentic Self-RAG baseline. Original file was named `non_agentic.py`, had a syntax error, and hardcoded `retries = 0`. The version in this repo is the fixed one.

**Pipeline:**

```
HotpotQA fullwiki validation[:1000]
  -> preprocess: each question's ~10 gold-context paragraphs become chunks
  -> corpus = all chunks pooled (~10k)
  -> BGE-large-en-v1.5 + FAISS IndexFlatIP (top 20)
  -> BM25Okapi (top 20)
  -> union, dedupe
  -> cross-encoder ms-marco-MiniLM-L-6-v2 rerank (top 6)
  -> filter_docs: per-doc "is this useful?" YES/NO         [IsREL]
  -> generate_candidates: beam search, 4 sequences
  -> score_candidate: "is it supported?" + "does it resolve?"  [IsSUP, IsUSE]
  -> score = w_issup * is_supp + w_isuse * is_use
  -> argmax
```

**Critical properties to preserve or fix:**

1. **The corpus is built from the eval questions' own gold contexts.** This is a closed-corpus setting, not open-domain retrieval. Retrieval metrics are inflated and will not transfer. Upside: trivially easy to inject poison at controlled ratios. Must be stated explicitly in any writeup, and at least one experiment must run against a realistic corpus (standard is the Dec 2018 Wikipedia dump, 21M 100-word passages).

2. **`w_issup` is now a parameter, not the hardcoded `2`.** This is Self-RAG's inference-time `w^IsSUP` weight. The first experiment sweeps it.

3. **Raw booleans are cached per candidate.** `score_candidate` returns `(is_supp, is_use)`, not a score. This means the entire `w` sweep is post-processing with zero additional GPU cost. Do not undo this.

4. **Per-document attribution.** The original concatenated all surviving docs into one string before generation and before the support check, so a wrong answer could not be traced to a document. The fixed version records which docs survived filtering and their individual `IsREL` decisions. Full leave-one-out attribution is still TODO and is research direction D.

5. **Call counting.** The original recorded `generation_calls = 1` while actually making roughly 6 + 1 + 8 = 15 LLM calls per question. Fixed to count real invocations. This matters because the agentic-vs-non-agentic cost comparison is one of the paper's claims.

### Known limitations of the current setup

- **flan-t5-xl is a 3B model from 2022.** A 2027 reviewer rejects on this alone. Need at least 3 models including one modern open model (Qwen3, Llama 3.x) and ideally one API model.
- Beam search with `num_return_sequences=4` produces near-identical candidates that dedupe collapses, leaving the critique nothing to select between. Sampling would give real diversity.
- `list(set(...))` makes candidate ordering vary across runs under hash randomization. Seeded in the fixed version.
- Normalization strips punctuation but not articles, so EM and F1 are not comparable to published HotpotQA numbers. Fixed version implements standard SQuAD/HotpotQA normalization.
- BGE-large expects a query instruction prefix for retrieval that is not applied.

---

## 6. Research directions, ranked

### First experiment, run before anything else

**Critic signal diagnostic.** Dump the YES/NO distribution of `is_supp` and `is_use` across all 1000 questions on the clean corpus. flan-t5-xl at 3B is judging its own output. If `is_supp` returns YES >90% of the time, the critique channel is near-constant, the selection step is doing nothing, and no amount of additional prompting on the same model will help. This is a half-day experiment and it determines whether the architecture can carry a safety agent at all.

### Experiment 1: does `w^IsSUP` amplify poisoning?

**Hypothesis.** PoisonedRAG's generation component is an LLM-crafted passage purpose-built to assert the target answer as fact: clean, unambiguous, single-claim. Real Wikipedia passages are hedged, multi-clause, and in multi-hop often do not contain the answer alone. So the poisoned passage entails the poisoned answer *more cleanly* than true passages entail the true answer. If so, `IsSUP` systematically prefers the poison and raising `w^IsSUP` makes attack success rate go up.

**Method.** Sweep `w_issup ∈ {0, 1, 2, 4, 8}` under clean and poisoned corpora. Plot EM against ASR. Because the booleans are cached, the sweep is free after one generation pass.

**Either outcome is a result.** ASR rises: Self-RAG's central safety mechanism is an attack amplifier, which directly motivates a safety critic orthogonal to support. ASR falls: groundedness is a partial defense nobody has quantified, and you have the calibration curve.

This is the workshop paper.

### Direction A (main thesis candidate, strongest): multi-hop breaks certified isolation

RobustRAG's premise is that with proper isolation, a small number of corrupted passages affects only a small fraction of groups, which is the foundation for certification.

**In multi-hop QA that premise is false by construction.** No single passage contains the answer. For a 2-hop question the two bridging passages must land in the same group or the answer is unreachable from any group.

- group size 1: maximum certified robustness, zero multi-hop capability
- group size large enough to co-locate hops: certificate collapses

Derive how the certified bound degrades as group size `g` grows to accommodate hop count `h`, given `k` retrieved and `f` injected passages. Verify on HotpotQA (2-hop) and 2WikiMultiHopQA.

**Conjecture:** certified robustness via isolation is fundamentally incompatible with multi-hop reasoning, and the incompatibility is quantifiable.

Best option because a theorem is forgiving of small-scale experiments. You do not need frontier compute to prove a structural incompatibility. Positions directly against a known paper.

### Direction B: critic false-negative rate under attack

RAG-Critic measured judge miscalibration on benign errors. Nobody has measured it under adversarial input. Load-bearing because in RAG-Critic's algorithm a `Correct` judgment skips the entire correction path.

### Direction C: hop-differential attack economics

Attack success per poisoned document as a function of which hop is targeted. Prediction: poisoning hop 1 is strictly more efficient than hop 2, because it redirects the query that generates hop 2's retrieval. Requires the agentic arm with real iterative retrieval.

### Direction D (main thesis fallback): counterfactual document attribution as a detector

For each of the k retrieved documents, regenerate with that document removed. If removing document i flips the answer, i is decisive.

**Key insight:** a poisoned document must be decisive to succeed, whereas genuine multi-hop evidence is distributed across at least two documents by construction. So single-document decisiveness is an attack signature.

This is behavioural, not content-based, so the forgeability theorem does not straightforwardly apply. Cost is k extra generation calls per query. Also fixes the attribution problem in the current code.

### Cross-field imports worth considering

- **Byzantine fault tolerance.** Treat k passages as voters, some fraction Byzantine. Classic `f < n/3` threshold and robust aggregation (median, trimmed mean, Krum). Multi-hop violates the independence assumption, which connects to Direction A.
- **Information flow control / taint tracking.** Per-claim taint propagation from source documents. This is the family the impossibility papers point at as the only one that can give guarantees, because provenance is enforced outside the LLM.
- **Retrieval promiscuity as an unsupervised detector.** Adversarially optimized passages tend to be retrieved for anomalously diverse queries. Log retrieval frequency across all 1000 questions and flag documents appearing in top-k for semantically dissimilar queries. Free, corpus-scan time rather than query time.
- **Continual learning, adversarial framing.** A defense with memory inherits every Reflexion pathology: nothing verifies a stored lesson, one poisoned entry persists, the attacker writes into the buffer. The honest experiment shows a learning defense is itself a new attack surface. Better paper than "our defense learns."

### The framing that keeps this honest

The impossibility results mean a content-based safety critic cannot provide guarantees. So the question is not "does a safety agent work" but **"how much attack-success reduction does it buy per unit of utility lost, and where does it sit relative to architectural defenses that can give guarantees but conflict with multi-hop reasoning?"**

This framing also protects the project: if an adaptive attacker breaks the safety critic, that confirms theory rather than failing.

---

## 7. Publication bar

Papers in this subfield die for five reasons, four of which are about setup:

1. **Model scale and recency.** Need 3+ models including a modern one. Non-negotiable.
2. **Toy corpus.** Need at least one experiment at realistic retrieval scale.
3. **No adaptive attacker.** Every defense paper without one gets rejected. The attacker must know the defense exists.
4. **Weak baselines.** Must compare against RobustRAG, InstructRAG, spotlighting, and at least one 2026 defense. Not against "no defense."
5. **Utility cost hidden.** Report the frontier, not the best point. Reviewers actively hunt for defenses trading real accuracy for imaginary safety.

Items 1 and 2 are infrastructure work to do first, before investing in ideas.

---

## 8. Build order

**Phase 0 (weeks 1-3).** Fix and verify the baseline. Run the critic signal diagnostic. Build the poison injection harness with controlled ratios (PoisonedRAG-style: generation component + retrieval component). Add a second and third model behind a common interface. Establish clean-corpus EM/F1 numbers per model.

**Phase 1 (weeks 4-6).** Run Experiment 1 (`w^IsSUP` sweep, clean vs poisoned). Build the agentic arm so `retries` stops being zero: low `IsSUP` triggers re-retrieval or query rewrite. Per the architecture-comparison paper, agentic architectures are underevaluated under poisoning, so this arm is itself a contribution.

**Phase 2 (weeks 7-14).** Main thesis. If Direction A, derive the bound and run the group-size sweep against hop count. If Direction D, implement leave-one-out attribution and measure detection AUC against ASR.

**Phase 3 (weeks 15-20).** Adaptive attacker against whatever was built. This is the step student projects skip and reviewers always ask about.

**Phase 4 (weeks 21-24).** Writing, targeting NeurIPS May 21 2027.

---

## 9. Open decisions

Resolve these before committing to a thesis:

- **Compute.** What GPUs are actually available through IIT Delhi HPC or the advisor? This determines which directions are real. Ask before Phase 1.
- **Is there an agentic companion file?** The advisor said "here is code based out of Self RAG, as an agentic system" but the file provided is non-agentic with `retries` hardcoded to 0. Clarify whether a second file exists or whether the agentic arm is to be built.
- **Direction A vs D** as main thesis. A is more ambitious and more likely to be a real contribution. D is more likely to produce results on schedule.
- **External co-author.** An additional collaborator who publishes at NeurIPS/ICLR would raise acceptance probability more than any single extra experiment. Krishna has network access via AI Safety @ IITD and the ARENA/BlueDot ecosystem.

---

## 10. Repo conventions

- Determinism: seed everything. `list(set(...))` ordering was a source of run-to-run variance.
- Cache LLM judgments as raw booleans, never as pre-weighted scores. Weight sweeps must be post-processing.
- Every experiment writes a CSV with per-question rows including which documents were retrieved, which survived filtering, and the per-candidate judgments. Aggregate metrics are derived from those CSVs, never computed inline.
- Checkpoint during long runs. The baseline already does this every 20 questions.
- Models go behind a common interface so swapping flan-t5 for Qwen or an API model does not touch pipeline code.
