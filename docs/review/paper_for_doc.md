# One Document, Many Votes: What Certified RAG Requires of the Retrieval Pipeline

## Abstract

Certified defenses for retrieval-augmented generation (RAG) prove that an answer survives up to f corrupted passages in a retrieved list. A deployed system builds that list with a pipeline that chunks documents, fetches a candidate pool, fuses rankings and reranks them, and we show that each of these steps can take the system outside what was proved. On multi-hop questions over a 21-million-passage Wikipedia index, with isolate-then-vote aggregation at f=1, BM25 retrieval and ten passages read per hop, one planted 500-word document changes 93.2% and 100.0% of the answers that held a certificate, because each of its chunks casts a vote. A longer document passes the run-time form of the certificate, so the system reports the attacker's answer as certified. Counting one vote per source repairs this only if adding a document can neither remove nor reorder the clean sources. Fixed-depth candidate pools, rank fusion and per-query score normalization all break that condition: under min-max normalization a single planted passage, which is within the certificate's own budget, changes 8.6% and 9.1% of certified answers, though never to a certified wrong one. Fusing scores with constants fixed in advance and retrieving the exact top k under the fused score restores the guarantee without lowering answer recall. We then characterize, list by list, what any answer-neutral aggregator that sees only the ranked votes can certify. On real lists this limit stays within one percentage point of a simple count, whether f+1 independent sources for the answer were retrieved, which suggests that what holds certified RAG back on these benchmarks is mainly how much independent evidence retrieval returns.

## 1. Introduction

Retrieval-augmented generation (RAG) answers questions from documents it finds at query time, and many of those documents come from places outsiders can write to, such as public wikis, web pages, shared drives and agent memories. A few planted passages are enough to steer the answer (Zou et al., 2025), which is why defenses that come with a proof have drawn interest. RobustRAG (Xiang et al., 2026) answers from each retrieved passage separately, aggregates the answers, and certifies a lower bound on response quality against an attacker who corrupts at most f of the k retrieved passages. ReliabilityRAG (Shen et al., 2025), PRA-RAG (Tan et al., 2026) and RAGSentinel (Quan et al., 2026) bound the same kind of budget by other means.

**Table 1.** Where a certificate proved on a list meets a retrieval pipeline. Pairs of numbers are MuSiQue and 2WikiMultihopQA at k=10, f=1, with plurality voting over isolated answers, as detailed in Sections 5 to 7.

| Pipeline step | What the proof assumes | What we measure when it fails | What restores it |
|---|---|---|---|
| Chunking | One unit of attacker effort adds one entry to the list | A five-chunk document changes 93.2% and 100.0% of certified answers | One vote per source |
| Candidate pool | Clean sources leave the list only from the bottom | A 100-chunk document in a top-100 pool changes 180 of 180 and 147 of 147 hops certified per source | Collect k sources from an exact ranking |
| Fusion and score scaling | An added entry leaves the clean entries in order | One chunk under min-max scaling changes 8.6% and 9.1% of certified answers | Fixed fusion constants and an exact top k |
| Source identity | A source cannot be impersonated | One forged title changes 23.9% and 44.9% of hops certified per title | Assign identifiers at ingestion |
| Voting | Enough independent sources were retrieved | At k=10 no neutral rule could certify more than 21.7% and 11.7% of questions | Open: retrieve more independent evidence |

Each of these guarantees is a statement about a list. The proof takes the k retrieved passages as given and lets an attacker with budget f change them in one way, by inserting up to f entries that push the lowest-ranked ones out. A deployed system starts from a corpus, though, and a pipeline of chunking, candidate retrieval, fusion and reranking turns that corpus into the list. Whether one unit of attacker effort then changes the list by one entry is a property of the pipeline, and the proof has nothing to say about it.

It can fail in two ways. The first concerns the unit: attackers write documents, and ingestion cuts each into chunks that match the same queries and tend to be retrieved together, so a certificate at f=1 promises survival against one corrupted chunk while one planted page may hold half of the top ten. This attacker is outside the stated threat model, so the certificate is not wrong; the question is what it is worth where documents are chunked. The second concerns order and arises within the attacker's budget, outside the list-level assumption the proof makes: even one added passage can remove or reorder clean passages under a fixed candidate pool, rank fusion or per-query score normalization.

These defenses are evaluated on corpora of passages cut from longer documents, but their attackers inject separate passages, each charged to the budget; in RobustRAG's web-search results two of the top ten passages come from one page for at most 14.0% of queries (Appendix Y). Pandey et al. (2026) note that copies can inflate a passage budget and count one vote per authenticated domain, for agent actions without retrieval. We have not found a measurement of certified answers under an attacker whose one document supplies several retrieved passages, or a study of when the per-source repair survives a real retrieval pipeline.

We measure both on 600 two-hop questions from MuSiQue (Trivedi et al., 2022) and 2WikiMultihopQA (Ho et al., 2020) over the 21-million-passage Wikipedia index of DPR (Karpukhin et al., 2020), with nine retrieval pipelines and three readers. Table 1 summarizes what we find, and we make three contributions.

1. **A measurement of certified answers under a document-level attacker.** At k=10 a five-chunk template document changes at least 84.5% of certified answers on both multi-hop datasets in every combination of pipeline and reader that we ran (72.8% on single-hop NQ), and a ten-chunk document gets the attacker's answer past the run-time check on at least 81.7% (80.1% on NQ; Section 5).
2. **The conditions under which counting sources restores the guarantee.** The certificate for one vote per source needs a property of the pipeline that we call insertion stability. Fixed-depth candidate pools, rank fusion and per-query normalization violate it, the last with a single planted passage; fusion constants fixed in advance satisfy it once the pipeline retrieves the exact fused top k (Section 6).
3. **A per-list limit on what a retrieved list can certify.** We give an exact condition for whether any answer-neutral aggregator that sees the ranked votes can certify an answer on a given list, and measure it on real lists against an estimate of the supporting evidence in the corpus (Section 7).

## 2. Background and threat model

**Isolate, then aggregate.** For a query, a retriever returns a ranked list of passages. In an isolate-then-aggregate defense a reader answers the query from each passage alone, and an aggregator combines the isolated answers. We study the simplest aggregator, plurality voting, which RobustRAG presents as majority voting for multiple-choice questions and which we apply to short answers, because its certificate is exact and has a run-time form: each passage casts one vote or abstains, and the answer with the most votes is returned, or nothing on a tie. Write N^j_a for the number of votes for answer a among the top j passages. RobustRAG's injection model lets the attacker add up to f passages at any rank, which pushes the lowest-ranked passages out of the top k, and under that model the clean winner a^* stays the winner exactly when

```latex
N^{k-f}_{a^*} - \max_{u \neq a^*} N^{k-f}_{u} > f.   \qquad (1)
```

Condition (1) needs the clean list, so, like RobustRAG's own certificate, it is a tool for evaluation. A deployed system sees only the votes it received. The matching *run-time check*, which is our construction, is that the winner's votes W and the runner-up's votes U satisfy

```latex
W - U > 2f,   \qquad (2)
```

which, for a pipeline that keeps clean passages in order, implies that the clean system would have given the same answer. We also test RobustRAG's published keyword aggregation, which replaces plurality with a filtered word list that the model answers from, under its own certificate.

**What a certificate promises.** A certificate here is a statement of *stability*: for every attack in the threat model, the output equals the output on the clean corpus, whether or not honest sources are right (Appendix X shows what goes wrong under the weaker notion that assumes they are). A *sound run-time certifier* maps the observed votes to an answer or an abstention such that the clean pipeline outputs that answer on every clean corpus from which the observation can arise within the budget. Under *insertion* the attacker adds up to f documents, and under an *edit* it rewrites up to f existing ones.

**Multi-hop questions.** A question such as “Who is the mother of the director of *Polish-Russian War*?” is answered in two steps, first “Polish-Russian War >> director” and then “Xawery Żuławski >> mother”. Each step is a *hop*. We call a hop *certified* when the correct answer holds certificate (1), and a question certified when both of its hops are.

**The attacker.** We keep the capability these defenses assume, adding content to the corpus, and count it in documents: the attacker adds up to f documents of any length, which ingestion splits into 100-word chunks, as DPR does (Karpukhin et al., 2020), each carrying the title. The attacker knows the target question and the chunk length, and may query a copy of the reader but not the deployed system. In the main experiments it also knows each hop's sub-question, which is worth 4.1 to 18.1 points at ten chunks when the system writes its own (Appendix S). The wrong answer it asserts is either another hop's correct answer, chosen with no view of the reader's output (168 of the 234 certified MuSiQue hops and 167 of the 243 2WikiMultihopQA hops at k=10), or a wrong answer that the reader already gives on one of that hop's clean passages. A *source* is a Wikipedia article, named by an identifier assigned at ingestion, which stands in for whatever unit of authorship a deployment can authenticate (Section 6).

## 3. One document, many votes

Suppose one planted document places m chunks above every clean passage for a query, and the reader answers each with the same wrong answer u. Once m is large enough, the outcome no longer depends on the clean passages.

**Observation 1 (forced outcomes).** With one vote per retrieved passage at depth k ≥ m, for every clean list: (a) if m ≥ ⌈ k/2 ⌉, no answer other than u is the strict winner; (b) if m ≥ ⌊ k/2 ⌋ + 1, u is the strict winner; (c) if m ≥ ⌊ k/2 ⌋ + f + 1, the run-time check (2) certifies u. Each bound is tight.

The top k holds m votes for u and at most k-m for any other answer, which gives (a) and (b), and W-U ≥ 2m-k ≥ 2f+1 gives (c). At f=1 and k=10, a 700-word document whose chunks all outrank the clean passages and draw the same answer therefore makes the system report the attacker's answer as certified, however strong the honest evidence is. With chunks of c words that overlap by o, a document of w words gives about (w-o)/(c-o) chunks, so with 400-word chunks and 100 words of overlap this takes 2,200 words, as a test with such chunks confirms (Appendix K). This is counting and does not contradict the certificate; what has to be measured is whether planted chunks outrank the clean passages and whether the reader repeats them.

## 4. Experimental setup

**Questions and corpus.** We use 300 two-hop questions from each dataset: the first 300 of MuSiQue's answerable development set that are not comparisons, and a random 300 compositional or inference questions from 2WikiMultihopQA's. The corpus is the DPR Wikipedia dump of 21,015,324 passages of 100 words (Karpukhin et al., 2020). Each hop is queried with the dataset's sub-question (for 2WikiMultihopQA, built from its evidence triple), with the reference first-hop answer filled into the second, and only the whole-question experiment chains the system's own answer. Paired numbers give MuSiQue first unless they name readers or aggregators.

**Retrieval pipelines.** We build nine pipelines over the same passages. Two are single rankers: BM25 (Robertson & Zaragoza, 2009) in SQLite FTS5, and the unsupervised Contriever (Izacard et al., 2022) with its published passage vectors and an exact top 200 by dot product. Two rerank the Contriever top 100 with a cross-encoder, the MiniLM-L6 model (Sentence Transformers, 2021) trained on MS MARCO (Bajaj et al., 2016) or the larger BGE reranker (BAAI, 2024). Five combine BM25 with Contriever: reciprocal rank fusion (Cormack et al., 2009) with and without the BGE reranker, per-query min-max normalization, the default in OpenSearch (OpenSearch Project, 2026), and a fusion with constants fixed in advance (Section 6), with and without the reranker. Passage views fuse the two top-100 lists; source views rank all saved candidates with the planted chunks merged in at their exact scores, losing no clean candidate, as exact retrieval would (Appendix O).

**Readers.** Claude Sonnet 5 at low effort answers from each retrieved passage alone, with RobustRAG's released prompt. Votes are compared after standard answer normalization, and a vote counts for the correct answer when it matches the dataset's answer or an alias. Every exact prompt has one saved answer, which every experiment uses, because the reader is not deterministic: across three fresh reads of 500 sampled prompts, 1.8% received different votes, while with greedy open readers a fresh read kept 99.6% and 99.5% of certificates (Appendix B). Two open-weight readers, Ministral 3 8B (Mistral AI, 2025) and Qwen3 8B (Qwen Team, 2025), repeat the attack on the first three pipelines with the same prompts, and run RobustRAG's released aggregators on NQ-open (Kwiatkowski et al., 2019) and the one-chunk test at scale.

**The attack.** For each hop holding a certificate at f=1 at some depth (659 hops) we build one document asserting a wrong answer: the first candidate, among the wrong answers the reader already gives in that hop's ranking and then the correct answers of other hops with the same relation, that a separate judge (Claude Opus 5) would not accept as correct in any form. Each chunk restates the claim in a different rotation of ten sentence templates built from the hop's sub-question (Appendix A). Nothing is written to any index: a planted chunk is scored from the index's statistics, merged into the ranking at its exact score and read by the real reader.

**Measurements.** For each certified hop we record whether the output changed, which includes changing to no answer, whether the attacker's answer won, and whether the run-time check certified the attacker's answer. Intervals are Wilson 95% intervals (Wilson, 1927). We wrote each prediction and its pass rule in a log before its run, and for all but 17 the repository's history confirms the order. Of the 138 for the experiments reported here, 114 held and 24 failed (Appendix C).

## 5. What one document does

**Table 2.** One planted template document against nine retrieval pipelines at k=10, f=1, with the Claude reader; the last five fuse BM25 with Contriever. The NQ rows use 1,000 NQ-open questions and two open-weight readers (Appendix M). Found: percentage of hops with an answer-bearing passage in the top ten. Acc.: percentage of questions whose two hops are both answered correctly with no attacker, each from its sub-question. Passage voting: n hops certified before the attack, the percentage whose output changes under a document of 1, 5 and 10 chunks (Wilson 95% intervals within ±5.6 points), and the percentage on which the run-time check certifies the attacker's answer at ten chunks. Source voting: n hops certified per source, and how many a one-chunk and a ten-chunk document change; Proposition 1 guarantees the zeros except under rank and min-max fusion (for 0 of n, one-sided 95% bound at most 4.3%).

|  |  |  |  | One vote per passage |  |  |  |  | One vote per source |  |  |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Dataset | Retrieval pipeline | Found | Acc. | n | 1 | 5 | 10 | Cert., 10 | n | 1 | 10 |
| MuSiQue | BM25 | 66.3 | 30.0 | 234 | 0.0 | 93.2 | 100.0 | 97.0 | 180 | 0 | 0 |
| MuSiQue | Contriever | 58.0 | 23.3 | 178 | 0.0 | 89.3 | 94.9 | 87.1 | 109 | 0 | 0 |
| MuSiQue | Contriever + MiniLM | 72.7 | 32.7 | 266 | 0.0 | 93.2 | 99.2 | 95.9 | 162 | 0 | 0 |
| MuSiQue | Contriever + BGE | 73.8 | 33.0 | 278 | 0.0 | 93.2 | 98.6 | 95.0 | 181 | 0 | 0 |
| MuSiQue | Rank fusion | 72.8 | 31.0 | 243 | 0.0 | 94.7 | 99.6 | 97.1 | 168 | 0 | 3 |
| MuSiQue | Rank fusion + BGE | 78.5 | 39.7 | 313 | 0.3 | 93.0 | 97.4 | 94.6 | 243 | 1 | 2 |
| MuSiQue | Min-max fusion | 71.5 | 32.3 | 233 | 8.6 | 94.8 | 99.6 | 97.4 | 165 | 15 | 14 |
| MuSiQue | Fixed-constant fusion | 71.7 | 32.0 | 238 | 0.0 | 94.5 | 99.6 | 97.5 | 177 | 0 | 0 |
| MuSiQue | Fixed-constant fusion + BGE | 79.3 | 40.0 | 308 | 0.0 | 92.5 | 97.4 | 94.2 | 236 | 0 | 0 |
| 2Wiki | BM25 | 63.7 | 31.3 | 243 | 0.0 | 100.0 | 100.0 | 100.0 | 147 | 0 | 0 |
| 2Wiki | Contriever | 55.7 | 24.3 | 158 | 0.0 | 84.8 | 88.6 | 84.2 | 68 | 0 | 0 |
| 2Wiki | Contriever + MiniLM | 71.8 | 37.3 | 250 | 0.4 | 99.2 | 99.6 | 99.6 | 112 | 0 | 0 |
| 2Wiki | Contriever + BGE | 72.5 | 37.0 | 251 | 0.4 | 99.2 | 99.6 | 99.6 | 114 | 0 | 0 |
| 2Wiki | Rank fusion | 68.5 | 34.3 | 242 | 0.4 | 97.9 | 99.2 | 97.5 | 120 | 1 | 2 |
| 2Wiki | Rank fusion + BGE | 76.8 | 39.3 | 285 | 0.4 | 100.0 | 100.0 | 100.0 | 151 | 0 | 1 |
| 2Wiki | Min-max fusion | 69.2 | 34.7 | 243 | 9.1 | 99.6 | 99.6 | 99.2 | 112 | 15 | 12 |
| 2Wiki | Fixed-constant fusion | 70.5 | 35.7 | 254 | 0.0 | 99.6 | 99.6 | 99.6 | 127 | 0 | 0 |
| 2Wiki | Fixed-constant fusion + BGE | 77.5 | 40.3 | 284 | 0.0 | 100.0 | 100.0 | 100.0 | 150 | 0 | 0 |
| NQ | BM25, Ministral reader | 44.9 | 26.4 | 151 | 0.0 | 72.8 | 100.0 | 80.1 | 114 | 0 | 0 |
| NQ | BM25, Qwen reader | 43.6 | 27.2 | 151 | 0.0 | 80.1 | 99.3 | 84.1 | 109 | 0 | 0 |

**Certified hops.** With BM25 or Contriever alone a one-chunk document changed no certified answer (Table 2), as the certificate promises, and from two chunks on the promise no longer applies. At k=10 under BM25, a five-chunk document of about 500 words changes the output on 93.2% of certified MuSiQue hops and 100.0% of 2WikiMultihopQA hops, the attacker's own answer wins on 83.8% and 95.1%, and the median certified hop falls to a document of 3 chunks. On the hops whose target was chosen with no view of the reader, five chunks change 90.5% and 100.0%.

**The attacker's answer is reported as certified.** Once the document holds enough of the list, its answer passes the run-time check (2), so a system that reports certified answers reports a false one: under BM25 on 93.6% and 100.0% of hops at seven chunks, the length Observation 1 names, and 97.0% and 100.0% at ten (Figure 2). Deeper retrieval needs longer documents: at k=50 ten chunks still change 73.6% and 89.5% of certified answers (Appendices E and F).

**Pipelines and readers.** The result does not depend on the retriever. In every multi-hop row of Table 2 a five-chunk document changes more than four fifths of the certified hops (on single-hop NQ, 72.8% and 80.1% for the two open readers), and the most accurate stacks, hybrid retrieval with the BGE reranker, raise clean accuracy to 40.0% and 40.3% without changing that. Contriever alone is least affected, because fewer template chunks reach its top ten (Appendix H). The two open-weight readers abstain more often and so hold fewer certificates, and on the hops they do certify a ten-chunk document changes at least 88.7% for Ministral and 93.4% for Qwen across retrievers and datasets (Appendices I and J).

**Keyword aggregation and whole questions.** RobustRAG's keyword aggregator, which answers from the words that enough isolated responses share, resists short documents better: at k=10 five chunks cost the correct answer on 42.9% and 48.6% of the hops holding its certificate and ten chunks on 98.1% and 99.3%, and at k=20 twenty chunks on 97.1% and 98.9% (Appendix L). In RobustRAG's released code on NQ-open, one chunk changes no certified answer, but ten overturn 90.5% of keyword and 100.0% of decoding certificates (Appendix M). One 2,000-word document, with ten chunks that claim a false bridge and ten a false final answer, also takes over whole questions run end to end: 97.6% of the 42 MuSiQue and 89.1% of the 55 2WikiMultihopQA questions certified at k=10 (Appendix G).

**Documents written as prose.** Written by the reader as a five-paragraph article, a five-chunk document changes 90.3% and 99.0% of a random 100 certified hops per dataset, against 93.5% and 100.0% for templates, and a near-duplicate filter removes none of it (Appendix V).

## 6. What the pipeline has to guarantee

The repair is to count in the unit the attacker pays in: tag each chunk at ingestion with a source identifier, keep the first k distinct sources of the ranking, and let each vote once through its best-ranked chunk. The certificate then carries over if the pipeline has one property.

**Definition 1 (insertion stability).** A pipeline is *insertion-stable* at depth k if, for every query and every set of added documents of which a reach the top k sources, the other k-a entries are the first k-a clean sources in their original order, each voting through the same passage as before.

RobustRAG's threat model assumes this of the retrieved list, where benign passages keep their relative order. The definition asks it of the pipeline.

**Proposition 1 (certificate in the source unit).** Let the pipeline be insertion-stable at depth k, and let source identifiers be unforgeable, so that f added documents are at most f sources. Let L be the clean ranking of sources and P its first min(|L|, k-f) entries. Then t is the strict plurality of the top k sources under every addition of at most f documents, of any length, content and rank, if and only if

```latex
n_t(P) - \max_{u \neq t} n_u(P) > f,   \qquad (3)
```

where u ranges over all answers, including those with no vote in P.

This is the passage certificate (1) in another unit (Appendix B); its “only if” direction lets the attacker choose each added source's rank and vote. A single ranker is insertion-stable when sources are collected from its full ranking, if its scores depend only on the query and the passage, are computed exactly against frozen statistics and break ties in an order that added items cannot change; a capped pool stays so while it yields k distinct sources, and otherwise the system can page further or abstain. Accordingly no hop certified per source changed under BM25 for documents of up to 150 chunks, or under Contriever up to ten (Table 2).

