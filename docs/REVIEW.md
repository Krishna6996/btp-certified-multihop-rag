# Internal review of the experiments

Written as a reviewer would: every claim checked against the raw results and
the rules we set ourselves before running. Errors are listed first, by how
much they change the conclusions. Numbers are f = 1 unless stated. All figures
come from `results/` and `runs/`; the scripts that produced them are named.

## 1. What the work claims

1. Certified isolate-then-aggregate defenses (RobustRAG) cannot answer a
   multi-hop question directly, because no single passage contains the answer.
2. Decomposing the question and certifying each hop is sound if hop 1 is
   certified stable before hop 2's question is written, with one shared attack
   budget (Theorem 1).
3. Measured on 300 two-hop MuSiQue questions over 21,015,324 Wikipedia
   passages, end-to-end certification is rare, and the cause is retrieved
   support, not the voting rule.

## 2. Short verdict

Claim 1 is wrong as stated. Run on the whole question, RobustRAG certifies
4.0% (model M) to 8.7% (injection) of two-hop questions at k = 10, and 5.0%
with its own keyword certificate: some passages state both facts, and the
model fills in the other one from memory. Decomposition certifies more at
every setting we compared (RobustRAG's prompt; with our stricter prompt there is
no gain at k = 10). At standard depth the gap is small and not significant
(7 to 10 questions of 300 at k = 10). It grows with depth: at k = 100 under
injection 25.3% vs 15.0% (p = 0.0004), and with RobustRAG's own keyword
certificate 20.7% vs 11.0% at k = 50 (p = 0.0004); both survive correction for
11 tests. Claim 2 holds. Under
model M, counting the attacker's budget in articles rather than passages
removes most certificates (7.0% to 0.7% at k = 10), so model M numbers
overstate robustness; injection numbers are unaffected. Claim 3 holds in direction but the headline number was
the most pessimistic of several defensible configurations: 2.7% under the
strictest attacker model with our stricter prompt, against 14.3% under
RobustRAG's own attacker model with its prompt and correct answer matching,
20.7% with RobustRAG's own certificate at k = 50, and 25% at deep retrieval. Two hypotheses were mis-scored against our own
rules, one was stated backwards on the slides, and the baseline that H3's
confirmation rule requires was never run until this review.

## 3. Errors and weaknesses, by severity

### High: these changed conclusions

**E1. The headline used the strictest attacker model.** Model M lets the
attacker replace any f retrieved passages; certification needs
`N(a*) - N(u) > 2f` over all k. RobustRAG's default, and the realistic model
for planted documents, is injection: planted passages push out the bottom f,
so certification needs `N(a*) - N(u) > f` over the top `k - f`. Same saved
votes (`NEUTRAL-1`):

| end-to-end | k = 10 | k = 20 | k = 100 |
|---|---|---|---|
| our prompt, model M (old headline) | 2.7% | 7.0% | 11.0% |
| RobustRAG prompt, model M | 7.0% | 9.7% | 16.3% |
| RobustRAG prompt, injection | 11.7% | 14.7% | 25.3% |

Model M was the pre-registered choice, so the verdict stands, but reporting it
alone overstated the negative.

**E2. We measured a different certificate from the one RobustRAG uses.** Our
numbers used exact-answer majority voting. RobustRAG's keyword aggregation keeps
keywords appearing in at least `tau = min(beta, alpha * L)` isolated answers
(`beta = 3`, `alpha = 0.3`, `L` = non-abstaining answers), answers from them,
and certifies if every keyword set an attacker could force still gives a
correct answer. Reimplemented from their released code (`n3`): **8.3% end to
end at k = 10, 15.7% at k = 20, 20.7% at k = 50**. Our earlier approximation of it (S6) was not
their rule: it required both an absolute count of 2 and a 0.3 fraction.

**E3. String matching threw away correct answers.** Of extractor answers on
judged-supporting passages that did not match gold, 45 of 80 sampled were the
same answer in another form ("Cape Verde" / "Cabo Verde", "Season 3" /
"season three", "DRDO"). Relabelling with an LLM equivalence check (`n7`, 67
answers across 48 hops) raises every number:

