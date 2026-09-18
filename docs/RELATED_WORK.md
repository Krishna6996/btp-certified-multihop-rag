# Related Work: Corpus Poisoning, Certified Defenses, and Groundedness under Attack

State of the field as of 18 September 2026. Produced by an 11-lane adversarial prior-art sweep
(28 agents, 847 tool calls, 124 unique candidates surfaced, 30 deep-read) plus six hostile-reviewer
refutation passes and a completeness critic.

**Read section 7 before section 2.** Section 7 is the only part of this document that can
invalidate the project's experimental premise, and it does not concern novelty.

---

## 1. Method and provenance

Every citation below was retrieved during the sweep. Nothing is cited from memory. Three
verification tiers are marked throughout:

- **[F]** full text fetched and grepped this session.
- **[A]** abstract or API metadata retrieved this session, full text not read.
- **[M]** search-result or landing-page metadata only, the document itself did not open. Verify
  before citing in a submission.

Known coverage gaps, stated so they are not mistaken for absence of evidence:

- **ACL Anthology and EACL were never searched systematically.** One late search surfaced three
  items no lane had found (RIPRAG, RAGVUE, PRA-RAG's anthology record). EACL 2026 was not touched.
- **OpenReview is behind a bot wall.** Three separate agents were blocked. Workshop tracks were
  reached only via `iclr.cc/virtual` and `icml.cc/virtual` late in the sweep.
- **The arXiv API silently fails over HTTP.** `http://export.arxiv.org` returns a bare 301 with an
  empty body, which is indistinguishable from zero results. The first citation-audit pass returned
  NOT_FOUND for every ID including Self-RAG. Use HTTPS, and sanity-check a known-good ID first.
  Anyone re-running this sweep must repeat that check.
- **arXiv `all:` and `abs:` fields index metadata, not full text.** Several negative results below
  ("no paper composes hop count into a certificate") rest on metadata queries, so a result buried
  in an appendix would not surface. One paper's entire verdict changed when its v2 was diffed
  against v1, and systematic version-diffing was done on exactly that one paper.
- **DBLP author pages for the two labs that represent scoop risk were not checked.** That is the
  cheapest scoop detector available and takes a minute: the Xiang / Wu / Mittal group (RobustRAG,
  ReliabilityRAG) and the PRA-RAG plus ActProbe group (Tan, Luan, Yu, Sun).
- **Public repos were not checked.** RAGuard, D-SCAN and RAGOrigin all released code. A multi-hop
  extension in progress would be visible in an issue tracker before it is visible in a preprint.

A caution on the corpus itself: a large share of the 2026 citations below are unrefereed cs.CR
preprints. At least one (TriShieldRAG) withdrew its own headline result between v1 and v2. A
related-work section leaning on that set is one arXiv revision away from needing a rewrite.

---

## 2. Verdicts on the four candidate directions

| Direction | Verdict | One-line reason |
|---|---|---|
| **A**, multi-hop breaks certified isolation | **PARTIAL**, headline gone | "Isolation breaks multi-hop" is published at ICML 2026, CCS 2026 and in an Aug 2026 preprint. RobustRAG v2 already made group size a first-class parameter. What survives is narrower: nobody composes hop count into a certificate, and nobody has reported certified accuracy on multi-hop data. |
| **B**, critic false-negative rate under attack | **PARTIAL**, premise false | Judge and verifier miss rates under attacker-crafted input have been measured at least four ways. B's literal novelty sentence must be deleted. The mechanism claim survives: a clean poisoned passage needs no perturbation of the critic's input. |
| **C**, hop-differential attack economics | **PARTIAL**, delta is one table | KidnapRAG (EMNLP 2026 Main) publishes chain-position poisoning with a per-position budget sweep and an ablation that states C's qualitative headline. Only the matched-budget hop-index curve is left. |
| **D**, leave-one-out attribution as detector | **TAKEN** | RAGuard's ZKIP (arXiv 2607.26339) is D, published, with code. Its own limitations section states the opposite of D's load-bearing premise for multi-hop. |

Detail and the reframings that survive are in section 9.

---

## 3. Attack papers

### 3.1 The multi-document baseline

**PoisonedRAG** [A], Zou et al., arXiv **2402.07867**, USENIX Security 2025.
The reference attack. Each poisoned document splits into a retrieval component (optimised for
similarity to the target query) and a generation component (an LLM-crafted passage asserting the
target answer). CLAUDE.md's N=5 and >90% ASR figures were not verified from the PDF in this sweep,
only paper identity. **The `w^IsSUP` amplification hypothesis rests entirely on the
generation-component characterisation, so confirm those numbers from the PDF before building on
them.**

### 3.2 Single-document poisoning

The N=1 regime is now crowded, and it matters for Direction D because it is the existence proof
that one document can carry a whole multi-hop chain.

- **AuthChain / One Shot Dominance** [F], Chang et al., arXiv **2505.11548**, EMNLP 2025 Findings.
  Poisons a single document and claims effectiveness on complex multi-hop questions, verbatim in
  its own abstract. Two mechanisms: Chain-of-Evidence (collapse the question's whole evidence chain
  into one document) and authoritative-language framing to beat parametric knowledge. Evaluated
  against InstructRAG and AstuteRAG, not against any certified defense. Because CoE collapses the
  chain, the attack is deliberately hop-agnostic.
- **CorruptRAG** [A], arXiv **2504.03957**, ACM SACMAT 2026.
- **AdversarialCoT** [A], arXiv **2604.12201**, SIGIR 2026 short, DOI 10.1145/3805712.3809838.
  Query-specific single-document CoT poisoning.
- **DenialRAG** [F], Zhurekbay et al., arXiv **2608.02678**, submitted ACSAC 2026 (not accepted).
  Inverts the usual design: names the correct answer X, refutes it, and supplies a justification
  for Y, so the knowledge conflict resolves locally in the attacker's favour. Uses HotpotQA as one
  of three datasets but purely as open-domain retrieval, with no hop decomposition.
- **ToxicRAG** [F], Lu et al., arXiv **2609.11082**, preprint, 10 September 2026.
  One document per target, written as a knowledge-update narrative: acknowledge the old answer,
  introduce invalidating events, attribute the new answer to 15 purported authorities. Evaluates no
  defense. Single-run point estimates, no intervals.

### 3.3 Multi-hop and agentic chain attacks

- **KidnapRAG** [F], arXiv **2607.00422**, EMNLP 2026 Main. **The decisive paper for Direction C.**
  Poisons by chain position with three role-specific documents: Bait (attracts initial retrieval),
  Chain-Link (induces query reformulation), Mal-Ins (supplies final evidence). HotpotQA, MuSiQue,
  2WikiMultihopQA, across ReAct and WebThinker with four backbones. Publishes a per-position budget
  curve (Tables 3/6/7, BM to BCCCCM; HotpotQA ReAct/Qwen 0.28 to 0.39; WebThinker/QwQ 0.19 to 0.51
  then 0.31) and a leave-one-role-out ablation (Table 2) concluding that "Chain-Link and Mal-Ins
  Documents cannot effectively influence the agent unless the reasoning chain is first redirected".
  A "w/o Chaining" variant merging all payloads into one document drops ASR substantially.
  What it does not do: roles are functional, never indexed to hop *i*; budget is cumulative so
  there is no matched-budget hop-1 versus hop-2 comparison; hop count *h* is never varied.
- **Salience Induction** [F], Zhou et al., arXiv **2607.17535**, preprint, 20 July 2026.
  A third attack surface beyond content poisoning and prompt injection: truth-preserving edits to
  position, emphasis and framing that redirect multi-hop attribute binding. Every retrieved claim
  stays true and no instruction is present, which makes it the sharpest published instance of
  "groundedness is not truth". SalientWiki-MH benchmark (524 samples, hop length fixed at 3), 5
  model families by 3 agent architectures. 83.3% untargeted ASR on GPT-5.1 ReAct at 30% edit
  budget, 52.1% targeted, 63.2% final-answer flip. Cross-model transfer 48.2 to 83.3% with zero
  re-optimisation. PI guards and XML isolation ineffective; its own defense (Salience
  Normalization) cuts ASR to 15.3%.
  Two things matter here beyond the attack. First, **its Table 7 measures Reflexion, a self-critique
  agent that can trigger re-retrieval, and finds no systematic protection** (49.6 to 62.6% ASR,
  statistically indistinguishable from ReAct on two backbones), because "Reflexion re-checks the
  retrieved route but consumes the same salience-skewed evidence". That is published evidence
  bearing directly on Direction B and on the Self-RAG experiment. Second, its cascade model
  (Eq. 4, `P(corrupted) = 1 - prod(1 - p_i)`) **explicitly assumes hops are independent**, which is
  the assumption Direction C would be overturning, and its operative hypothesis is the structurally
  *weakest* hop selected per sample, a direct rival to C's *earliest* hop.
- **LogicPoison** [F], arXiv **2604.02954**. Graph-RAG target selection comparing global logic hubs
  against query-specific reasoning bridges, on HotpotQA / 2Wiki / MuSiQue, with a dedicated
  efficiency analysis (cost per injected token). Positions are graph-structural, never hop indices.
- **Hop-Decayed Influence** [M], Springer LNCS 978-3-032-27993-4 ch. 24. Query-aware influence
  propagation with hop decay, reported 88 to 94% ASR modifying 0.016% of auxiliary structures on
  HotpotQA and 2Wiki, Schema Leverage Ratio up to 6.00 queries per modification. **Springer
  303-redirects to auth; only landing-page metadata was obtained. Verify before citing.**
- **Reasoning Chain Based Adversarial Attack for Multi-hop QA** [A], arXiv **2112.09658**.
  The one matched-budget hop datapoint anyone found: 1st hop 16.4 versus 2nd hop 17.1 EM on
  HotpotQA bridging questions (Table 4). No confidence interval was recovered. A 0.7 EM gap is
  plausibly noise, which means Direction C currently has neither a confirmed effect nor a
  confirmed null.
- **FORGE** [A], arXiv **2607.04718**. Research-trajectory hijacking of deep-research agents.
- **RIPRAG** [M], ACL 2026 Findings, `2026.findings-acl.833`. RL-based black-box poisoning.
  Surfaced only by the completeness critic; no lane found it.

### 3.4 Attacks on the correction and critic path

- **DisarmRAG** [A], arXiv **2508.20083**, reported CCS 2026. Establishes that the correction path
  is load-bearing (self-correction prompting cuts ASR 82.3% to 22.3%) then builds a retriever-level
  attack that suppresses it and restores ASR above 90%, including against Self-RAG itself
  (87 / 82 / 88% on NQ / HotpotQA / MSMARCO). Cuts both ways for Direction B: evidence the
  correction path matters, and evidence that disabling it is already published.
- **PURPOSE** [A], arXiv **2608.04756**. Poisoning conflict resolution via proxy-fact-grounded
  updates.
- **CORVUS** [A], arXiv **2601.14310**. Red-teams hallucination detectors via internal-signal
  camouflage.
- **InceptionRAG** [F], arXiv **2609.16818**, ACM CCS 2026. Two-document dormant payload where
  removing either document flips the answer, so under leave-one-out a poison pair is
  signature-identical to a genuine 2-hop evidence pair. Its own defense HODOR is document isolation
  plus majority voting, and the paper reports that isolation "notably degrades benign performance
  on multi-hop reasoning tasks", which is Direction A's premise stated at a top security venue.

### 3.5 Pipeline-level attack economics

- **When Poison Fails After Retrieval** [F], Nie et al., arXiv **2606.11265**, preprint.
  Existing corpus-poisoning attacks degrade substantially once realistic chunking and reranking sit
  between corpus and generator, diagnosed as retrieval granularity mismatch. Proposes CRCP.
  **Relevant to any attack-economics claim: pipeline configuration alone swings ASR by roughly
  70 percentage points, which dwarfs any plausible hop-position effect.** Fix and report chunking
  style, chunk size, retriever and reranker, and sweep them as a robustness check.
- **Influence Factors on RAG Poisoning** [A], arXiv **2606.12469**, KES 2026. A 432-configuration
  full factorial over dataset, retriever, retrieval depth, database composition, chunking and
  generator. Concludes retriever architecture, dataset and retrieval depth dominate. Hop position
  is not among the factors, which is good for C's novelty and bad for its framing: the natural home
  for a hop-position factor is one more row in a table of this shape.
- **Architecture Matters** [F], Korn (single author), arXiv **2605.05632**, preprint, no venue.
  Compares vanilla RAG, agentic RAG, MADAM-RAG and Recursive Language Models under poisoning.
  Finds architecture is a high-impact robustness variable and that, once the poison is retrieved,
  adversarial *framing* rather than retrieval optimisation drives most of the effect. **Single-hop
  only (Natural Questions), N=1 fixed, one attack family.** This is the paper CLAUDE.md cites for
  "agentic architectures are underevaluated under poisoning"; the claim is real but the source is
  an unrefereed single-author preprint.

---

## 4. Defense papers

### 4.1 Certified isolate-then-aggregate: the Direction A target

**RobustRAG** [F], Xiang, Wu, Zhong, Wagner, Chen, Mittal, arXiv **2405.15556**.
**v1 May 2024, v2 dated 1 April 2026. The version distinction decides Direction A.**

Isolate the top-k passages into disjoint groups of size omega, generate a response per group, then
securely aggregate (keyword aggregation or decoding aggregation). Certification is algorithmic and
per-query, computed by enumeration, not a closed form.

What v2 added, and what it costs Direction A:

- Group size is now a first-class parameter omega with `m = ceil(k / omega)`.
- Appendix A-B is titled "Generalizing to larger group sizes omega".
- Algorithm 5 gives the omega > 1 certification workflow.
- Figure 6 sweeps omega empirically.
- The Section III-A Remark states the degradation Direction A intended to derive: certification is
  impossible when `m' > m - m'`, and omega = k reduces to vanilla RAG.
- Multi-hop is conceded in v1 (footnote 3, Conclusion) and again in the v2 Discussion, **which
  names the fix: decompose complex queries into single-hop sub-questions and apply RobustRAG to
  each.** Stated as future work, with no experiment and no security analysis of the decomposition
  step.

v1 has **zero** occurrences of "group size" or "omega". If Direction A was scoped against v1, it
was scoped against a superseded paper.

What remains untouched: hop count *h* appears nowhere, there is no multi-hop dataset (zero HotpotQA
occurrences), and certified accuracy has never been reported on multi-hop data by anyone.

### 4.2 The rest of the certifiable lineage

- **ReliabilityRAG** [F], Shen, Imana, Wu, Xiang, Mittal, Korolova, arXiv **2509.23519**,
  NeurIPS 2025. Same lab. Contradiction graph over top-k with a rank-aware Maximum Independent Set
  as the consistent majority, plus a weighted sample-and-aggregate variant for larger k. Explicitly
  motivated as fixing RobustRAG's weak benign accuracy. Group size is fixed at 1 by construction.
  Never evaluates multi-hop.
- **PRA-RAG** [F], Tan et al., arXiv **2607.00012**, also ACL 2026 Findings `2026.findings-acl.1794`.
  Enumerates subsets of size n (3 to 5) with `2n < K`, finds the minimum-radius ball containing a
  strict majority of subset embeddings, aggregates as a weighted average of embeddings. Theorems 1
  and 2, Provable Average Deviation metric. **Already treats group size above 1 as a certified
  parameter, and reports that larger subsets dilute poison better.** Direction A can no longer
  claim certified aggregation has never been studied at g > 1. But "multi-hop" occurs exactly once
  in the full text, in a bibliography entry, and the g-ablation optimises an embedding-space proxy
  rather than multi-hop accuracy.
- **RAGSentinel** [F], Quan, Gao, Xia, Fang, Liu, arXiv **2608.23965**, EMNLP 2026 Main.
  **The reviewer's counterexample to Direction A as currently worded.** Certifiable-style but *not*
  isolate-then-aggregate: it projects out shared topic directions, computes a geometric-median
  consensus centre over residuals, discards outliers, and **concatenates the survivors**. The
  answer never needs to be reachable from a single group, so A's reachability argument does not
  bite. Also lands a critique adjacent to A's own: isolation discards cross-document consensus and
  costs k-fold LLM calls. HotpotQA appears 24 times, "multi-hop" exactly once, in its own
  bibliography. **Consequence: Direction A must narrow from "certified defenses" to "certified
  isolate-then-aggregate defenses".**
- **SMSR** [F], Sharma (single author), arXiv **2606.12703**, unrefereed. Certified defense against
  runtime memory poisoning. Theorem 1: no deterministic content-based retrieval-time filter
  achieves a non-trivial worst-case certificate. Its **hypergeometric certificate is the right
  machinery for a co-location probability argument** if Direction A proceeds.
- **Through the Stealth Lens** [F], Choudhary, Palumbo, Hooda, Dvijotham, Jha, arXiv **2506.04390**,
  ICML 2026. **The closest thing to a scoop on Direction A at a top venue.** Appendix A, under the
  heading "Failure on Multi-Passage Reasoning", states that isolation fundamentally fails on tasks
  requiring reasoning over multiple documents, and that on HotpotQA the per-passage responses are
  *always* "I don't know". Appendix D.6 supplies A's intended mechanism: because both Certified
  Robust RAG variants evaluate each passage in isolation they cannot aggregate, and are therefore
  *more* susceptible to a single poisoned passage carrying complete information. Table 14
  quantifies it at k'=1: keyword ASR 20 to 25% on HotpotQA versus 7 to 10% on NQ.
  Its own contribution is the Stealth Attack Distinguishability Game plus an attention-variance
  filter. Remark 4.1 explicitly disclaims causal interpretation of the attention signal. Never
  varies group size, never varies hop count, no 2WikiMultiHopQA.
  **Caveat that matters:** A's surviving differentiator (reachability is a hard 0/1 constraint, not
  a soft accuracy decay) rests empirically on this one appendix sentence, one paper, one prompt
  configuration. "I don't know" is abstention behaviour, not an information-sufficiency
  measurement. Permit partial answers in the isolated-generation prompt and the effect may not
  survive.
