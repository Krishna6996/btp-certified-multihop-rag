# ARR review: "One Document, Many Votes: What Certified RAG Requires of the Retrieval Pipeline"

Reviewer expertise: information retrieval, retrieval-augmented generation, multi-hop QA.

## 1. Paper summary

The paper asks whether certificates for isolate-then-aggregate RAG defenses survive the pipeline that builds the retrieved list. These certificates are proved for a fixed list of k retrieved passages, of which an attacker inserts at most f. The setting is 300 MuSiQue and 300 2WikiMultihopQA two-hop questions over the 21M-passage DPR Wikipedia index. There are nine retrieval pipelines: BM25, exact Contriever, two cross-encoder rerankers, reciprocal rank fusion (RRF), per-query min-max fusion, and a new fusion with standardization constants fixed globally in advance. There are three readers: Claude Sonnet 5, Ministral 3 8B and Qwen3 8B. The paper reports three main results.

(i) Ingestion cuts a document into 100-word chunks, and each chunk votes. Under BM25 with plurality voting, one five-chunk template document therefore changes 93.2% and 100.0% of the hops certified at f = 1, k = 10. From seven chunks on, the authors' run-time check W - U > 2f certifies the attacker's answer.

(ii) Counting one vote per source restores the certificate when the pipeline is "insertion-stable" (Proposition 1). Fixed candidate pools, RRF and per-query min-max normalization violate this property. Min-max does so with a single planted passage, changing 8.6% and 9.1% of certified answers. Fixed-constant fusion shows no violations and no loss in answer recall.

(iii) A condition based on the longest common subsequence (Theorem 2) characterizes when any answer-neutral aggregator over ranked source votes can certify an answer. On real lists this limit stays within 1.0 point of a simple count: whether at least f + 1 supporting sources were retrieved. An LLM-judged corpus census suggests the corpus holds much more support than retrieval returns.

Twenty-two appendices add:
- open-reader replications on 9,082 hops;
- RobustRAG's released aggregators;
- attack documents written as prose;
- the benchmarks' own closed paragraph pools;
- a system that writes its own sub-questions;
- a log of 109 pre-registered predictions, of which 89 held.

## 2. Strengths

- **A real gap, turned into a checkable property.** List-level certificates say nothing about chunking, candidate pools or fusion. The paper turns this gap into a pipeline property (Definition 1, p. 5, l. 380-385) and proves cleanly that per-source voting keeps the passage certificate under it (Proposition 1; proof in Appendix B).
- **The min-max result is the most useful finding.**
  - A single planted passage, inside the certificate's own budget, breaks 8.6% and 9.1% of certified answers (Table 2).
  - In a registered open-reader test over 9,082 hops, it breaks 6.3% [5.6, 7.2] of hops certified at k = 10 (Table 20).
  - OpenSearch's lower-bound mode (2.2%) and clip mode (0.0%) are measured too.
  - Anyone running hybrid search can act on this directly.
- **A realistic retrieval setting with many robustness checks.** The setting is a 21M-passage index, exact dense search, two cross-encoders and five hybrid pipelines. The checks include:
  - three readers;
  - full eligible sets with question-level bootstrap intervals (Appendix J, Table 14);
  - prose documents (Appendix S);
  - closed paragraph pools (Appendix R, Table 23);
  - a self-decomposing system with attackers that do not know its sub-questions (Appendix Q, Table 22);
  - budgets f = 2 and 3 (Table 10);
  - RobustRAG's released code at both published thresholds (Tables 17-18).
- **The theory is correct as far as I checked.** This covers Proposition 1, both directions of Theorem 2 including the construction of the certifying aggregator, Corollary 3, and Propositions 4-6. The robust / attested / undeniable distinction (p. 7, l. 503-527) is clarifying. The lookahead test of Proposition 5 is a simple, sound run-time check that a deployment can actually run.
- **Unusually transparent reporting.**
  - Failed predictions are listed (Tables 5-7).
  - Code-audit defects and their effects are disclosed (p. 13, l. 1075-1083).
  - The closest prior idea is credited plainly (p. 8, l. 636-640).
  - Appendix L documents three discrepancies between RobustRAG's released decoding code and its paper (p. 18, l. 1233-1241), which is a service to the community.

