# Reading list

Ordered by WHEN you need it, not by importance. Every item was retrieved and checked during the
19 September 2026 foundations sweep (16 agents, 590 tool calls). Verification tier is marked:
**[F]** full text read, **[A]** abstract or metadata retrieved, **[M]** landing page or search
metadata only, verify before citing.

---

## Tier 0: this week, before any code

**1. RobustRAG v2, arXiv 2405.15556v2 [F].** Sections II-C, IV-D, and the Discussion.

Section IV-D is the one that matters and it is not what you think. In the authors' own words the
certification algorithms "operate on benign passages, require the reference answer a (to compute
quality scores), and can be computationally expensive", and are "different from the inference
algorithms ... the defense algorithms we will deploy in the wild."

**RobustRAG ships no deployable certificate.** Certification is an offline evaluation instrument.
This changes what you can claim: you cannot attack "the certificate a deployed system emits",
because no such thing exists. Read this before you design anything.

Section II-C carries the feasibility condition: robust generation is "tractable and meaningful only
when useful benign passages outnumber malicious ones." That condition, not the decomposer, is
likely the binding constraint on your headline number.

**2. Through the Stealth Lens, arXiv 2506.04390v2, ICML 2026 [F].** Section 5.2, Table 14, and
Appendix D.7. **Correction to earlier notes in this repo: the multi-hop content is in §5.2 and
Table 14, not Appendix A.** Appendix A is background.

This is the paper most likely to kill your control. Verbatim: "On HotpotQA, where questions require
multi-hop reasoning, individual responses are always 'I don't know', rendering the approach
ineffective." And: because both Certified Robust RAG variants evaluate passages in isolation they
"are more susceptible to a single poisoned passage that contains complete information aligned with
the adversarial target answer."

Read the second quote carefully. On multi-hop, benign groups abstain, so the one group holding a
complete poisoned passage wins the vote. If that reproduces, your hop-2 control degenerates.

**3. `prof_baseline.py`, lines 155 to 200, 295 to 330, 400 to 420 [F].** Your own code is the third
reading. Specifically: `context` is computed once per question and the same string is passed to
`score_candidate` for every candidate, so `is_supp` can only vary through the answer string, across
beam candidates the code's own docstring says are near-duplicates. That bounds the entire
`w^IsSUP` sweep from above.

---

## Tier 1: weeks 2 to 5, before you commit to the design

**4. KidnapRAG, arXiv 2607.00422, EMNLP 2026 Main [F].** Full text, then the repo
(`chanwoochoi316/KidnapRAG`). **This is your closest prior art and your attack baseline.**

It already hijacks the decomposer. Its Chain-Link documents work by "recommending a follow-up query
that retrieves the next document." Read Table 2's ablation especially: the "Ours w/o M" row, which
keeps Bait and Chain-Link but removes the final attacker-evidence document, reports **ASR 0.00 on
HotpotQA, MuSiQue and 2WikiMultihopQA.** That condition is close to your proposed experiment.
Understand exactly why it is zero before you build.

**5. arXiv 2608.00585 [F], single author, no venue.** Your setup paper and your closest
methodological ancestor. It establishes that per-chunk verification fails on multi-hop
(AUC 0.643 / 0.523 / 0.560 on HotpotQA / 2Wiki / MuSiQue versus 0.951 on single-hop SQuAD) and
that the repair is conditioning verification on the decomposed sub-question (0.546 to 0.840 on a
MuSiQue hop).

Its most useful number for you: a Qwen2.5-7B decomposer given only the question reaches 0.533 AUC,
**below** the no-decomposition baseline of 0.546, while the same decomposer given the question plus
the top retrieved paragraph "in the shape Self-Ask uses" reaches 0.637. So retrieval-conditioned
decomposition is the version that works, which means the attack surface is load-bearing rather than
incidental. Reproduce these numbers yourself rather than citing an unrefereed single-author preprint.

**6. Self-Ask, Press et al. [F].** Section 3.3. Your primary victim pipeline. Verbatim: the model
"decomposes it by first outputting an initial sub-question that is fed into the search engine; the
answer is fed back to the LM, which generates another sub-question", and critically "we insert the
results from the search engine back into the prompt as if the LM had output that result." Retrieved
text enters the decomposer's context verbatim and unmarked. Its own Figure 2 gives you the
motivating example for free. Repo `ofirpress/self-ask`, verified live.

**7. HoG-GRAG, `aclanthology.org/2026.acl-short.47/` [F/M].** **Correction to earlier notes:** this
is not "the certified fix shipped". Algorithm 1 line 1 generates all sub-queries from q alone before
any graph access, then fills arguments: `q* <- (i=1) ? q1 : FILL(qi, r_{i-1})`. So it is an up-front
template design and a genuine partial defense. It makes no certification claim anywhere. It never
runs its own decomposer (experiments use MuSiQue gold decompositions and BREAK for HotpotQA).