| RobustRAG prompt, end-to-end | string match | semantic match |
|---|---|---|
| model M, k = 10 | 7.0% | 8.3% |
| injection, k = 10 | 11.7% | **14.3%** |
| injection, k = 20 | 14.7% | **17.7%** |

**E4. Hypotheses were mis-scored against our own rules.**
- **H1 was stated backwards** on the slides ("hop 1 is harder"). The rule says
  the bridge hop has more support. Verdict unchanged: falsified.
- **H2 was reported as falsified. It is inconclusive.** Its only falsification
  condition is vanilla hijack below 10%; measured 23-43%.
- **H4 was reported as "partly". It meets its confirmation rule.**
  Certification rises monotonically by more than 5 points, and clean accuracy
  rises with depth rather than falling.

**E5. The baseline H3 requires was never run.** H3's confirmation needs RobustRAG
on the undecomposed question below 5%. Run during this review (`n5`, RESEARCH_LOG
N5-BASELINE): 4.0% under model M (the clause holds), 8.7% under injection (it
fails), 5.0% with RobustRAG's keyword certificate, all at k = 10; 7.3% and
11.7% at k = 20. Paired against the decomposed pipeline, no difference is
significant at k = 10 or 20 under majority voting, and the two routes certify
mostly different questions (8 in common under injection at k = 10). The gap
grows with depth and is significant at k = 100 under injection (25.3% vs 15.0%,
p = 0.0004) and with the keyword certificate at k = 50 (20.7% vs 11.0%,
p = 0.0004). RESEARCH_LOG N5-DEPTH has all 11 comparisons. Our claim 1 in section 1 was never measured
before this; it was wrong.

**E13. Model M counted passages, but one edit changes a whole article.** DPR
splits each article into 100-word passages, and in certified hops 313 of 893
correct votes are extra passages of an article that already voted. An attacker
who edits one Wikipedia article controls all of them. Re-checked exactly with
the budget counted in articles (`n9`, `article_level_certified`, tested):
model M end to end falls from 7.0% to 0.7% at k = 10 and from 16.3% to 3.7% at
k = 100 (arm B). Injection is unaffected because planted passages are new
documents. This was not in the pre-registration and changes how model M
results can be read.

### Medium: these limit how far the results generalise

**E6. One dataset, one retriever, one model family.** (Partly addressed: W1 repeats the
central comparison on 300 random 2WikiMultihopQA questions and it holds, more
strongly. Still one retriever and one model family, and both datasets are
built from Wikipedia.) MuSiQue only, BM25 only,
Claude only. Every claim about "multi-hop" is a claim about this combination
until repeated.

**E7. The sample is not random.** Items are the first 300 in MuSiQue's file
order. The first 50 (used for the depth study) have 1.8x the other 250's
both-hops rate, with matching per-hop rates.

**E8. The corpus is not MuSiQue's source.** MuSiQue's gold paragraph (or its
answer, in the same article) exists in this Wikipedia for 520 of 600 hops
(86.7%). About 1 hop in 8 cannot be answered from the corpus's copy of the
evidence. BM25 retrieves the gold passage in the top 10 for 52.5% of hops where
it exists (74.8% in the top 100).

**E9. The support judge is only partly validated.** It marks MuSiQue's gold
paragraph as supporting for 376 of 469 retrievals (recall 0.80). Precision is
unmeasured. Claims built on judged support (H0, the "zero support" statistics)
inherit this.

**E10. H0 is partly mechanical.** Certification needs supporting passages and
the judge counts supporting passages, so a high AUROC for judged support is
expected. The pre-registered predictor also subtracts rival support `r_2`,
which was never measured. The informative result is the contrast: corpus
frequency of the answer predicts at chance (0.54) while retrieved support
predicts at 0.92.

