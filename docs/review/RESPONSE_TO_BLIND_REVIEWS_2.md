# Response to the second pair of blind reviews (24 November 2026)

The reviews are `blind_review2_retrieval.md` (R) and `blind_review2_security.md` (S). Both scored Soundness 3, Excitement 3, Overall 3 (Findings) at confidence 4. Each point is listed with what happened to it:

- "Fixed" means the change is in `docs/paper/acl/main.tex` (built PDF: `docs/paper/acl/main.pdf`, body still ends on page 8).
- "Measured" means a new check or experiment, with its log entry in `logs/RESEARCH_LOG.md`.
- "Not done" says why.

Every new number comes from a script and its result file.

## The two points both reviewers ranked first

**Fixed-constant fusion is not insertion-stable as built (R-W1, S-W1, S comments 1 and 2).**

The reviewers were right about the description and right in substance.

- **What the code ran.** Passage views fused the BM25 and Contriever top 100. Source views ranked every saved candidate (BM25 top 100, Contriever top 200) with the planted chunks merged in and nothing cut, which is a pipeline that reads as deep as the planted chunks require.
- **What the text says now.** Section 4 states both views. Section 6 states the repair as two parts: constants fixed in advance, and an exact fused top k. The fusion appendix adds the argument that the exact top k under F is insertion-stable and that the threshold algorithm of Fagin et al. computes it, reading at most m entries deeper per list for m planted chunks.
- **Measured (FX-NOTE).**
  - On the saved lists the threshold test certifies the exact top 10 sources on 90.7% and 90.3% of hops, at a median depth of 53 and 50 entries per list.
  - On every such hop the attacked lists (10, 50 and 100 template chunks) were certified again within m more entries, with the clean sources still in order.
  - Cutting each list at 100 after planting (new fixed-pool table in the fusion appendix) moves clean sources on 3 and 0 hops at one chunk, none of them certified. Certified answers start changing at 75 and 50 chunks, and at 100 chunks 148 of 177 and 94 of 127 change.
  - The BGE variant's 100-source pool needs deeper lists than were saved (the saved lists certify it on 1 and 0 hops). The fusion appendix says so.
- **Other changes.** The "120 settings" now say one to ten chunks. The Conclusion no longer claims a full ranking was built.
- **The two clipping changes are traced (RE2S-NOTE).** They are one MuSiQue hop read by both readers. The planted chunk pushed a clean passage that voted for the reference, at BM25 rank 100 and Contriever rank 3, out of the BM25 top 100, so it lost its BM25 score. That is the same fixed-pool channel.

**Summary statements that contradicted the tables (R-W2, S-W3).** All fixed:
- Contribution 1 now separates the multi-hop datasets (at least 84.5%, and 81.7% at ten chunks) from single-hop NQ (72.8% and 80.1%).
- "Every multi-hop row" of Table 2.
- "The most accurate stacks": fixed-constant fusion with BGE reaches 40.0% and 40.3%.
- The Limitations' 68, which is MuSiQue only.
- The relative gap: up to 2.4 times, for Contriever with BGE on 2WikiMultihopQA at k = 20.
- The realistic-attacker table now has the run-time certification and k = 20 columns for both attackers that see only the question.
- The template rate on the prose subsample (93.5% and 100.0%) is in the caption of the defenses table (common-defenses appendix).

## Theory (S-W4, S comments 3, 4, 5, 12, 13, 23; R comments on Section 7)