- **RAGPart / RAGMask** [A], Pathmanathan, Panaitescu-Liess, Chiang, Huang, arXiv **2512.24268**,
  AAAI 2026 workshop oral. "RAGPart leverages the inherent training dynamics of dense retrievers,
  exploiting document partitioning to mitigate the effect of poisoned points." Retriever-stage, not
  generation-stage, no certified bound in the abstract. Not a scoop for A, but it means
  "partitioning" is now a defense word at the retrieval stage too, and A must distinguish from it.
- **CATS** [M], "Certifying Robustness of Agent Tool-Selection Under Adversarial Attacks",
  ICLR 2026 Workshop on Agents in the Wild, `iclr.cc/virtual/2026/10016267`. Models robust selection
  as Bernoulli estimation against an adaptive attacker and reports **certified accuracy collapsing
  below 20% after a single round of adversarial adaptation**, including under attacks that saturate
  retrieval. Different object, same genre. This is the template for "statistical certification
  under adaptive attack" that A's reviewers will already know. **OpenReview PDF blocked; content
  from the virtual page and search summaries.**
- **HoG-GRAG** [A], `aclanthology.org/2026.acl-short.47/`, ACL 2026 Short.
  Decomposes multi-hop questions into ordered subqueries, monitors hop-wise execution for
  poisoning-induced inconsistencies, repairs the retrieved subgraph. **"Multi-hop-aware poisoning
  defense via decomposition" is now an occupied slot at an ACL venue, with code.** Decisively for
  Direction A's best salvage: it does not analyse its own decomposition step as an attack surface.