**E11. The H2 hijack metric scored correctness, not stability.** "Hijacked"
meant "the output equals the attacker's target". In 8 of 614 certified attacked
cases the clean output was already the target entity (it also happens with no
attacker). The theorem's claim, that an attack cannot change a certified
answer, held in all 614. Rescoring every cell as stability can move a hijack rate by at
most the no-attack baseline (at most 5 of 300 undefended, 4 of 300 isolated), so it
cannot change H2's verdict: at r = 1, f = 2 the isolated decomposer stays above
the undefended one (at least 158 vs at most 130 of 300).

**E14. Some correct votes do not come from the passage.** For 10% of per-hop
correct votes and 32% of whole-question correct votes at k = 10, neither the
gold answer nor the model's own answer appears in the passage (an upper bound
on answers from memory; some are paraphrases). Example: the passage says
Snappy Tomato Pizza "started in Fort Mitchell, Kentucky", and the model answers
Kenton County. Soundness is untouched, since a clean passage's vote cannot be
changed by the attacker, but "certified" then does not mean "grounded in the
retrieved text". A grounding check is needed before claiming the latter.

**E12. Some pieces are pilot scale.** Query fusion was tested on 50 questions;
the depth study judged support on a non-random 50.

### Low: fixed during the work, recorded for completeness

- Our isolated prompt abstains more than RobustRAG's (0.824 vs 0.771), which
  lowered our numbers. Both are now reported.
- Raw-triple sub-questions ("Green >> performer") reached the extractor for 314
  of 600 hops. Rewriting them as natural questions changed nothing (117 vs 116
  of 314 certified).
- Documentation errors corrected: the injection margin (f, not 2f), the
  per-hop multiplier in the coincidence rule (1/(2p), not 3-4x), a transcribed
  log row, an overwritten pilot result file.

## 4. The hypotheses, re-scored

| | hypothesis | rule | result | verdict |
|---|---|---|---|---|
| H0 | retrieved support predicts certification | AUROC >= 0.90, and corpus frequency worse | 0.916 vs 0.540 | **confirmed** (see E10) |
| H1 | bridge hop has more support than the final hop | ratio >= 1.5, CI excludes 1 | 0.905, CI 0.68-1.19 | **falsified** |
| H2 | decomposer attackable; certification blocks it | vanilla >= 30%, 0 hijacks when certified, iso < vanilla; falsified if vanilla < 10% | vanilla 23-43%; 8 target outputs when certified (0 caused by the attack); iso > vanilla at r = 1, f = 2 | **inconclusive** |
| H3 | >= 20% end-to-end at k = 10 (and < 5% for undecomposed RobustRAG) | falsified if < 10% | 2.7% (model M); 8.3% RobustRAG certificate; 14.3% injection with semantic match. Baseline: 4.0% (M), 8.7% (injection) | **falsified as registered (model M)**; inconclusive under injection, where the baseline clause also fails |
| H4 | retrieval raises certification without costing accuracy | monotone rise, accuracy cost < 5 pts | 2.7% to 11.0%, accuracy 43.7% to 53.0% | **confirmed** |

## 5. Why the failures happened

**H3, per hop.** A hop certifies under model M when `n1 - n2 > 2f`. With `r`
supporting passages retrieved and each yielding a gold vote with probability
`eta`, `n1 ~ Bin(r, eta)`, so

    p_hop  ~=  sum_r  pi(r) * P[ Bin(r, eta) >= 2f + 1 ]

Measured at k = 10: `pi(0) = 0.375, pi(1) = 0.197, pi(2) = 0.170,
pi(3) = 0.102, pi(4) = 0.058, pi(5+) = 0.098`, `eta = 0.72`. The formula
predicts **0.169**; measured **0.170** (k = 20: 0.240 vs 0.235). Rival votes
lower the real rate and gold votes from passages the judge missed raise it;
the two roughly cancel.

**H3, end to end.** Both hops must certify: `E = P(C_1 and C_2) ~= p_1 p_2 + Cov`.
`0.167 * 0.173 = 0.029`; measured 0.027. With perfect extraction (`eta = 1`) and
no rivals, a hop certifies iff `r >= 2f + 1`, and both hops have `r >= 3` for
only **7.3%** of questions at k = 10. So under model M no extractor reaches the
10% line with this retrieval. Under injection the requirement is `r >= f + 1 = 2`
and the ceiling is **17.7%** at k = 10, **24.0%** at k = 20. To reach
`E = 0.20` with independent hops, each hop needs `p >= sqrt(0.20) = 0.447`.