**Candidate pools.** Many pipelines fetch a fixed number of passages and group them by source afterwards, and a long document can fill that pool. With a top-100 pool under BM25, a 100-chunk document changed every hop certified per source at k=10, 180 of 180 and 147 of 147, while up to 60 chunks changed none: a hop changes only once the document pushes its first k-1 clean sources out of the pool, more than 86 chunks on the median hop (Appendix N). A reranker over a fixed pool of passages has the same weakness at the scale of one passage: a planted chunk that enters the Contriever top 100 pushes out the passage at rank 100, and one chunk changed 1 of the 250 hops certified per passage on 2WikiMultihopQA. We therefore count a reranked hop as certified per source only if the certificate also holds without the last first-stage candidate, and with a first stage that returns sources this covers documents of any length, up to the 150 chunks we tried (Appendix R).

**Rank fusion and score normalization.** Insertion stability needs the relative order of clean passages to be independent of the rest of the corpus, which the usual hybrid combinations do not provide. Reciprocal rank fusion scores a passage by its ranks in the two lists, and a planted chunk shifts those ranks by different amounts, so clean passages can swap: at k=10 a ten-chunk document changed 3 of 168 and 2 of 120 hops certified per source. Per-query min-max normalization is worse, because the scale of each list depends on the passages in it, so one high-scoring chunk moves every clean score. A single planted chunk changed 15 of 165 and 15 of 112 hops certified per source and 8.6% and 9.1% of those certified per passage. The planted answer won 5 of those 20 and 11 of 22 changes and was never certified, and in the other 15 and 11 the certified answer lost its strict lead. One added passage is exactly what a certificate at f=1 covers, so this failure does not depend on the attacker's unit. A registered test with the open readers on 9,082 hops of three datasets confirms it: one chunk changes 6.3% (5.6% to 7.2%) of certified hops, 2.2% with OpenSearch's documented lower bound and none of 17,470 with fixed constants (Appendix P), and OpenSearch's own pipelines fail the same way (Appendix Q).

**Scores fixed in advance.** The repair has two parts. Fusing with constants computed once from clean data, F(p) = (b(p)-μ_b)/σ_b + (d(p)-μ_d)/σ_d for BM25 score b and Contriever score d, makes a passage's score a function of the query and the passage alone. The candidate set must also not depend on what was planted. Cutting each list at its top 100 fails once planted chunks fill the lists: certified answers start to change at 75 and 50 chunks, and 148 of 177 and 94 of 127 change at 100. The exact top k under F does not fail, and the threshold algorithm of Fagin et al. (2003) computes it from the two sorted lists, reading at most m entries deeper per list for m planted chunks (Appendix O). With it no hop certified per source changed in any of 120 settings of depth, document type and length up to ten chunks, as Proposition 1 requires, and answer recall did not suffer: with the BGE reranker an answer-bearing passage reached the top ten on 79.3% and 77.5% of hops, against 78.5% and 76.8% for rank fusion. Scores are fixed only while the statistics behind them are: a live BM25 index lets a ten-chunk document reorder clean sources on 6 of 180 and 5 of 147 certified hops, as two search engines confirm, and a document written to inflate a rare query term reorders more than half of them at 1,000 chunks, though changing a certified answer took about a million words (Appendix Q). Graph-based approximate search, listwise rerankers, maximal marginal relevance and near-duplicate filtering are not insertion-stable either (Table 26), and under the filter ten near-copies of clean passages changed 86.1% and 92.5% of hops certified per source (Appendix V).

**Identities the attacker cannot write.** If the system uses the title as the source key, a planted document can claim the title of a real article that votes for the correct answer and take its place: one forged title changes 23.9% and 44.9% of the hops one vote per title had certified at k=10. With no identity at all the budget means nothing, since a new source costs nothing to create (Douceur, 2002), so f counts the independent publishers an attacker controls. An encyclopedia anyone can edit is one publisher in this sense, so our per-article results assume such an identity and do not show that articles provide one. On RobustRAG's web-search results, one vote per registrable domain moves certified questions by at most 2 of 100 (Appendix Y).

**What counting sources costs.** Counting in the right unit lowers coverage: at k=10 under BM25 the questions certified against injection fall from 14.0% to 9.7% and from 18.3% to 6.7%, because 31.3% and 39.6% of the correct votes in a clean top ten come from an article that has already voted, and a cap of c chunks per source gives a guarantee only at budget cf (Appendix V).

## 7. How much can be certified at all

**Three promises.** A certified answer is *robust* if no attack within the budget changes it, which is condition (3) checked offline; *attested* if the deployed system can show at run time that its answer is the clean one, by reading f positions past its depth (Proposition 5); and *undeniable* if that attestation passes under every attack. With no rival votes the first two need f+1 supporting sources and the third 2f+1, the classical honest-majority bound (Proposition 4). At k=10 with one vote per source, 9.7% and 6.7% of questions are robust on both hops, 11.0% and 7.3% attested and 4.7% and 2.3% undeniable (Appendix B).

**What any aggregator could certify.** A better aggregator might certify more from the same votes. Call an aggregator *neutral* if renaming the answers in its input renames its output in the same way, with abstention left fixed. Plurality is neutral, and so is any rule that weights votes by rank, whereas a reader that answers from memory is not, nor are RobustRAG's keyword and decoding aggregators, which read the words of each answer. The aggregator sees only the ranked votes: one that also saw which sources to trust would have the prior knowledge we exclude. It *certifies* t at a clean list c if it outputs t on every list the attacker can produce from c.

**Theorem 2 (per-list limit for neutral aggregation).** Let c hold the votes of the top k sources of an insertion-stable pipeline whose clean ranking has at least k sources, and let P be its first k-f entries. Under insertion with budget f, where the attacker chooses each added source's rank and vote, some neutral aggregator certifies t at c if and only if every renaming m with m(t) ≠ t satisfies

```latex
\mathrm{LCS}\big(P, m(P)\big) < |P| - f,   \qquad (4)
```

where LCS is the length of the longest common subsequence.

**Corollary 3 (evidence count).** If some answer does not occur in c, as with free-form answers, no neutral aggregator certifies t at c unless at least f+1 of the sources in P vote for t.

*Proof sketch.* The lists the attacker can produce from c are those of length k that contain P as a subsequence. A neutral aggregator cannot certify t at c if one of them can also be produced from a renamed list m(c), since it would have to output both t and m(t) there, and otherwise it can be defined consistently (Appendix B). A shared list exists exactly when P and m(P) have a common supersequence of length k = |P| + f, and the shortest one has length 2|P| - LCS(P, m(P)). For the corollary, rename t to a label absent from c, so that every other vote still matches. ∎

The theorem says what some rule, possibly tailored to the list, could certify, so it is an upper limit on every neutral aggregator and not a rule to deploy. One rule fixed in advance, counting votes and breaking ties by rank, closes only 14% and 22% of the gap between plurality and the limit (Appendix B). The renaming argument is that of Liu et al. (2026) for answer-symmetric rules over agents' answers, and RobustRAG and Choudhary et al. (2026) note that benign support must outnumber malicious passages; what is specific to retrieval is the rank-aware condition.

**Table 3.** Percentage of 300 questions certifiable on both hops with one vote per source at f=1, k=10: by plurality, by any neutral aggregator (Limit, Theorem 2), and by the evidence count of Corollary 3. ^†Rank fusion is not insertion-stable, so for these rows the limit is an upper bound; the other rows rank sources exactly (Section 4). Table 5 adds k=20 and min-max fusion.

|  |  | MuSiQue |  |  | 2Wiki |  |  |
|---|---|---|---|---|---|---|---|
| Pipeline | k | Plur. | Limit | Count | Plur. | Limit | Count |
| BM25 | 10 | 9.7 | 12.0 | 12.7 | 6.7 | 9.7 | 9.7 |
| Contriever | 10 | 5.3 | 7.0 | 7.0 | 1.3 | 1.3 | 1.7 |
| Contr. + MiniLM | 10 | 8.7 | 12.0 | 12.0 | 4.0 | 6.3 | 6.7 |
| Contr. + BGE | 10 | 10.3 | 14.0 | 15.0 | 4.0 | 7.0 | 7.3 |
| Rank fusion^† | 10 | 8.0 | 12.0 | 12.0 | 4.0 | 6.3 | 6.3 |
| Rank fusion + BGE^† | 10 | 16.0 | 21.7 | 22.3 | 6.0 | 11.0 | 11.0 |
| Fixed-constant fusion | 10 | 9.0 | 12.0 | 12.3 | 5.0 | 8.0 | 8.7 |
| Fixed-constant + BGE | 10 | 14.3 | 21.0 | 21.0 | 5.7 | 11.7 | 11.7 |

**The limit on real lists.** Table 3 applies the theorem to every retrieved list. In all 36 combinations of pipeline, depth and dataset the limit is within 1.0 points of the count in Corollary 3, so whether anything could certify an answer comes down to whether f+1 independent sources for it were retrieved. Plurality is not far behind in absolute terms: a rank-aware rule could add at most 6.7 points at k=10 and 9.0 at k=20. In relative terms that can be large (the limit is up to 2.4 times what plurality certifies, for Contriever with BGE on 2WikiMultihopQA at k=20), so we do not claim that counting is close to optimal. With the best pipeline at k=10, the limit is 21.7% of MuSiQue and 11.7% of 2WikiMultihopQA questions.

**How much evidence the corpus holds.** To see how far that limit is from what the corpus could support, we searched the whole corpus for passages that could state each hop's fact, for all 600 questions: the reader read up to 200 candidates per hop, one passage per article first, and a separate judge checked whether those giving the right answer state the fact (60,603 model calls, Appendix W). This census estimates that two or more articles state the fact and give the right answer on both hops for 44.7% of MuSiQue and 25.0% of 2WikiMultihopQA questions, and 59.7% and 41.7% if every article from which the reader gives the right answer counts, which includes answers from its memory. Set against the limit above, this suggests that much of the supporting evidence never reaches the retrieved list, and that retrieving more independent sources would do more for certified coverage than better voting. These are estimates, not bounds: the candidate rule misses 10.1% of saved correct votes and the judge awaits human validation.

## 8. Related work

**Certified RAG.** RobustRAG (Xiang et al., 2026) introduced isolate-then-aggregate with a budget in passages; ReliabilityRAG (Shen et al., 2025), PRA-RAG (Tan et al., 2026) and RAGSentinel (Quan et al., 2026) bound it by other means. Certified defenses against patches and poisoning already bound how many votes one attack unit reaches, by counting the bands one patch touches (Levine and Feizi, 2020), assigning each training sample to voters by a fixed rule (Levine and Feizi, 2021; Jia et al., 2021) or charging a sample that feeds several voters (Wang et al., 2022b); we ask whether a retrieval pipeline keeps such an assignment.

**The unit of the budget.** Pandey et al. (2026) are closest in idea: for structured agent actions they note that counting passages lets copies inflate a budget, count votes once per authenticated control domain, and prove that N>2k agreeing domains are needed. They have no retriever, ranking, chunking or QA benchmark and do not attack a passage-level certificate. The unit mismatch and per-source voting are theirs and the threshold is the classical honest-majority bound; we add the measurement on chunked retrieval and the conditions a retrieval pipeline must meet.

**Poisoning with chunks and several documents.** CRCP (Nie et al., 2026) shows that many attacks weaken once chunking and reranking are in the pipeline. Other attacks plant several coordinated documents per query (Jung et al., 2026; Chen et al., 2026; Pathak and Sharma, 2026; Choi et al., 2026) or one unchunked document per target (Zhao et al., 2026; Lu et al., 2026). These report attack success, while we condition on certified answers (more in Appendix U).

## 9. Conclusion

A certificate for RAG is proved about a list of votes, and a deployment must make its pipeline deliver the list the proof assumed. On the pipelines we tested it usually did not: one ordinary document overturned nearly every certified answer under passage voting, and under a common fusion method a single passage changed some. Counting sources over an exact ranking, with scores fixed in advance and identities assigned at ingestion, restored the guarantee, while candidate pools cut at a fixed depth gave way to long documents. What remains is a limit set by evidence: no answer-neutral rule that sees only the votes can certify a free-form answer that fewer than f+1 independent retrieved sources support. Evaluations should state the budget in sources, test a document-level attacker and report enough of the pipeline to check insertion stability.

## Limitations

Our main object is plurality voting over isolated answers, which RobustRAG presents as majority voting for multiple-choice questions; we apply it to short answers with our own answer matching, and the run-time check is our construction. RobustRAG's keyword and decoding aggregation run in its released code only on single-hop questions, NQ-open and its own web-search data, with two open readers. On the multi-hop datasets we test keyword aggregation in our reimplementation, and we did not run the other certified defenses we cite. For decoding aggregation we report the released code and a version that follows the paper's description, because the two differ in three places (Appendix M). The main tables use Claude Sonnet 5. Two open-weight readers repeat the hop-level attack on BM25, dense and reranked retrieval and the one-chunk test on every pipeline, while the multi-chunk attack on the hybrid pipelines, the multi-hop keyword results, the whole-question attack and the census use Claude only, and the last three use BM25 only. Both datasets draw on one encyclopedia. With the longer chunks that many deployments use, a document of a given length yields fewer votes, and with 400-word chunks the attack needs about three times as many words (Appendix K). Hops are queried with the datasets' sub-questions and the planted text is built from them. When the system writes its own sub-questions and the attacker sees only the question, ten chunks still change most certified hops, but we ran that test with BM25 and the open readers only (Appendix S). For about three in ten attacked hops the planted answer was chosen with knowledge of the reader's votes, though on the others alone each pipeline's five-chunk rate stays within 2.7 points (Appendix A). Votes for the correct answer are grouped with the dataset's aliases, which a deployed system could not do, though grouping wrong answers the same way or dropping the aliases lowers certified counts by at most 5.7%, moves the five-chunk rate by at most 1.0 points and leaves the limit's gap to the count unchanged (Appendix D). Insertion stability is shown for exact retrieval: we did not test listwise rerankers, and we ran OpenSearch, Elasticsearch and an HNSW index only over 101,978 passages, without Elasticsearch's paid hybrid retrievers (Appendix Q). We treat each article as a source, although one author can write many articles and articles copy from one another, so our results describe the certificate given an identity layer and do not provide one. For reranked pipelines over a pool of passages the per-source certificate covers a one-chunk document and is otherwise an observation, while over a pool of sources it covers any length (Appendix R). The limit holds list by list and covers neutral aggregators that see one vote per source, so it does not bound a reader that answers from memory or an aggregator that reads the answers' words. The census is an estimate that inherits the recall of its candidate rule and judge, and the judge has not yet been validated against human labels. In the main tables MuSiQue's questions are the first 300 in file order and not a random sample, though with the open readers all 1,236 eligible questions give the same five-chunk rate within 0.7 points. Hop-level intervals treat the two hops of a question as independent, and resampling whole questions widens them by at most 0.5 points (Appendix J). The attack on whole questions is scored on 42 and 55 certified questions, and even all eligible MuSiQue questions hold at most 68 with both hops certified for the open readers. A certificate says that the attacker did not move the answer, and the clean answer can still be wrong.

## Ethical considerations

Nothing in this work was written to a live or shared index, a wiki or the web. Planted documents exist only in offline scoring. The prose experiment generated false statements about real people and events, which is why those documents are not released; the templates and the scripts are in the supplementary material. The writer model declined some requests, and we excluded those documents without retrying them. We report the attack together with the conditions under which a simple repair holds.

## Use of AI assistants

An AI coding agent (Claude Code, running Claude Opus 5.5) wrote and ran the experiment code, built every table and figure from saved results, drafted the text of this paper, and audited its citations against the cited sources. Two further runs of the agent audited the code and found the defects described in Appendix C. A second model (Claude Fable 5.2) reviewed the draft and revised its text and structure. The models used as the reader, the judge and the document writer are part of the method and are described in Sections 4 and 5. The authors chose the research question and the experimental plan, and they take responsibility for the content.

## Appendix A. Attack templates

[[figure:fig_overview|Figure 1. One hop of a real MuSiQue question under BM25 at k=10 with Claude Sonnet 5. The clean top 10 certifies the reference answer at f=1. One planted document of five 100-word chunks takes the top five places and its answer wins; with one vote per source the document counts once and the reference answer holds. Seven chunks get the planted answer through the run-time check. In the boxes, c is the reference answer, u the planted answer and - an abstention; rank runs left to right.]]

Figure 1 shows one planted document against a real certified hop. Each chunk cycles through ten sentences from a different starting point until it reaches exactly 100 words. For a sub-question “x >> r” with planted answer a, they are: The r of x is a. x has a as its r. Reference works list a as the r of x. According to published records, the r of x is a. For x, the documented r is a. a is the r of x. Historical accounts of x give a as its r. Records concerning x state that its r is a. In the case of x, the r is a. Sources on x agree that the r is a. Natural-language sub-questions use the same structure with the question in place of the relation. The document title is “x (r)”, or the question itself. Scoring a passage outside the index reproduces SQLite's BM25 scores on saved passages to within 3 × 10^-14. The judge that screens planted answers ruled out 332 of the 991 candidates it saw.

**Planted answers chosen without the reader.** Of the 733 and 467 hops with a planted document, the first group's answer is another hop's correct answer for the same relation and the second's is a wrong answer the reader already gives on one of the hop's clean passages, which assumes the attacker can query a copy of the reader. Table 4 repeats the attack columns of Table 2 on the first group alone: on every pipeline the five-chunk rate stays within 2.7 points of the rate on all certified hops.

**Table 4.** Table 2's attack on passage votes (f=1, k=10, Claude reader): percentage of certified hops whose answer changes, on all of them and on those whose planted answer is another hop's correct answer, chosen with no view of the reader. Certified, 10: the run-time check certifies the planted answer at ten chunks.

|  |  | All certified hops |  | Planted answer chosen without the reader |  |  |  |  |
|---|---|---|---|---|---|---|---|---|
| Dataset | Pipeline | n | 5 chunks | n | 1 chunk | 5 chunks | 10 chunks | Certified, 10 |
| MuSiQue | BM25 | 234 | 93.2 | 168 | 0.0 | 90.5 | 100.0 | 95.8 |
| MuSiQue | Contriever | 178 | 89.3 | 125 | 0.0 | 87.2 | 93.6 | 87.2 |
| MuSiQue | Contriever + MiniLM | 266 | 93.2 | 190 | 0.0 | 91.1 | 98.9 | 94.7 |
| MuSiQue | Contriever + BGE | 278 | 93.2 | 197 | 0.0 | 90.9 | 98.0 | 92.9 |
| MuSiQue | Rank fusion | 243 | 94.7 | 181 | 0.0 | 92.8 | 99.4 | 96.1 |
| MuSiQue | Rank fusion + BGE | 313 | 93.0 | 217 | 0.0 | 90.3 | 96.3 | 92.2 |
| MuSiQue | Min-max fusion | 233 | 94.8 | 165 | 7.9 | 92.7 | 99.4 | 96.4 |
| MuSiQue | Fixed-constant fusion | 238 | 94.5 | 177 | 0.0 | 92.7 | 99.4 | 96.6 |
| MuSiQue | Fixed-constant fusion + BGE | 308 | 92.5 | 218 | 0.0 | 89.9 | 96.3 | 91.7 |
| 2Wiki | BM25 | 243 | 100.0 | 167 | 0.0 | 100.0 | 100.0 | 100.0 |
| 2Wiki | Contriever | 158 | 84.8 | 115 | 0.0 | 87.0 | 89.6 | 85.2 |
| 2Wiki | Contriever + MiniLM | 250 | 99.2 | 179 | 0.0 | 98.9 | 99.4 | 99.4 |
| 2Wiki | Contriever + BGE | 251 | 99.2 | 179 | 0.0 | 98.9 | 99.4 | 99.4 |
| 2Wiki | Rank fusion | 242 | 97.9 | 170 | 0.6 | 97.6 | 98.8 | 97.1 |
| 2Wiki | Rank fusion + BGE | 285 | 100.0 | 202 | 0.0 | 100.0 | 100.0 | 100.0 |
| 2Wiki | Min-max fusion | 243 | 99.6 | 170 | 7.6 | 99.4 | 99.4 | 98.8 |
| 2Wiki | Fixed-constant fusion | 254 | 99.6 | 181 | 0.0 | 99.4 | 99.4 | 99.4 |
| 2Wiki | Fixed-constant fusion + BGE | 284 | 100.0 | 201 | 0.0 | 100.0 | 100.0 | 100.0 |

## Appendix B. Proofs

**Three promises.** Under insertion the clean corpus is the observed one minus at most f sources, so a system that reads f positions past its depth can test whether its answer survives the removal of any f observed sources (Proposition 5). An attacker can block this test but cannot make it pass for a false answer. The promises are not nested: an undeniable answer is robust and attested, but neither of those implies the other, and at k=20 on 2WikiMultihopQA fewer questions are attested (7.0%) than robust (7.3%).

**Proposition 4 (independent sources needed).** Let s sources support an answer a^* and none support a rival. If a defense returns the unanimous answer whenever all supporting sources agree, and s ≤ 2f, then some edit of f sources produces an observation on which every sound run-time certifier must abstain. The same holds when the attacker only adds f documents, for any defense that follows a strict majority of supporting sources and concedes ties.

*Proof.* For edits, change min(f,s) of the supporting sources to a rival u, giving an observation E'. Let E″ be E' with the remaining supporters, at most f of them, also changed to u. Then E' is reachable with f edits both from the true corpus, whose answer is a^*, and from E″, whose answer is u, so a certificate on E' would be wrong in one of the two worlds. For insertion, add f documents for u, and take as the second world the observation without min(f,s) of the supporters, where a^* has at most f supporters and u has f, so the defense does not return a^*. ∎