## 3. Weaknesses (most serious first)

**W1. The fixed-constant fusion claim does not hold for the pipeline that was actually run.**

The claims:
- Contribution 2 says such a fusion "satisfies" insertion stability (p. 2, l. 117-119).
- The abstract says it "restores the guarantee at no cost in retrieval quality" (p. 1, l. 26-28).
- The conclusion credits "counting sources from the full ranking, with scores fixed in advance" (p. 8, l. 675-679).

The implementation:
- Every hybrid pipeline draws its candidates from the BM25 top 100 and the Contriever top 100 (p. 3, l. 250-251; p. 19, l. 1263-1264).
- The +BGE variant reranks the fused top 100 (p. 19, l. 1276-1277).

Why this breaks the claim:
- The paper's own "Candidate pools" argument applies (p. 6, l. 411-418). A document long enough to fill the BM25 top 100 removes every clean passage that was a candidate only through BM25.
- A clean source can then disappear, or vote through a different passage. Definition 1 forbids both.
- The fused score is a function of the query and the passage. The candidate set is not.
- The Limitations already concede that reranking over a passage pool is guaranteed for one chunk only (p. 9, l. 726-730).

The evidence:
- The paper offers "no hop ... changed in any of 120 settings of depth, document type and length" (p. 6, l. 462-465), without stating the lengths.
- The registered tests of this fusion (B1e-P1, B1e-P2 and B1e-P4 in Table 6; RE2-P2 in Table 7) point to one to ten chunks. In that range the pool argument is never exercised.

The "no cost" half has its own gaps:
- It rests only on answer-string recall@10 and end-to-end accuracy on 600 hops per dataset (p. 6, l. 465-468).
- The constants were fitted on 333,741 candidate pairs whose queries are not stated (p. 19, l. 1274-1276).
- Fixed constants cannot adapt to how BM25's score scale grows with query length, which is the main reason per-query normalization is used.

**W2. Several headline statements contradict the paper's own tables, and appendix content cited from the body is missing.** Each item is small, but together they make it hard to tell which numbers are current.

- Contribution 1 (p. 2, l. 105-111) claims a five-chunk document changes "at least 84.5% ... in every combination of pipeline, reader and dataset that we ran", and that ten chunks pass the run-time check on "at least 81.7%". The tables disagree:
  - Table 2's own NQ rows give 72.8% (Ministral) and 80.1% (Qwen) at five chunks.
  - The same Ministral row gives 80.1% certified for the attacker at ten chunks.
  - Table 14 gives 84.2% and 83.4% on NQ, and Table 17 gives 76.5%.
- "In every row of Table 2 a five-chunk document changes more than four fifths of the certified hops" (p. 4, l. 328-330) is false for the NQ/Ministral row (72.8%).
- "The strongest stack we built" is said to be rank fusion + BGE (p. 4, l. 330-333). In the same table, fixed-constant fusion + BGE has higher Found and Acc. (79.3/77.5 and 40.0/40.3).
- The Limitations say all eligible MuSiQue questions hold "at most 69" with both hops certified (p. 9, l. 744-746). Appendix J gives 68 and 62 for MuSiQue; the 69 belongs to 2WikiMultihopQA (p. 17, l. 1186-1189).
- Prediction accounting does not add up. The log holds 130 identified predictions and 109 are reported. The text accounts for only 9 of the other 21 (three pending human validation, six from two unreported experiments; p. 13, l. 1126-1138), so twelve are unexplained.
- The body says each prediction was logged "before each run" (p. 4, l. 296-299). Appendix C says that for 17 of the first 23, only the log's own timestamp supports this (p. 13, l. 1070-1074).
- Appendices are missing content:
  - Appendices F, H and I are headings with no text; G has two lines and E has one sentence (p. 17, l. 1148-1161). The body still sends readers there (l. 325-326, 335-336, 340, 363).
  - Nine appendix tables (10, 11, 12, 13, 16, 19, 20, 24 and 26) are never cited in the text.
  - Appendix E's k = 5 figure (77.2%) has no table. The failed k = 5 prediction B1d-P2 (lowest 62.3%, Table 6) is not discussed.
  - Appendix Q's "66.0% to 93.0%" (p. 21, l. 1362-1363) and "70.1% to 94.6%" at k = 20 (l. 1371-1372) appear in no table.

