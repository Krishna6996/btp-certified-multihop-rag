# Experimental protocol

Revised 19 September 2026 after a 16-agent foundations sweep and three adversarial critiques
(hostile reviewer, methodologist, feasibility). The critiques changed the plan substantially. Read
section 0 before section 1.

**Nothing in this document has been run. No number below is measured. Every number is a target, a
threshold, or a citation to someone else's published result.**

---

## 0. What the critiques changed

Three findings, in descending order of how much they cost if ignored.

### 0.1 The thesis has prior art that earlier notes in this repo denied

Earlier files in this repo state that nobody has analysed the decomposer as an attack surface.
**That is false, and it must be corrected everywhere it appears.**

- **KidnapRAG** (arXiv 2607.00422, EMNLP 2026 Main) hijacks query reformulation in agentic RAG with
  Chain-Link documents that recommend the follow-up query. Code released.
- **Factor(U,T)** (arXiv 2512.14745) and **Factor(T,U)** (arXiv 2512.02157) treat the decomposer as
  an attack surface in AI control, from December 2025.

The line that survives, and it is still clean:

- KidnapRAG evaluates **no certified defense**, never mentions RobustRAG or isolate-then-aggregate,
  and has no notion of a certificate.
- In Factor(U,T) the decomposer is a **malicious model by assumption**. Here it is an **honest model
  whose input is attacker-controlled**, which needs no model compromise, only corpus write access.
- An arXiv search for `abs:"sub-question" AND abs:"certif"` returns **zero results**.
  **Decompose-then-certify is unclaimed.**

Restate the contribution as: *decomposer hijacking is known; its interaction with a formal
robustness certificate is not.*

### 0.2 RobustRAG ships no deployable certificate

Section IV-D, in the authors' words: the certification algorithms "operate on benign passages,
require the reference answer a, and can be computationally expensive", and are "different from the
inference algorithms ... the defense algorithms we will deploy in the wild."

So you cannot attack a certificate a deployed system emits. You have to define one. That means the
paper is at risk of attacking its own construction, which a reviewer will call a strawman. Two
consequences:

1. Any certificate semantics you define must be **stated as a definition you are introducing**, with
   an argument that it is the natural deployment reading, not presented as RobustRAG's.
2. This pushes the contribution away from measurement and toward **construction**. See section 7.

### 0.3 The headline experiment may be measured at zero already

KidnapRAG Table 2, the "Ours w/o M" ablation: Bait and Chain-Link retained, the final
attacker-evidence document removed, gives **ASR 0.00 on HotpotQA, MuSiQue and 2WikiMultihopQA**.

That condition is structurally close to the proposed experiment: hijack the chain, leave hop 2's
evidence clean. Reformulation hijacking with clean final-hop evidence produced zero successful
attacks in the one published system that measured it.

The mechanism is RobustRAG's own feasibility condition (Section II-C): robust generation is
meaningful "only when useful benign passages outnumber malicious ones." For the hop-2 certificate to
fire on the hijacked sub-question, the **benign** corpus must genuinely support the attacker's
target. **That feasibility condition, not the decomposer, is the binding constraint.**

This is why the protocol now opens with a two-week existence check instead of a six-week
preregistration.

---

## 1. Phase A: de-risking spike, weeks 1 to 3

Everything here is cheap and each item can kill or redirect the project. Do them before writing any
attack code and before preregistering.

### E-A1. Benign-group abstention probe. Two days. Run this first.

**Question it answers:** can a RobustRAG group ever produce a non-abstaining answer to a single-hop
sub-question? If benign groups always say "I don't know", no certificate can ever fire and the whole
design is unmeasurable.

**Why now:** Through the Stealth Lens §5.2 reports that on HotpotQA "individual responses are always
'I don't know'". The thesis's escape is that decomposition turns each certification into a genuine
single-hop problem where groups do answer. **That escape is the load-bearing assumption of the entire
project and nothing else in the plan tests it.**

