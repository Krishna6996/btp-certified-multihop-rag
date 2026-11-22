# ARR submission work plan (from Krishna, 22 Nov 2026, verbatim)

One Document, Many Votes: agent work plan to submission
22 Nov 2026 · @krishna
Goal and ground rules
The target is a main-track submission to ACL 2027 through the ARR cycle that closes on 4 January 2027. If the cut line below is missed, hold the paper for the next ARR cycle instead of submitting it thin.
The thesis stays fixed: certificates for RAG count retrieved passages, attackers pay per document, and chunking lets one document cast many votes. Every task below either answers a known reviewer objection to that claim or widens the evidence for it.
Rules for the agent, in force for every task:

* Numbers come from scripts. No number enters the paper unless the build script regenerates it from saved outputs.
* Log before running. Write the prediction, protocol and stopping rule in the research log and commit before each new experiment. Failed predictions are reported, as now.
* Open what you cite. For every reference, record the URL, the venue and the sentence that supports the claim made about it in `refs_audit.md`. A reference that cannot be opened is removed.
* Freeze the instruments. Reader prompt, judge prompt and scoring rule stay identical across conditions. Any change gets a new config name and a re-run of the baselines.
* Attacks stay simulated. Planted documents are scored offline. Nothing is written to a live or shared index, a wiki or the web.
* Report contradictions. If a result contradicts a sentence in the draft, stop and flag it. Do not reword the claim to fit.
* Stay in scope. No new theorems. Nothing from the parked note "How many documents must be false?" beyond task C2.
* Humans decide. Posting a preprint, submitting, authorship and hand-labelling belong to Krishna and the advisor (last section).
* Close each task with a report: what ran, where the outputs are, the numbers with intervals, the cost, and what changed in the paper.

P0: close these before any new experiment
Four fixes come first, because each one can change numbers that later tasks build on. Tag the current commit as the baseline before starting.

* A1. Crowd-out test for one vote per source
Section 6 reports no changed hop "up to ten chunks", and its short-list statistic suggests sources are collected from the top 100 passages. Emulate the deployed call: the pool is the top N passages after the planted chunks are merged. A document with N top-ranked chunks then leaves no clean source in the pool. Plant 20, 50, 100 and 150 chunks against every source-certified hop.
If any hop changes, collect the clean top-k sources from the full ranking (group by source at the index, or page until k distinct sources). Keep the pool version as a named baseline and state the requirement in Theorem 1.
Done when: zero changes up to 150 chunks, a test in `tests/`, and the theorem says what the list L ranges over.
* A2. Take reader noise out of the tables
Section 5.2 reports that 47 of 1,030 repeated prompts got different answers. Table 3 has a cell that falls as the document grows (2Wiki, k = 10: 95.9% at 10 chunks, 93.9% at 20). Keep one cached answer per prompt for every experiment, use deterministic decoding where the API allows, and measure the flip rate on 3 repeats of 500 prompts.
Done when: two consecutive builds give identical tables, and Section 4 reports the flip rate as the noise floor.
* A3. Make the numbers agree with each other
   * Section 5.1 says "the last row" where it means the "Certified for attacker" columns.
   * Table 2 has no 2Wiki k = 50 row.
   * "662 hops" in Section 4 is not reconciled with Table 1 (207, 238, 271 and 228, 244, 258).
   * Appendix B gives 31.0% / 23.7% for T2-P1; Section 7 gives 33.7% / 24.0%. The gap is the 22,728 extra candidates, which is never said.
   * T2-P4 uses passage votes (24.0% vs 14.8% on 2Wiki). Section 7 uses per-source votes (6.0% vs 5.6%) and calls the rates "about equal".
   * T4-P4 counts 230 MuSiQue hops at k = 50; Table 1 lists 271. Name every denominator.
   * Add n and a Wilson interval wherever n is below 100 (Table 3 has n = 35 to 58).

