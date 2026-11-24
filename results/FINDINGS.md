> **STALE ABOVE THE S13 SECTION. DO NOT CITE FROM THIS FILE.**
>
> Everything in this file predating the S13 entry was written before the
> retraction pass and contains claims that were later withdrawn: the "redundancy
> bound is new", the "15/15 validation" (circular), "k is not a lever" (wrong
> corpus and depth), "benchmarks cannot support certification evaluation" (aimed
> at a setting Stealth Lens did not use), and the 20-25% certified-wrong figure
> (a scoring artifact; alias-aware P(gold | certified) = 1.00 at r>=3, f>=1).
>
> **The authoritative record is `logs/RESEARCH_LOG.md`**, with retractions
> catalogued in `docs/NOVELTY_LEDGER.md` section 3 and frozen thresholds in
> `logs/PREREGISTRATION.md`.

# FINDINGS

## Added 2026-11-24, late night: two attacks on the repair's conditions, and the last human check (RESEARCH_LOG LSA-RESULT, ND-RESULT, ND-NOTE, PA-PREREG)

- **Live statistics as an attack (LSA, all four predictions held, CPU and $0.03).** One document whose chunks all carry a query term the attacker picks raises that term's document frequency by the number of chunks while counting as one source. Exact rescoring of the clean BM25 top 1,000 for every choice of terms, on the 180 and 147 hops certified per source at k = 10: 10 chunks change no certified answer; 100 chunks (about 10,000 words) change 0 and 1; 1,000 chunks change 5 and 5 but reorder the clean sources on 92 (51.1%) and 86 (58.5%) hops; 10,000 chunks (about a million words) change 14 (7.8%) and 11 (7.5%). The run-time check never certified the attacker's answer. Every change came from inflating one rare query term (median document frequency 755 and 2,297), with the attacker's own source in the top 10. So frozen statistics are a real condition of the guarantee, but at f = 1 a live index is attackable only at lengths an ingestion limit would refuse.
- **Near-copies turn the near-duplicate filter into a deletion tool (ND, three of four predictions held, $1.14).** A near-copy of a clean passage (its text with the answer swapped, prefixed and titled with the sub-question) always outranks the original, and the filter then drops the original. One vote per source with the filter: the template chunk plus one near-copy changes 21.7% and 27.2% of certified hops at k = 10, ten near-copies 86.1% and 92.5%; the same documents without the filter change none, as Proposition 1 requires. Per passage, three near-copies change 40.6% and 65.0% of certified hops, against 33.8% and 35.8% for ten template chunks under the same filter.
- **Why one near-copy already does so much (ND-P4 failed).** The filter alone, with no attacker, leaves 85 of 234 and 126 of 243 hops certified per passage below the certificate's margin, because it removes clean supporting passages that repeat each other's text. Every hop one near-copy changes is among them. So part of a per-passage certificate's margin is duplicated text.
- **Planted answers, human check ready (PA-PREREG).** `docs/judge_validation/planted_sheet.csv`, 100 planted answers (50 per dataset, seed 20261125), for Krishna and Naman to label as wrong, correct or unsure. Prediction: each labeller marks at least 95% of decided rows wrong.
- **Paper.** Appendix Q gains the live-statistics attack (Table 29), the common-defenses appendix gains near-copies (Table 34), Section 6 gains a clause for each, and the component table rows for live BM25 and near-duplicate filtering point to the measurements. 138 predictions in the paper (114 held, 24 failed); 4 wait on human labels. The body still ends on page 8.
- **The attack does not need the reader (NV-NOTE, no model calls).** Splitting the nine-pipeline table by how the planted answer was chosen (another hop's correct answer, with no view of the reader, on 733 of the 1,200 hops; the reader's own wrong answer on 467) moves every pipeline's five-chunk rate by at most 2.7 points. The split reproduces the main table exactly (Table 4).
- **Min-max with longer documents (MML-NOTE).** Every hop that ten chunks change under min-max per source is also changed by one; on the 1 and 3 hops only one chunk changes, the other nine chunks also raised the Contriever list's maximum, shrinking the shift in the two lists' range ratio.
- **Submission rules (checked 24 November).** ARR now requires a qualified service contributor per submission (at least 2 papers at major CL venues; register within 48 hours of the deadline), separate Responsible NLP checklist within 48 hours, OpenReview profiles with ORCID. Limitations must not add new results (ours only repeats appendix numbers). Licences for every dataset and model were read from their official pages; see `docs/review/SUBMISSION_PACKAGE.md`.

## Added 2026-11-24, night: the engines themselves (RESEARCH_LOG RE2E-RESULT)

- **OpenSearch and Elasticsearch fail the way our simulation said (RE2E, all six predictions held, 2.27 GPU-hours, no API spend).** 600 hops (200 per dataset) over an index of the 101,978 passages in their BM25 and Contriever top 100. One planted chunk breaks insertion stability at k = 10 on 555 hops under OpenSearch's default min-max, 527 with its lower bound, 492 with z-score, 107 with rank fusion, 86 with L2 and 37 with clipped fixed bounds. Exact dense search breaks it on none, in either engine.
- **Our code reproduces the engine.** Our min-max matches OpenSearch's fused top 10 on 1,195 of 1,200 lists, and on all 1,200 once a list's minimum scores 0.001 as in the engine. Lower bound and rank fusion: 1,200. OpenSearch's z-score is not the textbook one: it floors scores at or below the mean at 0.001 and divides by the sample deviation. With both, 1,200 of 1,200; the textbook version matches 455.
- **Live statistics move BM25.** Both engines update document frequencies and lengths, so one chunk changes every old score (median largest change 0.095%, at most 4.6%). It reorders the old top 10 on 9 hops in each engine and changes which old passages are in it on 3. Clipping's 37 unstable hops split into 19 from the fixed top-100 lists and 18 from the statistics. So a certificate over a live index needs frozen statistics.
- **HNSW is not insertion-stable either, but rarely at OpenSearch's default depth (HN, all four predictions held, CPU only).** FAISS HNSW over the same 101,978 vectors (M = 16, efConstruction = 100): one chunk changes which clean passages are in the top 10 on 2 of 600 hops at efSearch 100 (8 at k = 20), 99 at efSearch 16, none at 400; exact search none. Every break swaps a clean passage for another old one, and breaks cluster where the clean search had already missed part of the exact top 10 (1 of 43 against 1 of 557 at efSearch 100). Votes were not read, so these are broken rankings, not changed answers.
- **Paper.** New Appendix Q with Table 27, a clause in Section 6 for each finding, and the Limitations sentence. The prediction accounting no longer has a running group: 126 reported, 3 wait on human labels, 6 belong to unreported experiments. The appendix tables were piling up at the end of the PDF. Prediction Table 5 fills 55% of a page and may go only on a float page, which the appendix allowed only at 60% full, so it blocked every later table. The appendix float-page threshold is now 0.25: 33 pages instead of 37, and every table sits near its text.