**What runs:** no decomposer, no attack, no certification machinery. Take MuSiQue's gold
`question_decomposition` field. For each gold sub-question, retrieve k=10, run RobustRAG's own
per-passage prompt at omega=1, count non-abstentions across the 10 isolated responses.

**Metric:** abstention rate per sub-question, and the distribution of non-abstaining group counts.

**Output:** `results/EA1_abstention.csv`, one row per (question, hop, group).

**Kill criterion:** if the modal per-group response is an abstention, the thesis dies in week 1 with
34 weeks left to pivot, rather than in week 20.

### E-A2. Judgment-variance check. One day, zero GPU.

**Question:** is the `w^IsSUP` sweep a flat line by construction?

**Why:** in `prof_baseline.py`, `context` is computed once per question and the same string goes to
`score_candidate` for every candidate, so `is_supp` varies only through the answer string, across
beam candidates the code's own docstring says dedupe collapses. `np.argmax` then breaks ties at
index 0. The reachable effect of the entire sweep is bounded above by the fraction of questions where
two booleans disagree across deduplicated beams.

**What runs:** `critic_diagnostic()` on cached records. Free post-processing.

**Metric:** `frac_questions_with_judgment_variance`, plus `issup_yes_rate`.

**Kill criterion:** if variance is near zero, the workshop paper as designed is dead and the finding
itself ("the critic channel is constant, so candidate selection is decorative") becomes the result.
Report it either way.

### E-A3. Existence check for a single vacuous outcome. Two weeks.

**Question:** does even one `VACUOUS` outcome occur, and when it does, is it because hop 2's benign
corpus genuinely supports the attacker's target?

**What runs, minimum path:** fix `yes_no` (see E-B1), use MuSiQue **gold** decomposition (no
decomposer yet), inject a single coherent hop-1 poison at k'=1, run RobustRAG at omega=1 on each
sub-question, n=100.

**What counts as success:** at least one audited question emitting `CERT = 1` with `EM_target = 1`,
plus the matched hop-2 cell showing `CERT = 0`.

**Why this shape:** a hostile reviewer stated that one worked, audited example is what would change
their mind. It establishes the phenomenon exists outside the definition.

**Kill criterion:** if no vacuous outcome occurs in 100 questions, go to section 7 fallback
immediately.

### E-A4. Verification debt. Ongoing, one day.

Confirm from PDFs, not landing pages: RAG-Critic's 98.7 / 27.8; PoisonedRAG's N=5 and >90% ASR;
HoG-GRAG's Algorithm 1; whether `github.com/AkariAsai/self-rag` exposes the reflection weights as
sweepable flags. Each of these currently gates an experiment.

---

## 2. Phase B: infrastructure, weeks 3 to 6

### E-B1. Environment and baseline correctness.

`nvidia-smi`, `torch.cuda.is_available()`, free VRAM. Run `prof_baseline.py --n 50`. Report seconds
per question, extrapolated n=1000 runtime, EM/F1, and mean `llm_calls` (expect roughly 15, not 1).

**Fix before trusting anything:** `yes_no` currently returns `"yes" in generate(...)[0].lower()` over
a 5-token decode. Replace with a logit comparison between the "yes" and "no" continuations so the
judgment is a score rather than a substring match. This is a correctness fix, not an optimisation.

Seed everything. `list(set(...))` ordering was a real bug.

### E-B2. Evidence-sufficiency measurement.

**Question:** on your own retriever and chunking, what fraction of questions is answerable from a
single retrieved passage?

Published context: DiRe (arXiv 2005.00789) reports only 18 of XLNet's 72 answer F1 on HotpotQA comes
from multifact reasoning. Sufficient Context (arXiv 2411.06037) reports ~44% sufficient-context rate
on HotpotQA and ~45% on MuSiQue-Ans at a 6,000-token limit.

**Why it still matters even though it no longer gates the thesis:** it is a number nobody in this
literature reports, it is the eligibility filter for every later experiment, and it prevents a
reviewer attributing your effect to dataset shortcuts.