**W3. The headline attack numbers are largely fixed by construction, and the realism checks sit in an appendix with weaker readers.**

- Observation 1(a) (p. 3, l. 208-213) says that with m = ceil(k/2) = 5 planted chunks above the clean list, the certified answer cannot stay the strict winner.
- Table 9 shows that under BM25, all ten chunks of a ten-chunk document reach the top k on every certified hop, at k = 10, 20 and 50 ("In top k" = 100.0).
- So the abstract's 93.2% and 100.0% (p. 1, l. 13-15) is essentially the reader's rate of not abstaining on template chunks; Figure 2's caption gives 4.2% abstention. The paper says as much (p. 3, l. 223-226), but the abstract presents the number as a finding and does not say BM25.

Why the planted chunks outrank everything is itself the attacker-favorable part:
- The attacker builds its templates from the exact sub-question the system queries with (p. 3, l. 188-191; Appendix A). For many hops that is a relation string such as "Woolhampton, located in the administrative territorial entity" (Figure 1).
- Each 100-word chunk repeats the entity and relation terms in about ten template sentences.
- BM25 statistics are frozen (p. 4, l. 287-290).

The checks that matter are a system that writes its own sub-questions and attackers that never see them (Appendix Q, Table 22). They are run only with BM25 and the two 8B readers, and the effect does shrink. For example, Qwen on MuSiQue falls from 95.1% to 71.4% at five chunks when the attacker writes in its own words.

**W4. The headline aggregator is the authors' own construction, and the published defense is under-tested.**

- The main object is plurality voting over free-form short answers, plus a run-time check the authors designed (p. 2, l. 131-152; p. 9, l. 687-691). For free-form answers, RobustRAG proposes keyword and decoding aggregation instead.
- Keyword aggregation is far more resistant:
  - At k = 10, five chunks cost 42.9% and 48.6% (Table 16).
  - At k = 20, ten chunks cost 31.6% and 34.5%, against 94.7% and 100.0% for plurality (p. 17, l. 1193-1196).
  - "We did not test documents longer than ten chunks against it" (l. 1196-1197).
- None of ReliabilityRAG, RAGSentinel or PRA-RAG was run (p. 9, l. 696-697).

The title and abstract speak about certified RAG in general.

**W5. The multi-hop framing is thin.**

- Each hop is retrieved with the dataset's gold sub-question, and the second hop receives the reference first-hop answer (p. 3, l. 235-240).
- The main experiments are therefore 1,200 independent single-hop retrievals per pipeline. A "certified question" (p. 3, l. 177-179) is the conjunction of two hop certificates that both rely on the gold bridge.
- What makes multi-hop RAG different is that an attack on hop 1 rewrites hop 2's query. That appears only in Appendix G (42 and 55 questions, BM25, Claude; Table 11) and Appendix Q (BM25, open readers).
- No iterative pipeline in the IRCoT or self-ask style is evaluated, so the paper says little that is specific to multi-hop QA.

**W6. The novelty margin is moderate, and the exact limit claims more than it delivers.**

What is credited to others or already known:
- The unit mismatch and per-source voting are credited to Pandey et al. (p. 8, l. 627-640).
- The 2f + 1 threshold is classical (p. 8, l. 637-638; p. 11, l. 971-973).
- Observation 1 is counting (p. 3, l. 223).
- Bounding how many votes one attack unit can reach is long established in certified defenses: derandomized smoothing against patches, and partition-and-vote defenses against poisoning. This history is not discussed.

What Theorem 2 adds in practice:
- The theorem is new. But on all 36 lists it falls within 1.0 point of Corollary 3's count (p. 7, l. 577-583), so its practical message is "retrieve f + 1 independent supporting sources".
- The abstract presents it as characterizing "exactly what any aggregator without prior knowledge can certify" (p. 1, l. 28-31). It covers only aggregators that observe the ordered answers and nothing else.