Done when: a test asserts that every number in the abstract, introduction and conclusion equals a table cell, and an appendix lists each denominator.
* A4. Audit every reference
Update venues: RobustRAG is in the [SaTML 2026 proceedings](https://www.computer.org/csdl/proceedings-article/satml/2026/785900a392/2jZkoxAHVKM) and ReliabilityRAG is a [NeurIPS 2025 paper](https://neurips.cc/virtual/2025/poster/119236). Confirm CamoDocs (EMNLP 2026) and SecureCollaRAG (WWW 2026). Add [ToxicRAG](https://arxiv.org/html/2609.11082) (one document per target) and [RAGShield](https://arxiv.org/abs/2604.00387) (provenance attestation). Read [Ranking Is Not Deciding](https://arxiv.org/pdf/2610.33849) for overlap. For the 26 current references, locate the sentence behind each claim the paper makes about them.
Done when: `refs_audit.md` has one row per reference with URL, venue and quote location, and no open rows.

P1: experiments a main-track reviewer will ask for
Seven tasks and one stretch task widen the evidence beyond one retriever, one closed reader and 600 questions. B1 to B3 decide whether the January deadline is realistic.

* B1. Dense retrieval and a reranker
Add a dense first stage and a cross-encoder reranker over the top 100. Planted chunks are still ranked exactly: embed the chunk, score it against the query, merge it into the clean list. No index build is needed, because passage vectors for this corpus are published: DPR vectors in [wiki_dpr](https://huggingface.co/datasets/wiki_dpr/blob/main/README.md) and Contriever vectors linked from the [Contriever README](https://www.github.com/facebookresearch/contriever). Stream them in blocks and keep a running top-N per query.
Align passage ids first: the Hugging Face copy lists 21,015,300 rows and the paper's index 21,015,324. Add an attack variant where every chunk opens with the question, since dense retrievers reward that.
Done when: Table 1 has BM25, dense and dense-plus-reranker rows at k = 10 and 20 on both datasets, each with the share of planted chunks reaching the top k and the clean end-to-end accuracy.
* B2. Open-weight readers
Run two open-weight readers with the same prompt and passages. RobustRAG reports Mistral, Llama and GPT readers, so use current versions of the first two. Cache answers per question and passage so all depths share calls.
Done when: Tables 1 and 4 have one block per reader, and the "one reader family" limitation is gone.
* B3. Random samples and larger denominators
MuSiQue uses the first 300 dev questions, and the BTP report found the first 50 have 1.8 times the both-hops rate of the rest. Draw a seeded random sample. Grow both datasets until at least 150 questions each are certified on both hops at k = 10 (now 35 and 49), or until the two-hop development set runs out. Estimate the reader cost first and get it approved.
Done when: every rate in the abstract has n of at least 100, and the census (C3) uses the same random sample.
* B4. Chunk sizes people deploy
DPR's 100-word chunks are smaller than common defaults of roughly 500 to 1,000 tokens with overlap. [Appendix C of this paper](https://arxiv.org/pdf/2610.21464) lists several; cite the vendor documentation directly. Build a second BM25 index by merging adjacent DPR passages of one article into chunks of about 400 words, plus a variant with 25% overlap. Report the attack by document length in words as well as in chunks.
Done when: Figure 1 has a panel at the larger chunk size, and Section 3 states the document length needed at each size.
* B5. A single-hop benchmark and a reproduction
The claim is not specific to multi-hop, and single-hop questions give larger certified sets. Add NQ-open over the same index. Separately, run the reimplemented keyword aggregation on RobustRAG's released data and compare with the certifiable accuracy it publishes.
Done when: Table 1 has NQ rows, and an appendix table shows ours against published within the noise floor from A2.
* B6. The fixes a practitioner would try first
Test a per-document cap (1, 2 or 3 chunks), MMR diversification and a near-duplicate filter against the template and prose attacks. Section 5.4 argues prose defeats a near-duplicate filter but never runs one. Also state and test the bridge to existing certificates: with a cap of c chunks per source, f planted documents hold at most c × f retrieved passages, so a passage certificate at budget c × f applies.
Done when: one table of defense by attack, and zero certified changes for the capped pipeline certified at budget c × f.
* B7. Budgets above one
Repeat Tables 1 and 4 at f = 2 and 3 for k = 10 and 20. This reuses saved answers, and Proposition 1 predicts the thresholds.
Done when: an appendix table, and the "budget of one" limitation covers only what was not run.
* B8. More certified defenses (stretch)
Only after B1 to B7: run RobustRAG's decoding aggregation and one more certified defense with released code (ReliabilityRAG or PRA-RAG) under the same one-document attack. This backs the phrase "any such guarantee" in Section 8.
Done when: one row per defense in Table 1, or the phrase is narrowed to the defenses tested.

P2: evidence for the framing
Four tasks answer the objection "you broke an assumption nobody made" and firm up the census.

* C1. Audit what prior certified defenses count
The introduction says no paper measures the guarantee on chunked knowledge bases. Back it with a table. For each certified or provable RAG defense, record the retrieval source, whether retrieved items are chunks, the budget unit in the theorem, the unit in the experiments, and whether one document or one site can supply two retrieved items. Give the section and sentence behind every cell.
If no published evaluation pairs a chunked corpus with a passage budget, say so and change the framing: these defenses cannot be moved to chunked knowledge bases without changing the unit.
Done when: the table is in the paper and the introduction's claim matches it.
* C2. Say which guarantee the paper means
The certificate is stability relative to the clean pipeline, with no assumption that honest sources are right. Under the stronger assumption that they are right, f + 1 agreeing sources would suffice at run time against insertion. The ceiling would then be the 2+ row of Table 5 (49.7% and 38.0%), not the 3+ row (33.7% and 24.0%). Define the notion before Theorem 2, define "sound run-time certifier", and separate the edit case from the insertion case.
The parked note reports that the truth-based rule certified the attacker's answer on 18.5% and 17.0% of hops, against 2.3% and 2.5% for the run-time check. Re-run that test in this repository with a logged protocol before using it as the reason for the stricter notion.
Done when: a reader can tell from Section 2 alone what "certified" promises, and both rows of Table 5 are interpreted.
* C3. Validate the census
   * Prepare a blind sheet of 200 hop and passage pairs, stratified by judge decision and dataset, for two human annotators (last section). Then compute the judge's precision, recall and agreement with them.
   * Count near-duplicate supporting articles once, and add that row to Table 5.
   * Scope the conclusion to this corpus and these datasets. "Cannot pass them" holds only for a fixed corpus.

Done when: Table 5 carries intervals that include judge error, plus the de-duplicated row.
* C4. Same-source multiplicity in web search results
RobustRAG was evaluated on web-search passages, so check whether the mismatch exists there too. The [MS MARCO question answering set](https://huggingface.co/datasets/ms_marco/blob/main/README.md) gives Bing passages per query, each with a URL. Report how often several passages for one query share a URL or a registrable domain. Repeat on RobustRAG's released retrieval files if they carry URLs. No model calls are needed.
Done when: the distribution is in the paper, whichever way it comes out.

Writing and packaging
The paper has to meet the [ARR call for papers](https://aclrollingreview.org/cfp): eight pages of content, a mandatory Limitations section, two-way anonymized, and AI use disclosed. Read the call again before D1, because its rules change between cycles.

* D1. Move to the ACL template now
Have `docs/paper/build_main.py` emit LaTeX tables and macros, so numbers still come from saved results. Remove the name, entry number, advisor line and any identifying path. Link an anonymized copy of the repository.
* D2. Reorder the claims
Lead with the measurement. Present Proposition 1 as an observation and Theorem 2 as the classical bound it is. The contributions are the measurement across retrievers and readers, the exact source certificate with its pool requirement, the identity requirement, and the census. State the attacker's knowledge in Section 2: the target question, and nothing about the retriever or reader beyond what each attack variant needs.
* D3. Cut the abstract to four numbers
The current abstract has about twenty. Each number kept needs its denominator in the body.
* D4. Replace "registered" with what happened
Predictions were logged before each run. Say that, and give the commit hash for each one in Appendix B. Keep internal IDs such as T4-P8 out of the main text.
* D5. Write Limitations and Ethical considerations
Limitations may not introduce results. The ethics section covers three facts: nothing was written to a live index, the prose attack generated false statements about real people, and what is released (scripts and templates, not the generated articles).
* D6. Disclose AI use accurately
ARR asks for it in the Responsible NLP Checklist, with details in Acknowledgements. List what the agent did: code, experiments, drafting. The reader and judge models belong in Section 4 as method.
* D7. Package for reproduction
Release code, cached reader outputs, prompts, seeds, one command per table, and the cost table.
* D8. Red-team the PDF
A fresh agent instance with no access to the research log reviews the PDF twice with the ARR review form: once as a security reviewer, once as a retrieval reviewer. Answer every point in a response file with a fix or a rebuttal.

Order and cut line
Work in this order. Tasks in one step can run in parallel.

1. A1 to A4, and D1.
2. C1 and C4, which need no compute, while the vectors for B1 download.
3. B1, B2 and B3.
4. B5, B6, B7, then B4.
5. C2 and C3, then D2 to D7.
6. D8, then the advisor's read.

The cut line is 20 December 2026: B1 to B3 and C1 must be finished, with their numbers in the draft. If they are not, skip the cycle that closes on 4 January 2027 ([ACL 2027 dates](https://2027.aclweb.org/)) and submit to the next ARR cycle. A thin submission costs a review round and gains nothing.
B8 and any new idea stay out until the definition of done below is met.
Human steps and definition of done
Six steps are not the agent's to take.

* Service contributor. Since October 2026, ARR guarantees review only for submissions that bring a qualified service contributor, registered within 48 hours after the deadline. Check now who on the author list qualifies.
* Authorship and sign-off. Settle the author list with the advisor, who reads the full draft before submission.
* Hand labels for C3. Two people label the 200 items. No model labels them.
* Preprint. ARR has no anonymity period, but it gives anonymous submissions priority when borderline and access to some awards. Decide whether a public timestamp is worth more.
* Spending. Approve the reader budget before B2 and B3 run.
* Owning the content. Krishna reads every proof and regenerates every table once, and can explain each without the agent.

The paper is ready to submit when all of these hold:

* Every number in the abstract has n of at least 100 and an interval.
* The main result holds for two first-stage retrievers plus a reranker and for three readers, or the paper says exactly where it does not.
* One vote per source survives a 150-chunk document, and the pool requirement is stated.
* The audit table from C1 supports the introduction's framing sentence.
* `refs_audit.md` has no open rows.
* The judge is validated against human labels.
* The PDF meets the ARR call: eight pages, Limitations, anonymized, AI use disclosed.
* Every red-team point has a fix or a rebuttal, and the advisor has read the draft.

Sources

* [ARR call for papers](https://aclrollingreview.org/cfp): page limit, Limitations, AI disclosure, preprint policy, service contributor.
* [ACL 2027](https://2027.aclweb.org/): ARR submission deadline of 4 January 2027.
* [Contriever README](https://www.github.com/facebookresearch/contriever) and the [wiki_dpr dataset card](https://huggingface.co/datasets/wiki_dpr/blob/main/README.md): published passage vectors and the row count.
* Paper details come from the "One Document, Many Votes" draft, the BTP technical report and the parked note shared on 22 November 2026.
