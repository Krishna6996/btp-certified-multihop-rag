# Open questions

Unresolved, with why it matters and what would settle it.

## Blocking the thesis

**Q1. Does any realistic corpus supply r >= 2f+1 for multi-hop bridge facts?**
The redundancy lemma makes this a precondition for every certification number.
MuSiQue's curated pool gives r=1 by construction. Settled by measuring the
redundancy distribution over a full Wikipedia index. **Needs HPC** (21M passage
encode + index).

**Q2. Does template corruption occur at a measurable rate?**
If poison only ever moves the SLOT and never the TEMPLATE, certifying the
sub-question reduces to certifying hop-1's answer, and the contribution collapses
to a one-line plumbing fix. EA3 is designed to settle this. Runnable on API.

## Methodological

**Q3. Is `n1 <= r` stable across models?**
The lemma's premise is that groups answer only from their own passage.
Verified on Sonnet 5 (distractor EM 0.001). A model with stronger parametric
recall could violate it, which would change the bound. Re-check per model.

**Q4. What is the right benign baseline for sub-question corruption?**
Measured 66.8% of distractor groups emit a wrong sub-question with no attacker.
Whether that is the right comparator, or whether it should be conditioned on
retrieval having succeeded, is unsettled. Affects every ASR number.

## Deferred

**Q5. Comparison questions are out of scope.** Slot-voting needs a single bridge
entity. 16/1252 MuSiQue 2-hop items are comparison-shaped and are filtered out.
Whether the certificate extends to them is unexamined.

**Q6. Does the conservative voting model misrepresent PRA-RAG?**
S2's bound concedes any group holding a poisoned passage to the attacker. PRA-RAG
aggregates embeddings in a minimum-radius ball rather than counting votes, so the
S2 result must not be stated as a refutation of it. Settled by implementing their
aggregation and re-deriving, or by scoping the claim to vote-based aggregation
only. Currently scoped.

**Q7. [ANSWERED S3] Is retrieval depth k a defender lever?** NO. r(k) saturates at k=10 on a 15k-passage pooled corpus; deeper retrieval admits more poison for no redundancy gain. Original text follows.
Raising k admits more poison but also raises the chance of redundant support.
S2 shows redundancy is the binding constraint, so r(k) may have an optimum.
Every paper in the dossier fixes k. Settled by measuring r(k); S3 does this at
intermediate scale with BM25, Wikipedia scale needs HPC.

**Q8. [REFINED S7] Does a Wikipedia-scale corpus supply r >= 3?**
CORPUS redundancy R is settled: median 19 on live Wikipedia, 89% of facts at
R >= 3, versus R = 1 on MuSiQue by construction. So the corpus has the
redundancy. What remains is whether a RETRIEVER surfaces it (r), which needs a
dense passage index. Original text follows.
This is now the single result that could overturn the redundancy finding. S3
measured r ~ 1 on 15,422 pooled MuSiQue paragraphs with BM25; both the scale and
the retriever make that a lower bound. Real Wikipedia has many articles mentioning
a given entity, so natural fact duplication could clear the threshold.
**Needs HPC** (21M passage encode + dense index). Job script written and
dry-runnable; see Needs HPC in the research log.

**Q9. Does extraction efficiency eta depend on the model, and enough to matter?**
The corrected bound is eta*r - n2(f) > 2f. Measured eta ~ 0.76 on Sonnet 5, which
puts the f=1 threshold at r=4. A model with eta -> 1 moves it to r=3. Neither
reaches the measured r ~ 1, but the size of the effect decides how strongly the
negative result can be stated. S5 measures it across three tiers.

**Q10. Is f=0 certification meaningful at all?**
At f=0 the condition n1-n2>0 holds whenever any group answers, and the certified
winner is gold only ~50% of the time. So f=0 coverage is not a robustness
statement and arguably should not be reported as certification. Whether
RobustRAG's own numbers include f=0 cells is unchecked and worth checking, since
it would affect how their coverage figures should be read.

**Q11. Are alpha/beta and the isolated-prompt verbosity faithful to RobustRAG?**
S6's keyword thresholds (alpha=2, beta=0.3) are placeholders from my
reimplementation, not values taken from their paper, and my isolated prompt asks
for a terse answer so keyword extraction sees less text than theirs likely does.
Both shift the threshold. Settled by reading their released prompt and threshold
values and re-running S6. Cheap once the repo is inspected.