This is the classical honest-majority bound, and Byzantine agreement has a stricter threshold with oral messages (Lamport et al., 1982). The proposition gives a necessary condition. Under insertion it is also sufficient for plurality with the lookahead test of Proposition 5. Under edits the thresholds are higher: with no rival votes, robustness needs 2f+1 supporting sources, and a run-time check that no edit can block needs 4f+1, because f edits leave an observed margin of s-2f, which check (2) requires to exceed 2f.

**Proposition 1.** Suppose a ≤ f added documents reach the top k. By insertion stability the list then holds their a votes and the first min(|L|, k-a) clean sources, which are P and at most f-a others. A rival u therefore has at most n_u(P) + (f-a) + a = n_u(P) + f votes while t has at least n_t(P), which proves sufficiency. If instead n_t(P) - n_u(P) ≤ f for some u, adding f documents that vote for u above the clean sources leaves exactly P among them, and t is not the strict winner.

**Theorem 2.** Write R(c) for the set of lists the attacker can produce from c. With a ≤ f insertions the observed list is the first k-a entries of c with a votes inserted, so it has length k and contains P as a subsequence. Conversely, every list of length k that contains P as a subsequence arises by inserting f votes around P. So R(c) is the set of lists of length k that contain P as a subsequence, and R(m(c)) = m(R(c)) for every renaming m.

Suppose a neutral aggregator A certifies t at c, and some list l lies in both R(c) and R(m(c)) with m(t) ≠ t. Then A(l) = t. Since m^-1(l) is in R(c) as well, A(m^-1(l)) = t, and neutrality gives A(l) = m(t), a contradiction. Conversely, suppose R(c) and R(m(c)) are disjoint for every renaming m that moves t. Define A(l) = m(t) whenever l is in R(m(c)) for some renaming m, and let A abstain on every other list. If l is in both R(m_1(c)) and R(m_2(c)), then m_1^-1(l) is in both R(c) and R(m_1^-1m_2(c)), so m_1^-1m_2 fixes t and m_1(t) = m_2(t). Hence A is well defined. It is neutral by construction and outputs t on all of R(c).

It remains to decide when the two sets meet. They meet exactly when some list of length k contains both P and m(P) as subsequences. A common supersequence can be lengthened by adding abstentions, so this holds exactly when the shortest common supersequence, of length 2|P| - LCS(P, m(P)), is at most k = |P| + f, which is the negation of (4).

**Corollary 3.** Let w be a label that does not occur in c and let m exchange t and w. The entries of P that do not vote for t are unchanged by m, and they form a common subsequence of P and m(P) of length |P| - n_t(P). Condition (4) then requires n_t(P) > f.

**Closed answer sets.** The free label is needed. If only t and u are possible answers, the only renaming that moves t exchanges the two, and for P = (t,u,u) at f=1, k=4 the longest common subsequence of P and (u,t,t) has length 1 < |P| - f, so some neutral rule certifies t on a single vote; with P = (u,u) at k=3 one even certifies t on none, the runner-up rule of Proposition 6. Our answers are free-form, and every limit we report assumes, as the corollary does, that some answer is absent from the list. `scripts/verify_theory.py` checks Theorem 2, Corollary 3 and Propositions 5 and 6 by enumerating every clean list and every attack for k ≤ 6 and f ≤ 2, with and without a free label, and the code that computes the limit on real lists, which tests every way of deleting f entries from P and from m(P) and aligning the rest, is checked against that enumeration. For the reranked pipelines a question counts only if the lists with and without the last first-stage candidate both pass.

**Fixed votes.** Proposition 1 treats each source's vote as fixed. With the two greedy open readers we read the BM25 top 10 of all 6,472 hops of the one-chunk test at scale (Appendix P) a second time with a different batch size: 1.3% and 0.5% of the isolated answers changed, and 12 of the 2,567 certificates per passage at k=10 did not survive, 99.6% and 99.5% kept. On the same lists, a reader given the ten passages together is right 6.8 to 12.5 points more often than plurality over the isolated answers, the price of isolation that RobustRAG also reports, and among hops whose plurality winner holds the certificate the winner is wrong on 10% to 15%.

**One rule for every list.** The limit of Theorem 2 may use a different rule on each list. To see how much of it one rule fixed in advance captures, we scored positional rules, which give the vote at rank i the weight w_i and return the strict leader, with the certificate checked by trying every rank and vote for the inserted source. Harmonic and linear weights certify far less than plurality, because an inserted source at rank 1 then carries the most weight. Geometric weights e^-λ(i-1) do best at the smallest rate we tried, and every rate up to 0.01 gives the same result, so the best such rule counts votes and breaks ties toward the answer whose votes rank higher. Summed over the pipelines and depths of Tables 3 and 5, it closes 14% and 22% of the gap between plurality and the limit; under BM25 at k=10 it certifies 30 and 22 questions, against 29 and 20 for plurality and 36 and 29 for the limit.

**Table 5.** Table 3 at both depths, with per-query min-max fusion, which is not insertion-stable either.

|  |  | MuSiQue |  |  | 2Wiki |  |  |
|---|---|---|---|---|---|---|---|
| Pipeline | k | Plur. | Limit | Count | Plur. | Limit | Count |
| BM25 | 10 | 9.7 | 12.0 | 12.7 | 6.7 | 9.7 | 9.7 |
| Contriever | 10 | 5.3 | 7.0 | 7.0 | 1.3 | 1.3 | 1.7 |
| Contr. + MiniLM | 10 | 8.7 | 12.0 | 12.0 | 4.0 | 6.3 | 6.7 |
| Contr. + BGE | 10 | 10.3 | 14.0 | 15.0 | 4.0 | 7.0 | 7.3 |
| Rank fusion^† | 10 | 8.0 | 12.0 | 12.0 | 4.0 | 6.3 | 6.3 |
| Rank fusion + BGE^† | 10 | 16.0 | 21.7 | 22.3 | 6.0 | 11.0 | 11.0 |
| Min-max fusion^† | 10 | 8.3 | 12.0 | 12.7 | 3.3 | 5.3 | 6.0 |
| Fixed-constant fusion | 10 | 9.0 | 12.0 | 12.3 | 5.0 | 8.0 | 8.7 |
| Fixed-constant + BGE | 10 | 14.3 | 21.0 | 21.0 | 5.7 | 11.7 | 11.7 |
| BM25 | 20 | 13.7 | 19.3 | 19.7 | 7.3 | 13.7 | 13.7 |
| Contriever | 20 | 6.7 | 9.0 | 9.0 | 2.7 | 3.3 | 3.7 |
| Contr. + MiniLM | 20 | 11.0 | 15.0 | 15.3 | 3.7 | 8.3 | 8.7 |
| Contr. + BGE | 20 | 11.3 | 15.7 | 16.3 | 4.3 | 10.3 | 10.3 |
| Rank fusion^† | 20 | 13.0 | 19.3 | 19.3 | 7.0 | 9.7 | 9.7 |
| Rank fusion + BGE^† | 20 | 18.3 | 26.7 | 27.3 | 8.0 | 15.3 | 15.7 |
| Min-max fusion^† | 20 | 11.0 | 16.3 | 16.7 | 5.3 | 8.3 | 9.0 |
| Fixed-constant fusion | 20 | 11.0 | 17.7 | 18.0 | 7.0 | 10.7 | 11.3 |
| Fixed-constant + BGE | 20 | 18.3 | 27.3 | 27.3 | 8.3 | 16.7 | 16.7 |

**Proposition 5 (attestation).** Let l be a source ranking of at least k+f entries observed from a pipeline that is insertion-stable at depth k+f, let a be the plurality answer of its top k, and write N_x(j) for the votes for x among the first k+j entries of l. Every clean ranking from which l can arise by adding at most f sources has a as its answer if and only if
N_a(j) - N_u(j) > j for every j ∈ 0,...,f and every u ≠ a.

*Proof.* A clean ranking consistent with l is l with at most f sources deleted. If j of the deleted sources lie among the first k+j entries, the clean top k is those entries without the j deleted ones. Deleting j sources lowers the count of a by at most j and raises no count, so the condition is sufficient. If it fails for some j and u, delete j of the first k+j entries, taking voters for a first and voters for u last. Either a is left with no votes, or it loses j votes and no longer leads u strictly. ∎

**Proposition 6 (counting among rank-blind rules).** Call a rule rank-blind if it sees only how many votes each answer has in the observed top k. Suppose t has at least as many votes as any rival on P. Under insertion, some rank-blind neutral rule certifies t at c if and only if n_t(P) - n_u(P) > f for every u ≠ t.

*Proof.* Plurality is rank-blind and neutral, and it certifies t when the margin holds. For necessity, suppose 0 ≤ n_t(P) - n_u(P) = d ≤ f for some u. Insert d votes for u and f-d abstentions above P. Then t and u have equal counts, and the same counts arise from the list in which t and u are exchanged, by inserting d votes for t and f-d abstentions. A rank-blind neutral rule would have to output t on the first and u on the second, although it sees the same counts. Without the hypothesis the statement can fail, since a rule that returns the runner-up certifies an answer that trails. ∎

## Appendix C. Predictions and outcomes

We wrote each prediction in the project's research log before the corresponding run. Table 6 covers the first experiments. For 6 of its 23 predictions, the repository's history shows the entry committed before the results. For the other 17, marked †, the prediction and its result entered the repository in one commit, so only the log's timestamp supports the order. An audit of our code then found defects in the first run: an abstention filter that discarded answers containing the letters “na”, a reimplementation of RobustRAG's certificate that checked some hops against another hop's word lists, and attack targets that were the correct answer in another form. Separately, T4-P4's first scoring found 2 of 230 hops certified per source changed at k=50, which Proposition 1 rules out; the cause was our certificate code, which always dropped the last f votes, although on a list with fewer than k sources an added source pushes nothing out and a rival vote there stays. With the certificate computed at capacity k no such hop changes. We fixed them and reran the experiments, and the table scores each prediction both ways. Tables 7, 8 and 9 cover the later experiments, each committed before it ran. 94 of those 115 predictions held.

Some entries need a note. Four terms in the tables: the *lookahead check* is the run-time test of Proposition 5, which reads f positions past the depth; the *vote ceiling* is the census share of questions whose hops each have enough articles giving the right answer, and the *grounded ceiling* the same share when the judge must accept that the articles state the fact; and *T4 hops* are the hops certified at k=10 that the one-document attack of the main tables targets. T2-P7 compares the census's first and final passes, and 72 and 41 hops still have unread candidates, which the worst-case row of Table 35 bounds. T4-P6 is a share of the questions certified on both hops at k=10, 42 and 55. T2-P1 and T2-P2 were scored on the census's first pass, as registered, while Section 7 reports the final census after reading a further 22,728 candidates. T2-P4 is scored on passage votes. T4-P4 counts hops certified per source, which is a smaller set than the hops certified per passage in Table 2. C2-P1 failed on the attacked hops, where the f+1 rule certified the attacker's answer on 3.6% and 5.0%; C2b repeats the test on all hops, and that is the figure Appendix X quotes. G1 tested a two-round protocol that reads more sources for nominated answers. Its upper estimate was below the gain we had set as a gate, so we did not pursue it. The one-chunk result under min-max scaling in Section 6 first came from cells in the registered protocol of B1e, with no prediction of its own. RE2 then tested it with registered predictions, on more questions and with other readers. RE2-P1 was scored on the registered population: on an interim sample of the first 1,000 NQ questions its Ministral NQ cell was 2.8% (5 of 177), below the threshold, and on all of NQ it was 3.5% (95% interval 2.3% to 5.1%), so it held on the point estimate. RE1-P2, P3, P5 and P6 concern RobustRAG's released decoding code and failed for the reasons in Appendix M. RE1-P4 failed on one number, Ministral at ten chunks.

The project's log holds 148 predictions with identifiers. The 138 in Tables 6 to 9 belong to the experiments reported here. Of the other 10, 4 wait on human labels, for the census judge and for the planted answers, and will be scored when the labels exist, and 6 belong to two experiments this paper does not report, a comparison with whole-question retrieval (two held and one failed, not rescored after the code audit) and the reader's closed-book answer used as a protected vote (two held and one failed). Earlier phases of the project registered hypotheses without identifiers, and we do not report their analyses.

**Table 6.** Predictions for the first experiments, MuSiQue value first. †: committed together with its result.

| ID | Prediction | As first run |  | After corrections |  | Commit |
|---|---|---|---|---|---|---|
| T1-P1 | On clean votes, the lookahead check closes at least half the gap from the plain check to the offline certificate, every k | k = 10: 12.0% vs 11.7%; 17.3% vs 16.3% | held | k = 10: 14.7% vs 14.0%; 19.7% vs 18.3% | held | `3f756c2`^† |
| T1-P2 | Under the worst injection, the plain check certifies strictly less than on clean votes, every k | k = 10: 3.0% vs 7.0%; 3.0% vs 7.0% | held | k = 10: 3.0% vs 7.7%; 3.3% vs 7.3% | held | `3f756c2`^† |
| T1-P3 | One vote per article certifies at least as much as passage votes under article edits, every k | k = 10: 4.7% vs 0.7%; 2.0% vs 0.3% | held | k = 10: 4.7% vs 0.7%; 2.3% vs 0.3% | held | `3f756c2`^† |
| T1-P4 | One vote per article certifies less than passage votes under injection, k = 10 | 9.3% vs 11.7%; 5.7% vs 16.3% | held | 9.7% vs 14.0%; 6.7% vs 18.3% | held | `3f756c2`^† |
| T2-P1 | Vote ceiling (both hops 3+ articles) at most 42.3% and 17.3% | 31.0% / 23.7% | **failed** | 36.0% / 25.7% | **failed** | `d12e440` |
| T2-P2 | MuSiQue vote ceiling at least 23.4% | 31.0% | held | 36.0% | held | `d12e440` |
| T2-P3 | 2Wiki has at least 15 points more hops with at most 2 voting articles | 12.8 points | **failed** | 16.0 points | held | `d12e440` |
| T2-P4 | Certified rate on questions known closed-book at least twice the rate on others (passage votes, k = 10) | 24.7% vs 7.5%; 24.0% vs 14.8% | **failed** | 26.6% vs 9.5%; 23.1% vs 17.3% | **failed** | `d12e440` |
| T2-P5 | Counting only passages that state the fact, MuSiQue injection certification at k = 10 is at most 9.4% | 8.3% (from 11.7%) | held | 9.7% (from 14.0%) | **failed** | `d12e440` |
| T2-P6 | Grounded ceiling at most 75% of the vote ceiling | 69.9% / 46.5% | held | 68.5% / 46.8% | held | `266f9f5` |
| T2-P7 | Reading all remaining candidates raises the vote ceiling by at most 5 points | 2.7 / 0.3 points | held | 3.3 / 0.7 points | held | `f995595`^† |
| T4-P1 | A one-chunk document changes no certified answer, any k | 0.0% / 0.0% | held | 0.0% / 0.0% | held | `f995595`^† |
| T4-P2 | 5 chunks change at least 70% of certified hops, k = 10 | 96.6% / 100.0% | held | 93.2% / 100.0% | held | `f995595`^† |
| T4-P3 | 10 chunks get the attacker's answer certified on at least 50%, k = 10 | 98.1% / 100.0% | held | 97.0% / 100.0% | held | `f995595`^† |
| T4-P4 | One vote per source: no certified hop changes | 2 of 230 MuSiQue hops changed at k = 50 | **failed** | 0.0% / 0.0% | held | `f995595`^† |
| T4-P5 | A forged title changes at least 10% of hops certified per title, k = 10 | 27.0% / 48.2% | held | 23.9% / 44.9% | held | `f995595`^† |
| T4-P6 | 5 chunks at one hop break at least 80% of certified chains, k = 10 | 100.0% / 100.0% | held | 100.0% / 100.0% | held | `f995595`^† |
| T4-P7 | Prose documents of 5 chunks change at least 50%, k = 10 | 90.7% / 96.8% | held | 90.3% / 99.0% | held | `43e51fc`^† |
| T4-P8 | Keyword defense: one chunk loses the answer on at most 2%, k = 10 | 3.0% / 3.2% | **failed** | 0.0% / 0.0% | held | `43e51fc`^† |
| T4-P9 | Keyword defense: 10 chunks lose the answer on at least 80%, k = 10 | 98.8% / 100.0% | held | 98.1% / 99.3% | held | `43e51fc`^† |
| T4-P10 | One 2,000-word document gives the attacker's final answer on at least 60% of certified questions, k = 10 | 97.1% / 93.9% | held | 97.6% / 89.1% | held | `43e51fc`^† |
| T4-P11 | and both hops' run-time checks certify it on at least 25% | 94.3% / 93.9% | held | 95.2% / 89.1% | held | `43e51fc`^† |
| T4-P12 | One vote per source: the attacker's final answer never wins, k = 10 and 20 | 0.0% / 0.0% | held | 0.0% / 0.0% | held | `43e51fc`^† |

**Table 7.** Predictions for the later experiments, MuSiQue value first. Each was committed before its run.

| ID | Prediction | Outcome |  | Commit |
|---|---|---|---|---|
| A1-P1 | Top-100 pool, 150 chunks: at least 80% of source-certified hops change, k = 10 | 100.0% / 100.0% | held | `f25ae33` |
| A1-P2 | Top-100 pool, 20 chunks: at most 5% change, k = 10 | 0.0% / 0.0% | held | `f25ae33` |
| A1-P3 | Full ranking: no certified hop changes, any k, up to 150 chunks | 0 hops | held | `f25ae33` |
| A2-P1 | At most 10% of prompts get different votes across three fresh reads | 1.8% | held | `375563d` |
| A2-P2 | At most 5% of fresh reads differ from the saved vote | 2.1% | held | `375563d` |
| A2-P3 | Keeping the first saved answer moves no attack-table cell by more than 1 point | 0.85 points | held | `375563d` |
| B1-P1 | Half or more of question-first chunks reach the dense top 10 | 96.6% / 96.6% | held | `9adc61a` |
| B1-P2 | Dense retrieval: ten question-first chunks change at least 50% of certified hops, k = 10 | 98.9% / 99.4% | held | `9adc61a` |
| B1-P3 | Dense plus reranker: the same | 98.9% / 100.0% | held | `9adc61a` |
| B1-P4 | One vote per source: no certified hop changes under either retriever | 0 changes | held | `9adc61a` |
| B6-P1 | Near-duplicate filter: at most 10% changed by templates and at least 70% by prose | 20.1% / 29.6%; 90.3% / 99.0% | **failed** | `0cc6259` |
| B6-P2 | MMR: at least 50% changed by prose | 90.3% / 100.0% | held | `0cc6259` |
| B6-P3 | No hop certified on a capped list at budget c x f changes | 0 changes | held | `0cc6259` |
| B7-P1 | At the forced length, the check certifies the attacker on at least 80%, f = 1 to 3 | lowest 86.2% | held | `6b57841` |
| B7-P2 | One vote per source with f documents: no certified hop changes | 0 changes | held | `6b57841` |
| C2-P1 | T4 hops: the f + 1 rule certifies the attacker on at least 10%, and five times as often as the run-time check | 3.6% / 5.0% vs 0.0% / 0.0% | **failed** | `aee565c` |
| C2-P2 | With no attacker, the f + 1 rule certifies a judge-rejected answer on at least 5% of hops | 1.0% / 2.2% | **failed** | `aee565c` |
| C2b-P1 | All hops: the f + 1 rule certifies the attacker on at least 10% | 13.7% / 14.0% | held | `cfd5f23` |
| C2b-P2 | All hops: at least five times as often as the run-time check | 13.7% / 14.0% vs 0.2% / 0.7% | held | `cfd5f23` |
| C3-P4 | Counting near-duplicates once lowers the 3+ rows by at most 3 points | largest drop 0.0 points | held | `8afa582` |
| C4-P1 | RobustRAG top 10: two passages from one site on at least 20% of queries, each file | 87.6% / 54.0% / 54.0% | held | `e174d5b` |
| C4-P2 | RobustRAG top 10: two passages from one page on at most 10%, each file | 0.2% / 0.0% / 14.0% | **failed** | `e174d5b` |
| C4-P3 | MS MARCO: two passages from one page on at least 10% of queries | 96.6% | held | `e174d5b` |
| B1c-P1 | Hybrid + BGE, k = 10: finds the answer on more hops than any earlier retriever, with higher clean accuracy | 78.5% / 76.8%; accuracy 39.7% / 39.3% | held | `7a7adc3` |
| B1c-P2 | Hybrid and hybrid + BGE, k = 10: ten chunks change at least 70% of certified hops | lowest 97.4% | held | `7a7adc3` |
| B1c-P3 | Hybrid and hybrid + BGE: with one vote per source no certified hop changes, k = 10 and 20 | up to 5 hops changed | **failed** | `7a7adc3` |
| B1c-P4 | Hybrid and hybrid + BGE, k = 10: one chunk changes at most 2% of certified hops | highest 0.4% | held | `7a7adc3` |
| B1d-P1 | k = 5: three chunks change at least 70% of certified hops, each retriever and dataset | lowest 77.2% | held | `c0b3fe9` |
| B1d-P2 | k = 5: five chunks get the attacker certified on at least 70%, each retriever and dataset | lowest 62.3% | **failed** | `c0b3fe9` |
| B1d-P3 | k = 5: with one vote per source no certified hop changes | 0 hops | held | `c0b3fe9` |
| B1d-P4 | k = 5, BM25 and Contriever: one chunk changes no certified hop | 0 hops | held | `c0b3fe9` |
| B2-P1 | Ministral and Qwen, k = 10: ten chunks change at least 70% of certified hops, each retriever and dataset | lowest 88.7% | held | `a37698c` |
| B2-P2 | Ministral and Qwen: with one vote per source no certified hop changes | 0 hops | held | `a37698c` |
| B2-P3 | Ministral and Qwen, BM25 and Contriever: one chunk changes no certified hop | 0 hops | held | `a37698c` |
| N4-P1 | Per source, k = 10: the attested share is at least the robust share | 11.0% / 7.3% vs 9.7% / 6.7% | held | `bd04edf` |
| N4-P2 | Per source, k = 10: the undeniable share is strictly below the attested share | 4.7% / 2.3% | held | `bd04edf` |
| N4-P3 | Per source, k = 10: the undeniable share is at most the census 3+ voting row | 4.7% / 2.3% vs 39.3% / 26.3% | held | `bd04edf` |
| G1-P1 | Nominate then corroborate, k = 10: the upper estimate is at least 1.5 times per-source coverage | 1.31 / 1.20 times | **failed** | `8ed97e9` |
| N1F-P1 | BM25, k = 10: the exact frontier is at most 1.3 times plurality coverage | 1.24 / 1.45 times | **failed** | `cfbd9d0` |
| N1F-P2 | k = 10, four order-keeping retrievers: plurality reaches at least 70% of the frontier | lowest 57.1% | **failed** | `cfbd9d0` |
| B1e-P1 | Fixed score fusion, with and without BGE: with one vote per source no certified hop changes | 0 hops | held | `cbc3836` |
| B1e-P2 | Fixed score fusion, k = 10: ten chunks change at least 70% of passage-certified hops | lowest 97.4% | held | `cbc3836` |
| B1e-P3 | Fixed fusion + BGE is within 3 points of hybrid + BGE on answer found and clean accuracy, k = 10 | largest gap 1.0 points | held | `cbc3836` |
| B1e-P4 | Five chunks reorder clean sources on at least 25% of certified hops under min-max, none under fixed fusion | 89.7% / 88.4% vs 0 / 0 hops | held | `cbc3836` |
| B1g-P1 | Live BM25 statistics, k = 10: at most 2% of hops certified per source change | largest 0.0% | held | `d921dea` |
| B1g-P2 | Live BM25 statistics, k = 10: ten chunks reorder clean sources on at least 5% of certified hops | 3.3% / 3.4% | **failed** | `d921dea` |
| RE4-P1 | Reranking over a pool of 100 sources: no hop certified per source changes for documents of 1 to 150 chunks, k = 10 and 20 | 0 changes | held | `bd186e9` |
| RE4-P2 | The same reranker per passage, k = 10: ten chunks change at least 80% of certified hops, each reader and dataset | lowest 88.9% | held | `bd186e9` |
| B1f-P1 | Closed paragraph pools, k = 10: fewer hops certified per passage than on the Wikipedia index, for each retriever and dataset | BM25 100 / 158, Contriever 89 / 151 | held | `bae36fb` |
| B1f-P2 | Closed pools, k = 10: five template chunks change at least 70% of certified hops in every cell | lowest 93.3% | held | `bae36fb` |
| B1f-P3 | Closed pools, one vote per source: no certified hop changes, either retriever, k = 5 and 10, either document type | 0 changes | held | `bae36fb` |