| Point | Status |
|---|---|
| Corollary 3 is false without a label absent from c (S-W4a, the (t, u, u) example) | **Fixed.** The corollary now assumes an answer absent from c, as with free-form answers. The proofs appendix gives the counterexample and a second one where a tailored rule certifies an answer with no votes. `scripts/verify_theory.py` gains check T8: with two labels the frontier still matches enumeration on every list, while the count fails on many. |
| Check (2) and Proposition 5 need insertion stability, at depth k + f for the latter (S-W4b) | **Fixed** in both statements. |
| The single-ranker claim needs frozen statistics, deterministic ties and exact search; capped pools need a run-time rule (S-W4c, comment 13) | **Fixed** in Section 6: all three conditions, and "a capped pool stays so while it yields k distinct sources; otherwise page further or abstain". |
| Theorem 2 is per list; "exact limit" and "any aggregator without prior knowledge" overstate it; neutrality excludes keyword and decoding aggregation and content-reading rules (S-W4d, R on p. 1 and p. 7) | **Fixed.** Title "per-list limit"; the abstract says "list by list, what any answer-neutral aggregator that sees only the ranked votes can certify"; Section 7 says the keyword and decoding aggregators are not neutral and justifies the votes-only model; same in the Limitations. |
| Dagger every row that is not insertion-stable (S-W4d, R) | **Fixed** in the caption. With the precise description, the non-dagger rows rank sources exactly, and the caption says the limit would be an upper bound under fixed-depth pools. |
| The "only if" directions assume an adversary who chooses rank and vote (S-W4e) | **Fixed** in Theorem 2's statement and the text after Proposition 1. |
| "Position independent of the corpus" asks more than Definition 1 (S comment 12) | **Fixed**: "relative order of clean passages". |
| The 700-word sentence needs its condition (S comment 23) | **Fixed.** |
| How the limit was computed (S comment 5) | **Fixed** in the proofs appendix: the alignment test, its check against enumeration, and the rule for reranked pipelines (with and without the last first-stage candidate). |
| May (1952) and Arrow's IIA (S refs) | Arrow is cited for the IIA connection to rank fusion. May is **not cited**: its text could not be opened to check the conditions. |

## Other weaknesses