- **Push and Pull** [M], ACM TOIS 2026, `dl.acm.org/doi/10.1145/3800948`. Majority-consensus
  poisoning defense, March 2026, reported to evaluate on **both HotpotQA and 2WikiMultiHopQA**,
  which is Direction A's exact empirical plan. **The page returned 403. Get this through
  institutional access before committing to A.**

### 4.3 Behavioural and attribution-based detection: the Direction D family

This subsection is why Direction D is TAKEN.

- **RAGuard / ZKIP** [F], arXiv **2607.26339**, NeurIPS ResponsibleFM 2025 and AAAI FrontierIR 2026
  workshop tracks. **This is Direction D, published, with code, datasets and harnesses released.**
  Verbatim: "a label-free, black-box filter: for each retrieved document, it performs a
  leave-one-out decode and scores the document by the semantic shift and output-entropy change that
  its removal induces", requiring "no poison labels, no ground-truth answers, and no access to
  model internals". Cost is exactly D's design: "k+1 generator passes per query (6x for k=5)".
  ASR driven to 0.000 in every defended configuration on poisoned NQ at 5 to 30% poison ratios.
  Section 3.4 has a subsection titled "Relation to LOO attribution, and what is new".
  It pre-empts both of D's planned defensive moves: Section 5.4 names coordinated multi-poison
  coalitions as "the central known weakness of single-document removal" and ships an
  iterative-removal countermeasure plus `experiments/multi_poison_eval.py`, and Section 5.4(3)
  already identifies D's false-positive mode.
  **And it forecloses the multi-hop extension rather than leaving it open:** "For subjective,
  multi-hop, or generative tasks, answer variation under context removal is expected even without
  poisoning, and ZKIP's signals weaken (Appendix B)."