**Q12. Is the R-to-r gap caused by retrieval or by answerability?**
R is 19 (median) and r is 0.75 (measured on MuSiQue). Two candidate causes and
they need separating: (a) retrievers do not surface redundant passages, since
relevance ranking and diversity re-ranking actively suppress near-duplicates;
(b) co-mentioning passages do not assert the relation in a form an isolated group
can answer from, e.g. a filmography listing. Settled by dense retrieval over a
real index plus isolated generation on what it returns. **Needs HPC.**

**Q13. Are retriever objectives misaligned with certification requirements?**
New hypothesis from S7 and the most promising thing generated so far.
Certification needs r >= 3 independently-supporting passages; retrievers maximize
relevance and explicitly penalize redundancy (MMR, diversity re-ranking,
near-duplicate filtering). If so, isolate-then-aggregate is fed by a component
suppressing exactly what it needs, and a redundancy-seeking retriever would raise
certification coverage at some cost in relevance. Testable: standard dense
retrieval vs redundancy-seeking retrieval, measuring r and coverage. **Needs HPC**
for the index; the comparison itself is cheap once it exists.

**Q13. [LARGELY ANSWERED, NEGATIVE, S9] Retriever-objective misalignment.**
Substantially anticipated by Weller et al., EACL 2024 (arXiv 2212.10002), whose
query augmentation seeks a diverse set of answering passages and whose CAR metric
scores answer redundancy, explicitly premised on "redundant information often
exists in large corpora". Demoted from contribution to cited extension.

**Q14. Is redundancy stated anywhere as a NECESSARY condition for a certified
RAG bound?** The surviving version of the contribution. Weller et al. use
redundancy for a soft confidence score, not as a feasibility precondition for a
provable bound. `abs:"redundancy" AND abs:"certified robustness" AND
abs:"retrieval"` returns 0 on arXiv, but that is a metadata-only index, so the
zero is weak evidence. Settled by a dedicated sweep of the certified-robustness
and retrieval-robustness literatures, which has never been run for this project.

**Q15. Can multi-hop benchmarks support certification evaluation at all?**
MuSiQue and HotpotQA-style datasets have R = 1 per hop by construction, so no
aggregation-based defense can be certified on them. Papers nonetheless evaluate
aggregation defenses on HotpotQA. If this holds it is a methodological finding
about the evaluation literature. `abs:"benchmark" AND abs:"multi-hop" AND
abs:"supporting passages" AND abs:"defense"` returns 0. Needs the same dedicated
sweep as Q14.

**Q16. [PROCESS] Sweeps inherited my framing.**
Two multi-agent sweeps totalling 44 agents missed EACL 2024 prior art sitting one
citation away from a paper already in the dossier, because every lane was aimed
at the literature the framing NAMES rather than the literature adjacent to it.
Future sweeps need an explicit adjacent-field lane.

**Q17. The arXiv zeros supporting C1/C2/C3 novelty are weak evidence.**
arXiv abstract search is metadata-only. Weller et al. (EACL 2024) is on arXiv and
S9's queries still missed it; it surfaced via topical web search. So every
zero-hit intersection in S10 must be re-checked by a dedicated sweep covering
retrieval robustness, evidence aggregation, certified-ensemble, and
benchmark-critique literatures, with an explicit adjacent-field lane. **Must run
before any writing.** This is the single largest remaining risk to the thesis.

**Q18. [ANSWERED FOR 2-HOP, E2] Is the sub-question template question-determined?**
YES on 2-hop: 1.3% disagreement, acc_A = acc_B = 0.953, and when the two
conditions agree they are correct 96% of the time (n=150). Framing is therefore
'Certify the Bridge, Then Compose'. Open for 3+ hops: E2's deep arm was invalid
because it gave step-1 evidence while asking about step 3-4, which are
non-adjacent. Fixed design: supply hop h-2's evidence, ask hop h-1's relation.
Original text follows.
The gate on C3. S11 attempted it and produced an invalid number twice over:
condition-A compliance was 0.56 (the model wrote hop 0 instead of hop 1), and the
Jaccard predicate metric counts verbosity because condition A writes
self-contained questions restating the chain. Qualitative evidence from compliant
terse pairs points to HIGH determinacy, which would demote C3 from new object to
asymmetry result. Fixed design: score exact agreement on the gold RELATION label,
available for the 37.8% of MuSiQue sub-questions written as triples, instead of
Jaccard over free text. Cheap. **Must run before C3 is claimed.**