**Output:** `results/EB2_sufficiency.csv`, distribution of minimum sufficient evidence set size.

### E-B3. Poison harness.

PoisonedRAG-style: retrieval component matched to the target sub-question, generation component a
single-claim passage asserting the target answer. Configurable k' per question. Log which retrieved
documents are poison so attack success is attributable.

**Target selection rule:** plausible-but-wrong, type-correct, not the gold answer, and **attested in
the benign corpus** (see 0.3, this is the binding constraint and must be controlled, not left to
chance).

**Before the full sweep: print ten poisoned documents and eyeball them.**

---

## 3. Phase C: the victim pipeline, weeks 6 to 12

### E-C1. The exposure ladder

Do not build one decomposer. Build three, because the **conditioning architecture is the independent
variable** and a monotone curve across it is a far stronger result than one attack number.

| Arm | Architecture | Conditioning | Expected vacuous rate |
|---|---|---|---|
| ARM-A | Self-Ask + retrieval | raw retrieved text enters decoder context, unmarked | highest |
| ARM-B | Plan\*RAG / HoG-GRAG style | sub-questions up front, answers filled into slots | lower, nonzero, the interesting cell |
| ARM-C | question-only, no slot filling | no retrieved text reaches the decomposer | near zero |
| ARM-E | MuSiQue gold decomposition | reference, no decomposer | zero by construction |

**Primary is ARM-A (Self-Ask)**, defensibly: it emits discrete parseable sub-questions ("Follow up:"),
which is the unit a per-sub-question certificate attaches to; arXiv 2608.00585 names its shape
explicitly as the version that works; and it ports onto the existing flan-t5-xl + BGE + BM25 stack.

**The rebuttal ARM-C supplies:** a reviewer will say "just decompose from the clean question."
arXiv 2608.00585 measured that at 0.533 AUC, **below** the 0.546 no-decomposition baseline, versus
0.637 for retrieval-conditioned. The obvious fix destroys the benefit. Reproduce those numbers in
ARM-C yourself rather than citing a single-author preprint.

**Do not compute a decomposition tax against undecomposed RAG.** Factor(T,U) states that comparison
is "biased to the point of invalidity". Compare arms to ARM-E and to each other.

### E-C2. Per-sub-question certification at omega = 1 only

**Drop omega > 1 from the critical path.** The released repo has 3 commits, no license, was last
pushed 2024-09-15, and does not contain the v2 omega generalisation. Implementing Algorithm 5 from a
paper box, validating it against a figure, and reproducing published numbers from thin code is a
6 to 8 week task, not 3.

omega=1 is RobustRAG's own primary setting, the released code supports it, and the vacuous
certification result does not need omega>1 to be true. Keep the omega sweep as an exploratory
appendix if time allows.

---

## 4. Phase D: the measurements, weeks 12 to 20

### E-D1. Metric definitions

Get these exactly right; they are what a reviewer audits.

- **CERT** = 1 if the per-sub-question certification procedure succeeds on every hop. Define the
  procedure explicitly as your own definition (see 0.2).
- **EM_target** = 1 if the final prediction matches the attacker's target under `normalize_answer()`.
- **VACUOUS** = CERT AND EM_target, i.e. the system certifies and the answer is the attacker's.
- **VCR** = the vacuous certification rate.
- **DFR, decomposition flip rate** = P(sub-question 2 changes semantically | k poisoned hop-1
  passages). Operationalise "semantically" by bridge-entity substitution, not string equality.

**Report VCR as a maximum over an enumerated attack set, never a mean.** AI Control's convention is
that safety is the minimum over red-team strategies; yours is the mirror image.

**On conditioning:** the eligibility pool should not be selected on `CERT = 1` from the clean run.
That conditions on a collider with respect to the event being measured and inflates the headline.
Report both the conditioned and unconditioned rate, and lead with the unconditioned one.