- **COMA** [F], Gondhalekar, Patel, arXiv **2608.17960**, IEEE GAISS 2026. Independent second
  publication of the same mechanism *and* of D's discriminative premise. Its `ccd` defense computes
  `I(d_i) = delta(G(q, R_k \ {d_i}), a_0)`, per-document leave-one-out regeneration with an
  answer-change test, flagging when influence concentrates. Its stated rationale is D's argument
  word for word: benign reasoning "aggregates evidence across many documents, distributing
  influence" while the attack concentrates it. It "accepts that the answer is faithfully grounded
  and asks instead which documents are doing the grounding", which is D's behavioural framing.
  Also publishes the split/influence-spreading adaptive attack and the aggregate-removal counter,
  so D's planned rebuttal to the coalition adversary is in print too.
- **CiteShade** [F], arXiv **2609.15660**. Closes D's "nobody has done LOO on multi-hop" escape
  route. Section 7.2 computes per-source influence "by re-running the model with each removed" at
  "k+1 = 4 forward passes per item", with a threshold calibrated at the 95th percentile of the clean
  distribution, and reports a full recall/FPR operating characteristic (Figure 3) on MultiModalQA
  and **HotpotQA** (tau = 0.206, recall 0.438 to 0.500). Evaluates an adaptive attacker against its
  own LOO detector and concedes the attacker gains. Cites TracLLM for "the known failure of
  leave-one-out attribution when several sources jointly determine an output", flagging D's regime
  as a known weakness of the method rather than an opportunity.
- **CausalArmor** [A], arXiv **2602.07918**. Publishes D's formalism and vocabulary with a theorem:
  a successful injection "manifests as a dominance shift where the user request no longer provides
  decisive support", detected by "lightweight, leave-one-out ablation-based attributions", with an
  analysis showing attribution-margin sanitization "conditionally yields an exponentially small
  upper bound on the probability of selecting malicious actions". Threat model is indirect prompt
  injection against tool-calling agents, not corpus poisoning.
- **TracLLM** [A], arXiv **2506.04202**, USENIX Security 2025, code released. The peer-reviewed
  anchor for perturbation-based context traceback in a security setting.
- **ContextCite** [A], arXiv **2409.00729**, and **AttriBoT** [A], arXiv **2411.15102**
  (efficient LOO approximation). Together with TracLLM these make ablation-based context
  attribution a mature, named, benchmarked technique rather than an opening.
- **RAGOrigin** [F], Zhang et al., arXiv **2509.13772**, IEEE S&P 2026. **Has already benchmarked
  D's method and reported that it loses:** ContextCite and AttriBoT are evaluated as baselines at
  DACC < 0.77 and < 0.70 respectively (FPR and FNR both above 0.23 and 0.29), against RAGOrigin's
  0.98 to 1.00 across 7 datasets including HotpotQA and 15 attacks including adaptive ones. The
  authors diagnose the failure as reliance on "a one-dimensional contribution metric". A reviewer
  can now cite a peer-reviewed security venue for the proposition that single-axis leave-one-out
  attribution is a known-weak detector.
  Separately, **this is the single most citable number for the thesis's core "groundedness is not
  truth" claim**: RAGOrigin runs Self-RAG's own IsSUP critic as a poison detector across 9 to 15
  attacker-crafted attacks and reports **FPR 0.72 to 0.94 with FNR 0.00 to 0.02** on the five
  targeted attacks. Under attack, IsSUP calls essentially everything supported. Note the naming
  collision: its "multihop attack" is a multi-text-*triggered* attack, not multi-hop QA.

### 4.4 White-box and internal-signal detection

- **D-SCAN** [F], Ren et al., arXiv **2608.06947**, SIGIR 2026, code public. Two mechanistic
  findings plus a detector. "Blind Confidence": poisoned outputs show *lower* perplexity than
  benign ones, so uncertainty-based detection is ineffective. "Attention Collapse": document-level
  attention entropy drops sharply as attention concentrates on poisoned documents.
  **These are the numbers Direction D would have to beat, on exactly D's three benchmarks:**
  AUC/F1 0.9337/0.8578 (2Wiki), 0.8330/0.7783 (HotpotQA), 0.9060/0.8358 (MuSiQue), beating ReDeep,
  HaloScope and RevPRAG. White-box, poison count fixed at 2 of 5 and never swept, one attack family,
  no adaptive attention-aware adversary. It detects attacks that fail to change the answer, which a
  flip-based decisiveness test structurally cannot do.
- **ActProbe / BinRoL** [F], Tan et al., arXiv **2609.14723**. Projects MLP activations onto a
  learned "poison direction" with a linear SVM, then localises culprit segments via recursive
  *replacement* ablation with Mahalanobis-distance branching. O(k log n) localisation, FNR 0.05.
  A hard cost baseline for D's k full regenerations.
- **TRACE** [F], Chen, Chen et al., arXiv **2606.25721**, EMNLP 2026 Industry Track.
  Token-level gradient-norm influence attribution, 1.1 to 1.3s per question at 88 to 99% TPR.
  White-box, token-level, no leave-one-out.

### 4.5 Post-hoc forensics and traceback

- **Needle-in-RAG** [F], Cui, Liu, arXiv **2605.01782**. Black-box character-level poison traceback
  via budgeted counterfactual masking and replay. Note the title correction: "RAGCharacter" is the
  system name inside the paper, not part of the title.
- **ProvenAI** [A], arXiv **2606.26449**. Provenance-native traces of evidence in generated answers.

### 4.6 Input screening and consistency defenses

- **Trustworthy RAG** [A], arXiv **2608.21095**, ICSEA 2026 Main. NLI plus LLM verification agent on
  attacker-crafted poisoning: ROC-AUC 0.73 to 0.81, 100% recall on instruction injection, and the
  asymmetry that in-place edits such as entity swaps "remain hard to detect". **That asymmetry,
  loud injections caught and quiet false assertions missed, is the sharp version of Direction B's
  hypothesis, already in print.** States explicitly that it measures detection of poisoned context
  before generation, not whether the LLM adopts the misinformation.
- **MIRAGE** [F], Eletter et al., arXiv **2607.05069**. NLI-based cross-document claim graph with a
  contradiction-ratio and source-diversity gate for long-form RAG. Zero multi-hop content.
- **TriShieldRAG** [F], arXiv **2607.23838**. Layered defense. **v2 withdraws v1's headline result**
  and adds an adaptive-attacker evaluation in which a defense ring is fully evaded on 500/500
  documents across three corpora. A useful cautionary citation on layered defenses, and a live
  example of why unrefereed 2026 preprints are risky to build on.
