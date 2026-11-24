# Errata, 22 November 2026

An independent audit of the code before submission found two bugs that affect numbers we had already shown, including the midterm deck. The full record is `AUDIT-1` and the entries after it in `logs/RESEARCH_LOG.md`.

**1. Real answers were being discarded (since the first commit).** The abstention check matched "n/a" as the letters "na" anywhere in an answer, so China, Canada, Barcelona, Anna and every other answer containing "na" counted as "I don't know". That was 2,572 of 245,474 saved answers, or 8% of the answers that were not abstentions. Certified rates and accuracy were understated.

**2. RobustRAG's keyword certificate tested the wrong word lists.** A Python late-binding bug made each hop check another hop's words. Every keyword certificate has been recomputed (`experiments/n3b_keyword_recertify.py`, 20,410 calls, $4.29).

**Status of the documents.**

- `docs/paper/paper.pdf` uses the corrected numbers.
- `slides/btp_midterm.pptx` and `.pdf` are what was presented and are unchanged. Use the right-hand column below if you reuse a figure.
- `docs/paper/technical_report.pdf` is frozen at its original numbers, with this page as the correction.
- Corrected values for every deck figure are in `results/h2/deck_v2_corrected.json`, with two exceptions that were not recomputed: the semantic-matching row (N7), whose equivalence judgments were made on the old answer set, and the judge-based H0 and H1 statistics.

**What changed in the conclusions.** The direction of every main comparison held: decomposing certifies more than the whole question at every depth on both datasets, under plurality voting and under RobustRAG's keyword certificate. The keyword comparison on MuSiQue at k = 10 is not significant (p = 0.345). The certified rates under plurality voting went up, and the keyword rates went down.

**One older prediction changed outcome.** T0.2's prediction C said the product rule holds for every chain prefix at k = 10. With corrected labels it fails, because model M on the first two hops certifies 9.8% against a product of 5.7%. The other older verdicts that their scripts print (T0.1, T0.3, T0.6, N8, N10, T3) are unchanged. W1 and the H-series verdicts were not individually rescored, so treat those statements in the deck and report as needing a recheck before reuse.

| Figure | As shown before | Corrected |
|---|---|---|
| Certified end to end, injection, k = 10: MuSiQue / 2Wiki | 11.7% / 16.3% | **14.0% / 18.3%** |
| Certified end to end, injection, k = 20: MuSiQue / 2Wiki | 14.7% / 19.3% | **17.0% / 22.0%** |
| Certified end to end, injection, k = 50: MuSiQue / 2Wiki | 18.3% / 20.0% | **22.3% / 21.7%** |
| Certified end to end, injection, k = 100: MuSiQue / 2Wiki | 25.3% / 21.3% | **29.0% / 23.0%** |
| Certified end to end, edits (model M), k = 10: MuSiQue / 2Wiki | 7.0% / 7.0% | **7.7% / 7.3%** |
| Certified end to end, edits (model M), k = 20: MuSiQue / 2Wiki | 9.7% / 8.7% | **11.0% / 10.0%** |
| Certified end to end, edits (model M), k = 50: MuSiQue / 2Wiki | 13.7% / 9.3% | **16.0% / 10.0%** |
| Certified end to end, edits (model M), k = 100: MuSiQue / 2Wiki | 16.3% / 10.3% | **19.3% / 11.0%** |
| RobustRAG keyword certificate, end to end, k = 10: MuSiQue / 2Wiki | 8.3% / 8.7% | **7.0% / 7.3%** |
| RobustRAG keyword certificate, end to end, k = 20: MuSiQue / 2Wiki | 15.7% / 11.7% | **12.3% / 9.7%** |
| RobustRAG keyword certificate, end to end, k = 50: MuSiQue | 20.7% | **16.7%** |
| MuSiQue, decomposed vs whole question, injection, k = 10 | 11.7% vs 8.7% (p = 0.233) | **14.0% vs 8.7%** (p = 0.033) |
| MuSiQue, decomposed vs whole question, injection, k = 20 | 14.7% vs 11.7% (p = 0.262) | **17.0% vs 12.3%** (p = 0.087) |
| MuSiQue, decomposed vs whole question, injection, k = 50 | 18.3% vs 14.3% (p = 0.175) | **22.3% vs 15.3%** (p = 0.024) |
| MuSiQue, decomposed vs whole question, injection, k = 100 | 25.3% vs 15.0% (p = 0.0004) | **29.0% vs 16.7%** (p < 0.0001) |
| 2Wiki, decomposed vs whole question, injection, k = 10 | 16.3% vs 8.3% (p = 0.0005) | **18.3% vs 9.0%** (p < 0.0001) |
| 2Wiki, decomposed vs whole question, injection, k = 20 | 19.3% vs 8.0% (p < 0.0001) | **22.0% vs 8.7%** (p < 0.0001) |
| 2Wiki, decomposed vs whole question, injection, k = 50 | 20.0% vs 11.7% (p = 0.0008) | **21.7% vs 12.0%** (p = 0.0003) |
| 2Wiki, decomposed vs whole question, injection, k = 100 | 21.3% vs 12.0% (p < 0.0001) | **23.0% vs 12.7%** (p < 0.0001) |
| MuSiQue, keyword certificate, decomposed vs whole, k = 10 | 8.3% vs 5.0% (p = 0.099) | **7.0% vs 5.0%** (p = 0.345) |
| MuSiQue, keyword certificate, decomposed vs whole, k = 20 | 15.7% vs 9.0% (p = 0.0055) | **12.3% vs 7.3%** (p = 0.032) |
| MuSiQue, keyword certificate, decomposed vs whole, k = 50 | 20.7% vs 11.0% (p = 0.0004) | **16.7% vs 9.7%** (p = 0.0086) |
| 2Wiki, keyword certificate, decomposed vs whole, k = 10 | 8.7% vs 2.3% (p < 0.0001) | **7.3% vs 2.3%** (p = 0.0015) |
| 2Wiki, keyword certificate, decomposed vs whole, k = 20 | 11.7% vs 5.0% (p = 0.0012) | **9.7% vs 4.0%** (p = 0.0046) |
| One vote per article, injection, k = 10: MuSiQue / 2Wiki | 9.3% / 5.7% | **9.7% / 6.7%** |
| One vote per article, edits, k = 10: MuSiQue / 2Wiki | 4.7% / 2.0% | **4.7% / 2.3%** |
| One vote per article, injection, k = 50: MuSiQue / 2Wiki | 15.7% / 7.0% | **17.3% / 7.7%** |
| One vote per article, edits, k = 50: MuSiQue / 2Wiki | 11.7% / 3.0% | **13.7% / 3.3%** |
| Census: both hops have 3+ articles giving the right answer: MuSiQue / 2Wiki | 33.7% / 24.0% | **39.3% / 26.3%** |
| Census: both hops have 3+ articles stating the fact: MuSiQue / 2Wiki | 22.3% / 11.0% | **25.3% / 12.0%** |