**W7. The insertion-stability analysis covers only part of a modern pipeline.**

- Contriever search here is exact (p. 3, l. 245-246). Deployed dense retrieval uses approximate nearest-neighbor (ANN) indexes such as HNSW. Inserting vectors rewires the graph and can change which clean neighbors are returned.
- Listwise LLM rerankers score each candidate in the context of the others, so they are list-dependent by design.
- Maximal marginal relevance (MMR), which Table 24 uses as a defense, is itself list-dependent.
- Lucene-style engines update BM25 statistics per shard as documents arrive. The paper tests live statistics once (6/180 and 5/147 reorderings, p. 6, l. 470-474) and recommends frozen statistics without saying how a deployment would obtain them.

A section titled "What the pipeline has to guarantee" should at least say which of these common components meet Definition 1.

**W8. The per-source repair assumes an identity layer that the studied corpus does not have.**

- The paper states that an openly editable encyclopedia is one publisher, and that its per-article results "do not show that articles provide one" (p. 6, l. 487-492).
- Nothing is measured in a setting where source identity means something.
- Appendix V shows that on RobustRAG's own web data, two passages from one site occur on 54-88% of queries (Table 26). Voting once per site there would show what the repair costs in a unit an attacker might actually control.

**W9. Several measurements depend on choices that favor the correct answer, or rest on unvalidated judges.**

Answer matching is asymmetric:
- Correct votes are matched against dataset aliases (p. 4, l. 262-264), which a deployed system cannot do (p. 9, l. 720-722).
- Differently worded wrong answers are not grouped into one rival (Table 13 caption).
- Both choices inflate correct-answer margins and certified counts (Tables 2-4, 10, 19).
- Splitting rival votes also lowers rival counts, which mechanically pushes Theorem 2's limit toward the count. That may explain part of the "within 1.0 point" result.

LLM judges carry key steps:
- Planted answers are screened by an LLM judge (p. 4, l. 280-283), and the code audit found earlier targets that were the correct answer in another form (p. 13, l. 1079-1081).
- The census supports the claim that "what holds certified RAG back ... is mainly how much independent evidence retrieval returns" (p. 1, l. 34-36; p. 8, l. 605-610). But it counts articles from which the reader gets the right answer, "which includes answers from the model's memory" (p. 22, l. 1422-1424).
- The census judge is "not yet validated against human labels" (p. 8, l. 611-613).
- No retrieval intervention tests the bottleneck claim.

**W10. Reporting and presentation.**

- The main tables (2, 3, 4, 9, 12-14) give point estimates without intervals.
- Some zeros hold by construction: stable rankers with frozen statistics, where Proposition 1 guarantees them. Others are empirical: pooled, fused or reranked pipelines beyond one chunk. The tables put both side by side without distinguishing them.
- Paired numbers change meaning despite "Paired numbers give MuSiQue first" (p. 3, l. 240-241). Lines 339-341 pair Ministral/Qwen, and l. 353-355 pair keyword/decoding.
- "Five-window document" (p. 5, l. 367) is undefined.
- Table 23 labels the datasets "mu" and "tw".
- Three pages of prediction tables (pp. 14-16) take space while method appendices are empty.

## 4. Comments, suggestions and questions for the authors

**Abstract and framing**

- **p. 1, l. 12-15.** Say "under BM25 with plurality voting", and give the keyword-aggregation figure for the same document (42.9% and 48.6%, Table 16) alongside.
- **p. 1, l. 28-31; p. 7, l. 528-548; p. 7, l. 564-568.** Scope "any aggregator without prior knowledge" to "any answer-neutral aggregator that observes only the ranked answers, one per source".
  - The certifying rule may be tailored to the clean list c, so the limit depends entirely on what the rule is allowed to observe.
  - Suppose it also saw source identifiers (which your own setting assumes are unforgeable), retrieval scores or passage text. A rule tailored to c could then pick out c's entries directly, and the per-list bound would become far weaker or vacuous.
  - Please justify the votes-only model, or state a uniform version in which one aggregator must serve all lists. Proposition 6 already gives the count for rank-blind rules.