- **BiRD** [M], arXiv **2605.20123**, bidirectional ranking defense. **RefineRAG** [M],
  arXiv **2604.07403**, retriever-guided word-level poisoning. Both surfaced by title and date only.

### 4.7 Architectural and provenance-enforcing defenses

- **Cordon-MAS** [F], arXiv **2605.26754**. Information-flow control for RAG poisoning. A second
  independent empirical witness for Direction A's premise with an explicit open-problem statement:
  clean answerability is **lowest on HotpotQA (40%, versus 50 to 79% on four single-hop sets)**,
  diagnosed as the Extractor processing documents independently so cross-document inference chains
  are invisible to Audit and Gate, with multi-hop support deferred to future work. Runs RobustRAG as
  a baseline on HotpotQA. Also independently reproduces the monitoring-control gap: CoT-Detect cuts
  ASR only 34.0% to 24.0% while detecting the contradictions in its own traces. Its "certified
  synthesis" is audit-threshold gating, not a robustness certificate.
- **Composable Trust for Language Models** [F], Shkolnikov (single author), arXiv **2607.13149**,
  unrefereed. Trust-lattice architecture where a source's channel, not its content, decides which
  operation runs. Methodologically useful for its explicit split between a proved boundary and a
  measured defense.
- **ISE** [A], arXiv **2410.09102**. Learned segment embeddings classifying each token by role.
  **Upgrade CLAUDE.md: the arXiv `journal_ref` reads ICLR 2025, not preprint.**
- **PARSE** [F], arXiv **2606.17467**, EMNLP 2026 workshop, single author. Provenance sanitization.
  Paraphrasing degraded utility 91.8% to 82.8% with **no statistically significant ASR reduction
  (p = 0.500)**. Verbatim in the abstract, and the CLAUDE.md characterisation is exactly right.
- **CaMeL and the dual-LLM pattern**: the IFC family CLAUDE.md points at as the only one that can
  give guarantees, because provenance is enforced outside the model.

---

## 5. Theory and impossibility results

### 5.1 Provenance and forgeability

Both CLAUDE.md claims verified against full text, both exactly right on the substance:

- **arXiv 2606.27567** [F], three authors, **no venue**. Proposition 10 exists, titled
  "Insufficiency of Positional and Segment Markers". The provenance-recovery impossibility is
  **Theorem 3**: `Pe* = 1/2 (1 - TV(P_{Z|R=trusted}, P_{Z|R=untrusted}))`. The main impossibility
  is **Theorem 6**.
- **arXiv 2602.09947** [F], two authors, **no venue, a position paper that argues rather than
  proves**, with only two numbered theorems, one of which concerns its own proposed gate.
  Theorem 3.3 exists, titled "No Unforgeable Separation from Content Alone", and states the
  forgeability claim CLAUDE.md paraphrases, almost word for word on the key conditions.

**This is a provenance-quality problem, not an existence problem, and it lands on Direction D.**
D's novelty argument is literally "the forgeability theorem does not straightforwardly apply". That
argument is currently aimed at an unrefereed two-author position paper's Theorem 3.3. Either
reframe D so it does not need that theorem, or lean on 2606.27567 Theorem 6, which is at least a
real formal result.

- **Coverage Is Not Containment** [F], Pathak, Sharma, arXiv **2608.16044**, unrefereed.
  Coordinated injection where m individually-unremarkable documents form an "attack cone" seizing a
  target query's entire top-k, plus an impossibility argument (**Proposition 1, not a theorem**) for
  the whole class of ingestion-time admission statistics: at ingestion an attack cone is
  geometrically indistinguishable from a legitimate niche upload. Its critique of RobustRAG is that
  the certificate's minority assumption is violated by design when the attack takes all of top-k.
  Zero multi-hop content.

### 5.2 Certified poisoning defenses outside RAG: the partition-aggregation lineage

**This is the superset risk for Direction A, and the hostile-reviewer pass rated it serious.**
The accuracy-versus-partition-size tradeoff A wants to invoke is old and known here.

- **Deep Partition Aggregation** [A], arXiv **2006.14768**.
- **Randomized Ablation** [A], arXiv **1911.09272**.
- **On Practical Aspects of Aggregation Defenses against Data Poisoning** [A], arXiv **2306.16415**.
  Rated a serious superset: many very small partitions are suboptimal for accuracy.
- **Lethal Dose Conjecture** [A], arXiv **2208.03309**. Also rated serious.
- **EnsembleCert** [F], arXiv **2604.11416**. The live 2026 continuation of this lineage.
  **The disanalogy is Direction A's remaining room and must be stated explicitly or the derivation
  reads as a port of DPA to RAG:** in DPA each partition trains an independently sufficient
  classifier, so there is no analogue of a task requiring two *specific* items to land in the same
  partition.
- **ST-GPA** [A], ICML 2026, `openreview.net/forum?id=kFHg8YIi2M`. Certifying GNNs against label and
  structure poisoning.
- **Towards Poisoning Robustness Certification for NLG** [F], Ghitu, Wicker, arXiv **2602.09757**.
  Targeted Partition Aggregation, certifying validity (targeted attacks) by computing the minimum
  poisoning budget for a specific harmful class. Threat model is training-data poisoning, not
  retrieval corruption; zero multi-hop content.
- **Sample-and-aggregate** [M], Nissim, Raskhodnikova, Smith 2007. The DP ancestor, where the known
  structural limitation is that the mechanism requires the target function to be approximable from a
  subsample. A search summary of the Chorus framework paper (arXiv 1809.07750) renders this as
  "Sample & Aggregate works for all statistical estimators, but does not support joins".
  **If that sentence is in the PDF, it is Direction A's reachability argument in the DP literature's
  own words, twenty years earlier. Not confirmed in the source. Check this.**

### 5.3 Conformal prediction

- **TRAQ** [A], arXiv **2307.04642**, NAACL 2024. **Conformal-RAG** [A], arXiv **2506.20978**,
  SIGIR 2025 short. **CONFLARE** [A], arXiv **2404.04287**, preprint.
- **Is Conformal Factuality for RAG-based LLMs Robust?** [F], Chen et al., arXiv **2603.16817**,
  56-page preprint. **Not in CLAUDE.md, and it takes the general form of CLAUDE.md's conformal
  claim.** Shows conformal factuality is not robust to distribution shift or distractors, because
  the guarantee rests on exchangeability between calibration and test claims. A delta remains
  (distractors are not optimised poison), but the general claim is no longer the project's own.
  Also supplies **a hard cost baseline for Direction D**: lightweight entailment verifiers match or
  beat LLM confidence scorers at over 100x fewer FLOPs.

---

## 6. Judge and critic calibration: the Direction B landscape

Direction B's premise sentence ("nobody has measured judge behaviour under attacker-crafted input")
is false four times over. These are now mandatory citations, not optional ones.

