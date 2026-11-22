# Audit of certified and provable RAG defenses (task C1)

Checked on 22 November 2026. Quotes are verbatim and at most 14 words. Not stated means I looked in the sections named and found nothing.

## Novelty threats

I looked for any paper that measures certified answers under an attacker who controls a multi-chunk document, or that states the passage versus document unit mismatch. The search used 37 arXiv API queries, Semantic Scholar's citation lists for RobustRAG and ReliabilityRAG (219 papers returned), a keyword scan of titles and abstracts in the 2026 ACL and EMNLP main and Findings volumes (9,571 papers), and targeted web searches. I then opened each candidate named in this file and read the sections that bear on the unit question, except where a row says abstract only. Submissions that are not public, and papers that neither cite these defenses nor use these terms, are not covered.

**Result.** I found no paper that measures certified answers under a one-document, multi-chunk attacker, so the core measurement still looks new. One paper (rank 1) does state the unit mismatch for RobustRAG, builds the per-source fix, proves the same threshold and runs a corroboration census, in a neighboring setting. The draft does not cite it, and it has to be cited and positioned before submission.

Ranked by overlap with our claim:

### 1. Certified Multi-Source Integrity for Structured Agent Actions (Pandey, Jain, Chen, Maple, Panchev)

- **Overlap:** High on framing and repair, none on the measurement.
- **Where:** UK AI Conference 2026, PMLR 348:134-147 (listed at https://proceedings.mlr.press/v348/ ); https://arxiv.org/abs/2609.34245 , 28 Sep 2026. Not cited in the draft.
- **Key line (Sec. 1, on RobustRAG):** "it counts passages, so duplicated copies inflate the budget"
- **What overlaps:** States our unit argument about RobustRAG. Gives one vote per authenticated control domain however many records an attacker emits (Sec. 2, Proposition 3; App. B Table 5 compares counting per attestation, per root and per domain). Proves N agreeing classes certify against budget k if and only if N > 2k (Proposition 2), the threshold of our Theorem 2, by an indistinguishability argument (Theorem 1, App. A). Measures how often the corroboration exists (Sec. 4: about 15% of 70,966 sanctioned entities have three or more issuing domains, and apparent third witnesses on npm and PyPI collapse to two), which is the same move as our Section 7 census. Requires unforgeable origin identifiers (Sec. 2), like our identity requirement.
- **What differs:** It certifies structured agent actions such as payments. It has no retriever, ranking, chunking or QA benchmark, and it runs no attack on a passage-level certificate.
- **What to do:** Cite in Sec. 1, 6, 7 and 8. Do not present the unit mismatch, per-source voting or the 2f + 1 threshold as new ideas. What survives: the measurement on chunked retrieval, the exact rank-aware certificate including the short-list case (Theorem 1), the forged-title result inside a retrieval pipeline, and the census on a QA corpus.

### 2. Consistency Is the Attack Surface: Detecting Coordinated Retrieval Poisoning with Embedding Geometry (CoordGuard)

- **Overlap:** Medium.
- **Where:** https://arxiv.org/abs/2610.24834 , 17 Oct 2026. Not cited in the draft.
- **Key line (Sec. 2):** "A small number of corpus edits need not remain a minority after retrieval."
- **What overlaps:** Measures RobustRAG and ReliabilityRAG on NQ as retrieved poison grows: exposure-conditional attack success of 0.228 with one poison passage, 0.519 with two and 0.591 with three (Sec. 4.2). This is the nearest empirical neighbor to our Table 1.
- **What differs:** The attacker injects three separate passages, with no chunked document. Rates are over exposed queries, not over answers that held a certificate, and the authors say the results do not contradict the certificates.
- **What to do:** Cite in Sec. 8 and say that we condition on certified hops and change the attacker's unit.

### 3. RAGShield: Detecting Numerical Claim Manipulation in Government RAG Systems (Patil)

- **Overlap:** Medium to low.
- **Where:** https://arxiv.org/abs/2604.00387 , v2, 4 Apr 2026. Not cited in the draft (task A4 adds it).
- **Key line (Sec. VII-B1):** "2+ independent source passages (different publications or different sections discussing the same value)"
- **What overlaps:** Proposition 4 bounds tolerance in compromised sources (fewer than half of k), and Definition 4 defines independence by publication channel. So it counts sources rather than passages. Its evaluation then counts different sections of one publication as independent, which is the unit slip we describe.
- **What differs:** It verifies numbers in five IRS publications. It has no certified answer and no document-level attacker on a retrieval certificate.
- **What to do:** Cite with the independence work. The remark about sections is my reading of Sec. VII-B1, so check it before using it in the paper.

### 4. SecureCollaRAG (Wang et al.)

- **Overlap:** Medium to low.
- **Where:** WWW 2026, pp. 2661-2672; https://arxiv.org/abs/2608.04366 . Already cited.
- **Key line (Sec. V-A):** "each source retrieves top-5 documents per query"
- **What overlaps:** Its budget is the fraction of malicious sources, and each source supplies several documents, so it already counts the unit we argue for, in a federated setting.
- **What differs:** Sources are a fixed set of participants. It does not address one planted document in a shared corpus, and its bound concerns accepting malicious documents, not certified answers.
- **What to do:** State this in Sec. 8 instead of listing it only as an honest-majority assumption.

### 5. Illusory Truth or Salient Anomaly? Model-Dependent Responses to Repeated Poisoned Passages in RAG-Style Contexts

- **Overlap:** Medium to low.
- **Where:** https://arxiv.org/abs/2610.41012 , 29 Oct 2026. Not cited in the draft.
- **Key line (Sec. 2, robust aggregation paragraph):** "whether several paraphrases of one source assertion are treated as distinct evidence"
- **What overlaps:** Raises the question of one source counted as several evidence items, and names RobustRAG when doing so.
- **What differs:** It uses fixed seven-document contexts with no retriever and no certificate, and it says it did not evaluate RobustRAG.
- **What to do:** Cite as concurrent motivation.

### 6. CamoDocs (Jung et al.)

- **Overlap:** Low to medium.
- **Where:** EMNLP 2026; https://arxiv.org/abs/2608.28389 . Already cited.
- **Key line (Sec. 4.2):** "is violated by both PoisonedRAG and CamoDocs"
- **What overlaps:** Observes that RobustRAG's fewer-than-k/2 assumption fails in its evaluation.
- **What differs:** The cause is ten injected documents per query. It reports attack success and does not look at certified answers.
- **What to do:** Reword as in refs_audit.md, Fix 3.

### 7. Coverage Is Not Containment (Pathak and Sharma)

- **Overlap:** Low.
- **Where:** https://arxiv.org/abs/2608.16044 . Already cited.
- **Key line (Sec. II):** "rest on a minority assumption that our coordinated attack violates by design"
- **What overlaps:** Says the same of RobustRAG-style aggregation, with ten coordinated documents taking all ten slots.
- **What differs:** Its budget is in whole documents, each occupying one slot, and it measures no certificate.
- **What to do:** Keep as cited.

### 8. The Corroboration Illusion: When More News Makes LLM Forecasts Less True

- **Overlap:** Low.
- **Where:** https://arxiv.org/abs/2609.22246 , 5 Sep 2026. Not cited in the draft.
- **Key line (Sec. VI-A):** "Source-based defenses require unforgeable provenance"
- **What overlaps:** Shows that publisher labels can be spoofed and that isolate-then-aggregate fails once poison holds the majority (Sec. VI-A, VI-B). This is the identity lesson of our forged-title result, in news forecasting.
- **What differs:** It studies forecast probabilities, with no certificates and no chunking.
- **What to do:** Cite in the identity paragraph of Sec. 6.

### 9. Chunking and slot-domination attacks: Poisoning the Neighborhood (arXiv 2610.21464), CRCP and Pereira et al. (already cited), the polymorphic Sybil benchmark (arXiv 2607.03739), and TriShieldRAG's future-work note on source-diversity quotas (already cited)

- **Overlap:** Low.
- **Where:** https://arxiv.org/abs/2610.21464 ; https://arxiv.org/abs/2607.03739 ; others in refs_audit.md.
- **Key line (Poisoning the Neighborhood, App. C):** "chunk-level indexing may provide additional retrieval units for longer documents"
- **What overlaps:** These show that chunking can weaken, preserve or slightly help an attack, or that several passages can dominate the top 10. PoisonedRAG (Sec. 6.2) also ran on the same 21,015,324-passage Wikipedia corpus we use, with five separate injected texts per question.
- **What differs:** None of them touches a certificate.
- **What to do:** Optional citations.

## Defense table

Each cell gives the section and a quote or paraphrase. Rows run from the defenses the paper cites to the others I found.

| Defense | Retrieval source in experiments | Are retrieved items chunks of longer documents? | Budget unit in the theorem | Unit in the experiments | Can one document or site supply two retrieved items? |
|---|---|---|---|---|---|
| RobustRAG. SaTML 2026. https://arxiv.org/abs/2405.15556 | Sec. V-A: "For each query, we use Google Search to retrieve passages." | Not stated. Looked in Sec. II-A, V-A, App. B. Items are called passages, with no account of how they were cut from pages. | Passages. Sec. II-B: "the attacker can control a fraction of the retrieved passages". Definition 1 and Theorem 1 bound the number of injected passages. | Passages. One corrupted passage in ten by default (Sec. II-C, V-A), more in Sec. V-D. | Not stated. Looked in Sec. II-B, V-A, App. B. Its web example reasons about sites and passages as one count: "an attacker may launch malicious websites" (Sec. II-B). |
| ReliabilityRAG. NeurIPS 2025. https://arxiv.org/abs/2509.23519 | Google Search, reranked. App. C.1: "we initially retrieve only the search result snippets displayed on the first page". | Search snippets, not chunks from an ingestion step (App. C.1). Whether two snippets can share a page is not stated. | Documents. Sec. 3.2 Theorem 1: at most k/5 corrupted retrieved documents, holding with high probability under NLI error assumptions. | Documents. Sec. 5.1: "we simulate targeted corruption of one document at specific ranks"; more positions in Sec. 5.4 and App. C.5. | Not stated for the main runs (Sec. 2.2, 5.1, C.1). In the cleaned runs of App. C.5, slots are refilled with "rephrased version of the relevant documents", so one source can fill two positions. |
| PRA-RAG. Findings of ACL 2026. https://aclanthology.org/2026.findings-acl.1794/ | Contriever, Top-K = 8 by default, over NQ, MS-MARCO and HotpotQA (App. B.1, Table 4). The sizes are the BEIR corpora, with the MS-MARCO and HotpotQA rows swapped. | Not stated in the paper (Sec. 3.1, 6.1, B.1). The corpora are chunked: for NQ, BEIR App. D.2 says "We retain 2,681,468 passages as our corpus". MS MARCO has 8,841,823 passages from 3,563,535 web documents (its abstract). | Passages. Sec. 5 Theorems 1 and 2: any X-prime obtained by changing at most epsilon passages. | Poisoned texts. App. B.1: "20% (rounded down) of the retrieval results", so one of eight by default. | Not stated. In the BEIR NQ corpus one article supplies several items (the first six rows on Hugging Face are all from the article Minority interest), so clean retrieved items can share a source. Each poisoned text is charged separately. |
| RAGSentinel. EMNLP 2026. https://arxiv.org/abs/2608.23965 | Contriever, k = 10, over NQ, HotpotQA and MS-MARCO, 100 sampled queries each (Sec. 6.1). The corpus build is not named. | Not stated (Sec. 3, 6.1, App. C). If it uses the standard BEIR builds that its attack baseline uses, NQ and MS-MARCO items are chunks of longer pages. This is my inference. | Retrieved documents. Sec. 5.1 Assumption 1: "The poisoned documents are strictly outnumbered in the retrieved set". | Poisoned documents. One by default (Sec. 6.1), up to five in Sec. 6.2 Figure 2. | Not stated. Looked in Sec. 3, 5, 6. |
| SMSR. arXiv preprint. https://arxiv.org/abs/2606.12703 | Simulated enterprise agent memory, Sec. VII-A: "pre-seeded with 10 signed legitimate policy entries". | No. Each memory entry is one text string written by the agent (Sec. III-A). | Memory entries. Definition 2 and Theorem 2: at most t adversarial entries, of which t-prime are among the top m candidates. | Entries. t in {1, 2, 3}, m = 20, k = 5 (Sec. VII-A). | Yes for the attacker, and each write is counted. Sec. III-B: "Can inject at most t adversarially crafted entries per attack campaign". |
| SecureCollaRAG. WWW 2026. https://arxiv.org/abs/2608.04366 | NQ, HotpotQA, MediNote and Finance Alpaca, with Contriever, ClinicalBERT and FinBERT, split across sources by a Dirichlet partition (Sec. V-A). | Not stated. Looked in Sec. III-A, V-A. | Sources. Sec. III-C and Theorem 1: "when malicious sources constitute less than 50% of the total population". | Sources. Fewer than half are malicious (Sec. V-A). | Yes, by design: "each source retrieves top-5 documents per query" (Sec. V-A). The budget counts the source. |
| Certified Multi-Source Integrity (Pandey et al.). UKAI 2026, PMLR 348. https://arxiv.org/abs/2609.34245 | No retriever. Evidence is attested fields from documents and tool outputs, measured on OpenSanctions, npm and PyPI (Sec. 2, 4). | Not applicable. The unit is an attestation (Sec. 2). | Control domains. Figure 1 caption: "An adversary within budget k corrupts at most k control domains". Theorem 1, Propositions 2 and 3. | Control domains (Sec. 3, 4; App. B Table 5). | Yes. A corrupted domain may "emit arbitrarily many records" (Sec. 2), and Proposition 3 caps them at one vote. |
| RAGShield. arXiv preprint. https://arxiv.org/abs/2604.00387 | 2,742 passages from five IRS publications, plus a supplementary set mixing NQ passages (Sec. VII-A, VII-B1). | Yes. Sec. VII-B1: "Each publication is segmented into passages at natural section boundaries". | Sources per claim key. Sec. V-E Proposition 4: tolerates fewer than half of k sources compromised. Definition 4 ties independence to publication channels. | Source passages. Sec. VII-B1: "2+ independent source passages (different publications or different sections discussing the same value)". | Yes. Two sections of one publication count as two sources in the evaluation (Sec. VII-B1), which is looser than Definition 4. |
| Byzantine-Robust Federated RAG. arXiv preprint. https://arxiv.org/abs/2609.33037 | BM25 over OpenBookQA facts and 125,847 textbook passages, 16 virtual nodes (App. O.3). "Each node retrieves four passages from its own shard". | Yes for the medical tasks, which use passages from 18 textbooks (App. O.3). How they were cut is not stated. | Nodes. Sec. 2: the number of Byzantine nodes "obeys the declared integer budget A". Theorem 4.1. | Nodes, out of 16 (Sec. 5, App. O.3). | Yes within a node, which returns four passages and is charged once. Under the hash partition, passages of one book can land on several nodes (my reading of App. O.3). The paper does not discuss this. |
| MemSAD. arXiv preprint. https://arxiv.org/abs/2605.03482 | FAISS over 1,000 synthetic memory entries (Sec. 6.1). App. Q mixes in NQ passages. | No for the main corpus (Sec. 6.1). The App. Q variant uses NQ passages. | One adversarial passage. Lemma 8 gives a detection condition for a single passage, based on a similarity gap. There is no count budget. | Injected entries, 1 to 10 (App. D Table 7). | Not stated. Looked in Sec. 3, 6.1. |
| TrustRAG (blockchain committee). arXiv preprint. https://arxiv.org/abs/2608.20097 | No retrieval experiment. Sec. VIII-C: "We evaluate two parts of the system", the proofs and the committee protocol. | Not stated. Looked in Sec. IV, V, VIII. | Committee members. Theorem 3 holds "unless it corrupts the trust domain beyond the tolerated threshold". | Committee of 4 with threshold 3 (Sec. VIII-C). No poisoning run. | Not addressed. Scores are per document, and a score "reflects committee endorsement, not truth" (Sec. IV-B). |
| SAG (Provably Secure RAG). arXiv preprint. https://arxiv.org/abs/2508.01084 | Top-k chunks from an encrypted store (Sec. 3.1), on Enron, HealthCareMagic, BillSum and Fnspid (Sec. 4). | Yes. Sec. 3.1: the user "splits their private content into plaintext chunks". | No item budget. Sec. 3.3.3 proves confidentiality and integrity against an adversary who sees persistent storage. | Attack success on injected documents, with no budget in the guarantee (Sec. 4.2). | Not addressed. The proofs concern parties without keys (Sec. 3.3.3). |

Corpus evidence used above: BEIR App. D.2 (https://arxiv.org/html/2104.08663), the MS MARCO abstract (https://arxiv.org/abs/1611.09268), and the first rows of the BEIR NQ and HotpotQA corpora (https://datasets-server.huggingface.co/first-rows?dataset=BeIR/nq&config=corpus&split=corpus and the same URL with BeIR/hotpotqa). In those samples NQ has 10 distinct titles in 100 rows and HotpotQA has 100 in 100.

## Related work that is not a certified defense against corrupted retrieval

I opened these and left them out of the table, for the reason given.

- C-RAG (ICML 2024, https://arxiv.org/abs/2402.03181): certifies conformal generation risk. It has no attacker, so it has no corruption budget.
- RobustMask (https://arxiv.org/abs/2512.23307): certifies top-K ranking stability under character, word or phrase edits to a document. It says nothing about how many retrieved items an attacker holds.
- Targeted Partition Aggregation (https://arxiv.org/abs/2602.09757): certifies generation against poisoned training data, not retrieved text.
- RADAR (ICML 2026, cited): selects context by min-cut. I found no robustness certificate in the PMLR text. The theorems it invokes are max-flow min-cut and Bayes.
- Cordon-MAS (https://arxiv.org/abs/2605.26754): its certified synthesis is an architectural invariant, with no theorem or budget.
- Truthful Text Summarization (ICLR 2026, https://arxiv.org/abs/2509.25184): proves incentive properties for sources, not robustness to a bounded number of corrupted items.
- Composable Trust (https://arxiv.org/abs/2607.13149): proves a boundary on what low-trust sources can authorize, with no count of corrupted items.
- Proof-Carrying Certificates for LLM Pipelines (https://arxiv.org/abs/2605.16407, abstract only): verifies the deterministic pipeline around the model.
- A per-hop certified idea on the Lacuna site (https://lacuna.tiptreesystems.com/hypothesis/breaking-the-per-hop-honest-majority-poison-that-steers-multi-hop-retrieval-461d70c82de8de2f) is a research proposal with no results, so I do not count it as a publication.

## Verdict

**Does any published evaluation pair a chunked corpus with a passage budget? Yes.**

- **Confirmed: PRA-RAG (Findings of ACL 2026).** Its theorem counts changed passages, and it runs on the BEIR NQ corpus, whose items are passages of Wikipedia articles, with several items per article. It also runs on MS MARCO, whose passages are extracted from web documents.
- **Probable: RAGSentinel (EMNLP 2026).** It uses the same benchmark names with a budget in retrieved documents, but it does not say which corpus build it used.
- **Attack papers using a certified defense as a baseline on these corpora:** CamoDocs (App. A.1, A.4), Divide and Doubt (Sec. 5.1) and MONOLOGUE (App. D, F.6) run RobustRAG-style aggregation over the BEIR NQ corpus. They report attack success, not certificates.
- **Related case: RAGShield.** Its proposition counts sources, but its evaluation treats section-level passages of one publication as separate sources.
- **Not this case.** SecureCollaRAG, Byzantine-Robust Federated RAG and Pandey et al. count sources, nodes or control domains. RobustRAG and ReliabilityRAG use Google Search results and do not say whether two results can come from one site, which task C4 can test.

**What no paper I read does.** None plants a document that ingestion splits into several retrieved chunks against a passage-level certificate, and none reports what happens to answers that held a certificate under such an attacker.

**Consequence for the framing.** The plan's fallback sentence, that these defenses cannot be moved to chunked knowledge bases without changing the unit, is contradicted by PRA-RAG, which already ran on one. The introduction's sentence that we have not found a paper measuring the guarantee on chunked knowledge bases is too broad for the same reason. Suggested replacement, for Krishna to decide:

> Several of these defenses are already evaluated on corpora of passages cut from longer articles and web pages, PRA-RAG on NQ and MS MARCO for example, but their attackers inject separate passages, each charged to the budget. Pandey et al. (2026) point out that a passage budget can be inflated by copies, in a setting without retrieval. We have not found a paper that measures what happens to certified answers when one planted document supplies several retrieved passages.