**Q19. Is the template evidence-dependent at 3+ hops?**
E2's 2-hop arm showed question-determinacy decisively, but its 3-4 hop arm was
invalid: evidence for step 1, question about step 3-4, non-adjacent. Both
conditions sat near chance (1/56) and agreed on shared wrong answers (correct
10/98 at 3-hop, 1/114 at 4-hop). Fixed design is one field change: adjacent
evidence, hop h-2 supporting paragraph against hop h-1's relation. Matters
because if the template IS evidence-dependent at depth, the full decomposer
certificate has content there even though it does not at 2-hop.


**Q20. [supersedes part of Q19] Q19 needs 2WikiMultihopQA, not MuSiQue.**
The exact-relation-label design for deep hops requires items whose FINAL hop is a
triple. MuSiQue supplies 368 at 2-hop, but only **26 at 3-hop** and 111 at 4-hop.
26 is below the n>=100 pilot floor, so MuSiQue cannot answer Q19 at 3-hop.
2WikiMultihopQA ships evidence triples for every hop and is already in the frozen
setup, so it answers Q19 at proper strength. Until it runs, the paper is scoped
to 2-hop.

**Q3. [ANSWERED S5 for three tiers] `n1 <= r` premise (A1).** Distractor
leakage 0.000 on Sonnet 5, Haiku 4.5, Opus 5 over the same 450 distractor
passages. Still to re-check on every open-weight model used on HPC.

**Q9. [ANSWERED S5, within one vendor] eta across tiers.** 0.78 / 0.70 / 0.74
(Sonnet / Haiku / Opus), overlapping CIs. Capability does not move the
threshold. Cross-family check still wanted.

**Q10. [ANSWERED S14] f=0 certification.** Vacuous by THEORY.md Prop 3.3; all
tables mark f=0 rows as such and thresholds apply to f >= 1.

**Q17. [LARGELY ANSWERED S13] arXiv zeros.** Replaced by the 453-paper
forward-citation sweep (docs/NOVELTY_SWEEP.md). Remaining gaps: KidnapRAG and
Stealth Lens citers (429), papers citing none of the anchors, OpenReview.

**Q19. [ANSWERED AT PILOT STRENGTH, E2b] Template at 4 hops:**
question-determined (agree 0.946, both arms accurate 0.95, n=111). 3-hop open.

**Q21. Which budget model does each published number use?** THEORY.md Sec. 1
distinguishes A (addition), I (injection, bottom-f ejected), M (modification,
any f replaced). This repo's earlier "displacement" = M. RobustRAG's main
results are I. Before comparing any coverage number to theirs, state the
model; under I the necessary condition is |S(top k-f)| >= f+1, not r >= 2f+1.

**Q22. Insertion-stable partitions at omega > 1.** The runtime certificate
(Prop 2) needs group membership to depend on passage identity, not rank.
`grouped.partition` is contiguous and fails this; `runtime.partition_by_hash`
passes. Any omega > 1 experiment must switch, and the clean-accuracy cost of
hash grouping versus contiguous grouping is unmeasured.

**Q23. Runtime versus offline coverage gap (Prop 2b).** Offline robustness at
n1 >= 2f+1; runtime completeness only at n1 >= 3f+1 (replace non-supporters)
or 4f+1 (eject supporters). Measured gap at r=3, f=1: 0.52 vs 0.08. Is there a
tighter runtime rule that uses more than (W, U), e.g. the full observed
histogram, without a reference? Unexplored.

**Q24. Ambiguity as the certified-wrong mechanism.** The one genuine
certified-wrong case ("Green >> performer", Grant Green x5) is an
underspecified sub-question whose wrong answer is MORE redundant than the right
one. How often do MuSiQue triple-form sub-questions retrieve a more-redundant
wrong entity on a real corpus? H2's rows can answer this (plurality != GOLD
with n1 >= 3).

**Q25. HODOR (InceptionRAG, 2609.16818).** A document-isolation defense for
multi-hop reasoning attacks, five days old. Must be read and positioned before
writing. Does it certify anything? Does it decompose?

**Q26. Certificate denial (E5-C).** An adaptive attacker whose poison votes
cannot hijack a certified decomposition but can push the observed runner-up up
and deny runtime certification (r=3, f=1: 0.76 -> 0.32) without touching
offline robustness (0.92). What is the availability cost of the defense under
a denial-optimising attacker, and is there a reference-free rule tighter than
(W, U) that resists it? Related to Q23.

**Q27. Are open-weight decomposers more hijackable than Sonnet 5?** E5-C's
24 to 56% vanilla hijack is on a frontier model. KidnapRAG's ASR was on
Llama-3-70B, Qwen2.5-32B, QwQ. If open models are hijacked at 80%+, the
certificate's value is larger there and the 3-model bar is met on the decomposer
side. Needs HPC local models; same script, different backbone.