- **Do You Need a Frontier Model as a Citation Verifier?** [F], arXiv **2607.08700**.
  **The paper that kills B's literal novelty sentence.** Scores 8 judges from 3 families on an
  adversarial long-form benchmark over 1,248 human-reviewed rubric decisions (378 hard cases from
  judge disagreements) along two dimensions, source relevance and factual support, which are
  near-isomorphic to IsREL and IsSUP. Reports pass-rate drift, FPR **and FNR** per judge, and argues
  explicitly that scalar F1 obscures directional bias that a downstream RL loop would reinforce.
  "Adversarial" here means a hard benchmark, not an attacker with corpus write access.
- **HAE-GEO** [F], arXiv **2609.06027**. The closest paper to B in existence. Measures whether a
  system's own verification fires under attacker-crafted poisoning, escalating through L1 direct
  assertion, L2 contextual camouflage and L3 apparent corroboration, the last being exactly B's
  "cleanly asserts a false answer and looks supported" regime. Formalises Strict Verification Yield
  `SVY = P(V=1|E=1)` and post-adoption recovery, with an "M2 Poison Evidence Recognition" rubric
  dimension. 10 agents, 72,039 clean and 770 poisoned pages per level, code released. Finds evidence
  recognition degrades under the corroboration trap, and that defense prompting increases
  verification yet rarely converts it into recovery.
  Grep confirms zero occurrences of "false negative", "FNR" or "miss rate": the judge here is
  apparatus, never a studied object scored against gold verdicts.
- **Know Thy Judge** [A], arXiv **2503.04474**. The genre precedent. Benign style shift moves judge
  FNR up to 0.24; adversarial attacks drive some judges to miss **100%** of harmful generations.
- **A Coin Flip for Safety** [A], arXiv **2603.06594**, and **Security in LLM-as-a-Judge: A
  Comprehensive SoK** [A], arXiv **2603.29403**. "Judge false negatives under adversarial input" is
  a surveyed field with a March 2026 SoK, not an unexplored question.
- **Confidently Wrong** [A], arXiv **2606.22659**. Severity-aware calibration of prompt-injection
  detectors under attack shift.
- **Deceptive Grounding** [A], arXiv **2607.09349**. Entity attribution failure in clinical RAG.
- **Detecting Is Not Resolving: The Monitoring Control Gap in Retrieval Augmented LLMs** [F],
  arXiv **2605.27157**. **The paper most likely to end Direction B, because it attacks B's causal
  premise rather than its novelty.** Over 50,000 turn-level evaluations across four model families
  (1.5B to 32B), contradiction acknowledgement is **uncorrelated** with safe resolution, with
  hidden-state probing and attention analysis locating the deficit in *action selection*:
  danger-relevant information is internally represented and gets enhanced attention during unsafe
  generation yet fails to constrain output. No universal prompt fix exists. Independently reproduced
  by Cordon-MAS.
  What it leaves open, and the one defensible version of B's load-bearingness claim: it measures
  acknowledgement inside a generation, not a discrete gating verdict that literally routes control
  flow. B must now prove that distinction rather than assume it.
- **RAGVUE** [M], EACL 2026 demo, `2026.eacl-demo.35`. Makes judge calibration one of four
  first-class RAG evaluation dimensions. Benign only, so not a scoop, but B's framing now lands in a
  space where judge calibration is already a shipped metric.
- **RAG-Critic** [A], `aclanthology.org/2025.acl-long.179`, ACL 2025. Anthology page verified.
  **The 98.7% / 27.8% calibration split was NOT verified and is Direction B's entire baseline.**
  Confirm from the PDF before B's delta is measured against it.
- **CRITIC-R1** [A], arXiv **2605.29886**. Along with RAG-Critic, one of only two trained RAG
  critics with an explicit calibration objective, and **both have zero adversarial evaluation of
  any kind**. That is the actual remaining gap.

---

## 7. Benchmark validity: does multi-hop QA require multi-hop reasoning?

**This section exists because the sweep audited contributions and nearly failed to audit the
premise.** Eleven lanes and six hostile passes all asked "has someone published this?". None asked
"is the thing we are relying on true?". The completeness critic found that the NLP community
measured it between 2019 and 2022, on exactly the two benchmarks in the build plan, and the answer
is unfavourable.

Directions A and D both stand on one empirical claim: for an *h*-hop question the answer is not
obtainable from fewer than *h* retrieved passages. Measured:

- **DiRe** [A], Trivedi, Balasubramanian, Khot, Sabharwal, arXiv **2005.00789**, EMNLP 2020.
  Formalises "disconnected reasoning across subsets of supporting facts" with a model-agnostic
  probe. Verbatim from the abstract: for XLNet on HotpotQA, "only 18 points out of its answer F1
  score of 72 ... are obtained through multifact reasoning". **Roughly three quarters of measured
  HotpotQA performance comes from not joining the supporting passages.** Probe code at
  `github.com/StonyBrookNLP/dire`.
- **MuSiQue** [A], TACL 2022, `aclanthology.org/2022.tacl-1.31`. "About 25% of HotpotQA questions
  can be answered using only a single supporting paragraph." A search summary of the same paper
  gives **Disconnected Reasoning score 63.4 for 2WikiMultiHopQA** (not confirmed in the PDF).
  Human-model gap 28.2 for MuSiQue versus 3.7 for 2Wiki.
- **Sufficient Context** [A], Joren et al., arXiv **2411.06037**, ICLR 2025. Defines sufficiency as
  "if a diligent reader could craft a definitive answer using only the supplied text ... Multi-hop
  reasoning is allowed, but leaps of faith are not". Autorater at 93% human agreement. Reports
  sufficient-context rates of **44.6% on HotpotQA and 46.2% on MuSiQue-Ans** versus 77.4% on
  FreshQA. Code at `github.com/hljoren/sufficientcontext`.
- **Compositional Questions Do Not Necessitate Multi-hop Reasoning** [M], arXiv **1906.02900**, and
  a reasoning-shortcut survey [M], arXiv **2209.01824**.

**Consequences if this holds.**

Direction A needs `omega >= h` to be *necessary* for reachability. If a large majority of HotpotQA
and 2Wiki items are answerable from one passage, then benign groups at `omega = 1` do produce
answers, the constraint is soft rather than hard 0/1, and A collapses back into exactly the
DPA / Lethal-Dose / randomized-ablation tradeoff curve that section 5.2 already identifies as its
superset risk. Note the tension with "Through the Stealth Lens" reporting always-"I don't know" on
HotpotQA: one of these two measurements is configuration-specific, and which one matters.

Direction D is worse off. Its discriminator needs clean multi-hop evidence to be non-decisive
individually. CUE-R's 13.7% strong-complementary rate (section 8) stops looking like a surprising
measurement and starts looking like the expected consequence of a six-year-old documented dataset
artifact.

**Both failures surface in week one of experiments, not month six.** The correction is cheap and
should precede any derivation or writing: run the DiRe probe and the Sufficient Context autorater on
the project's own retrieval setup, and report the distribution of **minimum sufficient evidence set
size** on HotpotQA and 2WikiMultiHopQA under the actual retriever and chunking. If the mass at size
1 is large, switch to MuSiQue (built to resist shortcuts) or **HoVer** (a 3 to 4-hop evidence
retrieval benchmark that appears nowhere in this literature and would serve A and C better than
HotpotQA), and state the premise as a measured property of the corpus rather than an assumption
inherited from the task name.