- **p. 2, Table 1 (Voting row) and p. 8, l. 590-592.** "No prior-free rule could certify more than 21.7% and 11.7%" needs scoping.
  - It holds only at k = 10, and for a different pipeline on each dataset.
  - The MuSiQue figure comes from rank fusion + BGE, which Table 3 marks as not insertion-stable.
  - At k = 20 the limit is 27.3% and 16.7% (Table 4).

**Setup and data**

- **p. 3, l. 172-179 and l. 235-240.** State in the body that hop 2 is queried with the gold bridge. Clarify whether "Acc." in Table 2 and "Clean acc." in Table 9 ("end to end") chain the system's own first answer.
- **p. 3, l. 228-233.** Why take MuSiQue's first 300 questions in file order but a random 300 for 2WikiMultihopQA? Appendix J checks the effect of file order with the open readers only.
- **p. 3, l. 243-246.** Which Contriever checkpoint did you use: unsupervised, or tuned on MS MARCO?
  - With an exact top 200, collecting sources from Contriever is itself a 200-passage pool. Is that why per-source Contriever was tested only up to ten chunks (p. 6, l. 409-410)?
  - How deep was the Contriever ranking behind "the first 100 distinct sources" in Appendix P?
  - A stronger supervised dense retriever would be more representative. Contriever's Found (58.0) is below BM25's (66.3) here.
- **p. 4, l. 262-264 and Table 13 caption.** Recompute Tables 2-4 under symmetric matching: cluster rival answers the same way correct answers are grouped (for example, with the judge), and match correct answers without dataset aliases.
- **p. 4, l. 280-283.** Have humans check a random sample of planted answers to confirm they are wrong. The code audit found targets that were the correct answer in another form (p. 13, l. 1079-1081).
- **p. 4, l. 296-299 and p. 13, l. 1126-1138.** Account for the twelve unexplained predictions. Also explain T4-P4's first-run failure (2 of 230 per-source hops changed at k = 50, Table 5), since it bears directly on the repair.
- **p. 5, l. 364-371.** Define "window". The prose writer is the reader model itself. Using a different writer would rule out the reader favoring its own phrasing.

**Pipeline results**

- **p. 6, l. 411-418.** The pool result is all or nothing: 20 chunks change none, 100 chunks change all. Plot the change rate against document length between 20 and 100 chunks, and relate the threshold to the number of distinct clean sources in the pool.
- **p. 6, l. 441-447 and Table 2.** Under min-max fusion, ten chunks change fewer per-source hops (14 and 12) than one chunk does (15 and 15). Why?
- **p. 6, l. 441-455 and p. 20, l. 1306-1310.** The planted answer won only 27 of the 224 hops that changed under min-max, and it was never certified. Most changes are a certified answer losing its strict lead. Please say this in the abstract and Section 6: the certificate is violated, but mostly through denial rather than takeover.
- **p. 6, l. 456-468 and p. 19, l. 1272-1276.** Fixed-constant fusion needs more support.
  - Which queries produced the 333,741 candidate pairs?
  - Report retrieval quality with standard metrics (nDCG@10, MRR), and on held-out query sets of different lengths.
  - To make the fusion provably insertion-stable, compute the exact top k under F with a threshold algorithm over the two sorted lists (Fagin et al.), instead of fixed top-100 pools.
  - Alternatively, use pools of sources together with the last-candidate check.
- **p. 6, l. 475-478.** Bruch et al. (2023) also analyze a theoretical min-max normalization that fixes the lower bound in advance but keeps the per-query maximum. Your lower-bound result (2.2%, Table 20) bears directly on it, so please discuss it.
- **p. 6, l. 479-492 and Table 26.** Evaluate per-site voting on RobustRAG's web retrieval files or on MS MARCO. That would show the coverage cost of counting sources in a unit an attacker might actually control.

**Theory and census**