# Corrections of 23 and 24 November 2026

These come from the external review pass (`REVIEW-1` of 23 November in `logs/RESEARCH_LOG.md`) and from the checks that followed it. They change wording and comparisons, not measured values, except where a row says so. The paper (`docs/paper/acl/main.tex`) and the end-term talk (`slides/btp_endterm_talk.pptx`) carry the corrected statements. The midterm deck and older write-ups do not.

| Earlier statement | Corrected statement | Where it is recorded |
|---|---|---|
| "The defense's own run-time check" certifies the attacker's answer. | The run-time check W - U > 2f is this project's construction. RobustRAG certifies offline only (its Sec. IV-D). | REVIEW-1 |
| Majority voting is RobustRAG's method. | Majority voting is RobustRAG's warm-up aggregator for multiple-choice questions; we apply it to short answers. | REVIEW-1 |
| A check no attacker can block needs 2f + 1 sources. | That holds under insertion. Under edits, with no rival votes, it needs 4f + 1 (five sources at f = 1). | REVIEW-1 |
| Robust, attested and undeniable form a ladder. | Undeniable implies robust and attested; neither of those implies the other. | REVIEW-1, N4-LEVELS-RESULT |
| One vote per source is guaranteed under a reranker. | Over a pool of passages the guarantee covers a one-chunk document, and "no change" for longer documents is an observation. Over a pool of sources it is a guarantee for any length (RE4). | REVIEW-1, RE4-RESULT |
| No paper tests poisoning against rank fusion. | Two papers run hybrid retrieval under poisoning (arXiv 2603.18034 and 2611.04264). Neither treats order preservation as a condition for a certificate. | REVIEW-1 |
| The attacker does not query the reader. | For 66 of 234 and 76 of 243 certified hops at k = 10 the planted answer came from the reader's own wrong answers. | REVIEW-1 |
| One planted chunk was reported only per source at ten chunks under per-query min-max scaling. | One chunk, inside the certificate's budget, changes 8.6% and 9.1% of hops certified per passage at k = 10 (B1e's saved cells), and 6.3% in RE2's registered test with the open readers. | REVIEW-1, RE2-RESULT |
| RobustRAG's keyword aggregation was compared with its published range at alpha 0.3. | The 2026 paper's range (26.0% to 38.0%) uses alpha 0.2. Both thresholds are now run and each is compared with its own setting. | RE1-AMEND-3, RE1-A02-RESULT |
| RE3's first analysis merged planted chunks by sorting the list again. | Tied clean passages could move. Inserting chunks into the certified order changed no registered outcome and no rate by more than 0.72 points; both analyses are kept. | RE3-AMEND-1, RE3-RESULT |