Its Limitation (3) is your gap, admitted by the defender: "The approach assumes accurate query
decomposition ... We do not analyze how decomposition errors propagate or affect poisoning detection
and repair." One agent read this from the PDF and another could only reach the landing page, so
**confirm from the PDF yourself before quoting.**

**8. Factor(U,T), arXiv 2512.14745, AAAI 2026 workshop [F].** The single most useful alignment-side
citation you have, and it pre-empts the most obvious objection to your attack. A monitor that sees
only the natural-language decomposition scores **AUROC 0.52, chance**, versus **0.96** for a monitor
that sees the assembled solution, because "each decomposition step appears benign when examined
independently."

That is independent empirical evidence, on a different task, that "just add a sub-question sanity
checker" does not work. Draw the novelty line explicitly: in Factor(U,T) the decomposer is a
**malicious model by assumption**. In yours it is an **honest model reading attacker-controlled
input**, which is strictly weaker and strictly more realistic.

**9. Factor(T,U), `lesswrong.com/posts/tgLmDjKRXaX3dokrC/` [A].** The steelman: with a *trusted*
decomposer, decomposition genuinely improves safety (41% to 63%). Read it for the warnings rather
than the results. Two matter: decomposers hallucinate intermediate values that implementers inherit,
which is your benign baseline and must be measured; and it states plainly that "comparisons between
the usefulness of decomposition and non-decomposition protocols are biased to the point of
invalidity", so do not compute a decomposition tax against undecomposed RAG.

The pair is the sharpest statement of your thesis: **everything depends on the trust status of the
decomposer, and the certified-RAG literature never assigned it one.**

---

## Tier 2: the four assigned papers

You have detailed summaries. Economise.

- **Self-RAG, arXiv 2310.11511.** Read in full, it is the secondary thesis. Focus on Section 3.3
  (segment-level beam search, inference-time weights) since that is the mechanism you sweep.
  Separately: check whether `github.com/AkariAsai/self-rag` actually exposes the weights as
  sweepable flags. If it does not, the workshop experiment is a reimplementation task first.
- **ReAct, arXiv 2210.03629.** Summary is enough. ICLR 2023 confirmed via its arXiv comment.
- **Reflexion, arXiv 2303.11366.** Summary is enough. You need it for the "memory is a write channel"
  argument, not for method detail.
- **RAG-Critic, `aclanthology.org/2025.acl-long.179`.** Read the critic-calibration section only,
  and **verify the 98.7 / 27.8 figures from the PDF.** Those numbers are the entire baseline for any
  critic-calibration claim and remain unverified.

---

## Tier 3: framing and methodology

**10. AI Control, arXiv 2312.06942, ICML 2024 [F].** Sections 2 and 3.4.2. The control-evaluation
game: blue team publishes the protocol first, red team knows all of it, **safety is the minimum over
red team strategies**, and safety and usefulness are measured in separate runs (adversary present
for safety, honest pipeline on clean data for usefulness). This is the answer to "rejected without an
adaptive attacker", and it is a published formalism rather than something you invent.

Section 3.4.2's "signal jamming" gives you a defense baseline for free: paraphrase or redact
retrieved hop-1 text with a trusted model before the decomposer reads it, and report the usefulness
loss.

**11. Notes on control evaluations for safety cases [F],** alignmentforum.org. Where "safety = min
over red-team strategies" and the "design basis" idea are stated citably. Report your headline as a
maximum over an enumerated attack set, never an average.

**12. Prover-Estimator Debate, arXiv 2506.13609v2 [A].** **The one formal object worth importing.**
It gives the field's explicit sufficient condition under which recursive decomposition preserves
correctness: **stability**, meaning the parent claim must not hinge on arbitrarily small
perturbations in sub-claim probabilities. Your attack is a textbook violation: one poisoned hop-1
passage is a small perturbation that flips sub-question 2.

This lets you frame positively: **define decomposition stability as an assumption that RobustRAG v2's
Discussion and HoG-GRAG silently make and never state, then measure its violation rate.** "We
identify and falsify an unstated assumption of a published guarantee" reads as a contribution.
"We found an attack" reads as an engineering note.

**13. Obfuscated Arguments, Barnes and Christiano, 2021 [A].** The framing ancestor, but **the
analogy is not exact and a good reviewer will break it.** In an obfuscated argument a flawed step
exists and cannot be localised. In your attack there is **no flawed step at all**: every sub-answer
is genuinely correct with respect to its own sub-question. The precise ancestor is Barnes's narrower
comment on IDA about decompositions containing questions the model cannot answer. So import
**"obfuscated decomposition"**, not "obfuscated argument", and state the difference.