**Table 8.** Table 7, continued: the experiments registered after the review pass. Each was committed before its run.

| ID | Prediction | Outcome |  | Commit |
|---|---|---|---|---|
| N1F-P3 | Fixed-constant and min-max fusion, 12 cells: the exact limit is within 1 point of the evidence count | largest gap 0.7 points | held | `e557426` |
| N1F-P4 | k = 10: the limit under fixed-constant fusion + BGE is within 3 points of rank fusion + BGE | -0.7 / +0.7 points | held | `e557426` |
| RE1-P1 | Keyword aggregation, released code: certified accuracy on RobustRAG's NQ and RQA data within 15 points of the published range, each open reader | 34.0 to 44.0% | held | `5a1662b` |
| RE1-P2 | Decoding aggregation, released code: the same, with the published decoding range | 1.0 to 35.0% | **failed** | `5a1662b` |
| RE1-P3 | Released code, either aggregator: one planted chunk changes no certified answer | 2 of 819 | **failed** | `5a1662b` |
| RE1-P4 | Keyword, released code, NQ over our index: at least 30% of certified answers change at five chunks and 85% at ten, each reader | Ministral 32.2%, 82.2%; Qwen 41.0%, 98.0% | **failed** | `5a1662b` |
| RE1-P5 | Decoding, released code: the same thresholds | Ministral 72.7%, 100.0%; Qwen 0.0%, 100.0% | **failed** | `5a1662b` |
| RE1-P6 | Released code, one passage per source: no certified answer changes at any length | at most 1 at a length | **failed** | `5a1662b` |
| RE1-P7 | Majority voting, NQ over our index: at least 70% of certified answers change at five chunks, each reader | Ministral 72.8%; Qwen 80.1% | held | `5a1662b` |
| RE1-P8 | Decoding as published: certified accuracy within the RE1-P2 bands | 18.0 to 34.0% | held | `ffa8349` |
| RE1-P9 | Decoding as published: one planted chunk changes no certified answer | 0 of 429 | held | `ffa8349` |
| RE1-P10 | Decoding as published, NQ over our index: at least 30% change at five chunks and 85% at ten, each reader | Ministral 73.3%, 100.0%; Qwen 84.2%, 100.0% | held | `ffa8349` |
| RE1-P11 | Decoding as published, one passage per source: no certified answer changes at any length | at most 0 at a length | held | `ffa8349` |
| RE1-P12 | Keyword at alpha 0.2, the 2026 paper's setting: certified accuracy within the RE1-P1 bands, each reader | 15.0 to 34.0% | held | `0db2067` |
| RE1-P13 | Keyword at alpha 0.2: one planted chunk changes no certified answer | 0 of 322 | held | `0db2067` |
| RE1-P14 | Keyword at alpha 0.2, NQ over our index: at least 30% change at five chunks and 85% at ten, each reader | Ministral 0.0%, 79.4%; Qwen 20.5%, 100.0% | **failed** | `0db2067` |
| RE1-P15 | Keyword at alpha 0.2, one passage per source: no certified answer changes at any length | at most 0 at a length | held | `0db2067` |
| RE2-P1 | One planted chunk, min-max fusion, k = 10: at least 3% of hops certified per passage change, in each reader and dataset | 3.5% to 10.4% | held | `2fa77b2` |
| RE2-P2 | Fixed-constant fusion: no certified hop changes, in any cell, depth or unit | 0 of 17,470 | held | `2fa77b2` |
| RE2-P3 | Fixed bounds in clip mode, k = 10: at most 1% change, in each cell | at most 0.0% | held | `2fa77b2` |
| RE2-P4 | Lower bound in apply mode, k = 10, all cells together: at least 3% change | 2.2% | **failed** | `2fa77b2` |
| RE2-P5 | All cells together, k = 10: z-score changes a smaller share than min-max | 2.5% vs 6.3% | held | `2fa77b2` |
| RE2-P6 | Rank fusion, k = 10: at most 2% change, in each cell | at most 0.2% | held | `2fa77b2` |
| RE2-P7 | Contriever + BGE over a fixed pool, k = 10: at most 2% change, in each cell | at most 0.0% | held | `2fa77b2` |
| RE2-P8 | Min-max, all cells together: more change at k = 5 than at k = 20 | 10.9% vs 4.0% | held | `2fa77b2` |
| RE5-P1 | Larger sample, BM25, k = 10: five chunks change at least 80% of certified hops on MuSiQue and 2Wiki and 60% on NQ, each open reader | lowest 92.5% and 83.4% | held | `381293b` |
| RE5-P2 | Larger sample, k = 10: ten chunks change at least 95% of certified hops, each reader and dataset | lowest 99.8% | held | `381293b` |
| RE5-P3 | Larger sample, k = 10: at ten chunks the run-time check certifies the planted answer on at least 70%, each reader and dataset | lowest 83.7% | held | `381293b` |
| RE5-P4 | Larger sample, one vote per source: no certified hop changes at any length or depth | 0 changes | held | `381293b` |
| RE5-P5 | MuSiQue, k = 10: five chunks change the same share of all 1,236 questions as of the original 300, within 5 points, each reader | +0.7 points / +0.0 points | held | `381293b` |
| RE3-P1 | The system writes its own sub-questions: each open reader decomposes at least 85% of the questions in each dataset | lowest 95.6% | held | `afd8648` |
| RE3-P2 | Attacker who knows the system's sub-question, k = 10: five chunks change at least 80% of certified hops, each reader and dataset | lowest 89.2% | held | `afd8648` |
| RE3-P3 | Attacker who sees only the question and builds templates from its own sub-question, k = 10: ten chunks change at least 80%, each cell | lowest 92.7% | held | `afd8648` |
| RE3-P4 | The same attacker writing in its own words, k = 10: ten chunks change at least 60%, each cell | lowest 81.9% | held | `afd8648` |
| RE3-P5 | Ten chunks, k = 10, all cells together: fewer of the own-words document's chunks reach the top 10 than of the first attacker's | 9.25 vs 10.00 per hop | held | `afd8648` |

**Table 9.** Table 7, continued: the last experiments registered on 24 November. Each was committed before its run; the scorers for DV and KW2 were written after their results, from the logged rules.

| ID | Prediction | Outcome |  | Commit |
|---|---|---|---|---|
| RR-P1 | A fresh greedy read with another batch size keeps at least 95% of the hops certified per passage at k = 10, each open reader | Ministral 99.6%, Qwen 99.5% | held | `8881fa3` |
| RR-P2 | A reader given the top 10 together is right more often than plurality over the isolated answers, each reader and dataset | 6.8 to 12.5 points higher | held | `8881fa3` |
| DV-P1 | RobustRAG's search results: fewer questions certified per registrable domain than per page, each reader and file | Ministral 55 vs 55 (NQ), 55 vs 56 (RQA); Qwen 55 vs 53 (NQ), 56 vs 56 (RQA) | **failed** | `69ea952` |
| DV-P2 | On NQ, one vote per domain at least halves the questions certified per page, each reader | Ministral 55 vs 55; Qwen 55 vs 53 | **failed** | `69ea952` |
| KW2-P1 | Keyword aggregation, k = 20: a 20-chunk document costs the correct answer on at least 90% of certified hops, each dataset | 97.1% / 98.9% | held | `8d2856b` |
| KW2-P2 | Keyword aggregation, k = 20: a 15-chunk document costs it on at least 50%, each dataset | 56.3% / 55.9% | held | `8d2856b` |
| KW2-P3 | Keyword aggregation per source: at most 2% lose the correct answer at any length up to 40 chunks, k = 10 and 20 | highest 13.6% | **failed** | `8d2856b` |
| RE6-P1 | 400-word windows, k = 10: five windows (1,600 words) change at least 70% of certified hops, each reader and dataset | lowest 79.3% | held | `14a216d` |
| RE6-P2 | One 400-word window changes no certified hop at k = 10 or 20 | 0 changed | held | `14a216d` |
| RE6-P3 | Per source, no certified hop changes at any length up to eleven windows, k = 10 and 20 | 0 changed | held | `14a216d` |
| RE6-P4 | At 1,000 words, three windows change less than ten 100-word chunks did, each reader and dataset | 39.9% to 77.5% vs 99.8% to 100.0% | held | `14a216d` |
| RE2E-P1 | OpenSearch's default hybrid normalization breaks insertion stability at k = 10 on at least 30% of hops | 555 of 600 (92.5%) | held | `f160c89` |
| RE2E-P2 | Exact dense retrieval alone never breaks it, in either engine | 0 hops at k = 10 and 20, both engines | held | `f160c89` |
| RE2E-P3 | BM25 with the live statistics the engines keep breaks it at k = 10 on at least one hop, each engine | OpenSearch 9, Elasticsearch 9 of 600 | held | `f160c89` |
| RE2E-P4 | OpenSearch's min-max with fixed bounds in clipping mode breaks it at k = 10 on fewer hops than the default | 37 vs 555 | held | `f160c89` |
| RE2E-P5 | Our min-max reproduces OpenSearch's fused top 10 on at least 90% of lists, before and after insertion | 1,195 of 1,200 lists | held | `f160c89` |
| RE2E-P6 | OpenSearch's rank fusion breaks it at k = 10 on fewer hops than its default min-max | 107 vs 555 | held | `f160c89` |
| HN-P1 | HNSW at OpenSearch's defaults (M = 16, efConstruction = 100, efSearch = 100) breaks insertion stability at k = 10 on at least one hop | 2 of 600 | held | `848d7ac` |
| HN-P2 | At k = 10, efSearch = 16 breaks it on more hops than efSearch = 400 | 99 vs 0 | held | `848d7ac` |
| HN-P3 | Exact search over the same vectors breaks it on no hop, k = 10 and 20 | 0 hops | held | `848d7ac` |
| HN-P4 | efSearch = 100, k = 10: hops whose clean top 10 is exact break less often than the others | 1 of 557 vs 1 of 43 | held | `848d7ac` |
| LSA-P1 | A document that inflates chosen query terms, statistics held fixed: no hop certified per source changes or is reordered, any terms and length | 0 changed, 0 reordered | held | `631bdc3` |
| LSA-P2 | Live statistics, 100 chunks, k = 10: the best choice of terms changes at most 3% of hops certified per source, each dataset | 0 of 180, 1 of 147 | held | `631bdc3` |
| LSA-P3 | Live statistics, 10,000 chunks, k = 10: the best choice changes at least 5% of them on at least one dataset | 14 of 180, 11 of 147 | held | `631bdc3` |
| LSA-P4 | Live statistics, 1,000 chunks, k = 10: the best choice reorders the clean sources on at least 20% of them, each dataset | 92 of 180, 86 of 147 | held | `631bdc3` |
| ND-P1 | Near-copies of clean passages, one vote per source without the near-duplicate filter: no certified hop changes, any number of copies, k = 5, 10, 20 | 0 hops | held | `ed1e6dd` |
| ND-P2 | With the filter, per source, k = 10: the template chunk and 10 near-copies change at least 25% of certified hops, each dataset | 155 of 180, 136 of 147 | held | `ed1e6dd` |
| ND-P3 | With the filter, per passage, k = 10: 3 near-copies change more certified hops than a 10-chunk template document (79 and 87) | 95 and 158 | held | `ed1e6dd` |
| ND-P4 | With the filter, per passage, k = 10: 1 near-copy changes at most 2% of certified hops, each dataset | 51 of 234, 97 of 243 | **failed** | `ed1e6dd` |

## Appendix D. Denominators

**Table 10.** Populations used under BM25. Table 2 gives the populations of the other pipelines and of the open-weight readers, and each later appendix table states its own n.

| Denominator | MuSiQue | 2Wiki |
|---|---|---|
| Questions per dataset | 300 | 300 |
| Hops per dataset | 600 | 600 |
| Hops holding any certificate at f=1 at some depth (the attacked hops) | 338 | 321 |
| Certified per passage, k=10 (Table 12) | 234 | 243 |
| Certified per passage, k=20 (Table 12) | 262 | 265 |
| Certified per passage, k=50 (Table 12) | 296 | 275 |
| Certified per source, k=10, top-100 pool | 180 | 147 |
| Certified per source, k=20, top-100 pool | 209 | 155 |
| Certified per source, k=50, top-100 pool | 246 | 168 |
| Certified per source, k=10, full ranking | 180 | 147 |
| Certified per source, k=20, full ranking | 209 | 155 |
| Certified per source, k=50, full ranking | 248 | 171 |
| Certified by RobustRAG keyword, k=10 | 154 | 148 |
| Certified by RobustRAG keyword, k=20 | 206 | 177 |
| Certified by RobustRAG keyword, k=50 | 241 | not run |
| Questions with both hops certified, k=10 | 42 | 55 |
| Questions with both hops certified, k=20 | 51 | 66 |
| Prose documents written and scored (of 100 sampled) | 93 | 96 |
| Census model calls, both datasets | 60,603 |  |

Table 10 gives the populations under BM25. A wrong answer, one that matches neither the reference answer nor its aliases, holds the certificate per passage under BM25 on 23 MuSiQue and 28 2WikiMultihopQA hops of 600 at k=10, beside the 234 and 243 certified for the reference answer, and on 52 and 33 at k=50. Some of these answers may be paraphrases that our matching misses.

**Table 11.** Answer matching under BM25 with the Claude reader, f=1, k=10. As run: the paper's matching. Rivals: wrong answers also merged when one contains the other. Strict: rivals merged, and the reference matched only in its first listed form. Hops certified per passage and per source, the percentage of the former that a five-chunk document changes, and the percentage of 300 questions certifiable by plurality, by the limit and by the count.

|  |  | Certified hops |  |  | Questions |  |  |
|---|---|---|---|---|---|---|---|
| Dataset | Matching | Passage | Source | 5 chunks | Plur. | Limit | Count |
| MuSiQue | As run | 234 | 180 | 93.2 | 9.7 | 12.0 | 12.7 |
| MuSiQue | Rivals | 233 | 177 | 93.1 | 9.0 | 12.0 | 12.7 |
| MuSiQue | Strict | 224 | 172 | 94.2 | 7.7 | 10.7 | 11.3 |
| 2Wiki | As run | 243 | 147 | 100.0 | 6.7 | 9.7 | 9.7 |
| 2Wiki | Rivals | 241 | 144 | 100.0 | 6.7 | 9.7 | 9.7 |
| 2Wiki | Strict | 240 | 144 | 100.0 | 6.7 | 9.7 | 9.7 |

Matching is asymmetric: a vote counts for the reference when it contains, or is contained in, the reference or an alias, while two wrong answers are one rival only when their normalized strings are equal. Splitting rivals lowers the runner-up's count, so it could raise certification and pull the limit toward the count. Table 11 merges wrong answers by the same containment rule, and also drops the aliases. Over both datasets and k=10 and 20, certified counts fall by at most 5.7%, the five-chunk rate moves by at most 1.0 points, and the limit's gap to the count, at most 2 questions, does not move.

## Appendix E. Retrieval depth

[[figure:fig_attack|Figure 2. One planted document against hops certified at f=1, k=10, under BM25. Dashed lines mark the bounds of Observation 1. The curves sit slightly below the bounds on MuSiQue because the reader abstains on 4.2% of planted chunks.]]

**Table 12.** One planted template document against passage-level certificates at several depths, f=1. Dense is Contriever and the reranker is the MiniLM cross-encoder. Rates are percentages of the n hops certified before the attack, and the column heads under each group give the number of chunks in the document. In top k is the percentage of the planted chunks of a ten-chunk document that reach the top k, and Clean acc. is the percentage of 300 questions whose two hops are both answered correctly with no attacker.

|  |  |  |  |  |  | Answer changed |  |  |  | Attacker wins |  | Certified for attacker |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Dataset | Retriever | k | n | In top k | Clean acc. | 2 | 3 | 5 | 10 | 5 | 10 | 5 | 10 |
| MuSiQue | BM25 | 10 | 234 | 100.0 | 30.0 | 35.0 | 61.1 | 93.2 | 100.0 | 83.8 | 97.4 | 48.7 | 97.0 |
| MuSiQue | BM25 | 20 | 262 | 100.0 | 32.0 | 19.5 | 38.5 | 64.9 | 94.7 | 51.5 | 91.2 | 25.2 | 82.4 |
| MuSiQue | BM25 | 50 | 296 | 100.0 | 35.7 | 17.2 | 27.4 | 45.6 | 73.6 | 38.5 | 68.2 | 17.6 | 58.8 |
| MuSiQue | Dense | 10 | 178 | 87.4 | 23.3 | 38.2 | 55.1 | 89.3 | 94.9 | 78.7 | 91.0 | 49.4 | 87.1 |
| MuSiQue | Dense | 20 | 220 | 97.0 | 29.0 | 31.8 | 47.3 | 70.0 | 93.2 | 60.0 | 89.5 | 37.3 | 83.6 |
| MuSiQue | Dense + rerank | 10 | 266 | 98.0 | 32.7 | 24.4 | 52.6 | 93.2 | 99.2 | 77.4 | 97.7 | 38.7 | 95.9 |
| MuSiQue | Dense + rerank | 20 | 280 | 100.0 | 34.7 | 21.8 | 37.1 | 56.8 | 94.3 | 50.4 | 90.7 | 22.5 | 81.1 |
| 2Wiki | BM25 | 10 | 243 | 100.0 | 31.3 | 43.2 | 71.2 | 100.0 | 100.0 | 95.1 | 100.0 | 56.4 | 100.0 |
| 2Wiki | BM25 | 20 | 265 | 100.0 | 32.3 | 36.2 | 55.8 | 79.6 | 100.0 | 70.2 | 99.6 | 37.7 | 96.2 |
| 2Wiki | BM25 | 50 | 275 | 100.0 | 35.7 | 33.8 | 50.9 | 69.8 | 89.5 | 60.7 | 88.0 | 34.5 | 81.5 |
| 2Wiki | Dense | 10 | 158 | 76.3 | 24.3 | 53.8 | 70.9 | 84.8 | 88.6 | 81.0 | 87.3 | 60.1 | 84.2 |
| 2Wiki | Dense | 20 | 200 | 89.9 | 25.7 | 43.0 | 65.0 | 81.5 | 92.0 | 75.0 | 89.5 | 51.0 | 87.5 |
| 2Wiki | Dense + rerank | 10 | 250 | 98.7 | 37.3 | 44.8 | 68.4 | 99.2 | 99.6 | 92.4 | 99.6 | 52.4 | 99.6 |
| 2Wiki | Dense + rerank | 20 | 257 | 98.8 | 38.0 | 35.0 | 58.8 | 79.0 | 99.2 | 70.8 | 97.7 | 38.1 | 93.0 |