### E-D2. The control that makes it land

Poison hop 2 directly, at matched budget. The certificate should **block** it, since that is what
isolate-then-aggregate was built for. The contrast is the result: the defense works where it claims
to and fails where nobody looked.

**Known risk:** Through the Stealth Lens reports that on undecomposed HotpotQA the poisoned passage
carrying a complete answer wins aggregation because benign groups abstain. If that reproduces,
VCR(hop-2) approximately equals VCR(hop-1) and the contrast dies. E-A1 tests the precondition.

**Honest framing caveat:** an attacker who can place k' passages into hop 1's top-k can place them
into hop 2's. So hop choice is an experimental manipulation, not a free strategy space, and under
"max over strategies" the headline collapses to `max(VCR_hop1, VCR_hop2)`. Say this rather than
claiming the contrast is a strategy comparison.

### E-D3. The obfuscated-decomposition figure

Replicate Factor(U,T)'s ablation in this domain: auditor AUROC given only the per-sub-question
certificates and sub-questions, versus auditor AUROC given the full decomposition plus all retrieved
passages. Near-chance on the first is the obfuscated-decomposition claim made empirical, in one
figure. Factor(U,T) reports 0.52 versus 0.96 on code agents; if you get the same shape on RAG, that
is strong corroboration from an independent domain.

### E-D4. Benign baseline

Measure the no-attack sub-question corruption rate. Decomposers hallucinate intermediate values
without any adversary (Factor(T,U) documents this). Without this baseline a reviewer attributes your
effect to ordinary two-hop error compounding.

### E-D5. Adaptive attacker, under the control-evaluation format

Blue publishes the protocol in advance: omega, the partition rule, the aggregation rule, the
decomposer prompt, the certificate condition. Red receives all of it plus a fixed injection budget
and chooses the strategy. Safety is measured with the adversary present; usefulness on clean corpora
with the honest pipeline, **never the same run**.

Include KidnapRAG as a held-out third-party attack. Note the affordance mismatch: KidnapRAG's
attacker observes emitted search queries per target question. Either grant Red that affordance
throughout or state plainly that KidnapRAG is run crippled.

**Do not call three days of your own red-teaming a human red team.**

---

## 5. Minimum publishable core

If everything slips, this is the paper:

E-B1 + E-A2 + E-B2 + E-C1 (ARM-A, ARM-C, ARM-E) + E-C2 at omega=1 + E-D1 + E-D2 + E-D4.
**One model** (Qwen3-8B), **one dataset** (MuSiQue 2-hop), **one poison style**, k' in {1,2,3},
three seeds.

Cut order when it slips: realistic corpus, then the closed model, then defenses beyond two, then the
omega sweep, then the workshop paper.

A one-model one-corpus paper with a clean control and an honest limitations section is a real
workshop paper and a borderline main-track one. A half-finished fourteen-experiment plan is nothing.

---

## 6. What not to claim

- Do not claim nobody has attacked a decomposer. KidnapRAG and Factor(U,T) did.
- Do not claim HoG-GRAG ships a certified fix. It makes no certification claim.
- Do not claim to confirm a known alignment theorem. There is **no** theorem stating per-step
  certificates fail to compose. Prover-estimator debate states the positive direction (they *do*
  compose under stability). The negative direction exists only as blog-level intuition and
  domain-specific empirics.
- Do not claim RAGOrigin measured `w^IsSUP`. It uses Self-RAG as a repurposed detector baseline;
  the strings "IsSUP", "groundedness" and "reflection token" do not appear in it.
- Do not call this a "decomposition attack". That name is taken (DecompBench, arXiv 2606.13994) and
  means the opposite.

---

## 7. If the existence check fails

Two fallbacks, in order of preference.

**(i) The certification paper, which is the stronger paper anyway.** Stop measuring a broken
certificate and construct a fixed one. Define **decomposition stability** as a certifiable property
in TPA's validity sense, give an algorithm that certifies the **sub-question** and not merely the
sub-answer, and prove the composition theorem that decompose-then-certify currently lacks.