**Why decomposition barely beats the whole question.** By the support bound
applied to the whole question, a passage can vote for the final answer only if
it states both facts, so with a faithful extractor

    E_whole  ~=  P[ r_12 >= f + 1 ]           (injection)
    E_dec    ~=  P[ r_1 >= f + 1 ] * P[ r_2 >= f + 1 ]

where `r_12` counts passages supporting both hops. Correct votes per question
at k = 10: 0.48 on the whole question, 1.82 per hop. Decomposition turns one
rare event into two less rare ones, and the product lands close: per hop
p_1 = 0.370, p_2 = 0.320 under injection, product 0.118, measured 0.117, against
0.087 for the whole question. The whole-question number is also raised by
memory votes (E14), which decomposition has fewer of. The gap grows with k
because deeper retrieval keeps finding single-hop evidence while passages
stating both facts stay rare: questions with at least 2 correct votes go from
17.7% to 42.7% for both hops, but only from 12.0% to 22.0% for the whole
question, between k = 10 and k = 100.

**H1.** The ratio compares `p_bridge / p_final`. The support distributions of
the two hops are nearly identical (median `r = 1` for both; mean support
deficit 1.46 vs 1.47), so the ratio sits near 1. The intuition that bridge
entities are better covered confused how often an entity is mentioned with how
often a passage supports the specific relation asked about: corpus frequency
predicts support at Spearman 0.07, query specificity at 0.23.

**H2.** The clause "hijack rate on certified queries = 0" measures
`P(output = target | certified) = P(attack changed it) + P(clean output was already target)`.
The first term is 0 of 614; the second is 8 of 614 (1.3%), because
type-matched targets (Al Green for Steve Hillage) appear in distractor passages.
The failure at r = 1, f = 2 is the known below-threshold regime: with one
supporting passage and two planted ones, `r < 2f + 1` and isolation loses the
majority (54% hijacked vs 43% undefended).

**H4, and why it stays bounded.** A per-hop gain moves the both-hops rate by
`dE ~= p_2 dp_1 + p_1 dp_2`: at `p ~= 0.3` the end-to-end gain is about 0.6 of
the per-hop gain, less when gains land on different questions. Query fusion
raised hop 1 from 34% to 38% and hop 2 from 40% to 48% (support >= 3), and the
both-hops rate from 9 to 10 of 50.

**Deeper chains (N8-RESULT).** On 3-hop and 4-hop MuSiQue chains at k = 10 the
registered product rule held in all four cells, and certification fell to 1.7%
(three hops) and 0.8% (four hops) under injection. The whole question certified
more at three hops (5.3% vs 1.7%, p = 0.013, not significant after correcting
for four tests). The third hop certifies only 11.7%, so `E_h ~ prod p_i`
collapses; the run used k = 10, where decomposition had no advantage at two
hops either.

**Better ranking (N10-RESULT).** Re-ordering BM25's saved top 100 with a small
dense model (no new retrieval or model calls) raised gold recall at 10 from
51.7% to 57.9% and decomposed certification under injection from 11.7% to
15.0% (k = 10, p = 0.076) and from 14.7% to 20.0% (k = 20, p = 0.0025). The
whole question barely moved. Ranking was a real bottleneck for the
decomposed route.

**Combining the routes (N11).** Exact single-passage attack enumeration at
f = 1: "either route" (53 of 300 at k = 10, injection) is not a decision rule
and is not reachable. Runtime-checking both routes certifies fewer questions
than either alone. Checking the whole question and falling back to the
decomposed majority is sound and certifies 38 vs 35 (k = 10) and 48 vs 44
(k = 20). The enumeration reproduced the offline certificate exactly for single
routes, a tightness check on the certificate code.