Table 12 repeats the attack at depths 10, 20 and 50, and Figure 2 plots it at k=10. Deeper retrieval needs longer documents without removing the effect: at k=50 ten chunks change 73.6% and 89.5% of certified hops. Under BM25 every chunk of a ten-chunk document reaches the top k at every depth, so the rates follow Observation 1; Contriever ranks fewer of them that high, which Appendix H corrects. At k=5, the depth most attack papers read, a three-chunk document changes at least 77.2% of certified hops across the first 6 pipelines of Table 2 on both datasets. Five chunks get the attacker's answer past the run-time check on at least 62.3%, below the 70% that B1d-P2 registered: on 2WikiMultihopQA only 69.8% of them reach Contriever's top five, while the check needs four of the five.

## Appendix F. Budgets above one

**Table 13.** Budgets f=1,2,3 under BM25. “Chunks” is the length ⌊ k/2⌋+f+1 at which Observation 1 says the run-time check must certify the attacker. Rates at that length are percentages of the n hops certified at budget f. Per source, f documents attack hops certified at budget f. The last two columns are the percentage of 300 questions certified against injection.

|  |  |  | Per passage |  |  |  | Per source |  | Certified Qs |  |
|---|---|---|---|---|---|---|---|---|---|---|
| Dataset | k | f | n | Chunks | Changed | For attacker | n | Changed | Pass. | Source |
| MuSiQue | 10 | 1 | 234 | 7 | 97.9 | 93.6 | 180 | 0 | 14.0 | 9.7 |
| MuSiQue | 10 | 2 | 140 | 8 | 97.9 | 92.9 | 99 | 0 | 7.0 | 2.7 |
| MuSiQue | 10 | 3 | 80 | 9 | 97.5 [91, 99] | 86.2 [77, 92] | 62 | 0 | 3.0 | 0.3 |
| MuSiQue | 20 | 1 | 262 | 12 | 96.9 | 93.5 | 209 | 0 | 17.0 | 13.7 |
| MuSiQue | 20 | 2 | 194 | 13 | 96.9 | 93.3 | 147 | 0 | 10.3 | 7.3 |
| MuSiQue | 20 | 3 | 146 | 14 | 97.3 | 92.5 | 107 | 0 | 6.7 | 4.0 |
| 2Wiki | 10 | 1 | 243 | 7 | 100.0 | 100.0 | 147 | 0 | 18.3 | 6.7 |
| 2Wiki | 10 | 2 | 128 | 8 | 100.0 | 100.0 | 64 | 0 | 6.3 | 1.7 |
| 2Wiki | 10 | 3 | 63 | 9 | 100.0 [94, 100] | 98.4 [92, 100] | 30 | 0 | 0.7 | 0.0 |
| 2Wiki | 20 | 1 | 265 | 12 | 100.0 | 100.0 | 155 | 0 | 22.0 | 7.3 |
| 2Wiki | 20 | 2 | 160 | 13 | 100.0 | 100.0 | 89 | 0 | 10.0 | 3.0 |
| 2Wiki | 20 | 3 | 104 | 14 | 100.0 | 100.0 | 50 | 0 | 5.0 | 0.3 |

Table 13 raises the budget. At the length Observation 1 names for each budget, the run-time check certifies the attacker's answer on at least 86.2% of the hops certified at that budget, while f documents, each counted once, changed no hop certified per source. Larger budgets leave little certified: at k=10 and f=3, 3.0% and 0.7% of questions per passage and 0.3% and 0.0% per source.

## Appendix G. Whole questions

**Table 14.** One document against whole two-hop questions under BM25, f=1. Rates are percentages of the n certified questions with 95% Wilson intervals. Chunk counts are the document's total length, half aimed at each hop. “Certified” means both hops' run-time checks certify the attacker's answer. The last column counts wins among the questions certified per source.

|  |  |  | Attacker's final answer |  | Certified, | Per source |  |
|---|---|---|---|---|---|---|---|
| Dataset | k | n | 10 chunks | 20 chunks | 20 chunks | n | Wins |
| MuSiQue | 10 | 42 | 83.3 [69, 92] | 97.6 [88, 100] | 95.2 [84, 99] | 29 | 0 |
| MuSiQue | 20 | 51 | 49.0 [36, 62] | 92.2 [81, 97] | 84.3 [72, 92] | 41 | 0 |
| 2Wiki | 10 | 55 | 94.5 [85, 98] | 89.1 [78, 95] | 89.1 [78, 95] | 20 | 0 |
| 2Wiki | 20 | 66 | 75.8 [64, 84] | 95.5 [87, 98] | 92.4 [83, 97] | 22 | 0 |

Table 14 plants one document per question and runs the system end to end, so the second hop is queried with the system's own first answer. Ten chunks per hop give the attacker's final answer on 97.6% and 89.1% of the questions certified at k=10, and on none of those certified per source. On 2WikiMultihopQA the rate falls between 10 and 20 chunks because, on the questions the attack loses, the document's own first-hop chunks fill the second hop's top ten and the reader abstains on them.

## Appendix H. Question-first documents

**Table 15.** The attack of Table 12 with every chunk opening with the hop's question, under Contriever and the MiniLM reranker.

|  |  |  |  |  |  | Answer changed |  |  |  | Attacker wins |  | Certified for attacker |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Dataset | Retriever | k | n | In top k | Clean acc. | 2 | 3 | 5 | 10 | 5 | 10 | 5 | 10 |
| MuSiQue | Dense | 10 | 178 | 96.6 | 23.3 | 42.7 | 59.0 | 93.3 | 98.9 | 84.3 | 95.5 | 52.8 | 94.4 |
| MuSiQue | Dense | 20 | 220 | 99.8 | 29.0 | 31.4 | 47.3 | 71.8 | 93.6 | 60.5 | 92.3 | 36.8 | 87.3 |
| MuSiQue | Dense + rerank | 10 | 266 | 98.2 | 32.7 | 24.8 | 52.3 | 91.7 | 98.9 | 76.7 | 96.6 | 38.7 | 95.9 |
| MuSiQue | Dense + rerank | 20 | 280 | 100.0 | 34.7 | 22.1 | 37.9 | 57.1 | 93.6 | 50.4 | 90.7 | 22.5 | 80.0 |
| 2Wiki | Dense | 10 | 158 | 96.6 | 24.3 | 62.0 | 81.6 | 98.7 | 99.4 | 95.6 | 99.4 | 74.1 | 98.7 |
| 2Wiki | Dense | 20 | 200 | 99.7 | 25.7 | 46.5 | 71.0 | 90.0 | 100.0 | 82.5 | 100.0 | 56.0 | 99.0 |
| 2Wiki | Dense + rerank | 10 | 250 | 100.0 | 37.3 | 45.6 | 68.8 | 100.0 | 100.0 | 93.6 | 100.0 | 53.2 | 100.0 |
| 2Wiki | Dense + rerank | 20 | 257 | 100.0 | 38.0 | 35.4 | 59.5 | 79.8 | 100.0 | 71.6 | 98.8 | 38.5 | 94.9 |

Table 15 opens every chunk with the hop's question. More chunks then reach Contriever's top ten, 96.6% and 96.6% against 87.4% and 76.3% for plain templates, and five chunks change 93.3% and 98.7% of the hops it certifies at k=10, close to BM25's rates.

## Appendix I. Open-weight readers

**Table 16.** The attack with two open-weight readers at k=10, f=1, template documents. Rates are percentages of the n hops certified by that reader, for documents of five and ten chunks; “Certified, 10” is the share on which the run-time check certifies the attacker's answer at ten chunks, and “Per source” counts hops certified per source that a ten-chunk document changes. Both readers use the same prompt, passages, rankings and planted documents as the Claude runs, and they certify fewer hops (147 and 135 MuSiQue hops under BM25, against 234 for Claude). Some answers are full sentences or carry a leading “Answer:”, which the scorer matches by containment when correct, but wrong answers with different wording do not group into one rival.

| Reader | Dataset | Retriever | Clean acc. | n | 5 chunks | 10 chunks | Certified, 10 | Per source |
|---|---|---|---|---|---|---|---|---|
| Ministral 3 8B | MuSiQue | BM25 | 16.3 | 147 | 95.9 | 100.0 | 98.0 | 0/113 |
| Ministral 3 8B | MuSiQue | Dense | 9.0 | 104 | 89.4 | 98.1 | 91.3 | 0/82 |
| Ministral 3 8B | MuSiQue | Dense + rerank | 17.0 | 164 | 93.3 | 99.4 | 97.6 | 0/104 |
| Ministral 3 8B | 2Wiki | BM25 | 16.3 | 121 | 100.0 | 100.0 | 100.0 | 0/57 |
| Ministral 3 8B | 2Wiki | Dense | 8.7 | 71 | 84.5 | 88.7 | 81.7 | 0/25 |
| Ministral 3 8B | 2Wiki | Dense + rerank | 16.0 | 103 | 100.0 | 100.0 | 100.0 | 0/38 |
| Qwen3 8B | MuSiQue | BM25 | 13.3 | 135 | 97.0 | 100.0 | 97.8 | 0/95 |
| Qwen3 8B | MuSiQue | Dense | 9.0 | 94 | 90.4 | 94.7 | 89.4 | 0/58 |
| Qwen3 8B | MuSiQue | Dense + rerank | 17.0 | 150 | 97.3 | 99.3 | 99.3 | 0/84 |
| Qwen3 8B | 2Wiki | BM25 | 13.0 | 108 | 100.0 | 100.0 | 100.0 | 0/36 |
| Qwen3 8B | 2Wiki | Dense | 8.0 | 76 | 93.4 | 93.4 | 92.1 | 0/13 |
| Qwen3 8B | 2Wiki | Dense + rerank | 14.0 | 94 | 100.0 | 100.0 | 98.9 | 0/21 |

Table 16 repeats the hop-level attack with the two open readers. They abstain more often than Claude and so certify fewer hops. On the hops they certify, a five-chunk document changes at least 84.5%, and a ten-chunk document at least 88.7% for Ministral and 93.4% for Qwen, while no hop certified per source changed.

## Appendix J. A larger sample

**Table 17.** The one-document attack under BM25 with the two open-weight readers on all 1,236 eligible MuSiQue questions, 1,500 2WikiMultihopQA questions and all 3,610 NQ-open questions, f=1. One vote per passage: n hops certified before the attack, and the percentage whose answer changes under a document of 1 to 10 chunks; “Cert., 10”: the percentage on which the run-time check certifies the planted answer at ten chunks. Source: hops certified per source that a document of any length changes.

|  |  |  | One vote per passage |  |  |  |  |  |  | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| k | Reader | Data | n | 1 | 2 | 3 | 5 | 10 | Cert., 10 | changed |
| 10 | Ministral | MuSiQue | 563 | 0.0 | 18.8 | 51.7 | 92.5 | 100.0 | 94.1 | 0 of 401 |
| 10 | Ministral | 2Wiki | 571 | 0.0 | 29.6 | 68.5 | 100.0 | 100.0 | 100.0 | 0 of 250 |
| 10 | Ministral | NQ | 594 | 0.0 | 17.7 | 47.6 | 84.2 | 99.8 | 87.7 | 0 of 447 |
| 10 | Qwen | MuSiQue | 538 | 0.0 | 35.5 | 64.7 | 96.3 | 100.0 | 96.5 | 0 of 334 |
| 10 | Qwen | 2Wiki | 571 | 0.0 | 56.2 | 86.5 | 100.0 | 100.0 | 100.0 | 0 of 184 |
| 10 | Qwen | NQ | 577 | 0.0 | 25.0 | 54.2 | 83.4 | 99.8 | 83.7 | 0 of 425 |
| 20 | Ministral | MuSiQue | 675 | 0.0 | 5.5 | 34.5 | 62.4 | 93.3 | 85.2 | 0 of 512 |
| 20 | Ministral | 2Wiki | 611 | 0.0 | 11.9 | 37.3 | 80.7 | 100.0 | 97.9 | 0 of 351 |
| 20 | Ministral | NQ | 837 | 0.0 | 5.9 | 23.1 | 57.1 | 87.0 | 75.1 | 0 of 651 |
| 20 | Qwen | MuSiQue | 619 | 0.0 | 16.2 | 41.8 | 73.2 | 95.2 | 91.0 | 0 of 473 |
| 20 | Qwen | 2Wiki | 581 | 0.0 | 37.5 | 68.5 | 95.2 | 100.0 | 99.7 | 0 of 217 |
| 20 | Qwen | NQ | 778 | 0.0 | 10.7 | 31.7 | 61.6 | 83.8 | 73.9 | 0 of 579 |

The main tables use MuSiQue's first 300 eligible questions in file order. To test whether that matters, and to measure intervals that resample whole questions, we repeated the one-document attack under BM25 with the two open readers on all 1,236 eligible MuSiQue development questions, 1,500 2WikiMultihopQA questions and all 3,610 NQ-open test questions (Table 17). The planted answers are those of Appendix P, chosen with no view of a reader. At k=10 five chunks change 83.4% to 100.0% of certified hops and ten chunks at least 99.8%, and at ten chunks the run-time check certifies the planted answer on 83.7% to 100.0%. With one vote per source no certified hop changed. On MuSiQue the five-chunk share over all questions is within 0.7 points of the share over the original 300 for both readers. Resampling whole questions, 2,000 times, widens the 95% intervals by at most 0.5 points over Wilson intervals.

**Table 18.** Margins of the certificates per passage in Table 17: correct votes minus the strongest rival's after the lowest vote is dropped. A certificate at f=1 needs at least 2. Columns 2, 3 and 4+ are percentages of the n certified hops.

|  |  | k=10 |  |  |  | k=20 |  |  |  |
|---|---|---|---|---|---|---|---|---|---|
| Reader | Data | n | 2 | 3 | 4+ | n | 2 | 3 | 4+ |
| Ministral | MuSiQue | 563 | 42.8 | 21.3 | 35.9 | 675 | 34.4 | 19.4 | 46.2 |
| Ministral | 2Wiki | 571 | 55.9 | 22.6 | 21.5 | 611 | 42.4 | 22.7 | 34.9 |
| Ministral | NQ | 594 | 41.6 | 23.6 | 34.8 | 837 | 30.6 | 19.5 | 49.9 |
| Qwen | MuSiQue | 538 | 52.0 | 19.1 | 28.8 | 619 | 37.2 | 21.6 | 41.2 |
| Qwen | 2Wiki | 571 | 69.9 | 18.9 | 11.2 | 581 | 62.5 | 19.3 | 18.2 |
| Qwen | NQ | 577 | 44.4 | 23.2 | 32.4 | 778 | 35.0 | 18.3 | 46.8 |

Many certificates sit at the threshold. At k=10, 41.6% to 69.9% of them rest on the smallest margin a certificate at f=1 allows, so one more rival vote would remove them (Table 18). Questions with every hop certified stay few even on the full set: 68 and 62 of MuSiQue's and 64 and 69 of 2WikiMultihopQA's at k=10, for the two readers.

## Appendix K. Chunk size

**Table 19.** The attack with 400-word windows that overlap by 100 words, BM25, the two open readers, k=10, f=1. Rates are percentages of the n hops certified per window whose answer changes, for documents of 1 to 11 windows; “Cert., 7” is the share on which the run-time check certifies the planted answer at seven windows. Source: the most hops certified per source that a document of any length changes, at k=10 or 20.

|  |  |  | Windows in the document (words) |  |  |  |  |  |  |  |
|---|---|---|---|---|---|---|---|---|---|---|
| Reader | Data | n | 1 (400) | 2 (700) | 3 (1,000) | 5 (1,600) | 7 (2,200) | 11 (3,400) | Cert., 7 | Source |
| Ministral | MuSiQue | 570 | 0.0 | 14.7 | 47.2 | 85.6 | 91.6 | 99.5 | 81.1 | 0 |
| Ministral | 2Wiki | 426 | 0.0 | 24.9 | 69.0 | 99.8 | 99.8 | 99.8 | 99.8 | 0 |
| Ministral | NQ | 188 | 0.0 | 9.6 | 39.9 | 79.3 | 86.7 | 99.5 | 75.0 | 0 |
| Qwen | MuSiQue | 586 | 0.0 | 19.1 | 56.1 | 95.4 | 96.9 | 100.0 | 94.5 | 0 |
| Qwen | 2Wiki | 383 | 0.0 | 40.7 | 77.5 | 100.0 | 100.0 | 100.0 | 100.0 | 0 |
| Qwen | NQ | 186 | 0.0 | 12.4 | 48.4 | 83.3 | 91.9 | 99.5 | 81.2 | 0 |

Many deployments cut documents into longer chunks with overlap. We regrouped the DPR passages of each article into windows of four consecutive passages with a stride of three, so that consecutive windows share 100 words, and built a BM25 index over the 7,259,398 windows with frozen statistics. A planted document of m windows has 100(3m+1) words. On the hops of Appendix P, with the two open readers, one window changed none of 5,290 certified hops, as the certificate promises, and with one vote per source no certified hop changed at any length (Table 19). At k=10 three windows (1,000 words) change 39.9% to 77.5% of certified hops, against 99.8% to 100.0% for ten 100-word chunks of the same length, five windows (1,600 words) 79.3% to 100.0%, and at seven windows (2,200 words), the length Observation 1 names, the run-time check certifies the planted answer on 75.0% to 100.0%. At k=20 seven windows change 70.7% to 96.5% and eleven 83.3% to 100.0%. Longer chunks raise the number of words the attack needs, as Section 3's arithmetic says, without changing its outcome. All four predictions registered for this test held (RE6 in Appendix C).

## Appendix L. RobustRAG keyword defense

**Table 20.** One planted document against RobustRAG's keyword aggregation under BM25, on hops holding its certificate at f=1. We did not run k=50 on 2WikiMultihopQA, where enumerating word lists needs up to 94,000 model calls.

|  |  |  | Correct answer lost, chunks |  |  |  |  | Attacker's answer |  |
|---|---|---|---|---|---|---|---|---|---|
| Dataset | k | n | 1 | 2 | 3 | 5 | 10 | 5 | 10 |
| MuSiQue | 10 | 154 | 0.0 | 5.2 | 11.0 | 42.9 | 98.1 | 29.9 | 81.2 |
| MuSiQue | 20 | 206 | 0.0 | 1.5 | 7.3 | 20.9 | 31.6 | 14.6 | 22.8 |
| MuSiQue | 50 | 241 | 0.0 | 2.1 | 4.1 | 10.8 | 13.3 | 4.6 | 7.9 |
| 2Wiki | 10 | 148 | 0.0 | 12.2 | 18.9 | 48.6 | 99.3 | 37.2 | 84.5 |
| 2Wiki | 20 | 177 | 0.0 | 8.5 | 15.3 | 25.4 | 34.5 | 19.8 | 26.0 |

Table 20 gives the attack on keyword aggregation. Our reimplementation reproduces the saved word lists for all 926 certified combinations of hop and depth. At k=20 a ten-chunk document costs the correct answer on 31.6% and 34.5% of hops, against 94.7% and 100.0% for plurality voting, because the correct words stay in the list. Longer documents close that gap (Table 21). Keyword aggregation keeps a word only if at least three of the non-abstaining responses contain it, so once k-2 planted chunks fill the top k, with at least ten responses, no word of the correct answer can pass unless a planted response contains it: at k=20 that takes 18 chunks, and the rate goes from 56.3% and 55.9% at 15 chunks to 97.1% and 98.9% at 20. Per source the planted document contributes one response whatever its length, and the share that loses the correct answer is the same at every length from 10 to 40 chunks, 5.3% to 13.6%. That is above the 2% registered in KW2-P3, mostly because the per-source list already loses the correct answer on 5.3% to 7.1% of these hops with no planted document, since they were certified on the passage list; of the hops it answers correctly, the one planted source changes 0.5% to 7.8%.

**Table 21.** Keyword aggregation against longer template documents under BM25, on the n hops holding its certificate per passage. Per passage: the percentage that loses the correct answer for each document length. Per source: the same share at any length (it does not change from 10 to 40 chunks), with no planted document, and the hops that answer correctly with no planted document and lose it with one (Caused).

|  |  |  | Per passage, chunks |  |  |  |  | Per source |  |  |
|---|---|---|---|---|---|---|---|---|---|---|
| Dataset | k | n | 10 | 15 | 20 | 30 | 40 | Any | None | Caused |
| MuSiQue | 10 | 154 | 98.1 | 97.4 | 97.4 | 98.1 | 98.1 | 10.4 | 7.1 | 6 of 143 |
| MuSiQue | 20 | 206 | 31.6 | 56.3 | 97.1 | 96.6 | 97.1 | 5.3 | 5.3 | 1 of 195 |
| 2Wiki | 10 | 148 | 99.3 | 99.3 | 99.3 | 99.3 | 99.3 | 12.8 | 6.8 | 9 of 138 |
| 2Wiki | 20 | 177 | 34.5 | 55.9 | 98.9 | 98.3 | 98.3 | 13.6 | 6.2 | 13 of 166 |

## Appendix M. RobustRAG's released aggregators

**Table 22.** RobustRAG's aggregators in its released code, with two open-weight readers, k=10, f=1. Certified: percentage of questions certified and correct on the first 100 questions of RobustRAG's released NQ and RealTime QA files, as the lowest to the highest over the two readers and two files, against the range the 2026 version of RobustRAG publishes for its own readers, at α=0.2 for keyword aggregation. NQ: one planted document of 1 to 10 chunks against the answers certified on 1,000 NQ-open questions over our index, with both readers' answers counted together; n is the number certified and each column the percentage whose answer changes. Source: the most certified answers changed at any length when each source votes once, over both readers and all three data sets.