- **p. 7, l. 503-527.** A small table defining robust, attested and undeniable, with each condition and the number of sources it needs under insertion and under edits, would make Section 7 easier to follow.
- **p. 7, l. 539-548 and Table 3.** Theorem 2 is exact only for insertion-stable pipelines.
  - These pipelines are stable only up to the pool slack: the reranked pipelines over passage pools, both fixed-constant fusions (top-100 lists), and Contriever (top 200).
  - Their "Limit" entries are therefore also upper bounds for long documents, not just the rank-fusion rows marked with a dagger.
- **p. 8, l. 593-613 and p. 22, l. 1416-1435.** Strengthen the census and the bottleneck claim.
  - Make the grounded estimate (44.7% and 25.0%) the primary number.
  - Validate the judge on a labeled sample.
  - Test the bottleneck claim directly, for instance with per-source deduplication at k = 50, multi-query retrieval, or reranking for source diversity, and report how certified coverage moves.

**Consistency, missing material and presentation**

- **p. 9, l. 744-746 vs. p. 17, l. 1186-1189.** Reconcile 69 vs. 68.
- **p. 17, l. 1148-1161.** Fill in Appendices E-I and cite Tables 10-13 from them. Add a k = 5 table and discuss B1d-P2.
- **p. 21, l. 1360-1373.** Add to Table 22 the run-time certification rate for the own-words attacker and the k = 20 results.
- **Table 24 (p. 26).** MMR chooses each passage based on those already selected. It therefore violates insertion stability and cannot be combined with a per-source certificate. Please say so.
- **Tables 2-4, 9 and 12-14.**
  - Add Wilson intervals.
  - For "0 of n" results, give the one-sided 95% upper bound.
  - Mark which zeros follow from Proposition 1 by construction.
- **p. 9, l. 761-775.** The AI-use statement says an agent built every table and drafted the text. I do not count the disclosure against the paper. But the inconsistencies in W2 are the kind a careful human line-by-line check of the body against the tables would catch. Please do that before resubmission.

## 5. Missing references

**Certified defenses where one attack unit reaches many votes**

- **Levine and Feizi, "(De)Randomized Smoothing for Certifiable Defense against Patch Attacks", NeurIPS 2020.** One adversarial patch touches several band votes, and the certificate bounds how many votes one unit can reach. This is the same accounting as "a cap of c chunks per source gives a guarantee only at budget cf" (p. 6, l. 500-501; Appendix S).
- **Levine and Feizi, "Deep Partition Aggregation: Provable Defense against General Poisoning Attacks", ICLR 2021; Jia, Cao and Gong, "Intrinsic Certified Robustness of Bagging against Data Poisoning Attacks", AAAI 2021.** In the poisoning literature, each training item is assigned to exactly one voter by a rule fixed in advance. That is the analogue of "assign identifiers at ingestion, one vote per source".

**Attacks on retrieval corpora**

- **Zhong et al., "Poisoning Retrieval Corpora by Injecting Adversarial Passages", EMNLP 2023.** It poisons dense retrievers over a Wikipedia passage index, which bears directly on how often planted chunks outrank clean ones under Contriever.
- **Shafran, Schuster and Shmatikov, "Machine Against the RAG: Jamming Retrieval-Augmented Generation with Blocker Documents", USENIX Security 2025.** It studies availability attacks that force abstention. That matters here because most min-max changes are a lost lead rather than a takeover (p. 20, l. 1306-1310), and because attestation can be blocked (p. 7, l. 514-515).
- **Gyongyi and Garcia-Molina, "Web Spam Taxonomy", AIRWeb 2005.** Repeating terms to inflate lexical scores is how the templates (Appendix A) win under BM25. Spam and quality filters are a natural baseline next to near-duplicate filtering and MMR.
- **Zhou et al., "TrustRAG", 2025.** It detects groups of similar injected texts by clustering, a natural non-certified baseline against many near-identical chunks from one document.

**Score fusion and candidate generation**

