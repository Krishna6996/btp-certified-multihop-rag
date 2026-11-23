# Brief for the agent: what to do after the 24 November review

Read these first, in this order:

1. `docs/review/REVIEW_2026-11-24.md` (the review and what it changed)
2. `docs/review/blind_review_security.md` and `docs/review/blind_review_retrieval.md` (two reviewers who saw only the PDF; `docs/review/RESPONSE_TO_BLIND_REVIEWS.md` says what happened to each point)
3. The `REVIEW-1` entry at the end of `logs/RESEARCH_LOG.md`

All standing rules stay in force: numbers only from scripts, log and commit before each run, open what you cite, frozen instruments, attacks simulated offline, report contradictions at once, humans decide submission, authorship, preprint, hand labels and spending.

## How to work

- **Work at full pace until the cut line.** Keep the cluster busy: submit independent runs as parallel single-GPU shard jobs, and queue the next batch before the current one finishes. While jobs run, do the work that needs no compute (section 0, the deck, tables, appendices, the reference audit). Do not sit idle waiting on a job or on Krishna.
- **Stop only for what is in section 5.** If a step is blocked on Krishna, prepare both options and move to the next task. Collect questions and send them together, at most once a day.
- **Full pace relaxes no rule.** Predictions are still logged and committed before each run, contradictions are still reported in the same turn, and the API cap and the rule about the course allocation stand. Report GPU-hours used against the shared project allocation in each task report.
- **End every working session with a short status:** what finished, what is running, what is next, and what is waiting on Krishna.

## What "ready" means

Krishna writes the final draft himself and submits it. Everything else should be finished before he starts, so that his only inputs are the ones in section 5. By the cut line, have these in place:

1. **Results.** Every experiment in section 2 that fits the timeline, with numbers reaching `main.tex` through the build, all tables and appendices complete, and the limitations updated to match.
2. **A writing kit**, `docs/review/WRITING_KIT.md`. For each section of the paper: the claims it can make, each with its number, the table cell, the result file and the log entry, and what must not be said. Add two or three options for the title and for the abstract's key sentences, so he can choose and then write in his own words. Do not polish the prose further. Keep `main.tex` correct and current as the working text.
3. **References.** The audit with no open rows.
4. **The submission package.** Anonymized supplementary material (code, cached reader outputs, prompts, seeds, one command per table, the cost table), a check that the PDF is anonymous, draft answers to the Responsible NLP checklist with the section each one points to, and suggested entries for the ARR form (track, keywords, one-sentence summary).
5. **A pre-submission check**, `docs/review/PRESUBMISSION_CHECK.md`, produced by a script: page count, tests, undefined references, anonymity words, embedded fonts, and each requirement of the ARR call checked against the call as it reads that week.
6. **A second blind review** of the final PDF by two fresh instances, with every point answered, as in D8.
7. **One page for Krishna:** what is waiting on him, in the order he should do it, with a time estimate for each item (labels, decisions, the advisor's read, the writing pass, the submission form).

Do not submit, post a preprint, create accounts or publish a repository. Those are Krishna's steps.

## Timeline

| By | What |
|---|---|
| 26 Nov | Section 0 checks and the deck fixes. The end-term presentation is on 27 Nov. |
| 6 Dec | E1 and E2 run and written up, started together. The E5 sample read. Remind Krishna and Naman that the census labels are needed by 10 Dec. |
| 13 Dec | E3 and E4. E7 scored once the labels arrive. Related work and the smaller fixes done. |
| 20 Dec | Cut line: every number in the draft, items 1 to 7 of "ready" in place, and a go or no-go from Krishna for the January cycle. |
| 3 Jan | Krishna's final draft. Rebuild, checks and the second blind review run on his text. |
| 4 Jan | ARR deadline for ACL 2027, if go. |

If it is no-go on 20 Dec: aim for the next ARR cycle (about mid-March 2027, to be confirmed on the ARR dates page) and prepare a short version for an ICLR 2027 workshop, whose suggested deadline is 1 Feb 2027. E6 and E8 run only if the tasks above are on schedule.

## 0. Check the review pass before building on it

A different session rewrote the paper. Treat its changes as a draft to verify.

- [ ] Rebuild (`slides/.venv-qa/bin/python docs/paper/build_main.py`) and run `tests/test_paper_numbers.py` with `.venv-api`. The body must end on page 8.
- [ ] Read the new code at the end of `docs/paper/paper_values.py` (`pipe_cell`, the `mm1_*`, `fr_*`, `all_*`, `fx_*`, `k5_*`, `fz_*` values) and the three new tables in `acl_tables.py` (`tab_overview`, `tab_pipelines`, `tab_frontier`). Confirm each value against its result file.
- [ ] Open the three new references again and complete their rows in `refs_audit.md` (last section): The Consensus Trap, Through the Stealth Lens (confirm the proceedings title), Bruch et al.
- [ ] Add three readings to the RobustRAG audit row, with quotes: majority voting is the warm-up aggregator for multiple-choice questions (Sec. IV-A, V-A); certification is offline and differs from inference (Sec. IV-D); injection cannot change benign passages' relative ranking (Sec. II-B).
- [ ] Appendix "Fusion details" says OpenSearch's normalization processor accepts fixed lower and upper bounds. Open the page and confirm. If it does not support the sentence, delete it.
- [ ] The appendix now says an unblockable run-time check needs 4f + 1 supporting sources under edits. Add this case to the enumeration in `verify_theory.py`. If it fails, stop and flag it.
- [ ] Section 4 says each hop is queried with the dataset's sub-question, with the reference first-hop answer filled into the second. Confirm against the code that built the hop lists.
- [ ] Reconcile the prediction ledger: list every prediction ID in the log and mark each as in the paper, pending, or not in the paper with the reason. Make Appendix C's wording match that list exactly.

**Rollback:** the state before the review pass is the tag `pre-review-pass-2026-11-24`.

## 1. Before 27 November: bring the end-term deck in line (no new runs)

The deck must not contradict the paper. Use the deck preferences already on file.

- Any slide that calls W - U > 2f RobustRAG's check, or "the defense's own check": it is our run-time form of the certificate. RobustRAG certifies offline.
- Say once that majority voting is RobustRAG's warm-up aggregator for multiple-choice questions, applied here to short answers. Show keyword aggregation beside it: 42.9% and 48.6% lost at five chunks, 98.1% and 99.3% at ten (k = 10).
- Add one slide for the single-passage result: under per-query min-max scaling, one planted chunk changes 8.6% and 9.1% of hops certified per passage at k = 10, and fixed-constant fusion changes none. It is the best answer to "that attack is outside the threat model".
- The three levels are not a ladder. Either show that undeniable implies the other two and nothing else, or drop the ladder drawing.
- "Three sources" needs "under insertion". Under edits it is five at f = 1.
- For rerankers, "no certified hop changed" is an observation up to ten chunks, and the guarantee covers one chunk.
- Threat-model slide: the attacker knows the sub-question wording, and for 66 and 76 certified hops the planted answer came from the reader's own wrong answers.
- Theorem numbers now differ between deck and paper. Keep the deck's numbers and note the mapping in the speaker notes.

## 2. Experiments, in this order

Register predictions and commit before each run. Do all new reading with the open-weight readers on Pragya, so the API cost is zero unless a step says otherwise. About $59 of API budget is left.

### E1. Published defenses in their released code, on single-hop questions

This is the experiment both the security reviewer and the review put first.

- Run RobustRAG's released keyword and decoding aggregation at its published thresholds, with Ministral and Qwen as readers (decoding needs token probabilities, so it needs an open reader).
- Setting A: NQ-open over the DPR index, using the BM25 lists from the B3 and B5 job.
- Setting B: RobustRAG's released web-search files, with the page as the source, planting m passages that share one page.
- Report clean certified accuracy, the share of certified answers changed at m = 1, 2, 3, 5 and 10, the per-source variant, and n with intervals.
- Compare the reimplemented keyword aggregation with RobustRAG's published certifiable accuracy.
- **Done when** Table 2 has NQ rows for majority voting, a new table has one row per published aggregator, and the limitations no longer say "our own reimplementation".
- If the released code cannot run offline on Pragya, stop and say what is missing. ReliabilityRAG or PRA-RAG in released code is a stretch goal after this.

### E2. The single-passage result, at scale

- One planted chunk under per-query min-max, per-query z-score, rank fusion, and a fixed pool with a reranker. Controls: fixed constants, and fixed bounds as OpenSearch offers them.
- Run on the random sample from B3 and on NQ, at k = 5, 10 and 20.
- Compute the exact limit (`experiments/n1_frontier.py`) for the min-max and fixed-constant pipelines, so Table 3 includes the recommended pipeline.
- Real-engine check: in an actual OpenSearch instance on a small index, query, insert one document, query again, and compare the order of the old documents. Do the same for Elasticsearch with rank fusion and collapse. **Ask Krishna before downloading an engine.**
- **Done when** the one-chunk column has at least 300 certified hops per cell with intervals, and an appendix shows the real-engine comparison.

### E3. A realistic attacker

- Sub-questions written by the reader model from the original question, and second-hop queries built from the system's own first-hop answer.
- The attacker sees only the original question. Add paraphrased variants of the planted text.
- Planted answers chosen with no view of the reader, for every hop.
- Report how many planted chunks reach the top k, and the same three rates as Table 2.
- **Done when** the threat-model paragraph can drop "knows the sub-question", or states the measured cost of not knowing it.

### E4. A pool of sources for reranked pipelines

- First stage returns the top N sources, one passage each. The reranker reorders them. Certify with the last f first-stage sources removed.
- Test documents of 20, 50, 100 and 150 chunks. For Contriever, either extend past the top 200 or state the pool in the paper.
- **Done when** a reranked pipeline meets Proposition 1's hypotheses and Section 6 says so, or the paper keeps the word "observation".

### E5. Sampling and intervals (B3)

- The random MuSiQue sample and larger denominators, as planned. Price the reader on the cluster, not the API.
- Intervals by question-level bootstrap, since hops within a question are not independent.
- A histogram of vote margins on certified hops, to show how many certificates rest on a margin of two.

### E6. Chunk size

- First add the arithmetic to Section 3: with chunks of c words and overlap o, a document of w words casts about w / (c - o) votes.
- Then one run at about 400 words with overlap, if E1 to E3 are done.

### E7. Census validation

- Krishna and Naman label the 200-item sheet. No model labels it.
- Then score C3-P1 to P3, add intervals that include judge error, and measure candidate recall against a source the lexical rule did not produce, for example the dense top 100.
- Change "independent" to "distinct" wherever the paper counts articles.

### E8. Closed pools (B1f)

- About $11 of API budget, already registered. Run only after E1 to E3 are priced, and with Krishna's approval as the log says.

## 3. Writing

- **Overview figure**, if space allows: document, chunks, top ten, votes, check, with the per-source path beside it. Carry the Polish-Russian War example through with a real clean and attacked vote list (an appendix is fine).
- **Related work**: open and cite the works in the review's "To open and cite" table. Correct the label for Pandey et al.'s threshold (their Proposition 2).
- **Theory in the paper.** In the main text: the exact limit (N1) as Theorem 2, the evidence count (N2) as Corollary 3, and the three promises (N4) in prose. In Appendix B: the attestation condition (N4), counting among rank-blind rules (N3, insertion case), the classical 2f + 1 bound, and the cap conversion (N6) as one sentence in Section 6. N5 stays out because it failed its gate. If Krishna wants the theory complete, add the edit cases of N1 and N3 to Appendix B, since `verify_theory.py` already checks them. Add nothing else.
- **External review doc and PDF packet**: refresh both from the new draft. Fix the brief's sentence about rank fusion, the levels table, the run-time check wording and the title.
- **Anonymity**: `"we release the templates and the scripts"` needs an anonymized link. See decision 2 below for commit hashes.
- **`docs/ERRATA.md`**: add the corrections listed in `REVIEW-1`.
- **`docs/GUIDE.md` and `README.md`**: bring them in line if they describe the old structure.

**Smaller fixes the blind reviewers asked for** (none needs a model call unless marked):

- Table of BM25 results (`tab_sources`): give the forged-title denominators and the forged document's length. The k = 50 rates fit the pool populations (246 and 168), not 248 and 171. A1-P1 registered 150 chunks while the text reports 100; say which is which.
- Denominators table: add the fusion, dense and open-weight populations, or keep the new caption that points to Table 2.
- Appendix C: one line each for the terms the prediction tables use without defining (lookahead check, vote ceiling, grounded ceiling, T4 hops). Explain T2-P7 against the 72 and 41 hops still unread, and T4-P6's denominator.
- Proposition 1: state that each passage's vote is fixed (the saved answer), since the reader is not deterministic. With the open readers and greedy decoding, report how many certificates survive a fresh read.
- Count the hops on which a wrong answer holds the certificate, and report it beside the certified counts.
- Report a concatenated-context reader's accuracy (EM and F1) on the same lists, so a reader can place the isolate-then-vote pipeline. This needs reads, so use an open reader.
- Near-duplicate filter: report how many planted template chunks survive it.
- Census appendix: the 5+ row is the ceiling for an unblockable check under edits (4f + 1 at f = 1). Say so.

## 4. Do not claim

In addition to the existing list (the unit mismatch, per-source voting and N > 2k belong to Pandey et al.; the census is an estimate and never a bound; counting is not near-optimal):

- That the run-time check is RobustRAG's, or that RobustRAG has one.
- That majority voting is RobustRAG's main method, or that it is ours.
- "Three sources" without "under insertion".
- That robust, attested and undeniable form a ladder.
- That one vote per source is guaranteed under a reranker for documents longer than one chunk.
- That Wikipedia articles are independent publishers.
- That no paper tests poisoning against hybrid retrieval.
- That the exact limit bounds a reader which answers from memory.

## 5. Waiting on Krishna (do not decide these)

1. Title: "What Certified RAG Requires of the Retrieval Pipeline" or "Why Certified RAG Needs Independent Evidence".
2. Commit hashes in the prediction tables: keep them, or move them to supplementary material.
3. The AI-use statement, and whether a human rewrites the abstract and introduction.
4. Which ARR cycle. The cut line is still 20 December. E1, E2 and E7 should be in for January.
5. The census labels.
6. API budget for E8, and permission to download a search engine for E2.

If any result contradicts a sentence in the draft, stop and flag it in the same turn.