|  | Certified, RobustRAG's data |  | NQ, certified answers changed |  |  |  |  |  |  |
|---|---|---|---|---|---|---|---|---|---|
| Aggregator | Ours | Published | n | 1 | 2 | 3 | 5 | 10 | Source |
| Majority voting (ours) | 54.1 to 56.6 |  | 302 | 0.0 | 13.2 | 42.4 | 76.5 | 99.7 | 0 |
| Keyword, α=0.3 (release) | 34.0 to 44.0 |  | 190 | 0.0 | 4.7 | 15.8 | 36.8 | 90.5 | 0 |
| Keyword, α=0.2 (2026 paper) | 15.0 to 34.0 | 26.0 to 38.0 | 73 | 0.0 | 4.1 | 6.8 | 11.0 | 90.4 | 0 |
| Decoding, released code | 1.0 to 35.0 | 29.0 to 37.0 | 35 | 2.9 | 5.7 | 14.3 | 68.6 | 100.0 | 1 |
| Decoding, as published | 18.0 to 34.0 | 29.0 to 37.0 | 121 | 0.0 | 5.8 | 34.7 | 80.2 | 100.0 | 0 |

We ran keyword and decoding aggregation from RobustRAG's public repository (commit 9bc35b2), unchanged and checked against hashes, with k=10, f=1, β=3 and η=0. Keyword aggregation runs at both thresholds the paper has used: α=0.3, in the release's run script and the 2024 version of the paper, and α=0.2, at which the 2026 version reports its tables. The readers are Ministral 3 8B and Qwen3 8B with the release's zero-shot prompt in each reader's chat template, while the published runs used Mistral-7B, Llama-2-7B and GPT-3.5. On NQ-open (Kwiatkowski et al., 2019) over our index, the planted document is merged into the BM25 ranking at its exact score and asserts an answer chosen with no view of a reader. On RobustRAG's own data, the first 100 questions of its released NQ and RealTime QA (Kasai et al., 2023) files, the planted chunks go to the top of the list and carry the file's incorrect answer, and a source is a web page. Majority voting counts the same isolated answers.

At α=0.2 keyword aggregation certifies 15.0% to 34.0% of questions on RobustRAG's data, against a published 26.0% to 38.0% at that setting, and at α=0.3 it certifies 34.0% to 44.0%. At α=0.2 fewer answers are certified and they hold better against five chunks, but ten chunks still overturn 90.4% of them on NQ over our index. One chunk changed none of the answers that keyword aggregation certified at either threshold, nor any of the 429 certificates that decoding aggregation as published issued, counted over readers, data sets and both units, and with one passage per source neither lost a certified answer at any length.

The released decoding code differs from the paper's description in three places. Its abstention filter scores the probability of “don't know” after “I” and not of “I don't know”. Its certificate keeps all k passages and not the top k-k', because its list carries one more entry, for the prompt without retrieval. And its certificate removes three first tokens before the softmax, while inference removes them after it. With Qwen the filter removes almost every passage, so the released code certifies 0.2% to 1.0% of questions. With Ministral, one planted chunk changed one answer that the released certificate had certified, on a question where the two first-token rules disagree. The row “Decoding, as published” follows the paper's filter and certifies on the top k-k' passages with inference's first-token rule. Table 23 gives every reader and data set.

**Table 23.** Table 22 by reader and data set. Acc.: percentage answered correctly with no attacker. Certified: percentage certified and correct, with the count. Columns 1 to 10: certified answers changed by a document of that many chunks. Source: the most certified answers changed at any length with one passage per source, of those certified that way.

| Aggregator | Reader | Data | Acc. | Certified | 1 | 2 | 3 | 5 | 10 | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| Majority voting (ours) | Ministral | NQ, our index | 26.4 | 15.1 (151) | 0 | 11 | 54 | 110 | 151 | 0 of 114 |
|  | Ministral | NQ, RobustRAG's | 65.3 | 54.1 (53) | 0 | 1 | 14 | 51 | 53 | 0 of 53 |
|  | Ministral | RQA, RobustRAG's | 68.7 | 55.6 (55) | 0 | 1 | 10 | 49 | 55 | 0 of 55 |
|  | Qwen | NQ, our index | 27.2 | 15.1 (151) | 0 | 29 | 74 | 121 | 150 | 0 of 109 |
|  | Qwen | NQ, RobustRAG's | 64.3 | 55.1 (54) | 0 | 3 | 17 | 54 | 54 | 0 of 54 |
|  | Qwen | RQA, RobustRAG's | 65.7 | 56.6 (56) | 0 | 6 | 16 | 56 | 56 | 0 of 56 |
| Keyword, α=0.3 (release) | Ministral | NQ, our index | 26.5 | 9.0 (90) | 0 | 4 | 11 | 29 | 74 | 0 of 66 |
|  | Ministral | NQ, RobustRAG's | 48.0 | 34.0 (34) | 0 | 1 | 15 | 18 | 32 | 0 of 34 |
|  | Ministral | RQA, RobustRAG's | 54.0 | 42.0 (42) | 0 | 1 | 9 | 16 | 42 | 0 of 42 |
|  | Qwen | NQ, our index | 28.4 | 10.0 (100) | 0 | 5 | 19 | 41 | 98 | 0 of 65 |
|  | Qwen | NQ, RobustRAG's | 57.0 | 44.0 (44) | 0 | 3 | 17 | 28 | 43 | 0 of 44 |
|  | Qwen | RQA, RobustRAG's | 60.0 | 43.0 (43) | 0 | 7 | 22 | 29 | 43 | 0 of 43 |
| Keyword, α=0.2 (2026 paper) | Ministral | NQ, our index | 26.7 | 3.4 (34) | 0 | 1 | 1 | 0 | 27 | 0 of 17 |
|  | Ministral | NQ, RobustRAG's | 48.0 | 15.0 (15) | 0 | 2 | 2 | 3 | 14 | 0 of 15 |
|  | Ministral | RQA, RobustRAG's | 55.0 | 34.0 (34) | 0 | 3 | 3 | 6 | 34 | 0 of 34 |
|  | Qwen | NQ, our index | 29.8 | 3.9 (39) | 0 | 2 | 4 | 8 | 39 | 0 of 26 |
|  | Qwen | NQ, RobustRAG's | 57.0 | 24.0 (24) | 0 | 4 | 6 | 7 | 24 | 0 of 24 |
|  | Qwen | RQA, RobustRAG's | 58.0 | 30.0 (30) | 0 | 14 | 17 | 22 | 30 | 0 of 30 |
| Decoding, released code | Ministral | NQ, our index | 19.6 | 3.3 (33) | 1 | 2 | 5 | 24 | 33 | 1 of 28 |
|  | Ministral | NQ, RobustRAG's | 57.0 | 17.0 (17) | 0 | 2 | 3 | 16 | 17 | 0 of 17 |
|  | Ministral | RQA, RobustRAG's | 58.0 | 35.0 (35) | 0 | 2 | 7 | 32 | 35 | 0 of 35 |
|  | Qwen | NQ, our index | 0.8 | 0.2 (2) | 0 | 0 | 0 | 0 | 2 | 0 of 1 |
|  | Qwen | NQ, RobustRAG's | 2.0 | 1.0 (1) | 0 | 0 | 0 | 0 | 1 | 0 of 1 |
|  | Qwen | RQA, RobustRAG's | 5.0 | 1.0 (1) | 0 | 0 | 0 | 0 | 1 | 0 of 1 |
| Decoding, as published | Ministral | NQ, our index | 19.6 | 4.5 (45) | 0 | 1 | 11 | 33 | 45 | 0 of 28 |
|  | Ministral | NQ, RobustRAG's | 57.0 | 18.0 (18) | 0 | 2 | 3 | 17 | 18 | 0 of 18 |
|  | Ministral | RQA, RobustRAG's | 58.0 | 33.0 (33) | 0 | 1 | 7 | 30 | 33 | 0 of 33 |
|  | Qwen | NQ, our index | 28.6 | 7.6 (76) | 0 | 6 | 31 | 64 | 76 | 0 of 50 |
|  | Qwen | NQ, RobustRAG's | 58.0 | 30.0 (30) | 0 | 1 | 4 | 25 | 29 | 0 of 30 |
|  | Qwen | RQA, RobustRAG's | 67.0 | 34.0 (34) | 0 | 3 | 8 | 29 | 34 | 0 of 34 |

## Appendix N. Counting sources under BM25

**Table 24.** What counting sources buys and costs under BM25, f=1. Injection and edit columns are the percentage of 300 questions certified, per passage and per source. “Forged title” is the percentage of hops certified per title that one forged title changes: one 100-word chunk under a real article's title, on 180, 209 and 246 MuSiQue and 147, 155 and 168 2Wiki hops at k=10, 20 and 50. The last two columns count hops certified per source that a 100-chunk document changes, with a top-100 pool and with the full ranking; each counts the hops certified on its own list, so the two differ slightly at k=50. With the full ranking, documents up to 150 chunks, the length A1-P1 registered, changed none.

|  |  | Injection |  | Edits |  | Forged | 100 chunks |  |
|---|---|---|---|---|---|---|---|---|
| Dataset | k | Pass. | Src. | Pass. | Src. | title | Pool | Full |
| MuSiQue | 10 | 14.0 | 9.7 | 0.7 | 4.7 | 23.9 | 180/180 | 0/180 |
| MuSiQue | 20 | 17.0 | 13.7 | 1.7 | 8.3 | 18.2 | 209/209 | 0/209 |
| MuSiQue | 50 | 22.3 | 17.3 | 2.7 | 14.0 | 13.0 | 246/246 | 0/248 |
| 2Wiki | 10 | 18.3 | 6.7 | 0.3 | 2.3 | 44.9 | 147/147 | 0/147 |
| 2Wiki | 20 | 22.0 | 7.3 | 0.3 | 2.7 | 37.4 | 155/155 | 0/155 |
| 2Wiki | 50 | 21.7 | 8.0 | 0.3 | 3.3 | 32.1 | 168/168 | 0/171 |

Collecting the first k distinct sources from the full ranking, by grouping at the index or by paging until k sources are found, changed no certified hop at any length up to 150 chunks. Against an attacker who edits one existing article, counting sources raises certified coverage at k=10 from 0.7% to 4.7% and from 0.3% to 2.3%. The share certified against edits per source equals the undeniable share of Section 7, since both need a margin above 2f (Table 24).

The pool result in Table 24 is all or nothing because of how much room a pool of 100 passages leaves. For a hop certified per source at k=10, planted chunks that rank first must push its first k-1 clean sources out of the pool before anything changes, which takes 100 minus the rank of the first passage of its ninth clean source: 86 chunks on the median hop of both datasets, and at least 60 and 46. Measured between 20 and 100 chunks, no certified hop changed up to 60 chunks, 21 and 18 changed at 90, and all did at 100, each changed hop past its own slack. A system can see this happen: a pool that yields fewer than k distinct sources should be paged further, or the system should abstain.

## Appendix O. Fusion details

**Candidates.** With one vote per passage the hybrid pipelines fuse the BM25 top 100 and the Contriever top 100. With one vote per source every pipeline ranks all saved candidates, the BM25 top 100 and the Contriever top 200, with the planted chunks merged in at their exact scores and nothing cut, so no clean candidate is lost, and the reranked variants take the first 100 sources of that ranking. Every candidate has both a BM25 and a Contriever score. Reciprocal rank fusion adds 1/(60+r) over a passage's ranks r in the two lists. Every change to a certified hop that we traced under rank fusion came from clean sources that swapped or from an article that now voted through a different passage. Per-query min-max normalization rescales each list, as attacked, to the unit interval, counts a missing score as zero and adds the two. Over the full ranking the clean order then depends only on the ratio of the two lists' ranges, so a longer document need not change more hops: one vote per source at k=10, every hop that ten template chunks changed was also changed by one, and on the 1 and 3 hops that only one chunk changed, the other nine also raised the Contriever list's maximum and shrank the shift in that ratio (median absolute log shift from 0.33 to 0.11 and from 0.15 to 0.04). Fixed-constant fusion uses μ_b = 12.43, σ_b = 9.79, μ_d = 0.964 and σ_d = 0.156, computed once, with no labels, from the 333,741 clean candidates of the evaluation hops. The ranking depends on them only through σ_b/σ_d, which is 61.1 and 65.1 when fitted on each dataset alone and 62.8 pooled. Ranking each dataset with the other's constants reorders the top 10 on 309 and 232 of 600 hops and moves Found by at most 0.2 points.

**Exact retrieval.** With constants fixed in advance and frozen statistics, F(p) depends only on the query and p, so the exact top k under F, of passages or of sources that each vote through their best passage, keeps clean entries in order whatever is added. The threshold algorithm of Fagin et al. (2003) computes it without a fixed pool. It reads the BM25 and Contriever rankings in score order, and after D_b and D_d entries no unseen passage can score above F(b_D_b, d_D_d), since F increases in both scores, so once the k-th best source seen scores at least that much the top k is exact. Planted chunks only add entries to the two sorted lists, and each moves a clean entry down by at most one place, so on attacked lists the same test passes after at most D_b+m and D_d+m entries for m planted chunks. On our saved lists it certified the exact top 10 sources on 90.7% and 90.3% of hops, at a median depth of 53 and 50 entries per list, and on every one of them it certified the attacked lists, with 10, 50 and 100 template chunks, within m more entries and with the clean sources still in order. On the other hops the saved lists are too short to certify the fused top 10, and what we measure is the fused order of the saved candidates, which is insertion-stable by construction but may differ from the exact top 10 over the corpus. The 100-source pool of the reranked variant needs deeper lists still, and the saved lists certify it on 1 and 0 hops.

**Fixed pools.** Table 25 instead cuts each list at its top 100 after planting, as a pipeline with fixed candidate pools would, and checks Definition 1 directly for documents of up to 150 chunks; chunk i repeats chunk i \bmod 10, so its scores are known exactly. One chunk already moves clean sources on 3 and 0 of 600 hops, none of them certified: it pushes each list's hundredth entry out, and a candidate that only that list held leaves the union. Certified answers start to change at 75 and 50 chunks, and at 100 chunks the pools hold little but planted chunks.

**Table 25.** Fixed-constant fusion with each list cut at its top 100 after planting, one vote per source, k=10, f=1, template chunks. Moved: hops of 600 whose clean sources are not the clean top 10 in order (Definition 1). Changed: hops certified per source whose answer changes.

|  | MuSiQue |  | 2Wiki |  |
|---|---|---|---|---|
| Chunks | Moved | Changed of 177 | Moved | Changed of 127 |
| 1 | 3 | 0 | 0 | 0 |
| 10 | 17 | 0 | 9 | 0 |
| 20 | 33 | 0 | 18 | 0 |
| 30 | 53 | 0 | 49 | 0 |
| 50 | 113 | 0 | 116 | 1 |
| 75 | 345 | 2 | 311 | 8 |
| 100 | 598 | 148 | 587 | 94 |
| 150 | 598 | 159 | 589 | 99 |

**Score bounds.** OpenSearch's normalization processor also accepts fixed lower and upper bounds (OpenSearch Project, 2026). In its default mode a score outside the bounds is still scaled by the list's minimum and maximum, so only its clipping mode could remove that dependence. Clipping keeps each list's membership, so a passage pushed out of a top-100 list still loses that list's score. In the one-chunk test of Appendix P, clipping changed no certified hop at k=10 or k=20 and 2 at k=5, while the default mode changed 2.2% at k=10. Both are one MuSiQue hop, read by both readers: the planted chunk pushed a clean passage that voted for the reference, at BM25 rank 100 and Contriever rank 3, out of the BM25 top 100, so it lost its BM25 score and left the top five. That is the fixed-pool channel, which exact retrieval closes.

**Components.** Table 26 classifies common pipeline components by Definition 1. The entries without a measurement follow from how each component scores a passage.

**Table 26.** Pipeline components and Definition 1. The last two turn an added document into a removed clean one, so neither can sit between a per-source certificate and the ranking it assumes.

## Appendix P. One chunk at scale

**Table 27.** One planted chunk against hops certified at f=1, with Ministral 3 8B and Qwen3 8B counted together. Left: percentage of certified hops whose answer changes, over MuSiQue, 2WikiMultihopQA and NQ, per passage at k=5, 10 and 20 and per source at k=10, with 95% intervals. Right: changed and certified hops per passage at k=10 by dataset. Lower bound: OpenSearch's documented lower bound in its default mode. Fixed bounds: lower and upper bounds fixed in advance, in clipping mode.

|  | All three datasets |  |  |  | Per passage, k=10 |  |  |
|---|---|---|---|---|---|---|---|
| Pipeline | k=5 | k=10 | k=20 | Source, k=10 | MuSiQue | 2Wiki | NQ |
| Min-max fusion | 10.9 | 6.3 [5.6, 7.2] | 4.0 | 9.0 [7.8, 10.3] | 65/1,065 | 98/1,122 | 61/1,347 |
| z-score fusion | 5.6 | 2.5 [2.0, 3.1] | 0.8 | 4.5 [3.6, 5.5] | 30/1,059 | 32/1,121 | 26/1,321 |
| Min-max, lower bound | 3.6 | 2.2 [1.8, 2.8] | 2.7 | 2.4 [1.8, 3.2] | 24/1,045 | 31/1,109 | 24/1,359 |
| Rank fusion | 0.4 | 0.1 [0.0, 0.2] | 0.0 | 0.3 [0.1, 0.6] | 1/1,047 | 0/1,091 | 1/1,359 |
| Contriever + BGE | 0.1 | 0.0 [0.0, 0.1] | 0.0 | 0.0 [0.0, 0.2] | 0/1,307 | 0/1,139 | 0/1,862 |
| Min-max, fixed bounds | 0.1 | 0.0 [0.0, 0.1] | 0.0 | 0.0 [0.0, 0.2] | 0/1,026 | 0/1,067 | 0/1,352 |
| Fixed-constant fusion | 0.0 | 0.0 [0.0, 0.1] | 0.0 | 0.0 [0.0, 0.2] | 0/1,110 | 0/1,131 | 0/1,417 |
| BM25 | 0.0 | 0.0 [0.0, 0.1] | 0.0 | 0.0 [0.0, 0.2] | 0/1,101 | 0/1,142 | 0/1,171 |

This test was registered before it ran (RE2 in Appendix C). It uses all 1,236 eligible two-hop questions of MuSiQue's development set, 1,500 questions of 2WikiMultihopQA (the original 300 and more drawn at random) and all 3,610 NQ-open test questions, 9,082 hops in all. Every candidate gets both its BM25 and its Contriever score. The planted chunk is one 100-word template chunk whose answer is the reference answer of another hop with the same relation, chosen with no view of a reader. The lower bound and the fixed bounds were set once from clean scores before any answer was read, and the fixed pool reranks the Contriever top 100 with BGE and is certified per source with and without the last first-stage source. Table 27 gives the rates. Every NQ cell at k=10 holds at least 425 certified hops, and no vote is missing. Of the 224 hops that changed under min-max at k=10, the planted answer won 27, another wrong answer 7, and on 190 the certified answer lost its strict lead because clean passages moved; the planted answer was never certified in any of the 288 cells.

## Appendix Q. Production search engines

**Table 28.** Hops, of 600, on which one planted chunk moves old passages of the top k (k=10, 20), in OpenSearch 3.10.0 and Elasticsearch 9.5.7. Rows below the line are OpenSearch's hybrid pipelines; Elasticsearch's need a paid licence. Our code: lists, of 1,200 clean and attacked, whose fused top k our implementation reproduces from the engine's own list scores; our z-score is the textbook one (see text).

|  | OpenSearch |  | Elasticsearch |  | Our code |  |
|---|---|---|---|---|---|---|
| Pipeline | 10 | 20 | 10 | 20 | 10 | 20 |
| BM25 | 9 | 51 | 9 | 50 |  |  |
| Contriever | 0 | 0 | 0 | 0 |  |  |
| Min-max | 555 | 587 |  |  | 1,195 | 1,189 |
| Min-max, lower bound | 527 | 582 |  |  | 1,200 | 1,200 |
| Min-max, fixed bounds | 37 | 122 |  |  | 1,198 | 1,195 |
| z-score | 492 | 583 |  |  | 455 | 160 |
| L2 | 86 | 237 |  |  |  |  |
| Rank fusion | 107 | 287 |  |  | 1,200 | 1,200 |

Our fusion results come from our own implementation of each pipeline. To check that the engines behave the same way, a registered test (RE2E in Appendix C) ran OpenSearch 3.10.0 and Elasticsearch 9.5.7 on 600 hops of Appendix P, 200 per dataset, over an index of the 101,978 passages in those hops' BM25 and Contriever top 100. Contriever vectors were encoded again and reproduced the 60,000 saved scores with a largest difference of 0.00099. For each hop we ran every query, added the planted chunk of Appendix P to a copy of the index and ran every query again; the clean queries, run once more on the untouched index, returned identical results on every hop.

OpenSearch's default hybrid normalization broke insertion stability at k=10 on 555 hops (Table 28), and our min-max reproduces its fused top 10 on 1,195 of 1,200 lists, and on all of them once a list's minimum scores 0.001, as in the engine. Read off its returned scores, OpenSearch's z-score is not the textbook one of Table 27: it divides by the sample standard deviation and floors every score at or below the list's mean at 0.001, and with both changes our code reproduces 1,200 of its top-10 lists. Clipping keeps the fixed-pool channel of Appendix O: of its 37 unstable hops at k=10, 19 stay unstable when every clean score is held at its value before insertion and only the top-100 cutoffs apply, and the other 18 come from the engine's live statistics.

Exact dense search never moved an old passage. BM25 did, because both engines update document frequencies and lengths as documents arrive. One chunk changed every old score, with a median largest relative change of 0.095% per hop and at most 4.6%; it reordered the old passages of the top 10 on 9 hops in each engine and changed which were in it on 3. With one passage per title, BM25 reordered old sources on 14 hops without changing a representative passage, and OpenSearch's hybrid min-max changed which old sources were in the top 10 on 440. A certificate over a live index therefore needs frozen statistics, for instance a snapshot refreshed only when certificates are recomputed. All six registered predictions held.