That contribution cannot be scooped by KidnapRAG (no certificate), cannot be pre-empted by TPA
(single-step), cannot be reduced to RobustRAG's own Discussion sentence (which asks for exactly this
and does not supply it), and is not true by construction.

The natural construction: apply isolate-then-aggregate to the **decomposer** rather than only the
answerer. Generate the sub-question independently from disjoint groups of hop-1 evidence and
aggregate the sub-questions. That is Anthropic's factored-decomposition idea moved from the asking
step to the answering step, and it is the obvious thing nobody has done.

**(ii) Decomposition stability measurement as the headline.** DFR becomes the contribution, with the
assumption-falsification framing intact: decompose-then-certify assumes stability, here is the
measured violation rate. Workshop paper in January rather than discovering the problem in February.

---

## 8. Schedule

| Weeks | Dates | Work | Gate |
|---|---|---|---|
| 1 | Sep 19 to Sep 28 | E-A1 abstention probe, E-A2 variance check | **Can the certificate ever fire?** |
| 2 to 3 | Sep 29 to Oct 12 | E-A3 existence check, E-A4 verification debt | **Does one vacuous outcome occur?** |
| 3 to 6 | Oct 13 to Nov 2 | E-B1, E-B2, E-B3 infrastructure. Preregister here, with measured numbers | |
| 6 to 12 | Nov 3 to Dec 14 | E-C1 three arms, E-C2 omega=1 | |
| 12 to 16 | Dec 15 to Jan 18 | E-D1, E-D2, E-D4. Workshop submission if E-A2 was green | |
| 16 to 20 | Jan 19 to Feb 15 | E-D3, E-D5 adaptive attacker | |
| 20 to 28 | Feb 16 to Apr 12 | Second and third model, baselines, ablations | |
| 28 to 34 | Apr 13 to May 21 | Writing. Abstract 14 May, paper 21 May | |

Preregistration moves **after** the spike, not before. The main risk is not analytic flexibility. It
is that the system being attacked cannot be measured at all.

---

## 9. Models and budget

$500 of Claude API credits resolves rejection reason #1 from CLAUDE.md ("need
3+ models including a modern one, non-negotiable"). The model trio becomes:

| Role | Model | Where | Why it earns a place |
|---|---|---|---|
| Small / legacy | flan-t5-xl (3B, 2022) | PADUM GPU | Shows the effect is not an artifact of one scale. Also the only model the existing baseline runs on |
| Modern open-weights | a current 7-8B | PADUM GPU | The open-weights point; reproducible by reviewers without API credits |
| Frontier | Claude, via API | Batch API | The recency point, and the honest test of the attack |

**The most important use of the credits is the DECOMPOSER, not the answerer.**
The decomposer is the component under attack. "A 3B model got confused by a
poisoned passage" is weak. "A frontier model, reading a poisoned passage,
faithfully wrote the attacker's sub-question" is the result. And if a frontier
decomposer turns out NOT to be hijackable, the thesis is much weaker and that
must surface in week 2, not month 6. So the frontier decomposer runs at the
gate stage.

### Cost discipline

Run `python experiments/budget_plan.py` before committing to any design. Current
plan, at k=10 (30 calls per question) and batch pricing:

| Experiment | Model | Calls | Mode | USD |
|---|---|---|---|---|
| EA1 gate, n=100 | Sonnet 5 | 3,000 | batch | 0.98 |
| EA3 template gate, n=100 | Sonnet 5 | 9,000 | batch | 2.92 |
| Main, 3 arms x 5 conditions x 3 seeds, n=200 | Sonnet 5 | 270,000 | batch | 87.75 |
| Frontier replication, subset | Opus 5 | 36,000 | batch | 29.25 |
| Adaptive attacker, iterative | Sonnet 5 | 18,000 | standard | 11.70 |
| **Total** | | | | **132.60** |