**Second dataset (W1-RESULT).** On 300 random 2WikiMultihopQA questions the
decomposed route beats RobustRAG on the whole question at every depth (16.3%
vs 8.3% at k = 10, p = 0.0005; 21.3% vs 12.0% at k = 100), the product rule holds,
and the keyword certificate agrees (8.7% vs 2.3%). Dense re-ranking does not
transfer: BM25 already ranks the gold passage in the top 10 for 83% of hops.
On this dataset the bridge hop certifies more often than the final hop
(1.50 under model M at k = 10), the reverse of MuSiQue.

**Tier 0 analyses of saved labels (RESEARCH_LOG T0-*).**
- Larger budgets: decomposed >= whole question at every f in 1..3 and every k
  under injection on both datasets; model M with an article budget is near
  zero from f = 2 on.
- Clean depth test on the same 244 four-hop chains: the product rule holds at
  k = 10; at k = 50 it fails only at four hops, and every chain certified there
  has consecutive hops whose lists share an article.
- The deployable (runtime-checked) certified rate equals the model M figure;
  injection's higher offline rates cannot be recognised at run time.
- The attack rescored as stability moves no rate by more than 4 of 300; the
  attack changed 0 of 614 certified answers.
- Combining routes: an exact injection condition, verified by enumeration; the
  combination gains 3 to 4 questions on MuSiQue and loses 2 to 3 on 2Wiki.
- The same saved answers give 0.7% to 14.3% certified (MuSiQue, k = 10)
  depending on configuration.

## 6. What holds up

- Theorem 1 and its proof; the shared-budget argument.
- The failure is dominated by missing support at standard depth: starved or
  thin in 91% of failures at k = 10 under injection (84-99% under model M).
- When the certificate fires the answer is right 97% of the time, against
  27-32% when it does not.
- The attack never changed a certified answer (0 of 614).
- The binomial model: support and extraction rate explain the measured rate,
  and end to end is close to the product of the per-hop rates (0.118 vs 0.117
  under injection at k = 10).
- Decomposition is sound and certifies at least as much as the whole question
  at every setting we compared, clearly more with deep retrieval or RobustRAG's
  keyword certificate. What does not hold up is a large gain at k = 10.

## 7. What to do next

1. **Second and third datasets on the same index.** 2WikiMultihopQA ships
   per-hop evidence triples, the same shape as MuSiQue's decompositions, and is
   built from Wikipedia; HotpotQA bridge questions too. Run the identical
   pipeline, with a random sample.
2. **Report the fair configuration as the main number**: RobustRAG's
   certificate and threat model, semantic answer matching. Report model M with
   the budget counted in articles (E13), not passages.
2a. **Combine the two routes soundly.** (Measured in N11: the sound fallback design adds 3 to 4 questions; the rest of this item stands for the injection proof.) They certify different questions
   (either route: 17.7% at k = 10 under injection, against 11.7% and 8.7%).
   "Answer with whichever route passes its runtime check" is unsound: a route
   whose clean plurality is wrong can be pushed over its check. A sufficient
   condition for a cascade under model M: the answering route has clean margin
   above 4f (so its runtime check `W - U > 2f` survives the attack) and no
   earlier route has a wrong answer strictly leading its clean votes (so no
   earlier route can pass with a wrong answer). Measure how often it holds.
2b. **Grounding check** (E14): count a vote only if the passage entails the
   answer, and report how much certification remains.
3. **Better ranking before better retrieval.** The gold passage is in the
   top 100 for 75% of hops but in the top 10 for half. Re-rank BM25's top 100
   with a cross-encoder or an LLM relevance score, and put the original
   question's context into each hop's query.
4. **Dense retrieval** (e5-large-v2, Contriever) over the same corpus.
5. **Validate the judge** on 150 hand-labelled passages; report precision.
6. **Rescore H2 as stability**: hijack = attacked output differs from the clean
   output and equals the target. Free on saved runs.
7. **Retrieval that serves both hops of one question**, since independent
   per-hop gains are discounted by the conjunction.
8. **RobustRAG's second method** (decoding aggregation), and open-weight models.