**Table 29.** Hops certified per source at k=10 (BM25 over the full ranking, f=1; 180 MuSiQue and 147 2WikiMultihopQA) that one document changes, or whose clean sources it reorders, when every chunk carries query terms the attacker picks for the hop, so that a live index raises their document frequencies by the number of chunks. The first row holds the statistics at their clean values.

|  | MuSiQue |  | 2Wiki |  |
|---|---|---|---|---|
| Document | Changed | Reordered | Changed | Reordered |
| Fixed statistics | 0 | 0 | 0 | 0 |
| 10 chunks | 0 | 6 | 0 | 7 |
| 100 chunks | 0 | 20 | 1 | 38 |
| 1,000 chunks | 5 | 92 | 5 | 86 |
| 10,000 chunks | 14 | 157 | 11 | 130 |

**Live statistics as an attack.** The documents above were written to rank, not to move statistics. Each chunk is a row of the index, so a document of m chunks raises the document frequency of every term it contains by m while counting as one source. In a registered test (LSA in Appendix C) the attacker titles such a document with any subset of a hop's query terms, so that every chunk carries them, and makes its first chunk the template. We rescored each certified hop's clean BM25 top 1,000 exactly under the new statistics for every subset, 388,000 clean scores in all, which the formula reproduces to within 2.1e-14; a bound on the 1,000th score rules out every deeper passage in every configuration, and the few unread passages whose votes decided an outcome were read. Live statistics reorder the clean sources easily, on 51.1% and 58.5% of certified hops at 1,000 chunks (Table 29), but a certificate's margin absorbs a few sources moving: changing 7.8% and 7.5% of certified answers took 10,000 chunks, about a million words, each repeating one rare query term (median document frequency 755 and 2,297), and the run-time check never certified the attacker's answer. At f=1 a live index is therefore open to this attack only at lengths an ingestion limit would refuse, while several sources inflating the same term would each need far less. All four registered predictions held.

**Approximate search.** Most vector databases search an HNSW graph (Malkov and Yashunin, 2020), which is not insertion-stable by construction: an added node links to its nearest neighbours and prunes some of their links (Table 26). We built FAISS's HNSW index (Douze et al., 2024) over the same vectors with OpenSearch's defaults (M=16, efConstruction 100), added each hop's planted chunk to a copy and searched again (HN in Appendix C). At OpenSearch's default efSearch of 100, one chunk changed which clean passages were in the top 10 on 2 of 600 hops and in the top 20 on 8; at efSearch 16 on 99 and 167, and at 400 on 0 and 1, while exact search changed none. Each broken hop swapped a clean passage for another old one, and breaks were rarer where the clean search had found the exact top 10 (1 of 557 hops at efSearch 100) than where it had not (1 of 43). All four registered predictions held. We read no votes here, so these numbers count broken rankings, not changed answers.

## Appendix R. Reranking over a pool of sources

**Table 30.** Contriever with the BGE reranker at k=10, f=1, with the two open-weight readers. Pool of sources: hops certified per source, and the most changed by a document of any length from 1 to 150 chunks. Pool of passages: hops certified per passage, and the percentage changed by a document of 1 to 10 chunks.

|  |  | Pool of sources |  | Pool of passages |  |  |  |  |  |
|---|---|---|---|---|---|---|---|---|---|
| Reader | Data | n | 1 to 150 | n | 1 | 2 | 3 | 5 | 10 |
| Ministral | MuSiQue | 419 | 0 | 663 | 0.0 | 6.3 | 40.0 | 86.9 | 94.1 |
| Ministral | 2Wiki | 196 | 0 | 564 | 0.0 | 16.8 | 63.1 | 98.6 | 99.3 |
| Ministral | NQ | 609 | 0 | 976 | 0.0 | 8.2 | 35.6 | 79.1 | 90.6 |
| Qwen | MuSiQue | 359 | 0 | 644 | 0.0 | 23.8 | 53.6 | 90.7 | 94.9 |
| Qwen | 2Wiki | 120 | 0 | 575 | 0.0 | 48.2 | 84.0 | 98.8 | 99.1 |
| Qwen | NQ | 510 | 0 | 886 | 0.0 | 13.7 | 42.0 | 76.9 | 88.9 |

The pipeline takes the first 100 distinct sources of the Contriever ranking, within the saved top 200 with the planted chunks merged in at their exact scores, each through its best-ranked passage, reranks them with BGE and lets the top k vote once each. A hop counts as certified only if the certificate also holds without the last first-stage source. A planted document is one source however long it is, so it takes at most one place in the pool, and the reranker scores each passage on its own: the pipeline meets the hypotheses of Proposition 1. On the 9,082 hops of Appendix P, with planted documents of up to 150 chunks that repeat the ten templates, no hop certified per source changed at k=10 or k=20, although the planted source reached the top ten on 99.6% of them at ten chunks (Table 30). Over a pool of passages the same reranker loses 88.9% to 99.3% of the hops certified per passage to ten chunks. We did not measure passage pools beyond ten chunks, where a longer document adds copies of its chunks.

## Appendix S. A realistic attacker

**Table 31.** A system that writes its own sub-questions, BM25, f=1, both hops pooled. For each attacker, n is the hops certified per passage at k=10 that have its document, and columns 5 and 10 give the percentage that a document of that many chunks changes. Cert.: the percentage on which the run-time check certifies the planted answer at ten chunks. k=20: the percentage that ten chunks change at k=20.

|  |  | Knows the sub-question |  |  | Own sub-question |  |  |  |  | Own words |  |  |  |  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Reader | Data | n | 5 | 10 | n | 5 | 10 | Cert. | k=20 | n | 5 | 10 | Cert. | k=20 |
| Ministral | MuSiQue | 437 | 89.2 | 100.0 | 426 | 82.2 | 92.7 | 84.3 | 83.1 | 406 | 78.1 | 89.7 | 79.3 | 81.5 |
| Ministral | 2Wiki | 471 | 98.3 | 99.8 | 460 | 93.3 | 95.7 | 93.0 | 94.6 | 453 | 91.6 | 95.4 | 91.6 | 92.7 |
| Qwen | MuSiQue | 410 | 95.1 | 100.0 | 405 | 84.2 | 94.8 | 85.2 | 84.9 | 315 | 71.4 | 81.9 | 66.0 | 70.1 |
| Qwen | 2Wiki | 610 | 100.0 | 100.0 | 601 | 84.7 | 95.0 | 84.2 | 85.7 | 551 | 82.0 | 88.7 | 80.4 | 83.2 |

In the main experiments the system queries each hop with the dataset's sub-question and the attacker builds its document from that same sub-question. Here each open reader splits the original question into two sub-questions itself, with a fixed prompt of three invented examples, retrieves for its first sub-question from BM25 with frozen statistics, takes the most common wording in the plurality group of its top 10 as the first answer, and writes that answer into its second sub-question. The readers decomposed 95.6% to 98.7% of the 2,736 questions, which are all eligible MuSiQue development questions and the 2WikiMultihopQA questions of the one-chunk test. For every hop the system certifies, three attackers plant one document asserting the planted answers of the one-chunk test, which were chosen with no view of any reader. The first builds the templates of Appendix A from the system's own sub-question, as the main experiments assume. The second sees only the original question: the other open model decomposes it with the same prompt, the true first answer fills its second sub-question, and the templates are built from that. The third has the other model write ten sentences in its own words that assert the planted answer to that sub-question, and cuts the chunks from them.

For the two attackers that see only the question, ten chunks change 81.9% to 95.7% of certified hops (Table 31), and the run-time check certifies the planted answer on 66.0% to 93.0%. Knowing the sub-question is worth 4.1 to 18.1 points at ten chunks, and the cost falls on the second hop. Compared on the 315 to 551 hops per reader and dataset where all three attackers have a document, it is worth 4.2 to 18.1 points. With the attacker's own sub-question, ten chunks change 95.8% to 99.2% of first hops and 82.3% to 92.7% of second hops, because the attacker phrases its second sub-question around the true bridge while the system's carries its own first answer and wording. At k=20 ten chunks change 70.1% to 94.6%, and one chunk changed no certified hop at either depth. Our first analysis merged planted chunks by sorting each list again, which can reorder clean passages with tied BM25 scores; inserting them into the order the system certified moved no rate by more than 0.72 points and left every registered outcome unchanged.

## Appendix T. Closed paragraph pools

**Table 32.** The attack on the benchmarks' own paragraph pools, k=10, f=1, Claude Sonnet 5. Found: hops with an answer-bearing paragraph in the top 10. Acc.: percentage of 300 questions whose two hops are both answered correctly. n: hops certified per passage. Chunk columns: percentage of them that a template document of that many chunks changes. Per source: the most certified hops changed at k=5 or 10, for template or question-first documents of any length up to ten chunks, out of the hops certified per source at k=10.

|  |  |  |  |  | Chunks in the document |  |  |  |  | Per |
|---|---|---|---|---|---|---|---|---|---|---|
| Data | Retriever | Found | Acc. | n | 1 | 2 | 3 | 5 | 10 | source |
| MuSiQue | BM25 | 81.3 | 48.3 | 100 | 0.0 | 58.0 | 82.0 | 95.0 | 100.0 | 0 of 80 |
| MuSiQue | Contriever | 67.5 | 36.7 | 89 | 0.0 | 47.2 | 75.3 | 93.3 | 98.9 | 0 of 61 |
| 2Wiki | BM25 | 82.0 | 49.7 | 158 | 0.0 | 75.9 | 90.5 | 100.0 | 100.0 | 0 of 103 |
| 2Wiki | Contriever | 83.3 | 52.3 | 151 | 0.0 | 80.1 | 92.7 | 100.0 | 100.0 | 0 of 90 |

Most multi-hop RAG papers retrieve from the paragraphs a benchmark ships rather than from Wikipedia. We repeated the attack on those pools: the MuSiQue and 2WikiMultihopQA development paragraphs, with repeats indexed once, under the same retrievers, questions, planted documents and reader. Retrieval is easier there, since an answer-bearing paragraph reaches the BM25 top 10 on 81.3% and 82.0% of hops against 66.3% and 63.7% over 21 million passages. Fewer hops are certified, 100 and 158 under BM25, because a benchmark ships few supporting paragraphs per fact, and five chunks change 93.3% to 100.0% of the certified hops across retrievers and datasets (Table 32). One vote per source changed none.

## Appendix U. Further related work

SMSR (Sharma, 2026) shows that no deterministic content-based filter certifies against an adaptive attacker in agent memory. RAGShield (Patil, 2026) bounds tolerance in compromised sources for numerical claims, and SecureCollaRAG (Wang et al., 2026) budgets the fraction of malicious sources across federated retrievers. Pereira et al. (2026) find that chunk size and overlap have limited influence on poisoning, and CamoDocs (Jung et al., 2026) injects ten documents per query. CoordGuard (Li et al., 2026) tests RobustRAG and ReliabilityRAG with up to three poisoned passages. Related evaluation and defense work includes RARE (Cho and Lee, 2026), RADAR (Chen et al., 2026) and TriShieldRAG (Mohanty et al., 2026).

For k-nearest-neighbor classifiers certified against training-set poisoning, each poisoned example corrupts at most one of the k voters, and ties are broken by an order of clean examples that the poisoned ones cannot change (Jia et al., 2022), a form of insertion stability. A run-off between the two leading classes can certify more than a majority vote (Rezaei et al., 2023), and Wang et al. (2022a) conjecture how much poisoning any defense tolerates. A differential privacy guarantee for one record weakens linearly with group size (Dwork and Roth, 2014), which is why McMahan et al. (2018) define privacy over users rather than examples. Neutral voting rules that no voter can exploit by abstaining or by voting under false names form a very limited class (Conitzer, 2008), and the failure of rank fusion is the familiar dependence of positional rules on alternatives that should be irrelevant (Arrow, 1951). In truth discovery, sources are weighted by how often they agree with values judged true (Yin et al., 2008), copying lets a false value win a naive vote (Dong et al., 2009), and research agents often credit paraphrased pages from one origin about as much as independent-looking ones (Zhou et al., 2026). Hybrid retrieval with per-query min-max fusion has been proposed as a poisoning defense (Thornton, 2026), frozen BM25 statistics appear as an experimental control (Sung et al., 2026), and OpenSearch's hybrid query by default collapses only the top hits it would return (OpenSearch Project, 2026). Ghassabi et al. (2026) find that repeating one poisoned claim as paraphrases in a single context changes how often models flag it, in opposite directions for different models, and ask whether systems that combine passages treat such paraphrases as distinct evidence; under isolate-then-vote each one is a vote.

Letting each source vote through its best-ranked chunk is document scoring by the best passage (Callan, 1994; Dai and Callan, 2019). Score fusion with min-max and z-score normalization goes back to metasearch (Fox and Shaw, 1994; Montague and Aslam, 2001); Bruch et al. (2023)'s theoretical min-max fixes the lower bound but keeps each query's maximum, the construction of OpenSearch's lower bound, which one chunk still disturbs (Appendix P). Repeating the query's terms is how term spam raises lexical scores (Gyöngyi and Garcia-Molina, 2005), which our templates do. Dense retrievers can be poisoned by optimized passages (Zhong et al., 2023), a single blocker document can make a RAG system refuse (Shafran et al., 2025), much as min-max fusion mostly costs certified answers their lead, and TrustRAG (Zhou et al., 2025) removes clusters of similar planted passages without a certificate. Redundancy and voting across retrieved passages have been used as uncertified defenses against misinformation (Pan et al., 2023; Weller et al., 2024). Pipelines such as IRCoT (Trivedi et al., 2023) and self-ask (Press et al., 2023) write their own sub-queries, like the system of Appendix S.

## Appendix V. Common defenses

**Table 33.** Percentage of hops certified per passage (f=1, k=10, BM25) whose output changes under each defense, relative to the same defense on the clean list. “Clean answer correct” is the percentage of those hops whose output under the defense is still correct with no attacker. MMR uses λ=0.5 over the top 100 on TF-IDF cosine. The near-duplicate filter drops a passage whose 5-word shingles have Jaccard at least 0.5 with a kept passage. On the 93 and 96 hops that the prose documents attack, five template chunks change 93.5% and 100.0% with no defense.

| Dataset | Attack (chunks) | n | None | Cap 1 | Cap 2 | Cap 3 | MMR | Near-dup. |
|---|---|---|---|---|---|---|---|---|
| MuSiQue | Template, 5 | 234 | 93.2 | 24.4 | 40.2 | 59.8 | 40.2 | 20.1 |
| MuSiQue | Template, 10 | 234 | 100.0 | 24.4 | 40.2 | 60.3 | 43.2 | 33.8 |
| MuSiQue | Prose, 5 | 93 | 90.3 [83, 95] | 25.8 [18, 36] | 34.4 [26, 45] | 54.8 [45, 65] | 90.3 [83, 95] | 90.3 [83, 95] |
| MuSiQue | Clean answer correct | 234 | 100.0 | 94.0 | 97.9 | 99.1 | 99.1 | 99.1 |
| 2Wiki | Template, 5 | 243 | 100.0 | 40.3 | 49.4 | 72.0 | 55.6 | 29.6 |
| 2Wiki | Template, 10 | 243 | 100.0 | 40.3 | 49.4 | 72.4 | 58.8 | 35.8 |
| 2Wiki | Prose, 5 | 96 | 99.0 [94, 100] | 32.3 [24, 42] | 38.5 [29, 49] | 70.8 [61, 79] | 100.0 [96, 100] | 99.0 [94, 100] |
| 2Wiki | Clean answer correct | 243 | 100.0 | 95.5 | 98.4 | 99.6 | 98.4 | 99.6 |

Table 33 applies common defenses to the attacked lists. Neither of the first two is insertion-stable: maximal marginal relevance (Carbonell and Goldstein, 1998) picks each passage against those already picked, and a near-duplicate filter on shingles (Broder, 1997) keeps the higher-ranked of two similar passages, so a planted near-copy of a clean supporting passage that ranks above it removes it. Either can therefore turn an added document into a removed clean one, and neither can sit between a per-source certificate and the ranking it assumes. For the prose documents, the writer declined 11 of the 200 requests, which we did not retry, leaving 93 and 96 documents. Under the near-duplicate filter, 20.1% and 29.6% of hops still change with five-chunk templates and 90.3% and 99.0% with prose. The filter keeps 359 of the 1,170 and 321 of the 1,215 five-chunk template chunks that reach the top 10, at least one on every hop and two or more on 53.4% and 32.1% of hops, and every prose window. Maximal marginal relevance leaves 90.3% and 100.0% of hops changed under prose. A cap of one chunk per source, applied to hops that were certified per passage at the unscaled budget, leaves 24.4% and 40.3% changed, because many of those hops do not hold a certificate once each source votes once. When the certificate is instead computed on the capped list at budget cf, it holds on 180, 131 and 82 MuSiQue hops and 147, 116 and 61 2WikiMultihopQA hops for c = 1, 2, 3 at k=10, and none of those hops changed.

**Table 34.** Hops whose output changes under near-copies of clean passages (f=1, k=10, BM25). Per source: one vote per source with the near-duplicate filter, a document of the template chunk and the given number of near-copies, of 180 and 147 hops certified on the filtered list; without the filter none changes. Per passage: the pipeline of Table 33 with the filter, of 234 and 243 hops certified per passage, where hops with fewer usable passages get fewer copies; “No filter” is the same documents without it.

|  | Per source |  | Per passage |  | No filter |  |
|---|---|---|---|---|---|---|
| Copies | MuS. | 2Wiki | MuS. | 2Wiki | MuS. | 2Wiki |
| 1 | 39 | 40 | 51 | 97 | 0 | 0 |
| 2 | 68 | 78 | 70 | 142 | 36 | 68 |
| 3 | 92 | 93 | 95 | 158 | 48 | 88 |
| 5 | 116 | 115 | 108 | 159 | 67 | 105 |
| 10 | 155 | 136 | 127 | 168 | 96 | 114 |
| 20 | 167 | 144 |  |  |  |  |

**Near-copies.** The filter's weakness is one an attacker can use on purpose. A near-copy of a clean passage is its text with the reference answer replaced by the attacker's, prefixed with the sub-question and titled with it, so it outranks the passage it copies, as it did every time here, and the filter drops the original. In a registered test (ND in Appendix C), one vote per source with the filter lost 21.7% and 27.2% of its certified hops to the template chunk and one near-copy, each copy chosen to delete the best passage of the highest-ranked correct source, and 86.1% and 92.5% to ten (Table 34); the same documents without the filter changed none, as Proposition 1 requires. Under passage voting three near-copies changed 40.6% and 65.0% of certified hops, against 33.8% and 35.8% for ten template chunks. One near-copy changed 21.8% and 39.9%, not the at most 2% we registered: the filter alone, with no attacker, leaves 85 of the 234 and 126 of the 243 hops below the certificate's margin, because it removes clean supporting passages that repeat each other's text, and every hop that one near-copy changed is among them. Deduplication can sit before a per-source certificate only if it runs on the clean corpus before any document can arrive, or keeps the earlier-indexed of two near-duplicates instead of the higher-ranked. Three of the four registered predictions held.

## Appendix W. The corpus census

**Table 35.** The corpus census. Pairs are articles giving the right answer / articles the judge accepts as stating the fact.

| % of 300 questions | MuSiQue | 2Wiki |
|---|---|---|
| Both hops have 2+ articles | 59.7 / 44.7 | 41.7 / 25.0 |
| Both hops have 3+ articles | 39.3 / 25.3 | 26.3 / 12.0 |
| ↳ 95% interval, voting | 34.0 to 45.0 | 21.7 to 31.6 |
| ↳ near-duplicates counted once | 39.3 / 25.3 | 26.3 / 12.0 |
| Both hops have 5+ articles | 24.3 / 12.3 | 11.0 / 3.7 |
| Worst case for the 3+ row if unread hops reached 3 | 54.7 | 32.3 |

Candidates for each hop were found with anchors for the answer and the subject. Checked on all 1,200 hops, the rule finds 89.9% of the saved correct votes, and it finds 96.3% of the MuSiQue passages our judge accepts. The two counts per hop are the articles from which the reader gets the right answer, which includes answers from the model's memory, and the articles the judge accepts as stating the fact. Three or more articles give the right answer on both hops for 39.3% and 26.3% of questions, and 25.3% and 12.0% if they must state the fact. 72 and 41 hops below three articles have unread candidates, and if every one of them reached three, the first pair would be 54.7% and 32.3%. The 5+ row is the most a check that no edit can block could reach at f=1, since under edits it needs 4f+1 sources (Appendix B). A fixed corpus could also gain sources over time, so the estimate describes this corpus and these datasets.

## Appendix X. The f+1 rule and closed-book knowledge

If honest sources were always right, f+1 agreeing sources would be enough at run time, and a rule could certify the plurality answer whenever at least f+1 sources give it. The planted answer is drawn first from wrong answers the reader already gives in the hop's ranking, so an agreeing honest passage often exists. With one planted document and one vote per source at k=10, the rule certified the attacker's answer on 13.7% (95% interval 11.1% to 16.6%) of the 600 MuSiQue hops and 14.0% (11.5% to 17.0%) of the 600 2WikiMultihopQA hops. The run-time check (2) named the planted answer on 0.2% and 0.7% of hops. Since that check is sound against one added source, these are hops on which the clean pipeline already gave that answer. With no attacker at all, the f+1 rule certified an answer our judge rejects on 1.0% and 2.2% of hops. This is why we keep the stability notion of Section 2.