## Added 2026-11-24, late: the second blind review and the checks in reply (RESEARCH_LOG RR-RESULT, FX, PLC, SYM, POS, XF, RE2S, DV, KW2, RE3C, R2-NOTE)

- **Fixed-constant fusion needs an exact top k (FX).** Fixed constants keep clean scores, but cutting each list at its top 100 lets a long document push clean candidates out. Certified answers start to change at 75 (MuSiQue) and 50 (2Wiki) chunks, and at 100 chunks 148 of 177 and 94 of 127 change. The exact fused top k (threshold algorithm) is insertion-stable. The saved lists certify it for the top 10 sources on 90.7% and 90.3% of hops, and attacked lists need at most m more entries per list. The paper now states the repair this way.
- **Why the top-100 BM25 pool is all or nothing (PLC).** A hop changes only once the document pushes its first nine clean sources out of the pool: 86 chunks on the median hop, at least 60 and 46. Nothing changes up to 60 chunks; all hops change at 100.
- **Matching, one fixed rule, held-out constants.**
  - SYM: grouping wrong answers like right ones, or dropping aliases, lowers certified counts by at most 5.7%. It moves the five-chunk rate by at most 1.0 point and leaves the limit-to-count gap unchanged.
  - POS: counting votes and breaking ties by rank closes only 14% and 22% of the gap between plurality and the per-list limit.
  - XF: constants fitted on the other dataset move Found by at most 0.2 points.
- **Min-max mostly costs the lead.** One chunk at k = 10 with Claude: 5 planted wins and 15 lost leads (MuSiQue), 11 and 11 (2Wiki). At scale: 27 planted, 7 other wrong answers, 190 lost leads, never certified. The two clipping changes are one hop where a passage at BM25 rank 100 was pushed out of the top-100 list.
- **Fresh reads (RR, both predictions held).** 99.6% and 99.5% of certificates survive a fresh greedy read. A reader given all ten passages is 6.8 to 12.5 points more accurate than isolate-then-vote. Among certified plurality winners, 10% to 15% are wrong.
- **One vote per web domain (DV, both predictions failed).** On RobustRAG's NQ and RealTime QA files, per-domain voting certifies 53 to 56 of 100 questions against 55 and 56 per page, although it replaces 172 passages on 88 NQ questions. A unit an attacker would have to own costs almost nothing on web results.
- **Keyword aggregation with long documents (KW2, two of three held).** At k = 20, 15 chunks cost the correct answer on 56.3% and 55.9% of certified hops, and 20 chunks on 97.1% and 98.9%, as the threshold of three responses implies once 18 chunks fill the top 20. Per source the rate does not change with length (5.3% to 13.6%), mostly because the per-source list already misses on 5% to 7% of these hops. KW2-P3 (at most 2%) failed.
- **RE3 on common hops (RE3C).** Knowing the sub-question is worth 4.2 to 18.1 points at ten chunks, as before.
- **Theory.** Corollary 3 needs an answer absent from the list; with two possible answers it fails, which `scripts/verify_theory.py` T8 confirms. Check (2) and Proposition 5 now state insertion stability. Theorem 2 is the per-list limit for answer-neutral rules that see only the votes.
- **Paper.** Revision R2 answers both reviews (`docs/review/RESPONSE_TO_BLIND_REVIEWS_2.md`) and adds 23 verified references. The body still ends on page 8. API spend today since B1f is about $0.05.

## Added 2026-11-24, evening: closed pools, and two reviewer counts (RESEARCH_LOG B1f-RESULT, B1f-NOTE, B6-NOTE, WC-NOTE)

- **The benchmarks' own paragraph pools (B1f, all three predictions held, $10.90).** Retrieval is easier on the pools MuSiQue and 2WikiMultihopQA ship (an answer-bearing paragraph in the BM25 top 10 on 81.3% and 82.0% of hops) but fewer hops are certified (BM25 100 and 158; Contriever 89 and 151, against 234, 243, 178 and 158 on Wikipedia). Five template chunks change 93.3% to 100.0% of certified hops at k = 10, ten chunks 98.9% to 100.0%, and one vote per source changed none in any of 80 cells. So the main result does not depend on the open-corpus setting.
- **The near-duplicate filter keeps a quarter of the template attack and all of the prose attack.** It keeps 359 of 1,170 (MuSiQue) and 321 of 1,215 (2Wiki) five-chunk template chunks that reach the top 10, at least one on every certified hop, and every prose window.
- **Wrong answers that hold the certificate.** At k = 10 under BM25 a wrong answer (one that matches neither the reference nor its aliases) is certified on 23 MuSiQue and 28 2Wiki hops of 600, beside 234 and 243 certified for the reference; 52 and 33 at k = 50.
- **Paper.** New appendices for the closed pools and an overview figure of a real hop; Section 3 now gives votes per document for chunks with overlap, (w - o)/(c - o); the writing kit, submission package and ERRATA are updated. API spend about $451.56 by the log ($448.02 by the ledgers).

## Added 2026-11-24, afternoon: a system that writes its own sub-questions (RESEARCH_LOG RE3-PREREG, RE3-AMEND-1, RE3-RESULT)

- **The attack does not need the sub-question (RE3, all five predictions held).** Ministral 3 8B and Qwen3 8B decomposed 95.6% to 98.7% of 2,736 questions themselves and retrieved with BM25 for their own sub-questions. Against an attacker who sees only the original question, ten chunks still change 92.7% to 95.7% of certified hops at k = 10 with templates built from the attacker's own decomposition, and 81.9% to 95.4% with sentences in the attacker's own words. The run-time check certifies the planted answer on 84.2% to 93.0% and 66.0% to 91.6%.
- **What knowing the sub-question is worth.** 4.1 to 7.3 points at ten chunks for the own-template attacker and 4.4 to 18.1 for own words (5.0 to 23.7 at five chunks). The cost sits on the second hop (own, ten chunks: first hops 95.8% to 99.2%, second hops 82.3% to 92.7%), where the system's sub-question carries its own first answer and wording.
- **One chunk changed nothing** in any RE3 cell, at k = 10 or 20.
- **Instrument fix.** The first analysis merged planted chunks by re-sorting the list, which reorders clean passages tied on BM25 score; RE3-AMEND-1 inserts them into the certified order. No registered outcome and no k = 10 share changed; k = 20 cells moved by at most 0.72 points. Both analyses are kept (`results/h2/re3_realistic_attacker_v1.json`).
- **Paper and deck.** The threat model now states this cost instead of assuming the sub-question is known (new appendix "A realistic attacker"). The deck is now a 30-minute talk of 23 slides (`slides/btp_endterm_talk.pptx`), with the rest as backup.
- 3.95 GPU-hours over 35 jobs on `vizanalytics.spons`. No API spend.

