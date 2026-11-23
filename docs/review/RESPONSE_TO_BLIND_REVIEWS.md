# Response to the two blind reviews (24 November 2026)

Each point from `blind_review_security.md` (S) and `blind_review_retrieval.md` (R) is listed with what happened to it. "Fixed" means the change is already in `docs/paper/acl/main.tex`. "E1" to "E8" are the experiments in `AGENT_BRIEF_2026-11-24.md`. Nothing here is a rebuttal that needs no action: where the reviewers were right about the text, the text changed, and where they asked for evidence, a run is planned.

## Main weaknesses

| Point | What the reviewer said | Status |
|---|---|---|
| S1, R4 | The headline is about a voter and a run-time check that RobustRAG does not ship; keyword aggregation resists better | **Fixed** in wording: the check is described as ours, majority voting as RobustRAG's warm-up aggregator for multiple-choice questions, and the keyword numbers at five and ten chunks are in the main text. **E1** runs the released keyword and decoding aggregation. |
| S2 | The attack is outside the certified model, and title, abstract and conclusion read as a break | **Fixed.** The introduction says the document-level attacker is outside the stated threat model and the certificate is not wrong about it. The single-passage result under min-max scaling is inside the model and is now the second headline. Cap denominators are in the appendix. |
| R1 | The headline is close to a pigeonhole fact; per-source zeros are unit tests of the theorem | **Fixed** in framing: Section 3 says this is counting and that what is measured is whether planted chunks outrank clean ones and the reader repeats them. Per-source zeros are described as agreement with the proposition. Where the premise fails is **E3**. |
| S3, R2 | Attacker knowledge is understated: exact sub-question, chunk length, reader-derived targets | **Fixed** in the threat model and limitations. **E3** removes the knowledge. |
| R2 | Gold decompositions, gold bridge on hop 2, low clean accuracy, no concatenated-context baseline | Gold sub-questions and the reference first-hop answer are now **stated** in Section 4. The baseline is a small task in the brief. **E1** adds single-hop NQ. |
| S4, R6 | Articles are not publishers; the repair relocates the problem | **Fixed** in Section 6 and the limitations: the results show the certificate given an identity layer and do not provide one. |
| S4, R5 | The reranker guarantee is unproven; "full ranking" is undefined for Contriever's top 200 | **Fixed** in wording: observation up to ten chunks, guarantee for one chunk. **E4** builds a first stage that returns sources. |
| R5 | Rank-fusion counts are existence proofs; "breaks outright" overstates them; parameters unstated; Bruch et al. uncited | **Fixed**: "small but real", parameters in the new fusion appendix, Bruch et al. cited, and the min-max result is now given as a rate for one chunk. **E2** adds intervals and scale. |
| S5 | No new theory; Deep Partition Aggregation and user-level privacy uncited | The source certificate and the 2f + 1 bound are now propositions, and the exact limit is the only theorem. The citations are in the brief's list to open and add. |
| S6, R3 | "Certified" is under-specified; vote grouping uses gold aliases; reader noise | **Fixed**: a hop is certified when the correct answer holds the certificate, and the grouping rule and its use of aliases are stated. Certified-but-wrong counts and fresh-read survival are small tasks in the brief. |
| S7, R7 | Census: unvalidated judge, lexical candidate rule, articles not independent, memory-inclusive figure in the abstract | Census numbers are **out of the abstract**, and the text says estimates, not bounds, and that distinct articles are not always independent. **E7** is the validation. |
| S8, R8 | No intervals in the main table, hops cluster within questions, non-random sample, the f + 1 prediction that failed is hidden | The failed C2-P1 figure is now **in the appendix**. Intervals and sampling are **E5**. |
| S9 | One corpus, one chunk size | **Stated** in the limitations. **E6**, and setting B of **E1** (web-search files). |

## Mathematics (S, section 4)

| Point | Status |
|---|---|
| Observation 1: needs m <= k; "depends only on m and k" is false below the thresholds; (a) should say any answer other than u | **Fixed.** |
| Theorem 1: u must range over answers with no clean vote; P is simply the first min(L, k - f) sources; "full ranking" is an implementation requirement | **Fixed.** The requirement is now the definition of insertion stability. |
| Theorem 1 assumes deterministic votes | Small task in the brief. |
| Theorem 2: insertion case should remove min(f, s) supporters; "cannot certify" should be "must abstain" | **Fixed.** |
| Theorem 2: under edits an unblockable check needs 4f + 1 sources, and the text says "three" without restricting to insertion | **Fixed** in the appendix and in Section 7 ("under insertion"). To be enumerated in `verify_theory.py`. |

## Consistency and definitions

| Point | Status |
|---|---|
| "Does not query the reader" against reader-derived targets | **Fixed.** |
| "In top k", "Clean answer correct", "eligible", the first cross-encoder, the writer model, pair order | **Fixed.** |
| "Reports all of them" against gaps in prediction IDs | Reworded to the 69 predictions of the reported experiments, with the three pending census predictions named. Full ledger is in section 0 of the brief. |
| The run-time check's 0.2% and 0.7% look like a soundness failure | **Fixed**: these are hops where the clean pipeline already gave the planted answer. |
| The f + 1 rule's targets come from the reader's own wrong answers | **Fixed** in the appendix. |
| 4.7 and 2.3 appear as both "edits, per source" and "undeniable" | **Fixed**: the appendix says they coincide because both need a margin above 2f. |
| "A hop certified per passage was never certified per source" | **Fixed.** |
| Forged-title denominators, A1-P1's 150 against 100 chunks, the k = 50 denominators, Table 7's coverage, T2-P7, T4-P6, undefined terms in the prediction tables | Small tasks in the brief. |

## Writing

| Point | Status |
|---|---|
| Sentences overloaded with number pairs; Sections 5 to 7 read as a results log | Rewritten. The body now quotes fewer pairs and leaves the rest in tables. |
| Page 1 uses terms before defining them, and names no defense | The abstract now says isolate-then-vote aggregation and "run-time form of the certificate". An overview table is on page 2. |
| Needs an overview figure and a running example with real vote lists | In the brief (writing). |
| Cuts: Theorem 2's proof, "Which row applies", closed-book, web search, prediction tables | Done, except the prediction tables, which stay in the appendix. |

## Ethics, anonymity, policy

| Point | Status |
|---|---|
| Acknowledgements heading in a review version | **Fixed**: the section is "Use of AI assistants". |
| "Independent judge" from the same vendor as the reader | **Fixed**: "a separate judge model". |
| Commit hashes in the prediction tables | Decision for Krishna (brief, section 5). |
| No anonymized repository link | In the brief (writing). |
| The paper does not say what a human verified | Decision for Krishna. The statement should say it once it is true. |