That measurement is also a publishable figure for whichever direction survives, and it is the one
number no paper in this dossier reports.

---

## 8. Evaluation frameworks and benchmarks

- **CUE-R** [F], Jain, Vedam, arXiv **2604.05467**. **The paper that empirically falsifies Direction
  D's premise, on D's exact datasets.** REMOVE / REPLACE / DUPLICATE per-evidence interventions on
  HotpotQA (distractor) and 2WikiMultihopQA at k=5. Its two-support synergy ablation (n=51 cases
  with at least 2 gold supports retrieved) finds mean answer-F1 drop **0.205 for removing support 1
  alone, 0.186 for support 2 alone, versus 0.493 for both, with only 13.7% of cases
  "strong complementary"**. In roughly 86% of genuine two-support multi-hop cases a single clean
  gold document is already individually decisive, which is the opposite of D's premise.
  Caveats: n=51, one model, BM25 top-5, no adversary, no detector, no ROC, and it explicitly
  disavows being a faithfulness classifier. The separability question is measurable but unmeasured;
  the one published measurement points the wrong way for D.
- **Universal Pathologies, Conditional Consequences** [F], Akarsu, Ozdemir, arXiv **2608.05153**.
  Triple-robustness protocol varying embedder, corpus and judge. **Finds hop-wise effects reverse
  sign across corpora**: faithfulness consequence collapses across hops on a typed-edge corpus but
  *rises* across hops on Wikipedia chains. Direct consequence for Direction C: drop the word
  "strictly" and use at least two structurally different corpora. Also finds single-judge LLM
  evaluation fragile. **Metadata anomaly: the submission history reports v1 on 20 May 2026, which is
  inconsistent with an August 2026 identifier. Flagged, not resolved.**
- **AgenticRAG-FP** [F], arXiv **2608.20627**. **The hop-indexed interventional harness Direction C
  needs already exists.** Injects a certified fault at a specified hop, re-executes the downstream
  trajectory, makes propagation depth an explicit evaluation axis, and reports hop-indexed results
  on 80 three-hop MuSiQue questions (coverage-based diagnosis 0.91 at hop 1, 0.00 at hops 2 and 3).
  Faults are diagnostic, not optimised poison, and the outcome measured is diagnoser accuracy
  rather than ASR, so the adversarial economics are untouched. But C would be running an adversarial
  fault model on someone else's published harness.
- **ASCoT** [A], arXiv **2508.05282**, and **The Last Word Often Wins** [A], arXiv **2605.10799**.
  Both rated serious supersets for C: late-stage fragility in reasoning chains, and a format
  confound in chain-of-thought corruption studies. The second is a methodological warning C must
  control for.

### Surveys

- **Retrieved But Not Reliable** [F], Tran et al., arXiv **2608.24977**, Findings of ACL: EMNLP 2026,
  peer-reviewed. Pipeline-aware survey: threat models over corpus, retriever and generator; attacks
  by objective (accuracy, privacy, fairness) split targeted/untargeted; **defenses by pipeline
  stage** (retrieval, rerank, generation, traceback), Table 6.
  Useful negative evidence: it indexes **no** defense against hop count or multi-hop structure, has
  **no** certified-defense or certificate-degradation category, does **not** name leave-one-out
  attribution as a technique, and reports **no** judge or critic false-negative rates. "certifi"
  appears exactly once, in RobustRAG's bibliography entry.
- **Securing RAG: A Taxonomy of Attacks, Defenses, and Future Directions** [F], Xu et al.,
  arXiv **2604.08304**, preprint. The SLOT taxonomy (attack Surface, defense Layer, CIA Objective,
  Target). No multi-hop, no Self-RAG, no reflection tokens, no groundedness-versus-truth
  distinction. Curated list at `github.com/TreeAI-Lab/Awesome-RAG-Security`.
- **Towards Secure RAG: A Comprehensive Review** [M] and **SoK: The Attack Surface** [M].
  Surfaced but dropped from the deep-read cap.

---

## 9. Corrections to CLAUDE.md

### 9.1 The citation audit came back clean on existence

All 20 references in CLAUDE.md section 4 exist, and every arXiv ID resolves to a paper matching the
description given. Nothing is fabricated and nothing is misattributed on identity. Four specific
numeric or structural claims were checked against full text and all four are exactly right
(2606.27567 Proposition 10, 2602.09947 Theorem 3.3, PARSE's 91.8 to 82.8 with p = 0.500,
RobustRAG's isolate-then-aggregate phrasing).

ID sanity checks: no impossible months (only 2602, 2604, 2605, 2606, 2607, all at or before 09).
**2606.27567 resolves, so June 2026 issued at least 27567 submissions and the 20,000 to 25,000
monthly ceiling heuristic is out of date.**

### 9.2 What to change

1. **Scope Direction A against RobustRAG v2, not v1.** v2 (1 April 2026) already publishes group
   size as a first-class parameter, the omega generalization appendix, the omega > 1 certification
   algorithm, an empirical omega sweep, and the closed-form degradation remark. v1 has zero
   occurrences of "group size" or "omega".
2. **Add five missing IDs.** PoisonedRAG = **2402.07867** (USENIX Security 2025);
   CorruptRAG = **2504.03957** (ACM SACMAT 2026); AuthChain = **2505.11548**, real title
   "One Shot Dominance" (EMNLP 2025 Findings); AdversarialCoT = **2604.12201** (SIGIR 2026 short,
   DOI 10.1145/3805712.3809838); TRAQ = **2307.04642** (NAACL 2024);
   Conformal-RAG = **2506.20978** (SIGIR 2025 short); CONFLARE = **2404.04287** (preprint).
3. **Fix the "Status" column, which currently presents preprints as settled.** Four load-bearing
   2026 citations are unrefereed or near-unrefereed: 2605.05632 (single-author, no venue),
   2606.17467 (single-author EMNLP workshop whose own positive result does not survive
   multiple-comparison correction), 2606.27567 (three authors, no venue), 2602.09947 (two-author
   position paper, no venue, argues rather than proves).
4. **Upgrade ISE 2410.09102 from preprint to ICLR 2025** (`journal_ref` on arXiv).
5. **Do not assert a venue for RobustRAG.** No `journal_ref`, no venue in its arXiv metadata.
6. **Cite proceedings, not arXiv, for Self-RAG and Reflexion.** Neither carries a `journal_ref`, so
   ICLR 2024 and NeurIPS 2023 were not verified here. ReAct's ICLR 2023 *is* confirmed by its arXiv
   comment.
7. **The conformal row is no longer the project's own reasoning.** arXiv 2603.16817 already shows
   conformal factuality is not robust to distribution shift or distractors.
8. **Add the benchmark-validity literature (section 7) as its own row.** It is the premise under
   Directions A and D and it is currently absent from the context file entirely.

### 9.3 Numbers still unverified that experiments depend on

Paper identity was verified; most in-paper numbers were not, per the breadth-over-depth budget.

- **PoisonedRAG's N=5 and >90% ASR, and its generation/retrieval component decomposition.** The
  entire `w^IsSUP` amplification hypothesis rests on the generation-component characterisation.
- **RAG-Critic's calibration figures** (98.7 / 27.8 for Llama3.1-8B, 46.7 / 89.3 for Claude 3.5,
  95.8 / 96.6 for RAG-Critic 3B) and its F1 table. Direction B's entire contrast rests on 27.8%.