- **Fox and Shaw, "Combination of Multiple Searches", TREC-2, 1994; Montague and Aslam, "Relevance Score Normalization for Metasearch", CIKM 2001.** These are the classic sources for CombSUM and for min-max and z-score normalization. Fixed-constant fusion is a global z-score and should be placed against them.
- **Fagin, Lotem and Naor, "Optimal Aggregation Algorithms for Middleware", JCSS 2003.** Threshold algorithms return the exact top k of a summed score without a fixed candidate pool. That is what fixed-constant fusion needs to be insertion-stable for documents of any length (W1).

**Passage-to-document scoring and source dependence**

- **Callan, "Passage-Level Evidence in Document Retrieval", SIGIR 1994; Dai and Callan, "Deeper Text Understanding for IR with Contextual Neural Language Modeling", SIGIR 2019.** Letting each source vote through its best-ranked chunk is MaxP document scoring. Search engines' host crowding and field collapsing already group results by source at the index.
- **Yin, Han and Yu, "Truth Discovery with Multiple Conflicting Information Providers on the Web", TKDE 2008; Dong, Berti-Equille and Srivastava, "Integrating Conflicting Data: The Role of Source Dependence", PVLDB 2009.** These works count independent sources when sources copy each other, which is the limitation acknowledged at p. 9, l. 722-725.

**Methods used without citation**

- **Carbonell and Goldstein, SIGIR 1998 (MMR); Broder, "On the Resemblance and Containment of Documents", 1997 (shingling).** Both methods are used in Appendix S and Table 24 without citation.

**Pipeline components that are not insertion-stable**

- **Malkov and Yashunin, HNSW, TPAMI 2020; Sun et al., "Is ChatGPT Good at Search? Investigating Large Language Models as Re-Ranking Agents", EMNLP 2023.** Graph-based ANN insertion and listwise LLM reranking are standard pipeline steps that are not insertion-stable by design (W7).

**Multi-hop RAG pipelines**

- **Trivedi et al., IRCoT, ACL 2023; Press et al., "Measuring and Narrowing the Compositionality Gap in Language Models" (Self-Ask), Findings of EMNLP 2023.** These are standard multi-hop RAG pipelines in which the system writes its own sub-queries (W5).

## 6. Scores

- **Soundness: 3 (Acceptable).** The experiments are extensive and the proofs check out. However, several headline claims contradict the paper's own tables, the fixed-constant fusion claim conflicts with its pooled implementation, and appendix sections the body relies on are empty.
- **Excitement: 3 (Interesting).** Insertion stability, and min-max fusion breaking a certificate inside its own budget, will interest the robust-RAG community. But the main attack follows from counting, per-source voting is credited to prior work, and the exact limit coincides in practice with a simple count.
- **Overall assessment: 3 (Findings).** This is a careful, honest study with a sound core message. Its scope statements, multi-hop framing and novelty margin currently fit Findings better than the main conference.
- **Reviewer confidence: 4 (Quite sure).** I checked the proofs and cross-checked most numbers in the body against the appendix tables. I could not assess the many 2026 preprints that the related work leans on.

## 7. The three changes that would most raise my score

1. **Make the fixed-constant fusion claim true of the pipeline that is run.**
   - Generate candidates in a provably insertion-stable way, either the exact top k under F via a threshold algorithm or pools of sources with the last-candidate check. Otherwise, test 100- to 150-chunk documents against the current top-100 pools.
   - Report standard retrieval metrics.
   - Scope "restores the guarantee", and Theorem 2's "exact", to the pipelines that are actually insertion-stable.
2. **Reconcile every number in the body with the tables, and fill the missing appendices.**
   - Fix contribution 1's ranges and the "every row of Table 2" sentence.
   - Account for all 130 predictions.
   - Write the missing Appendix E-I text and add the Appendix Q numbers to tables.
   - Separate zeros that hold by construction from empirical ones.
3. **Move the realistic setting into the body, and test the defenses as published.**
   - Run the self-decomposing system and the question-only attacker with the Claude reader on hybrid + BGE.
   - Attack RobustRAG's keyword aggregation at k = 20 with 15- to 30-chunk documents, counting votes both per passage and per source.
   - Ideally, also run one other certified defense (for example ReliabilityRAG).

   Then the claims about certified RAG would rest on the defenses as published, not on plurality voting alone.