## Added 2026-11-24, night: rerankers over a pool of sources, and RobustRAG's keyword threshold (RESEARCH_LOG RE4-RESULT, RE1-AMEND-3, RE1-A02-RESULT)

- **Rerankers can carry the guarantee (RE4, both predictions held).** Contriever with BGE, where the first stage returns the first 100 distinct sources: no hop certified per source changed for planted documents of 1 to 150 chunks, at k = 10 or 20, with either open reader, on MuSiQue, 2Wiki or NQ (2,213 certified hops at k = 10). The planted source reached the top ten on 99.6% of them. Over a pool of passages the same reranker loses 88.9% to 99.3% of hops certified per passage to ten chunks. The paper's passage-pool rows keep the word observation.
- **RobustRAG's keyword threshold.** Our first keyword run used alpha 0.3, the release's and the 2024 paper's setting, but the paper compared it with the 2026 paper's table, which uses alpha 0.2 (found by the reference audit, confirmed on arXiv). At alpha 0.2 keyword aggregation certifies 15.0% to 34.0% of RobustRAG's data (published at that setting: 26.0% to 38.0%) and 3.4% and 3.9% of NQ over our index. One chunk and one vote per source change nothing, five chunks change 0.0% and 20.5%, and ten chunks change 79.4% and 100.0% (RE1-P14 failed on the five-chunk and Ministral ten-chunk thresholds). The paper and deck now report both thresholds.
- **Reference audit.** All 41 cited references checked against their sources; the six problems found are fixed and the audit has no open rows.

## Added 2026-11-24, evening: the larger sample, and the exact limit for the fusion pipelines (RESEARCH_LOG RE5-RESULT, N1F-EXT-RESULT)

- **The attack on the larger sample (RE5, registered, all five predictions held).** With Ministral 3 8B and Qwen3 8B under BM25 on all 1,236 eligible MuSiQue questions, 1,500 2Wiki questions and all 3,610 NQ questions, at k = 10 five chunks change 92.5% and 96.3% of certified MuSiQue hops, 100.0% of 2Wiki hops and 84.2% and 83.4% of NQ hops; ten chunks change at least 99.8% everywhere, and the run-time check certifies the planted answer on 83.7% to 100.0%. With one vote per source nothing changed. 1.7 GPU-hours.
- **The file-order sample does not matter.** On MuSiQue the five-chunk share over all 1,236 questions is within 0.7 points of the share over the original 300, for both readers.
- **Question-level intervals.** Resampling whole questions widens hop-level 95% intervals by at most 0.47 points over Wilson's (40 cells).
- **Thin certificates.** At k = 10, 41.6% to 69.9% of certificates per passage rest on the smallest margin a certificate at f = 1 allows (2), so one more rival vote removes them.
- **Few certified questions.** Even all eligible MuSiQue questions give at most 68 with both hops certified at k = 10 for these readers (2Wiki at most 69 of 1,500), so the plan's B3 target of 150 per dataset cannot be met with them.
- **The recommended pipeline loses no certifiable coverage (N1F-EXT, both predictions held).** At k = 10 the exact limit under fixed constants + BGE is 21.0% and 11.7% of questions, against 21.7% and 11.0% for rank fusion + BGE; at k = 20 it is the highest of all nine pipelines. A rank-aware rule could add up to 6.7 points over plurality at k = 10.

## Added 2026-11-24, later: one planted chunk at scale, and RobustRAG's released aggregators (RESEARCH_LOG RE2-RESULT, RE1-RESULT)

Both registered in advance, both with two open readers (Ministral 3 8B and Qwen3 8B), no API spend.

- **One planted chunk at scale (RE2).** This is the registered test of the REVIEW-1 observation below, on 9,082 hops from MuSiQue, 2Wiki and NQ. Under per-query min-max at k = 10, one chunk changes 6.3% [5.6, 7.2] of hops certified per passage (224 of 3,534) and 9.0% [7.8, 10.3] of hops certified per source (181 of 2,013). Every reader and dataset is between 3.5% and 10.4%. Per-query z-score changes 2.5%, OpenSearch's documented lower bound in `apply` mode 2.2%, and rank fusion 2 of 3,497. Fixed constants change 0 of 17,470 certified hops across all 36 cells, and BM25 alone changes none. Fixed bounds in `clip` mode and a fixed pool reranked by BGE change none at k = 10 and k = 20, and 2 hops each at k = 5 (not traced). The planted answer won 27 of the 224 changed min-max hops and was never certified in any cell.
- **RE2 predictions.** 7 of 8 held. RE2-P1 failed on the interim sample and held on the full NQ set: Ministral on NQ is 3.5% [2.3, 5.1], so the hold rests on the point estimate. RE2-P4 failed: the `apply` lower bound changes 2.2% [1.8, 2.8], under the registered 3%. 17.4 GPU-hours.
- **RobustRAG's released keyword aggregation (RE1).** On RobustRAG's own web-search files it certifies 34.0% to 44.0% of questions, against a published 26.0% to 38.0%. On NQ over the DPR index, pooled over the two readers, five chunks overturn 36.8% of its certified answers (70 of 190) and ten overturn 90.5% (172 of 190). One chunk changes none, and one passage per source changes none at any length.
- **RobustRAG's decoding aggregation as its paper states it (RE1).** One chunk changed 0 of 429 certified answers, and per source nothing changed at any length. On NQ, five chunks overturn 80.2% (97 of 121) and ten overturn all 121.
- **The released decoding code differs from the paper in three ways** (RE1-AMEND-1 and RE1-AMEND-2): its filter, its certificate slice, and where it masks first tokens. With Qwen the released filter removes almost every passage, so it certifies 0.2% to 1.0% of questions. With Ministral one chunk overturned one released certificate (`nq3394`), traced to the masking. Do not call this a bug in the paper or deck until it has been re-checked, and RobustRAG's authors should hear about it before any public claim (Krishna's step).
- **RE1 predictions.** 6 of 11 held. RE1-P2, P3, P5 and P6 failed for the released decoding code. RE1-P4 failed on one number (Ministral at ten chunks, 82.2% against 85%). 18.5 GPU-hours.

## Added 2026-11-24: review pass (RESEARCH_LOG REVIEW-1). No new runs, re-read from saved results.