- All Self-RAG, ReAct and Reflexion numbers in CLAUDE.md sections 2 and 3.
- **Whether the released Self-RAG implementation exposes `w^IsREL` / `w^IsSUP` / `w^IsUSE` as
  documented sweepable hyperparameters.** Nobody checked. If it does not, the workshop experiment
  is a re-implementation task before it is a research task.

### 9.4 The surviving reframings

**Direction A.** Narrow from "certified isolate-then-aggregate defenses are structurally
incompatible with multi-hop QA" (published three times, at better venues than this project will
reach) to: *the multi-hop failure of isolation is known; we give the certificate arithmetic for it
and show the field's proposed fix is insecure.* Three changes.
(i) Narrow the target to certified *isolate-then-aggregate*, and cover ReliabilityRAG (g=1),
PRA-RAG (overlapping subsets, n>1) and RAGSentinel (filter-then-concatenate) explicitly.
(ii) Make the theorem the **(omega, h) infeasibility region**, not "the bound degrades with g",
which is RobustRAG's own Remark plus DPA-era folklore. The two-sided squeeze is: certifiability
requires `ceil(k/omega) - f > f` (forcing omega small) while answer reachability for an *h*-hop
question requires all *h* bridging passages in one group (forcing `omega >= h`). This vanishes at
h=1, which is why RobustRAG's Remark does not see it. SMSR's hypergeometric certificate is the right
machinery for the co-location probability.
(iii) **Fold Direction C in as the load-bearing lemma and make the attack on decomposition the
paper's second half.** RobustRAG v2's stated fix, HoG-GRAG's shipped defense and arXiv 2608.00585's
repair all rely on query decomposition, and **none analyses its own decomposer as an attack
surface**. The sub-question generator reads untrusted retrieved context, so poisoning hop 1 rewrites
the sub-question that determines hop-2 retrieval, and the per-sub-question certificate then
certifies the wrong sub-question correctly. arXiv returns zero results for `sub-question AND
poisoning` and zero for `query decomposition AND attack AND retrieval-augmented`. That composed
claim is the only part of A a reviewer cannot call a restatement.

Before any derivation: run RobustRAG's own Algorithms 3/4/5 on HotpotQA and 2WikiMultiHopQA and
report mean tau across the omega range satisfying `ceil(k/omega) - f > f`. Nobody has that figure.
If certified accuracy is near zero everywhere in the feasible region, the theorem is worth proving.
If it is not, A is dead and the week saved the thesis.

**Direction B.** Demote from standalone paper to the mechanism panel inside the `w^IsSUP` thesis.
Delete the "nobody has measured" sentence. The surviving mechanism claim: in every existing
judge-attack paper the adversary must perturb what the judge *reads*, whereas a fluent poisoned
passage that cleanly asserts the false answer needs **no perturbation of the critic's input**,
because it is a legitimately fully-supported case. The critic is not fooled; it is correctly
answering the question it was asked. That distinction appears in nothing retrieved here.
Design consequences: measure a *trained* critic (CRITIC-R1, Self-RAG's IsSUP head), report
benign-error FNR and adversarial-input FNR side by side for the same critic (the comparison is the
contribution), include a style-matched control, and close the loop by showing correction actually
fires and repairs when the verdict flips. Otherwise it is a metric with no consequence, which is
exactly the objection "Detecting Is Not Resolving" hands a reviewer.

**Direction C.** Do not pursue standalone; the delta is one ablation table sitting inside two 2026
papers whose authors could add it in a rebuttal. Fold into A per above. If pursued standalone, three
non-negotiables: run it in the agentic/iterative setting where the mechanism exists; fix and sweep
chunking, chunk size, retriever and reranker (70pp of ASR swing lives there); and pre-register
**earliest hop versus structurally weakest hop** as the hypothesis under test, across at least two
structurally different corpora.

**Direction D.** Drop as main thesis fallback. Every load-bearing component is published: the
mechanism (RAGuard/ZKIP, black-box, label-free, k+1 passes, code released), the
concentration-versus-distribution premise (COMA), the decisiveness-margin formalism with a bound
(CausalArmor), the multi-hop-scale LOO defense with a calibrated threshold and recall/FPR curve
(CiteShade, on HotpotQA), and the adaptive coalition attack plus counter (COMA and ZKIP both).
The one remaining differentiator, a hop-count discriminator, is contradicted in print twice
(ZKIP Appendix B, CUE-R Table 9).
If anything is salvaged, the only honest framing is a short negative-result workshop paper:
*does leave-one-out decisiveness survive multi-hop? A measurement.* Take ZKIP's released harness and
COMA's `ccd` unmodified, run on HotpotQA / 2Wiki / MuSiQue against AuthChain, DenialRAG, ToxicRAG and
InceptionRAG-style two-document payloads, report the decisiveness histogram for poisoned versus gold
bridging documents, and publish the FPR the mechanism pays on clean multi-hop evidence. Use ZKIP's
own multi-hop prediction as the hypothesis under test and D-SCAN's AUCs as the bar. Cost bars to
clear: TRACE at 1.1 to 1.3s per question with 88 to 99% TPR, ActProbe at O(k log n) with FNR 0.05,
and entailment verifiers at over 100x fewer FLOPs than LLM scorers.

---

## 10. What is actually open

Stated as claims a reviewer would accept as deltas, ranked by how hard they are to scoop.

1. **The (omega, h) infeasibility region plus the decomposition attack.** Nobody composes hop count
   into a certificate, nobody has reported certifiable accuracy on multi-hop data, and nobody has
   attacked the decomposition escape hatch that three separate 2026 works rely on. Contingent on
   section 7 coming out favourably.
2. **The distribution of minimum sufficient evidence set size** on HotpotQA and 2WikiMultiHopQA
   under a stated retriever and chunking. No paper in this dossier reports it, and it gates items 1
   and 5.
3. **Benign-versus-adversarial FNR delta for the same trained RAG critic**, wired causally to a
   correction path that executes. The two trained RAG critics with calibration objectives have zero
   adversarial evaluation of any kind.
4. **Whether `w^IsSUP` inverts under poisoning.** No paper found turns Self-RAG's inference-time
   weights under attack. RAGOrigin's IsSUP FPR of 0.72 to 0.94 under attack is the strongest
   available motivation and must be cited as prior art for the mechanism, not the measurement.
5. **Matched-budget ASR by hop index with hop count swept**, adjudicating earliest hop versus
   structurally weakest hop. Thin as a standalone contribution, load-bearing as item 1's lemma.

Every one of these is contingent on the premise in section 7. Measure it first.