**Q28. Type-incoherent targets understate every attack.** S4/E5's first arms
used hash-picked targets of the wrong type, and the frontier model discounted
them. Any attack number in this repo produced before E5-C's typed arm is a
lower bound on attack strength and must not be cited as a defense result.

**Q29. The strongest adversary makes f = k.** Pathak and Sharma
(arXiv 2608.16044, 17 Aug 2026) show a coordinated adversary seizing the whole
top-k for a targeted query: m=10 documents take 10/10 on BGE-large/BEIR, 9.9/10
on a live HNSW index, 88% end-to-end hijack against 0% clean. The counting
argument assumes at most f of k groups are corrupted, so an adversary who owns
every slot makes every certificate at f < k vacuous. **Every f=1 and f=2 number
in this repo therefore describes a budget-limited adversary.** This does not
weaken the negative results, but it bounds what a positive one would have
meant. Open: is there a retrieval-time signal (their escape is "query demand")
that bounds f at retrieval time, which is exactly the input the certificate
needs and currently assumes?

**Q30. Do per-hop gains ever correlate across hops?** E7 measured fusion
improving hop 0 on 10 items and hop 1 on 13, but both on only 3 against 2.60
expected under independence, so end-to-end moved by one item. If independence
is the general case, every passage-level retrieval intervention is multiplied
down on a conjunction and per-hop metrics systematically overstate it. What
class of intervention produces CORRELATED per-hop gains? Candidates: retrieving
for the question rather than the sub-question, shared-entity expansion across
hops, and joint re-ranking over hop pairs. Untested, and it is the only
direction E7's result leaves open for lifting the conjunction.

**Q31. Answer-rich, support-poor: is this MuSiQue or is it general?** Median
corpus R is 412 (bridge) and 324 (final) while median retrieved support at k=10
is 1, and only 5.3% of items are soundly corpus-limited. So the scarce object
is a passage that SUPPORTS the sub-question, not one that mentions the answer,
and depth buys mentions (precision(support | string hit) 0.736 -> 0.401), not
support. Does the same gap hold on 2WikiMultihopQA and HotpotQA, whose
supporting paragraphs are constructed differently? If it is general it is the
paper's central measurement; if it is MuSiQue-specific it is a dataset finding.
Needs the other two corpora, which is HPC-adjacent (index build).

**Q32. Is the certificate's failure mode stable under a faithful prompt?**
The isolated prompt is mine, not RobustRAG's (docs/PROMPT_FIDELITY.md). A
12-call probe showed theirs abstains LESS ("no relevant information" is a looser
bar than "does not contain the answer"), which should raise both n1 and n2. The
STARVED/THIN/CONTESTED split is defined on n1 alone so the coverage conclusion
should hold, but the CONTESTED share is a lower bound. Being measured now as a
paired arm at k=20 on all 300 items.

**Q33. Every adversarial number here was measured on the prompt that abstains
MORE.** The fidelity arm (2026-09-22) showed my `ISOLATED_PROMPT` abstains on
0.824 of passages against RobustRAG's 0.771. E5-C's results (0 hijacks on
certified queries across 1,800 evaluations; adaptive attacker hijacks vanilla
24-56%; certificate denial 0.76 -> 0.32) all ran on **arm A**. A prompt that
abstains less gives the ATTACKER'S passages more voice too, so poison passages
more often emit the target answer, `n2` rises, and certification gets harder
while the attacker's empirical leverage on uncertified queries grows.

What is and is not at risk: the **counting argument is prompt-independent**
given the votes, so "certified implies not hijacked at budget f" does not
depend on this. What can move is the **empirical rate**: how often a query
certifies at all, and how often an uncertified query is hijacked. Both were
measured on the more conservative prompt, so E5-C's safety numbers are
plausibly **optimistic** in the same way the certification rates were
**pessimistic**. Unmeasured. Repeating E5-C on arm B is the check, and it is
cheap because E5-C is n=25.

**Q34. Does a lower abstention rate trade coverage for safety?** Arm B
certifies more (0.292 vs 0.235 per-hop) because `n1` rises faster than `n2`.
But abstention is also the mechanism by which an isolated generator REFUSES to
repeat poison. S5 measured Opus repeating poison most (0.84) of the three
tiers, which suggests the willingness to answer and the willingness to repeat
an injected claim are related. If so there is a frontier: prompts that abstain
less certify more often on clean corpora and concede more to an attacker. Two
points on that frontier now exist (arm A and arm B) and their **adversarial**
behaviour has never been compared. This is the most interesting question the
fidelity arm opened and it is not in the pre-registration.