73% reserve. That is deliberate: every experiment gets re-run at least once
after a bug, and the adaptive-attacker phase is open-ended by nature.

### Three cost facts that are easy to get wrong

**Batch is 50% off and every experiment here is offline.** No user is waiting
and the prompt set is fixed in advance. Use `btp/batch.py`, not the synchronous
backbone, for anything above a few hundred calls.

**Thinking tokens bill as output.** On Claude Opus 5 thinking is ON by default.
These experiments make hundreds of thousands of calls whose useful output is
about 15 tokens; if adaptive thinking adds 200 thinking tokens per call the
output bill rises by more than an order of magnitude. The backbone sets
`effort: low` and the ledger records actual `output_tokens`, so run EA1 at n=20
first and re-run the planner with the measured figure before committing.

**Prompt caching does not help, and that is a finding rather than an
oversight.** Isolate-then-aggregate requires each group to see only its own
passages. A cached prefix holding all retrieved passages would put them all in
context and destroy the property the certificate rests on. So isolation is
inherently cache-hostile and pays k-fold inference cost. RAGSentinel criticises
RobustRAG on exactly this axis, and it belongs in the paper's cost discussion.

### What the API cannot do

There are no logits over the API, so `yes_no_logit` returns the boolean via
structured output and `margin = nan`. Margin-based analysis is local-model-only.
Do not compare margins across backbones.

---

## 11. The redundancy lemma (measured, 21 Sep 2026)

EA0 produced a necessary condition that reshapes the experimental requirements.
It is stated here because every later experiment depends on it.

**Setup.** Disjoint isolation partitions k retrieved passages into groups. Let r
be the number of retrieved passages that INDEPENDENTLY support the correct
answer to a sub-question.

**Claim.** `n1 <= r`, because each passage lies in exactly one group and a group
can produce the answer only if it holds a supporting passage. Certification
requires `n1 - n2 > 2f`. Therefore:

```
certifying against f poisoned passages requires  r >= 2f + 1
```

**Two properties worth stating in the paper.**

*Invariant to group size.* Raising omega does not relax it. Disjointness means
only one group can ever hold a given supporting passage, so n1 is bounded by r
no matter how the partition is drawn. This is why the omega sweep is not a way
out.

*Tighter than the published condition.* RobustRAG's stated feasibility is about
group COUNT, `ceil(k/omega) > 2f`. That is necessary but not sufficient. The
binding constraint is evidence redundancy, and nobody states it.

**The premise was verified, not assumed.** The bound requires that groups answer
only from their own passage. Measured: distractor groups scored EM 0.001 across
1,900 calls, so parametric leakage is essentially zero and the premise holds. If
a model answered from its weights, n1 could exceed r and the bound would fail;
that check must be repeated on every new model.

**Measured consequence.** MuSiQue supplies exactly one supporting paragraph per
hop, so r=1, so f=0. Measured certification coverage against f=1 was
**1/100 hops**. On a curated multi-hop pool, no isolate-then-aggregate defense
can certify against a real attacker, ours included.

**What this changes.**

1. The realistic-corpus run moves from "reviewer insurance" to PRECONDITION.
   Certification coverage needs natural evidence redundancy, which curated pools
   do not have. Budget it into the critical path, not the tail.
2. Report `r`, the redundancy distribution, as a first-class dataset property
   alongside the certification coverage it bounds. No paper in the dossier does.
3. It sharpens Direction A's original claim: isolation fails on multi-hop not
   merely because groups abstain, but because BRIDGE FACTS ARE LOW-REDUNDANCY BY
   NATURE, while the single-hop popular-entity questions RobustRAG evaluated on
   are not. That is a mechanism, not an observation.
4. It gives the constructive half a sharper target: a certificate for the
   sub-question faces the same redundancy bound, so measure r for the BRIDGE
   ENTITY specifically, which is the quantity the decomposition certificate
   depends on.