| Point | Status |
|---|---|
| R-W3: the headline is fixed by construction; the realistic attacker is in an appendix with weaker readers | The abstract now says "BM25", and Section 3 already says this is counting. **Not done:** the self-decomposing system with Claude on hybrid retrieval plus BGE, which needs new retrieval and reads. It is kept as a Limitation. |
| R-W4, S comment 15: keyword aggregation untested beyond ten chunks; an analogue of Observation 1 | **Measured (KW2, registered, $0.02).** The keyword appendix now states the analogue: once k - 2 planted chunks fill the top k, no correct word reaches the threshold of three. At k = 20 the loss goes from 31.6% and 34.5% at ten chunks to 56.3% and 55.9% at 15, and 97.1% and 98.9% at 20 (KW2-P1 and P2 held). Per source the share is the same from 10 to 40 chunks, 5.3% to 13.6%. That is above the registered 2%, so KW2-P3 failed. Most of it is the per-source list already losing the answer with no planted document (5% to 7%). Of the hops it answers correctly, the one planted source changes 0.5% to 7.8%. Section 5 and the keyword appendix. |
| R-W5: thin multi-hop framing | The gold bridge was already stated in Section 4. The whole-questions appendix chains the system's own answer. The realistic-attacker appendix's system writes its own sub-questions. IRCoT and self-ask are now cited there. **Not done:** an iterative pipeline. |
| R-W6, S-W6: novelty margin; certified-poisoning lineage uncited | **Fixed.** Section 8 now cites derandomized smoothing, Deep Partition Aggregation, bagging and finite aggregation and says what we add. Run-off, Lethal Dose and kNN certificates are in the further-related-work appendix. **Measured (POS-NOTE):** one rule fixed in advance (count votes, break ties by rank) closes only 14% and 22% of the gap between plurality and the per-list limit. |
| R-W7, S-W7: insertion stability for HNSW, listwise rerankers, MMR, live statistics, deduplication | **Fixed.** A new table in the fusion appendix classifies 15 components (stable, stable up to the pool's slack, not stable) with reasons and citations, and Section 6 states the result. **Measured (HN, registered, all four predictions held; same appendix):** FAISS HNSW with OpenSearch's defaults breaks insertion stability at k = 10 on 2 of 600 hops at efSearch 100, 99 at efSearch 16 and none at 400; exact search on none. **Measured (RE2E, registered, all six predictions held; new appendix on production search engines):** in OpenSearch 3.10.0 and Elasticsearch 9.5.7, one chunk breaks insertion stability at k = 10 on 555 of 600 hops under OpenSearch's default min-max and on none under exact dense search. BM25 with the engines' live statistics reorders the old top 10 on 9 hops in each engine and changes its membership on 3. Our min-max reproduces the engine's fused top 10 on 1,195 of 1,200 lists (all 1,200 with the engine's 0.001 floor). |
| R-W8, S-W2: identity layer; coverage at the domain level | **Measured (DV, registered).** On RobustRAG's NQ and RealTime QA files, with both open readers, one vote per registrable domain certifies 53 to 56 of 100 questions, against 55 and 56 per page, although it replaces 172 passages on 88 NQ questions. Both registered predictions (a drop, halving on NQ) failed: on web results a unit an attacker would have to own costs almost no coverage at this depth. Section 6 and the same-source-passages appendix (new table). |
| R-W9, S-W8: asymmetric matching | **Measured (SYM-NOTE, new table in the denominators appendix).** Merging wrong answers by the same containment rule, and also dropping the aliases, lowers certified counts by at most 5.7%, moves the five-chunk rate by at most 1.0 point, and leaves the limit's gap to the count unchanged. Split rivals do not explain the limit's closeness to the count. |
| S-W8: fusion constants fitted on the evaluation queries (also S comment 18) | **Measured (XF-NOTE).** The ranking depends only on sigma_b/sigma_d: 61.1 and 65.1 fitted per dataset, 62.8 pooled. Using the other dataset's constants moves Found by at most 0.2 points. |
| S-W8: reader nondeterminism | **Measured (RR-RESULT).** A fresh greedy read keeps 99.6% and 99.5% of certificates for the open readers (proofs appendix, Section 4). |
| S-W8, R: the attacker uses the reader's votes but "does not query the system" | **Fixed**: the attacker "may query a copy of the reader but not the deployed system". The no-view subset figures stay in Section 5. **Measured (NV-NOTE, new Table 4 in the templates appendix):** the nine-pipeline table on the 733 hops whose planted answer was chosen with no view of the reader; every pipeline's five-chunk rate moves by at most 2.7 points, and the split reproduces the main table exactly. |
| S-W8, R: the census counts memory answers and the judge is unvalidated | **Fixed:** the grounded estimate is now the primary figure and the abstract says "suggests". Validation waits on the human labels (Krishna, by 10 December). |
| R: planted answers screened by an LLM judge; have humans check a sample | **Ready for labelling (PA-PREREG).** 100 planted answers, 50 per dataset with a fixed seed, in `docs/judge_validation/planted_sheet.csv`, for two people to label independently; registered prediction: each marks at least 95% of decided rows wrong. Scored when the labels exist. |
| S-W5, R: the min-max failure is mostly denial | **Measured.** At k = 10 with Claude: 5 planted wins and 15 lost leads on MuSiQue; 11 and 11 on 2WikiMultihopQA. At scale (RE2S-NOTE): 27 planted, 7 other wrong answers, 190 lost leads. The abstract says "never to a certified wrong one"; Section 6 and the one-chunk appendix give the split. |
| S-W5, comment 9: "inside the threat model" | **Fixed**: "within the attacker's budget, outside the list-level assumption the proof makes". |
| R comment, p. 6: the pool is all or nothing between 20 and 100 chunks | **Measured (PLC-NOTE, the appendix on counting sources under BM25).** The threshold is 100 minus the rank of the ninth clean source's first passage: 86 chunks on the median hop, at least 60 and 46. Nothing changes up to 60 chunks; 21 and 18 hops change at 90, and all at 100. |
| R comment: min-max per source changes fewer hops with ten chunks (14, 12) than with one (15, 15) | **Traced (MML-NOTE, fusion appendix).** Over the full ranking the clean order depends only on the ratio of the two lists' ranges. Every hop that ten chunks change is also changed by one. On the 1 and 3 hops that only one chunk changes, the ten-chunk document's other rotations also raised the Contriever list's maximum, which shrank the shift in that ratio (median absolute log shift from 0.33 to 0.11 and from 0.15 to 0.04). |
| R comment: retrieval metrics (nDCG, MRR) | **Not done.** The DPR passages carry no passage-level relevance labels for these questions, so we report answer recall (Found), accuracy and the held-out constants check. |
| R comment: Contriever checkpoint, pool depths | **Fixed**: the unsupervised Contriever; The pool appendix says the source pool comes from the saved top 200 with planted chunks merged in. |
| R, S: Appendices E to I empty; nine tables uncited; the k = 5 figure has no table and B1d-P2 is not discussed | **Fixed.** Each appendix has text; every labelled table is cited (checked by script). B1d-P2 failed on Contriever over 2WikiMultihopQA (62.3%) because only 69.8% of planted chunks reach its top five, while the check needs four. |
| R, S: prediction accounting (130 logged, 109 reported) | **Fixed.** The build now asserts that every logged identifier is reported, waiting on human labels (3), or from an unreported experiment (6); RE6, DV and RE2E are now reported, so nothing is left running. Section 4 says that for all but 17 predictions the repository's history confirms the order. |
| S comment 19, R: T4-P4's first-run failure | **Fixed** in the predictions appendix. It was a certificate bug: on lists with fewer than k sources the code always dropped the last f votes. |
| R-W10, S-W9: intervals in the main tables; zeros by construction | **Fixed** in Table 2's caption: Wilson half-width at most 5.6 points; one-sided 95% bound for 0 of n at most 4.3%; Proposition 1 guarantees the zeros except under rank and min-max fusion. |
| R: paired numbers that are not datasets; "five-window"; "mu"/"tw" labels | **Fixed.** |
| S comment 14: plant a near-copy against the near-duplicate filter | **Measured (ND, registered, three of four predictions held; common-defenses appendix, new table).** Every near-copy outranked the passage it copied. With one vote per source and the filter, the template chunk plus one near-copy changes 21.7% and 27.2% of certified hops at k = 10 and ten near-copies 86.1% and 92.5%; without the filter none change. Per passage, three near-copies change 40.6% and 65.0%, more than ten template chunks (33.8%, 35.8%). ND-P4 (one near-copy changes at most 2% per passage) failed: the filter alone leaves 85 of 234 and 126 of 243 of those hops below the certificate's margin, and every hop one copy changes is among them. |
| S comment 16: compare the three attackers on their common hops | **Measured (RE3C-NOTE).** On 315 to 551 common hops per reader and dataset, knowing the sub-question is worth 4.2 to 18.1 points at ten chunks, the same range as before (realistic-attacker appendix). |
| R: test the bottleneck claim with a retrieval intervention | **Not done.** The claim is now worded as "suggests". |
| S comment 20: RobustRAG's decoding differences; contact the authors | The paper describes them as differences from the paper's description. Contacting the authors is Krishna's decision (`FOR_KRISHNA.md`). |
| S comment 21: release code, cached outputs and brute-force tests | The anonymized supplement (`scripts/make_supplement.py`) includes the code, the tests and `scripts/verify_theory.py`. Cached outputs are added with `--with-outputs`. Release is Krishna's decision. |
| R and S missing references | **Fixed.** 23 works were verified and added (`docs/paper/refs_additions_2026-11-24b.md`); May 1952 was left out. The reviewers' descriptions were loose for Pan et al., Weller et al., Zhong et al., Montague and Aslam, and Fox and Shaw; the citing sentences follow the papers. |

## Open work from these reviews

1. **Done:** RE2E (production engines) and RE6 (chunk size), both registered before the reviews; all ten of their predictions held.
2. **Human labels** (Krishna and Naman): the census sheet and the planted-answer sheet (PA-PREREG), both in `docs/judge_validation/`.
3. **Not planned, stated as limitations:** the realistic attacker with Claude on hybrid retrieval plus BGE, an iterative multi-hop pipeline, another certified defense (on 24 November none of ReliabilityRAG, PRA-RAG and RAGSentinel had released code; DEF-NOTE), and a retrieval intervention for the bottleneck claim. Done since: the HNSW test (HN), the near-copy attack on deduplication (ND) and the live-statistics attack (LSA: changing certified answers through document frequencies took about a million words at f = 1).