- **A single planted passage can change certified answers.** Under per-query min-max scaling of a hybrid ranking, one planted chunk changes 8.6% (MuSiQue) and 9.1% (2Wiki) of hops certified per passage at k = 10 (20 of 233 and 22 of 243), and 15 of 165 and 15 of 112 hops certified per source. This is inside the certificate's own budget of one passage. Fixed-constant fusion changes none.
- **The run-time check is ours.** RobustRAG certifies offline. Majority voting is its warm-up aggregator for multiple-choice questions, which we apply to short answers. Its keyword aggregation resists short documents better: 42.9% and 48.6% of its certified hops lose the correct answer at five chunks, 98.1% and 99.3% at ten (k = 10).
- **Three sources is the insertion threshold.** A run-time check no attacker can block needs 2f + 1 supporting sources under insertion and 4f + 1 under edits. Robust, attested and undeniable are not a ladder.
- **Reranked pipelines.** The per-source certificate covers a one-chunk document. Beyond that, "no certified hop changed" is an observation up to ten chunks.
- The paper is restructured around these points: `docs/paper/acl/main.pdf`. Review: `docs/review/REVIEW_2026-11-24.md`.

## Added 2026-11-22: the main result, after the code audit (RESEARCH_LOG AUDIT-1, T4-RERUN)

All at f = 1, with one document per attack. The paper is `docs/paper/paper.pdf`. An independent audit found bugs that changed earlier numbers, including everything below this block: see `docs/ERRATA.md`.

- **One planted document breaks the certificate.** At k = 10, a 5-chunk document changes the answer on 93.2% (MuSiQue) and 100.0% (2Wiki) of certified hops. A 10-chunk document makes the run-time check certify the attacker's answer on 97.0% (MuSiQue) and 100.0% (2Wiki). The median certified hop falls to 3 chunks on both datasets.
- **The whole question falls too.** One 2,000-word document holding chunks for both hops gets the attacker's final answer out of the pipeline on 97.6% (MuSiQue) and 89.1% (2Wiki) of questions certified at k = 10, and both hops' checks certify it on 95.2% (MuSiQue) and 89.1% (2Wiki).
- **RobustRAG's own keyword defense** loses the correct answer on 98.1% (MuSiQue) and 99.3% (2Wiki) of its certified hops at k = 10 with 10 chunks. It is harder to break at k = 20 (31.6% (MuSiQue) and 34.5% (2Wiki)).
- **Repetition is not needed.** Documents written as ordinary prose change 90.3% (MuSiQue) and 99.0% (2Wiki) of sampled hops at 5 chunks. The writer declined 11 of 200 requests; those are excluded and were not retried.
- **One vote per source holds.** With a source id assigned at ingestion, no certified hop or question changed under this attack. A forged title defeats one vote per title on 23.9% (MuSiQue) and 44.9% (2Wiki) of hops at k = 10.
- **The price.** Certified questions under injection at k = 10 fall from 14.0% to 9.7% (MuSiQue) and from 18.3% to 6.7% (2Wiki) once each article votes once.
- **The ceiling (an estimate).** Both hops have three independent articles giving the right answer on 39.3% (MuSiQue) and 26.3% (2Wiki) of questions, and three that state the fact on 25.3% (MuSiQue) and 12.0% (2Wiki). In the strict worst case for unread candidates the first figure is 54.7% and 32.3%.
- **Predictions.** Of 23 registered predictions, 5 failed as first run (T2-P1, T2-P3, T2-P4, T4-P4, T4-P8) and 3 fail after the corrections (T2-P1, T2-P4, T2-P5). The paper's Appendix B scores each one both ways.
- **Bugs found on the way.** The abstention check discarded every answer containing "na"; RobustRAG's keyword certificate was tested on the wrong word lists; some attacks planted the correct answer in another spelling; and the injection certificate mishandled lists shorter than k.

## Added 2026-10-25: what a deployment can verify, and one vote per article (RESEARCH_LOG T1-*)

Free analyses of saved labels, registered in advance; all four predictions hold.

- **Runtime verification.** Under injection, the coverage any sound runtime
  check can guarantee under attack is exactly the model M offline set (proved;
  checked in every cell). A check that also reads ranks k+1 to k+f attains it;
  the plain check W - U > 2f keeps less than half at k = 10 (3.0% of 7.0% on
  both datasets). On clean inputs the lookahead check certifies the full
  injection rate (MuSiQue 12.0% vs 11.7%, 2Wiki 17.3% vs 16.3%, k = 10). This
  corrects T0.4's "cannot tell at runtime which ones they are".
- **One vote per article.** Under an article-level edit budget, deduplicating
  each list by article certifies 4.7% vs 0.7% (MuSiQue, k = 10) and 11.7% vs
  2.7% at k = 50; 2Wiki 2.0% vs 0.3%. Under injection with a document budget it
  gives 9.3% (MuSiQue) and 5.7% (2Wiki) at k = 10, against the passage-budget
  headline 11.7% and 16.3%.
- **Independence of support.** At k = 100, 34.5% (MuSiQue) and 40.6% (2Wiki)
  of gold votes are extra passages of an article that already voted; the median
  hop's gold votes come from 2 articles (MuSiQue) and 1 (2Wiki).

## READ FIRST: neutral review, 2026-09-24

The 2.7% headline below is the MOST PESSIMISTIC configuration (strictest
attacker model M, stricter isolated prompt). A neutral review recomputed it
under fairer setups:

| configuration, f = 1 | k = 10 | k = 100 |
|---|---|---|
| our prompt, model M (headline below) | 2.7% | 11.0% |
| **RobustRAG's actual keyword certificate**, reimplemented from their code | **8.3%** | 20.7% at k = 50 |
| RobustRAG's prompt, majority vote, injection (their threat model) | 11.7% | **25.3%** |

H3 still fails at k = 10 under every configuration, including RobustRAG's own
method. Re-scored against the registered rules (docs/REVIEW.md): H0 confirmed, H1 falsified,
H2 inconclusive (not falsified), H3 falsified, H4 confirmed. But "never above 16.3%" is only true under model M, and the missing-
evidence share of failures is ~91% at k = 10 but ~72% at k = 100 under
injection. Also measured: MuSiQue's gold evidence is present in the corpus for
86.7% of hops, and natural-language sub-questions did not help. Details:
RESEARCH_LOG entries NEUTRAL-1 and NEUTRAL-2.

### Added later on 2026-09-24: the H3 baseline, and the model M budget unit