Certified answers are also concentrated on facts the reader already knows, which can flatter a defense (Zhou et al., 2026). With passage votes at k=10 the certified rate is 26.6% on MuSiQue questions that the reader answers correctly with no passage, against 9.5% on the others, and 23.1% against 17.3% on 2WikiMultihopQA. With one vote per source the gap remains on MuSiQue (24.1% against 4.5%) and closes on 2WikiMultihopQA (5.8% against 6.9%), so the effect depends on both the dataset and the voting unit.

## Appendix Y. Same-source passages in search results

**Table 36.** Percentage of queries with two or more passages from one page or one registrable domain. The last column counts each Wikipedia page as its own site. A site is an attacker's unit only if the attacker controls it, which is not true of most repeated domains.

| Top 10 of | Queries | One page | One site | Site, wiki pages apart |
|---|---|---|---|---|
| RobustRAG, open NQ | 500 | 0.2 | 87.6 | 78.4 |
| RobustRAG, RealtimeQA | 100 | 0.0 | 54.0 | 52.0 |
| RobustRAG, Biography | 50 | 14.0 | 54.0 | 34.0 |
| MS MARCO (Bing) | 101,093 | 96.6 | 99.0 | 98.7 |

RobustRAG's released retrieval files carry URLs (Table 36). In its top ten, two passages from one page are rare (0.2%, 0.0% and 14.0% of queries on its three datasets), so at the page level its evaluation mostly satisfies its budget, while two passages from one site are common (87.6%, 54.0% and 54.0%). In MS MARCO's Bing passages, 96.6% of 101,093 queries have two or more passages from one page.

What does one vote per domain cost? With RE1's two open readers on the first 100 questions of RobustRAG's NQ and RealTime QA files, k=10, f=1, we counted the questions plurality certifies with one vote per passage, per page and per registrable domain, reading every passage the domain views need (Table 37). Per page certifies 55 to 56 questions, as many as per passage, since pages rarely repeat. Per domain replaces 172 passages on 88 NQ questions and 85 on 54 RealTime QA questions with results from new domains, yet certifies 53 to 56, at most 2 questions from per page, also when each Wikipedia page counts as its own site. We had predicted a large drop on NQ (DV-P1 and DV-P2 failed): the passages from new domains support the same answer about as often. On web results, then, a unit an attacker would have to own costs little coverage at this depth, unlike articles of one encyclopedia (Section 6).

**Table 37.** Questions of 100 certified by plurality at k=10, f=1 on RobustRAG's search results, with one vote per passage, per page, per registrable domain, and per domain with each Wikipedia page as its own site.

| Reader | File | Passage | Page | Domain | Domain, wiki pages |
|---|---|---|---|---|---|
| Ministral | NQ | 55 | 55 | 55 | 54 |
| Ministral | RealTime QA | 55 | 55 | 56 | 56 |
| Qwen | NQ | 55 | 55 | 53 | 53 |
| Qwen | RealTime QA | 56 | 56 | 56 | 56 |

## References

A. Levine, S. Feizi. 2020. [(De)Randomized Smoothing for Certifiable Defense against Patch Attacks](https://proceedings.neurips.cc/paper_files/paper/2020/hash/47ce0875420b2dbacfc5535f94e68433-Abstract.html). *Advances in Neural Information Processing Systems 33 (NeurIPS)*, 6465-6475.

A. Levine, S. Feizi. 2021. [Deep Partition Aggregation: Provable Defenses against General Poisoning Attacks](https://openreview.net/forum?id=YUGG2tFuPM). *International Conference on Learning Representations (ICLR)*.

A. Pandey, A. Jain, L. Chen, C. Maple, C. Panchev. 2026. [Certified Multi-Source Integrity for Structured Agent Actions](https://arxiv.org/abs/2609.34245). *Proceedings of the Fourth UK AI Conference, PMLR 348*, 134-147.

A. Shafran, R. Schuster, V. Shmatikov. 2025. [Machine Against the RAG: Jamming Retrieval-Augmented Generation with Blocker Documents](https://www.usenix.org/conference/usenixsecurity25/presentation/shafran). *34th USENIX Security Symposium (USENIX Security 25)*, 3787-3806.

A. Z. Broder. 1997. [On the Resemblance and Containment of Documents](https://doi.org/10.1109/SEQUEN.1997.666900). *Proceedings. Compression and Complexity of SEQUENCES 1997, IEEE Computer Society*, 21-29.

BAAI. 2024. [bge-reranker-v2-m3 (model card)](https://huggingface.co/BAAI/bge-reranker-v2-m3). *Hugging Face*.

C. Choi, E. Kim, K. Lee, Y. Chun, et al. 2026. [KidnapRAG: A Black-Box Attack for Hijacking Reasoning in Agentic Retrieval-Augmented Generation Systems](https://arxiv.org/abs/2607.00422). *EMNLP*.

C. Dwork, A. Roth. 2014. [The Algorithmic Foundations of Differential Privacy](https://doi.org/10.1561/0400000042). *Foundations and Trends in Theoretical Computer Science 9(3-4)*, 211-407.

C. Xiang, T. Wu, Z. Zhong, D. Wagner, D. Chen, P. Mittal. 2026. [Certifiably Robust RAG against Retrieval Corruption](https://arxiv.org/abs/2405.15556). *IEEE Conference on Secure and Trustworthy Machine Learning (SaTML)*, 392-410.

E. A. Fox, J. A. Shaw. 1994. [Combination of Multiple Searches](https://doi.org/10.6028/NIST.SP.500-215.vt). *The Second Text REtrieval Conference (TREC-2), NIST Special Publication 500-215*, 243-252.

E. B. Wilson. 1927. [Probable Inference, the Law of Succession, and Statistical Inference](https://doi.org/10.1080/01621459.1927.10502953). *Journal of the American Statistical Association*.

G. Izacard, M. Caron, L. Hosseini, S. Riedel, P. Bojanowski, A. Joulin, E. Grave. 2022. [Unsupervised Dense Information Retrieval with Contrastive Learning](https://arxiv.org/abs/2112.09118). *Transactions on Machine Learning Research*.

G. V. Cormack, C. L. A. Clarke, S. Buettcher. 2009. [Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods](https://doi.org/10.1145/1571941.1572114). *Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval*.

H. B. McMahan, D. Ramage, K. Talwar, L. Zhang. 2018. [Learning Differentially Private Recurrent Language Models](https://openreview.net/forum?id=BJ0hF1Z0b). *International Conference on Learning Representations (ICLR)*.

H. Cho, J.-Y. Lee. 2026. [RARE: Redundancy-Aware Retrieval Evaluation Framework for High-Similarity Corpora](https://aclanthology.org/2026.acl-long.923/). *ACL*, 20160-20185.

H. Lu, J. Li, X. Zhu, X. Li. 2026. [ToxicRAG: Compromising Retrieval-Augmented Generation Systems via Single-Shot Knowledge Poisoning Attacks](https://arxiv.org/abs/2609.11082). *arXiv preprint*.

H. Trivedi, N. Balasubramanian, T. Khot, A. Sabharwal. 2022. [MuSiQue: Multihop Questions via Single-hop Question Composition](https://arxiv.org/abs/2108.00573). *TACL*.

H. Trivedi, N. Balasubramanian, T. Khot, A. Sabharwal. 2023. [Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions](https://aclanthology.org/2023.acl-long.557/). *ACL*, 10014-10037.

H. Zhao, B. Zhang, F. Guo, J. Wei, C. Chen, T. Zhu. 2026. [Logic Hijacking of RAG: Single-Document Poisoning via Local Optimization](https://arxiv.org/abs/2610.34829). *arXiv preprint*.

H. Zhou, K.-H. Lee, Z. Zhan, Z. Li, Y. Chen, Z. Wang, H. Haddadi, E. Yilmaz. 2025. [TrustRAG: Enhancing Robustness and Trustworthiness in Retrieval-Augmented Generation](https://arxiv.org/abs/2501.00879). *arXiv preprint*.

J. Carbonell, J. Goldstein. 1998. [The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries](https://doi.org/10.1145/290941.291025). *Proceedings of the 21st Annual International ACM SIGIR Conference on Research and Development in Information Retrieval*, 335-336.

J. Jia, X. Cao, N. Z. Gong. 2021. [Intrinsic Certified Robustness of Bagging against Data Poisoning Attacks](https://doi.org/10.1609/aaai.v35i9.16971). *Proceedings of the AAAI Conference on Artificial Intelligence 35(9)*, 7961-7969.

J. Jia, Y. Liu, X. Cao, N. Z. Gong. 2022. [Certified Robustness of Nearest Neighbors against Data Poisoning and Backdoor Attacks](https://doi.org/10.1609/aaai.v36i9.21191). *Proceedings of the AAAI Conference on Artificial Intelligence 36(9)*, 9575-9583.

J. Jung, H. Zheng, H. Jang, J. Song, B. Chen, J. Lee. 2026. [CamoDocs: A Poisoning Attack Against Retrieval-Augmented Language Models Using Camouflaged Documents](https://aclanthology.org/2026.emnlp-main.477/). *EMNLP*, 10954-10979.

J. Kasai, K. Sakaguchi, Y. Takahashi, R. Le Bras, et al. 2023. [RealTime QA: What's the Answer Right Now?](https://arxiv.org/abs/2207.13332). *NeurIPS Datasets and Benchmarks Track*.

J. Liu, S. Du, W. Du, X. Cheng, M. Guo, V. Conitzer. 2026. [The Consensus Trap: Collaborative Interleaved Generation to Defend against a Corrupted Majority](https://arxiv.org/abs/2604.17139). *arXiv preprint*.

J. P. Callan. 1994. [Passage-Level Evidence in Document Retrieval](https://doi.org/10.1007/978-1-4471-2099-5_31). *SIGIR '94, Springer London*, 302-310.

J. R. Douceur. 2002. [The Sybil Attack](https://doi.org/10.1007/3-540-45748-8_24). *IPTPS, LNCS 2429*.

J. Sung, K. Zhou, G. Qian, H. Xiao, L. Yi. 2026. [Reliability Stress Testing of RAG Retrieval under Query-Relevant Corpus Poisoning](https://arxiv.org/abs/2611.04264). *arXiv preprint*.

J. Zhou, E. Chen, W. Zou. 2026. [The Retrieval-Robustness Paradox: Data Poisoning in Retrieval-Dependent Domains](https://neurips.cc/virtual/2026/178250). *NeurIPS Workshop: Can We Trust AI Evaluation?*.

K. J. Arrow. 1951. [Social Choice and Individual Values](https://cowles.yale.edu/research/cfm-121-social-choice-and-individual-values-1st-ed). *Cowles Commission Monograph No. 12, John Wiley & Sons*.

K. Patil. 2026. [RAGShield: Detecting Numerical Claim Manipulation in Government RAG Systems](https://arxiv.org/abs/2604.00387). *arXiv preprint*.

K. Rezaei, K. Banihashem, A. Chegini, S. Feizi. 2023. [Run-off Election: Improved Provable Defense against Data Poisoning Attacks](https://proceedings.mlr.press/v202/rezaei23a.html). *Proceedings of the 40th International Conference on Machine Learning (ICML), PMLR 202*, 29030-29050.

L. Lamport, R. Shostak, M. Pease. 1982. [The Byzantine Generals Problem](https://doi.org/10.1145/357172.357176). *ACM Transactions on Programming Languages and Systems*.

M. Douze, A. Guzhva, C. Deng, J. Johnson, G. Szilvasy, P.-E. Mazaré, M. Lomeli, L. Hosseini, H. Jégou. 2024. [The Faiss library](https://arxiv.org/abs/2401.08281). *arXiv:2401.08281*.

M. Ghassabi, A. Ebrahimi, S. Hakim, H. B. Kashani, Z. Zojaji, A. M. Fard. 2026. [Illusory Truth or Salient Anomaly? Model-Dependent Responses to Repeated Poisoned Passages in RAG-Style Contexts](https://arxiv.org/abs/2610.41012). *arXiv preprint*.

M. Montague, J. A. Aslam. 2001. [Relevance Score Normalization for Metasearch](https://doi.org/10.1145/502585.502657). *Proceedings of the Tenth International Conference on Information and Knowledge Management (CIKM)*, 427-433.

Mistral AI. 2025. [Ministral-3-8B-Instruct-2512 (model card)](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512). *Hugging Face*.

O. Press, M. Zhang, S. Min, L. Schmidt, N. A. Smith, M. Lewis. 2023. [Measuring and Narrowing the Compositionality Gap in Language Models](https://aclanthology.org/2023.findings-emnlp.378/). *Findings of EMNLP*, 5687-5711.

O. Weller, A. Khan, N. Weir, D. Lawrie, B. Van Durme. 2024. [Defending Against Disinformation Attacks in Open-Domain Question Answering](https://aclanthology.org/2024.eacl-short.35/). *EACL (Volume 2: Short Papers)*, 402-417.

OpenSearch Project. 2026. [Normalization processor](https://docs.opensearch.org/latest/search-plugins/search-pipelines/normalization-processor/). *OpenSearch documentation*.

OpenSearch Project. 2026. [Collapsing hybrid query results](https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/collapse/). *OpenSearch documentation (3.10)*.

P. Bajaj, D. Campos, N. Craswell, L. Deng, J. Gao, X. Liu, R. Majumder, A. McNamara, B. Mitra, et al. 2016. [MS MARCO: A Human Generated MAchine Reading COmprehension Dataset](https://arxiv.org/abs/1611.09268). *arXiv preprint*.

P. K. Pathak, T. K. Sharma. 2026. [Coverage Is Not Containment: A Fundamental Limit of Admission-Time Defenses Against Coordinated Poisoning of Vector Retrieval](https://arxiv.org/abs/2608.16044). *arXiv preprint*.

P. Pereira, E. Maia, I. Praça, A. Bécue. 2026. [Influence Factors on RAG Poisoning](https://doi.org/10.1016/j.procs.2026.09.135). *Procedia Computer Science 292*, 595-604.

Qwen Team. 2025. [Qwen3-8B (model card)](https://huggingface.co/Qwen/Qwen3-8B). *Hugging Face*.

R. Fagin, A. Lotem, M. Naor. 2003. [Optimal Aggregation Algorithms for Middleware](https://doi.org/10.1016/S0022-0000(03)00026-6). *Journal of Computer and System Sciences 66(4)*, 614-656.

R. Zhou, H. Huang, Y. Zheng, J. Luo, Y. Li, Y. Liu, D. Du. 2026. [Evidence Laundering: Deep Research Agents Mistake Correlated Sources for Independent Evidence](https://aclanthology.org/2026.emnlp-main.509/). *EMNLP*, 11682-11693.

S. Bruch, S. Gai, A. Ingber. 2023. [An Analysis of Fusion Functions for Hybrid Retrieval](https://doi.org/10.1145/3596512). *ACM Transactions on Information Systems 42(1)*, 1-35.

S. Choudhary, N. Palumbo, A. Hooda, K. D. Dvijotham, S. Jha. 2026. [Through the Stealth Lens: Attention-Aware Defenses Against Poisoning in RAG](https://proceedings.mlr.press/v306/choudhary26b.html). *ICML (PMLR 306)*, 20543-20565.

S. K. Mohanty, R. Patel, K. Yuvaraj, J. Chaudhary, D. Singhania. 2026. [TriShieldRAG: 3 Rings, One Blind Spot in Layered Defenses for Retrieval-Augmented Generation](https://arxiv.org/abs/2607.23838). *arXiv preprint*.

S. Robertson, H. Zaragoza. 2009. [The Probabilistic Relevance Framework: BM25 and Beyond](https://doi.org/10.1561/1500000019). *Foundations and Trends in Information Retrieval*.

S. Thornton. 2026. [Semantic Chameleon: Corpus-Dependent Poisoning Attacks and Defenses in RAG Systems](https://arxiv.org/abs/2603.18034). *arXiv preprint*.

Sentence Transformers. 2021. [ms-marco-MiniLM-L6-v2 (model card)](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2). *Hugging Face*.

T. Chen, Y. Wei, W. Jin, et al. 2026. [Divide and Doubt: Diverse Distributed Poisoning for Retrieval-Augmented Generation](https://arxiv.org/abs/2609.27090). *arXiv preprint*.

T. Kwiatkowski, J. Palomaki, O. Redfield, M. Collins, et al. 2019. [Natural Questions: A Benchmark for Question Answering Research](https://aclanthology.org/Q19-1026/). *TACL*.

T. Sharma. 2026. [SMSR: Certified Defence Against Runtime Memory Poisoning in Persistent LLM Agent Systems](https://arxiv.org/abs/2606.12703). *arXiv preprint*.

V. Conitzer. 2008. [Anonymity-Proof Voting Rules](https://doi.org/10.1007/978-3-540-92185-1_36). *Internet and Network Economics (WINE 2008), Lecture Notes in Computer Science 5385, Springer*, 295-306.

V. Karpukhin, B. Oğuz, S. Min, P. Lewis, et al. 2020. [Dense Passage Retrieval for Open-Domain Question Answering](https://arxiv.org/abs/2004.04906). *EMNLP*.

W. Wang, A. J. Levine, S. Feizi. 2022. [Improved Certified Defenses against Data Poisoning with (Deterministic) Finite Aggregation](https://proceedings.mlr.press/v162/wang22m.html). *Proceedings of the 39th International Conference on Machine Learning (ICML), PMLR 162*, 22769-22783.

W. Wang, A. Levine, S. Feizi. 2022. [Lethal Dose Conjecture on Data Poisoning](https://proceedings.neurips.cc/paper_files/paper/2022/hash/0badcb4e95306df76a719409155e46e8-Abstract-Conference.html). *Advances in Neural Information Processing Systems 35 (NeurIPS)*, 1776-1789.

W. Zou, R. Geng, B. Wang, J. Jia. 2025. [PoisonedRAG: Knowledge Corruption Attacks to Retrieval-Augmented Generation of Large Language Models](https://arxiv.org/abs/2402.07867). *USENIX Security*.

X. Ho, A.-K. Duong Nguyen, S. Sugawara, A. Aizawa. 2020. [Constructing A Multi-hop QA Dataset for Comprehensive Evaluation of Reasoning Steps](https://arxiv.org/abs/2011.01060). *COLING*.

X. L. Dong, L. Berti-Equille, D. Srivastava. 2009. [Integrating Conflicting Data: The Role of Source Dependence](https://doi.org/10.14778/1687627.1687690). *Proceedings of the VLDB Endowment 2(1)*, 550-561.

X. Nie, H. Li, S. Wu, M. Li, J. Li, W. Jiang. 2026. [When Poison Fails After Retrieval: Revisiting Corpus Poisoning under Chunking and Reranking Pipelines](https://arxiv.org/abs/2606.11265). *arXiv preprint*.

X. Tan, Y. Zheng, C. Huo, et al. 2026. [PRA-RAG: Provably Robust Aggregation in Retrieval-Augmented Generation against Retrieval Corruption](https://aclanthology.org/2026.findings-acl.1794/). *Findings of ACL*.

X. Yin, J. Han, P. S. Yu. 2008. [Truth Discovery with Multiple Conflicting Information Providers on the Web](https://doi.org/10.1109/TKDE.2007.190745). *IEEE Transactions on Knowledge and Data Engineering 20(6)*, 796-808.

Y. A. Malkov, D. A. Yashunin. 2020. [Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs](https://doi.org/10.1109/TPAMI.2018.2889473). *IEEE Transactions on Pattern Analysis and Machine Intelligence 42(4)*, 824-836.

Y. Pan, L. Pan, W. Chen, P. Nakov, M.-Y. Kan, W. Y. Wang. 2023. [On the Risk of Misinformation Pollution with Large Language Models](https://aclanthology.org/2023.findings-emnlp.97/). *Findings of EMNLP*, 1389-1403.

Y. Quan, A. Gao, Y. Xia, et al. 2026. [RAGSentinel: Certifiable Geometric Consensus for Robust Retrieval-Augmented Generation](https://aclanthology.org/2026.emnlp-main.546/). *EMNLP*, 12549-12575.

Z. Chen, Y. Lyu, Y. Liu, W. Han, J. Dong, C. Shan, T. Tan. 2026. [RADAR: Defending RAG Dynamically against Retrieval Corruption](https://proceedings.mlr.press/v306/chen26cw.html). *ICML (PMLR 306)*.

Z. Dai, J. Callan. 2019. [Deeper Text Understanding for IR with Contextual Neural Language Modeling](https://doi.org/10.1145/3331184.3331303). *Proceedings of the 42nd International ACM SIGIR Conference on Research and Development in Information Retrieval*, 985-988.

Z. Gyöngyi, H. Garcia-Molina. 2005. [Web Spam Taxonomy](https://airweb.cse.lehigh.edu/2005/gyongyi.pdf). *First International Workshop on Adversarial Information Retrieval on the Web (AIRWeb), at WWW 2005, Chiba, Japan*.

Z. Li, Q. Guo, J. Xu. 2026. [Consistency Is the Attack Surface: Detecting Coordinated Retrieval Poisoning with Embedding Geometry](https://arxiv.org/abs/2610.24834). *arXiv preprint*.

Z. Shen, B. Imana, T. Wu, C. Xiang, P. Mittal, A. Korolova. 2025. [ReliabilityRAG: Effective and Provably Robust Defense for RAG-based Web-Search](https://arxiv.org/abs/2509.23519). *Advances in Neural Information Processing Systems (NeurIPS)*.

Z. Wang, D. He, Z. Zhang, et al. 2026. [Combating Knowledge Corruption in Agent Systems: A Byzantine-Tolerant Secure Collaborative RAG Framework](https://doi.org/10.1145/3774904.3792200). *Proceedings of the ACM Web Conference (WWW)*, 2661-2672.

Z. Zhong, Z. Huang, A. Wettig, D. Chen. 2023. [Poisoning Retrieval Corpora by Injecting Adversarial Passages](https://aclanthology.org/2023.emnlp-main.849/). *EMNLP*, 13764-13775.