**14. Position: Certified Robustness Does Not (Yet) Imply Model Security, arXiv 2506.13024,
ICML 2025 [A].** Nine pages. The conceptual home for "vacuous certification": it identifies "an
alignment issue between how certifications are presented and perceived, relative to their actual
capabilities." Framing citation, and a reviewer will raise it, so cite it yourself.

**15. Adaptive Attacks on Trusted Monitors, arXiv 2510.09462, ICLR 2026 [A].** Structural precedent
for your own secondary hypothesis: a protocol mechanism intended to add safety (Defer-to-Resample)
amplifies the attack instead. That is the same shape as "raising `w^IsSUP` raises ASR."

**16. On Adaptive Attacks to Adversarial Example Defenses (Tramer et al.) and The Attacker Moves
Second, arXiv 2510.09023 [A].** The canonical guides to doing an adaptive attack properly. Note that
the second reports 500+ participants across 40 challenges. Three days of your own red-teaming is not
a scaled-down version of that; call it author red-teaming and claim nothing from the comparison.

---

## Tier 4: the certified-ML lineage

Reviewers will say "corollary of X". Skim all, read the first two.

- **Targeted Partition Aggregation, arXiv 2602.09757 [F].** Read this properly. It already
  formalises **stability versus validity** ("stability (robustness to any change in generation) and
  validity (robustness to targeted, harmful changes)") and certifies validity by computing the
  minimum poisoning budget for a specific harmful output. If you adopt that vocabulary, your thesis
  reduces to "RobustRAG certifies stability, not validity", which is TPA's premise. **You must say
  why you do not simply apply TPA per sub-question.**
- **Deep Partition Aggregation, arXiv 2006.14768** and **Randomized Ablation, arXiv 1911.09272.**
  Skim. The accuracy-versus-partition-size tradeoff is old here.
- **Lethal Dose Conjecture, arXiv 2208.03309** and **On Practical Aspects of Aggregation Defenses,
  arXiv 2306.16415.** Skim. Rated serious superset risk by a hostile reviewer.
- **The disanalogy you must state explicitly:** in DPA each partition trains an independently
  sufficient classifier, so there is no analogue of two specific items needing to land in the same
  partition. Without that sentence the derivation reads as a port of DPA to RAG.

---

## Tier 5: baselines you will be asked about

- **RAGSentinel, arXiv 2608.23965, EMNLP 2026 Main [F].** Certifiable, filter-then-concatenate,
  evaluated against adaptive attacks with full pipeline knowledge. Not isolate-then-aggregate, so it
  is the counterexample to any claim scoped over "certified defenses" generally.
- **SMSR, arXiv 2606.12703 [F].** Hypergeometric certificate plus HMAC provenance. Its contribution
  shape is "name an uncovered channel, show the certificate is silent on it, propose provenance",
  which is structurally your plan. Know it before a reviewer names it.
- **AV Filter**, inside Through the Stealth Lens. **This is the incumbent on multi-hop RAG poisoning**,
  outperforming Keyword aggregation on 6/6 HotpotQA settings. It is the number you have to beat, not
  a box to tick.
- **Salience Induction, arXiv 2607.17535 [F].** 83.3% ASR with **truth-preserving edits** and no
  decomposer required. A strictly stronger existence proof that a content-based certificate over
  passage subsets can be sound while the answer is attacker-chosen. Cite it or a reviewer will.
- **ReliabilityRAG, arXiv 2509.23519, NeurIPS 2025 [F].** Same lab as RobustRAG, the successor.
- **PoisonedRAG, arXiv 2402.07867, USENIX Security 2025 [A].** The attack you reimplement. Verify
  the N=5 and >90% ASR figures from the PDF; still unconfirmed.

---

## Naming, before you write anything

- **"Decomposition attack" is taken.** DecompBench, arXiv 2606.13994, June 2026, means the opposite:
  a user splitting a harmful request to evade filters. Use **"sub-question hijacking"** or
  **"decomposer hijacking"** and add one sentence distinguishing them, or you will be confused with
  it in every search.
- Use: **decomposition stability**, **vacuous certification**, **obfuscated decomposition**,
  **pointer forgery** (the bridge entity carrying hop 1's answer into hop 2 is a pointer, and your
  attack forges it).

---

## Deliberately deferred

Everything in the realistic-corpus, six-defense, multi-model bibliography. It will be stale by the
time you get there, and on current projections you will not run those experiments.