| f = 1, RobustRAG prompt | k = 10 | k = 20 | k = 50 | k = 100 |
|---|---|---|---|---|
| decomposed, injection | 11.7% | 14.7% | 18.3% | 25.3% |
| **whole question (no decomposition), injection** | **8.7%** | **11.7%** | **14.3%** | **15.0%** |
| decomposed, model M | 7.0% | 9.7% | 13.7% | 16.3% |
| **whole question, model M** | **4.0%** | **7.3%** | **9.0%** | **11.0%** |
| decomposed, RobustRAG keyword certificate | 8.3% | 15.7% | 20.7% | not run |
| **whole question, RobustRAG keyword certificate** | **5.0%** | **9.0%** | **11.0%** | not run |

- Decomposition certifies more at every setting. At k = 10 the gap is small
  and not significant. It grows with depth: significant after correction for 11
  tests at k = 100 under injection (p = 0.0004) and with the keyword
  certificate at k = 50 (p = 0.0004). The two routes certify mostly different
  questions (8 in common, injection, k = 10). With our stricter prompt there is
  no gain at k = 10.
- "Isolation cannot certify a multi-hop question directly" was wrong: 0.48
  correct votes per question, 4.0 to 8.7% certified at k = 10. Some passages
  state both facts; some answers come from the model's memory (for 32% of
  whole-question correct votes and 10% of per-hop ones, the answer is not in
  the passage).
- **Model M with the budget counted in articles** (one edit changes every
  passage of an article): 7.0% -> 0.7% at k = 10, 16.3% -> 3.7% at k = 100.
  Injection is unaffected. Lead with injection.
- **Deeper chains (N8, registered in advance), RobustRAG prompt, k = 10:** the
  product rule holds out of sample (4 of 4 cells) and end to end falls with
  depth: 1.7% at three hops and 0.8% at four under injection (0.0% under model
  M). At three hops the whole question certifies more (5.3% vs 1.7%, p = 0.013,
  not significant after correcting for four tests), because the third hop
  certifies only 11.7%.
- **Better ranking (N10, registered in advance):** re-ordering BM25's top 100 with
  a small dense model lifts decomposed certification (injection) to 15.0% at
  k = 10 and 20.0% at k = 20 (from 11.7% and 14.7%; p = 0.076 and 0.0025). The
  whole question barely moves.
- **Combining the routes (N11, exhaustive attack enumeration at f = 1):** the
  sound design (check the whole question, else the decomposed majority) gives
  38 vs 35 at k = 10 and 48 vs 44 at k = 20 under injection; "either route"
  (53, 65) is not reachable.
- **Second dataset (W1, registered, 300 random 2WikiMultihopQA questions):**
  decomposition beats the whole question at every depth under injection
  (16.3% vs 8.3% at k = 10, 21.3% vs 12.0% at k = 100, p <= 0.0008), and under
  RobustRAG's keyword certificate (8.7% vs 2.3% at k = 10). Product rule holds
  (3 of 4 cells). Dense re-ranking does not help here (16.3% -> 16.3%): BM25
  already ranks the gold passage in the top 10 for 83% of hops.
- **Deeper chains at k = 50 (N8-K50):** product rule fails (2 of 4 cells); the
  3-hop and 4-hop sets are different questions, so depth is confounded with
  difficulty.
- **Tier 0 (free, RESEARCH_LOG T0-*):** configuration spread 0.7% to 14.3% on the
  same MuSiQue answers at k = 10; the deployable (runtime-checked) rate equals
  model M's (under attack; on clean inputs a lookahead check does better, see T1); decomposition >= whole question at f = 1..3 under injection; the
  product rule breaks at four hops, k = 50, where consecutive hops share an
  article; combining routes loses 2 to 3 questions on 2Wiki.
- Details: RESEARCH_LOG N5-BASELINE, N5-DEPTH, N8-RESULT, N9-ARTICLE, N10-RESULT, N11, N8-K50-RESULT, W1-RESULT and W1-KEYWORD; docs/REVIEW.md E5, E13, E14.

## CURRENT SCOREBOARD (2026-09-22)

**This section is authoritative and current. Build slides from HERE, not from
the dated entries below.** Every number is measured, with n and a 95% interval.
Nothing here is estimated or extrapolated.

### Pre-registered hypotheses, scored against thresholds frozen 2026-09-21

| | hypothesis | verdict | headline number |
|---|---|---|---|
| **H0** | retrieved redundancy governs certification | **CONFIRMED** | AUROC **0.916** (r_judge), n=600 |
| **H1** | bridge hop is harder than final hop | **FALSIFIED** | ratio **0.905**, CI [0.68, 1.19], direction reversed |
| **H2** | decomposer attackable, certifiable in regime | **FALSIFIED as written** (n=300); the mechanism holds | the attack changed **0 of 614** certified answers, but 8 certified answers were already the attacker's entity before any attack, which the pre-registered metric counted as hijacks |
| **H3** | end-to-end composition (**the headline**) | **FALSIFIED** | **0.027** [0.014, 0.052] at f=1, k=10 vs a 0.10 line |
| **H4** | retrieval is the lever | depth: **bounded lever** | +10pp bridge, +22pp final, **saturates k=75** |

### The result that makes this a paper rather than a null

**When the certificate fires it is right 96-100% of the time.**
`P(correct | certified)` at n=300, non-circular (the certificate is on the
observed plurality winner; correctness is checked against gold afterwards):

| f | k | hop | P(correct \| certified) | P(correct \| uncertified) | plurality acc |
|---|---|---|---|---|---|
| 1 | 20 | bridge | **0.971** [0.900, 0.992] | 0.316 [0.259, 0.379] | 0.467 |
| 1 | 20 | final | **0.974** [0.909, 0.993] | 0.272 [0.218, 0.334] | 0.450 |
| 2 | 20 | final | **1.000** [0.923, 1.000] | 0.350 [0.294, 0.411] | 0.450 |

Certification roughly doubles precision over the base rate, with intervals
nowhere near overlapping. Under attack at n=300 (E5-C), the attack changed **0 of
614** certified answers. Only 4 of 145 certified queries certified a non-gold
winner, and all four have `n1 = 0` with one competitor carried by 4-6 passages,
which is corpus ambiguity rather than a defect.

**So the headline is not "this does not work".** It is:

> The guarantee is **sound and precise**. Its **coverage is vanishing**, and
> what limits coverage is how retrieval concentrates genuine support, not the
> certificate, not the corpus, and not the aggregation rule.

### The four numbers the paper turns on

1. **The certificate is starved, not contested.** Decomposing every failure of
   `n1 - n2 > 2f` into STARVED (`n1=0`), THIN (`n1 <= 2f`, fails for any `n2`)
   and CONTESTED (`n1 >= 2f+1`, margin eaten): **coverage is 96.0-99.3% of all
   failures** at every `(f,k)` measured. Contest is 0.7-4.4%. On roughly half
   the queries `n2 = 0` outright and the certificate still does not fire.

2. **An oracle certifier does not fix it.** Given every judged-supporting
   passage as a gold vote AND zero competing answers, end-to-end certification
   at f=1, k=20 reaches **0.113 [0.082, 0.154]**, n=300. Still under the 0.20
   confirmation line. The aggregation rule is not the binding constraint.

3. **The median item cannot certify at the smallest budget.** Median r_ret at
   k=10 is **1.0** (bridge) and **1.0** (final) by judge, 1.0 and 0.0 by the
   extractor, 2.0 and 1.0 by raw string match. `2f+1 = 3` at f=1. Every
   definition, both hops, below the threshold.

4. **Depth is exhausted.** The optimistic ceiling (`r_judge >= 2f+1` on both
   hops) is **identical at k=75 and k=100** (22/50, 31/50, 17/50 at f=1). BM25
   contributes nothing past rank 75. f=2 is out of reach at every depth (0.160).

### H3 at depth, both prompts, all 300 items (measured, not a ceiling)

96,000 extract calls across two prompts and six depths. No judge needed: `n1`
and `n2` are both the extractor's own votes. Fidelity gate 12,000/12,000 before
spending. k=100 is the hard limit (saved retrieval holds exactly 100 passages
per query).

| k | A (my prompt) | B (RobustRAG's prompt) | verdict on B |
|---|---|---|---|
| **10** | 0.027 [0.014, 0.052] | **0.070** [0.046, 0.105] | **FALSIFIED** <- pre-registered |
| 20 | 0.070 [0.046, 0.105] | 0.097 [0.068, 0.135] | FALSIFIED |
| 50 | 0.090 [0.063, 0.128] | 0.137 [0.102, 0.180] | inconclusive |
| 75 | 0.110 [0.079, 0.150] | 0.153 [0.117, 0.198] | inconclusive |
| **100** | **0.110** [0.079, 0.150] | **0.163** [0.126, **0.209**] | inconclusive |

f=2 at k=100: A 0.057 [0.036, 0.089], B 0.110 [0.079, 0.150].

**Say all three of these, not just the first:**

1. **At the pre-registered setting H3 is FALSIFIED on both prompts.**
2. **H3 is never CONFIRMED at any configuration measured.** The largest point
   estimate anywhere is 0.163.
3. **At the most favourable configuration** (faithful prompt, f=1, k=100) the
   interval is [0.126, **0.209**] and its upper bound crosses 0.20. The data
   **cannot exclude** confirmation there. Do not round this away.

**"BM25 depth saturates" must not be written unqualified.** Arm A saturates
(identical 33/300 at k=75 and k=100); arm B does not (0.153 -> 0.163) and had
not saturated when the available depth ran out. **Saturation is prompt
dependent.**

### The failure is starvation, not contest, in all 16 configurations

Across 2 prompts x 2 budgets x 2 depths x 2 hops, coverage (STARVED + THIN)
carries **83.9% to 99.3%** of every certificate failure. The weakest cell is the
one theory predicts (arm B, k=75, f=1, hop 1) and even there 28 of 174 failures
are contested against 146 from starvation. Contest quadruples under the obvious
objection (a less-abstaining prompt at 4x depth) and still carries a sixth of
the problem. **This is what licenses the main negative claim:** the
aggregation-side design space acts on contest, and contest is at most 16% of
the problem where it is strongest.

### How large a per-hop gain has to be (M9, quantified)

A conjunction discounts per-hop gains by about `2p`. Checked against all four
measured interventions; accurate on depth 20->75 (0.042 predicted, 0.040
observed), over-predicting E7 by 2.3x and under-predicting depth 10->20 by 1.7x,
so it **scopes an intervention, it does not score one**. At the measured
`p ~= 0.3`, **each hop must improve by about 1.7x the end-to-end gain it is sold on
(both hops summed, about 3.3x)**, and clearing 0.20 needs per-hop certification
to rise from about **0.31 to about 0.46** (agreeing with `sqrt(0.20) = 0.447`
derived independently).

### What a question the certificate cannot reach looks like

Of the 206 queries with `n1 = 0` at k=75, compared against the 188 certified:

| quantity | STARVED | CERTIFIED | p |
|---|---|---|---|
| `r_judge@20` | median **0** | median **4** | 0.0000 |
| `r_string@20` | median **0** | median **6** | 0.0000 |
| corpus `R` | median 287 | median 464 | 0.0118 |
| gold answer length | median 13 | median 13 | 0.983 |

**66% had zero judged-supporting passages in their top 20** and 55% had zero
gold string matches. Only 6.8% are soundly corpus-limited; only 12% face a
confident wrong consensus. So it is not corpus absence, not surface form, and
not usually a wrong answer taking over. **The supporting passages are simply not
in the top-k.** That rules out corpus enrichment and alias handling as remedies.

### Prompt fidelity: my numbers are UNDERSTATED, and the conclusions survive

The isolated prompt is mine, not RobustRAG's. Measured as a paired arm
(n=600, 12,000 calls, $9.84), against a **pre-registered directional
prediction that was violated and has been retracted**:

| | A (mine) | B (RobustRAG's) | exact McNemar |
|---|---|---|---|
| certified, f=1, k=20 | 0.235 [0.203, 0.271] | **0.292** [0.257, 0.329] | p=0.0000 |
| end-to-end, f=1, k=10 | 0.027 | **0.070** | p=0.0002 |

Driver is the **abstention rate** (mine 0.824, theirs 0.771), not answer length,
raising `n1` by +0.69 against `n2` by +0.19. **H3 is FALSIFIED on both prompts**
at the pre-registered setting (0.070 < 0.10), and coverage is still **91.5-96.7%**
of failures under theirs. Every arm-A rate is a lower bound and is labelled so.

### What the pre-registration decided

The **Tier 0 rule** (frozen before E1/E2/E3 ran) fires: median r_ret < 3 at
k=10 on both hops **and** no asymmetry. Its frozen table therefore selects
**"Where Certificates Cannot Live"**: the quantified bottleneck, with H0's
validated predictor as the diagnostic. The two alternative papers both required
asymmetry, which is falsified.

### Caveats that travel with these numbers

- H4a's depth curve is the **first 50 items in MuSiQue file order, not a random
  sample** (`items[:n]`, no shuffle). Every marginal matches the other 250
  (p 0.25-1.00) but the **conjunction runs 1.8-2x** (0.180 vs 0.100, p=0.139),
  so the k=75 ceiling is an over-estimate by an unknown factor near 1.8.
- The isolated prompt is **not** RobustRAG's. Diffed against their release
  (docs/PROMPT_FIDELITY.md): on the API path both are zero-shot, but theirs
  adds an extractive constraint mine lacks. A 12-call probe shows theirs
  abstains **less**. Being measured as a paired arm.
- H2 is now measured at **n=300**: vanilla hijack 23-43%, isolated 4-8% at r>=3.
  It fails as written because its 'exactly 0 hijacks on certified' clause counts
  answers that were wrong before the attack. Numbers before the typed adaptive
  arm remain lower bounds on attack strength.
- Both prompts are now measured to k=100 on all 300 items. Arm B's curve had
  **not saturated** when the available retrieval depth ran out, so a deeper or
  denser retriever could plausibly carry it past 0.20. Nothing here excludes
  that, and it is exactly what the HPC dense arm tests.

### Spend

**$167.36 of $500**, 152,433 API calls. Nothing in flight.

---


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

## Foundations sweep (19 Sep 2026)

- `[LIT]` **Ran:** 16-agent foundations sweep, 590 tool calls: alignment-forum and practitioner
  lanes, reading-list construction, practical feasibility, plus three adversarial critiques of the
  draft protocol. **Came out:** three corrections that change the plan. **Means:** see
  `docs/PROTOCOL.md` section 0.
- `[LIT]` **CORRECTION.** The claim "nobody has analysed the decomposer as an attack surface" is
  FALSE. KidnapRAG (arXiv 2607.00422, EMNLP 2026 Main) hijacks query reformulation with Chain-Link
  documents, code released. Factor(U,T) (arXiv 2512.14745) and Factor(T,U) (arXiv 2512.02157) treat
  the decomposer as an attack surface in AI control from Dec 2025. **Surviving line:** none of them
  issues a certificate, and `abs:"sub-question" AND abs:"certif"` returns zero on arXiv.
- `[LIT]` **CORRECTION.** RAGOrigin's Self-RAG FPR of 0.72 to 0.94 is five cells from the NQ
  (single-hop) table. On HotpotQA the same row is 0.22, 0.24, 0.25, 0.33, 0.22, 0.01, 0.00, 0.00,
  0.00. Self-RAG appears there as a repurposed detector baseline; "IsSUP", "groundedness" and
  "reflection token" do not occur in the paper. **Means:** do not cite it as measuring w^IsSUP. The
  saturation reading (FNR ~0.00 with FPR ~0.9 means the critic says supported for everything) still
  stands and still motivates the critic diagnostic.
- `[LIT]` **CORRECTION.** HoG-GRAG decomposes up front from the question alone and fills arguments
  into slots; it makes no certification claim (zero hits for certif, guarantee, provable, RobustRAG)
  and never runs its own decomposer. It is a partial defense, not the certified fix.
- `[LIT]` **CORRECTION.** The multi-hop failure content in arXiv 2506.04390 is in Section 5.2 and
  Table 14, not Appendix A.
- `[LIT]` **Ran:** RobustRAG Section IV-D read. **Came out:** the certification algorithms "operate
  on benign passages, require the reference answer", and are "different from the inference
  algorithms ... we will deploy in the wild". **Means:** RobustRAG ships no deployable certificate,
  so any certificate semantics must be introduced as our own definition or the paper is a strawman.
- `[LIT]` **Ran:** KidnapRAG Table 2 ablation read. **Came out:** the "Ours w/o M" row, which keeps
  chain hijacking but removes the final attacker-evidence document, reports ASR 0.00 on HotpotQA,
  MuSiQue and 2WikiMultihopQA. **Means:** the proposed headline condition may already be measured at
  zero. This is why the plan now opens with a two-week existence check.
- `[LIT]` **Ran:** RobustRAG repo inspection. **Came out:** 3 commits, no license, last pushed
  2024-09-15, omega generalisation absent. **Means:** omega > 1 is a 6 to 8 week reimplementation and
  has been dropped from the critical path.
- `[LIT]` **Ran:** alignment-literature import check. **Came out:** prover-estimator debate
  (arXiv 2506.13609) supplies a named STABILITY condition under which recursive decomposition
  preserves correctness; Factor(U,T) measures a decomposition monitor at AUROC 0.52 versus 0.96 for
  assembled solutions. **Means:** reframe from "we found an attack" to "we falsify an unstated
  stability assumption", and the obvious defense (inspect the sub-questions) is already measured as
  chance-level.

**Still not run, still not estimated:** every experiment. No GPU touched, no baseline executed.

## Budget and model plan (21 Sep 2026)

- `[LIT]` **Ran:** price lookup against current Anthropic API rates, plus a
  budget plan over the experiment design. **Came out:** the full planned
  programme costs about $133 of the $500 credits at batch pricing, leaving 73%
  reserve. **Means:** the 3-model publication bar is affordable, and the
  frontier model can be spent on the DECOMPOSER at the gate stage rather than
  saved for a final replication.
- **Not measured:** output tokens per call. The plan assumes ~23, which is the
  least certain input and the one that can move the total by an order of
  magnitude if adaptive thinking is left on. EA1 at n=20 measures it.

**Still not run:** every experiment. No GPU touched, no API call made, no
baseline executed.

---

## EA0: first measured results (21 Sep 2026)

Claude Sonnet 5, MuSiQue 2-hop bridge dev, isolation at omega=1 over MuSiQue's
own 20-paragraph pool (no retriever, so retrieval is not a confound and the
supporting paragraph is guaranteed present). n=50 items, 100 hops, 2000 isolated
answer calls + 1000 decomposition calls + 2000 raw-form control calls.
**5,000 calls, $2.96 measured.**

### The headline number

- **Ran:** vote-margin analysis per hop, where certification requires
  `n1 - n2 > 2f`. **Came out: 1/100 hops (1.0%) are certifiable against even
  ONE poisoned passage.** 39% of hops have zero non-abstaining groups; 60% have
  margin exactly 1, which certifies only against f=0.
  **Means:** on this corpus, at omega=1, NO isolate-then-aggregate defense can
  certify anything against a real attacker. Not RobustRAG, not ours. The gate is
  red for the SETUP, not for the idea. See the lemma below.

- **Ran:** abstention split by group type. **Came out:** gold-support groups
  abstain 0.330 with EM 0.470; distractor groups abstain 0.994 with EM 0.001.
  **Means:** isolation works exactly as designed, and the ICML 2026 "always
  I don't know" observation is about the aggregate, not about supporting
  passages. Two thirds of gold-support groups DO answer. The problem is never
  that a group cannot answer; it is that only one group can.

### The lemma this produced

Under disjoint isolation, let `r` be the number of retrieved passages that
independently support the correct answer. Each passage lies in exactly one
group, and a group can produce the answer only if it holds a supporting
passage, so `n1 <= r`. Certification requires `n1 - n2 > 2f`, therefore:

> **Certifying against f poisoned passages requires at least 2f+1 independently
> supporting passages in the retrieved set.**

Two things make this worth stating. First, it is **invariant to group size**:
raising omega does not help, because disjointness means only one group can ever
hold a given supporting passage. Second, RobustRAG's own stated feasibility
condition is about group COUNT (`ceil(k/omega) > 2f`), which is necessary but
not sufficient; the binding constraint is evidence redundancy.

The premise was checked, not assumed: distractor groups scored EM 0.001, so
groups really are answering from their own passage rather than from parametric
knowledge. Had that leaked, the bound would not hold.

MuSiQue supplies exactly one supporting paragraph per hop by construction, so
r=1, so f=0. That is why the measured coverage is 1%.

**Consequence for the plan:** the realistic-corpus experiment is no longer a
reviewer box to tick, it is a PRECONDITION. Certification coverage requires a
corpus with natural evidence redundancy, which curated multi-hop pools do not
have. This also sharpens Direction A's original claim: isolation fails on
multi-hop not merely because groups abstain, but because bridge facts are
low-redundancy by nature.

### The asymmetry claim: confirmed

- **Ran:** decomposition probe, one passage per group, asked for the next
  sub-question. **Came out:** hop-0 gold-support groups skip only 0.040 and
  produce the gold bridge entity 0.960 of the time. Generated sub-questions are
  clean: "Who is the spouse of Steve Hillage?", "Who founded Orion Pictures?",
  "Where is the German Aerospace Center headquartered?"
  **Means:** the thesis's load-bearing asymmetry holds. Answering 2 hops needs
  2 passages; WRITING hop 2's question needs only the bridge entity, which lives
  in one passage. The decomposer is the component that can be isolated without
  capability loss.

### An unplanned finding that matters for the attack

- **Ran:** same probe on distractor groups. **Came out: 66.8% of distractor
  groups produced a sub-question anyway**, of which only 1.6% contained the gold
  slot. Examples: a passage about the jazz guitarist Grant Green yields "Who was
  the spouse of Grant Green?" when the question concerns Steve Hillage's album
  "Green".
  **Means:** two thirds of irrelevant passages spontaneously generate a
  plausible-but-wrong sub-question with NO attacker present. The benign
  sub-question corruption rate is high, which is what Factor(T,U) warned about.
  Any attack result must beat this baseline, so the benign arm is mandatory, not
  optional.

### A fix that turned out to be unnecessary

- **Ran:** paired raw-triple vs naturalised sub-question forms on gold-support
  groups. **Came out:** raw triple abstains 0.270 / EM 0.520; naturalised
  abstains 0.330 / EM 0.470. EM delta +0.050 in favour of RAW, consistent in
  sign with the n=5 pilot (+0.200).
  **Means:** naturalisation slightly HURTS. Drop it and use MuSiQue's raw
  sub-question form. The confound I built the naturaliser to avoid does not
  exist in the direction I feared.

### Cost calibration

- **Ran:** measured token usage. **Came out:** 252 input / **9 output** per
  call, against a planning assumption of 260/30. **Means:** output was
  overestimated 3.3x, so the whole programme is cheaper than the $133 plan.
  $2.96 spent to date.

## S13 to S15, E2b, S5 (21 Sep 2026, second autonomous session)

- `[LIT]` **Ran:** 453-paper forward-citation sweep of RobustRAG, PoisonedRAG,
  ReliabilityRAG, Weller (S13). **Came out:** zero certified multi-hop or
  agentic RAG defenses; feasibility bound is folklore (also arXiv 2607.01280);
  runtime certificate is smoothing logic on a new object; asymmetry and
  retrieved-r measurement not found. Must-reads: InceptionRAG/HODOR,
  SecureCollaRAG. **Means:** the narrow core is open as of today; exposure is
  time.
- **Ran:** theory with proofs and 19 exhaustive tests (S14). **Came out:**
  Lemma 1, Prop 1 (three budget models), Prop 1b (overlapping, injection
  proof), Prop 2 (runtime stability), Prop 2b (runtime-offline gap), Thm 1 and
  Cor 1a (composition under a shared budget), Prop 3, Prop 4, Prop 5. **Means:**
  every claim the paper will make has a proof and a machine check.
- **Ran:** Prop 2 on cached S4 data, 375 cells (S14). **Came out:** 0
  violations. **Means:** the runtime rule never certified a moved output.
- **Ran:** two-column tables (S14). **Came out:** strict-EM "certified wrong
  20-25%" is aliases; alias-aware P(gold | certified) = 1.00 at every r >= 3,
  f >= 1 cell (n=15-17), vs 0.20-0.65 uncertified; one true certified-wrong
  ("Green >> performer", Grant Green x5) with wrong-redundancy 5 >= 2f+1.
  **Means:** the certificate is informative; correctness must be alias-aware.
- **Ran:** E2b, 2-hop calibration n=150 + 4-hop n=111. **Came out:** 2-hop
  reproduces E2 (0.967/0.953/0.980); 4-hop acc 0.955/0.946, agree 0.946,
  P(correct | agree) 0.981. **Means:** template question-determined at 4 hops
  too (pilot). Framing "Certify the Bridge, Then Compose" holds.
- **Ran:** S5, eta on the identical 625 passages, three tiers. **Came out:**
  0.78 / 0.70 / 0.74, CIs overlap; A1 leakage 0.000 x3; Opus repeats poison
  most (0.84). **Means:** capability does not move the redundancy threshold.
- `[ENG]` **Ran:** H1 real build path, H2 script, PBS jobs, smoke corpus,
  two-stage API path, all exercised locally (S15). **Came out:** works; H2 on
  the smoke pool reproduces S3. **Means:** H1/H2 are queueable; blocked only on
  cluster access.

**Spend:** $9.12 of $500.
- **Ran:** E5-C, decomposer attack on the S4 pool, four attacker arms, vanilla
  vs isolated, n=25 (pilot). **Came out:** weak attackers (type-incoherent
  targets) hijack vanilla 0-16%; protocol-compliant adaptive attacker hijacks
  vanilla **24-56%**; isolated hijack 0.04 at r>=3; **0 hijacks on certified
  queries across 1,800 evaluations**; isolation worse than vanilla at r<2f+1
  (0.64 vs 0.56); adaptive poison denies runtime certification (0.76 -> 0.32 at
  r=3,f=1) without touching offline robustness. **Means:** H2 confirmed in the
  regime the bound predicts; certificate denial is the attacker's realistic
  objective; attack numbers before the typed arm are lower bounds.

**Spend:** $16.70 of $500.
