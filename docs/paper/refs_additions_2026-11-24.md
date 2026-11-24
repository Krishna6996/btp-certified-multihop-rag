# Related-work additions: verification record (24 November 2026)

Every source below was opened on 24 November 2026. Each row records only what was opened. Quotes are verbatim, at most 14 words, one per source, and each was checked by exact string match against the text fetched from the URL named in its row (PDFs were read through their extracted text). Formulas are written as the source prints them. Where a landing page sat behind a bot check, it was not bypassed, and the entry was verified through another official page (Crossref record, author copy, the conference's own schedule) as stated in its row. Nothing in the existing paper files was edited.

## Read first

### Pages that could not be opened (no work is unverified)

No work is COULD NOT OPEN. Five landing pages refused automated access, and each work was verified another way:

- Conitzer 2008: the Springer chapter page (doi.org and link.springer.com) served a "Client Challenge" page and then a Springer sign-in redirect. Verified through the Crossref records of the chapter and the book, the Duke Scholars record, Conitzer's publication list and his author copy.
- Jia et al. 2022: the AAAI OJS article page served an Anubis proof-of-work bot check. Verified through the Crossref record of DOI 10.1609/aaai.v36i9.21191 and arXiv v3.
- McMahan et al. 2018: the OpenReview forum page and the OpenReview API both returned a challenge. Verified through the official ICLR 2018 schedule (poster listing and event page, which links to the OpenReview forum) and arXiv v3, whose comment says it is the ICLR 2018 camera-ready version.
- Dwork and Roth 2014: the DOI and the Now Publishers page both resolve to emerald.com, which served a Cloudflare challenge. Verified through the Crossref record and the authors' copy on Aaron Roth's page.
- DBLP (tried only as an extra check for Conitzer) served an Anubis bot check.

### Where the brief or the review turned out to be wrong or loose

1. **Run-off Election authors (item 4).** The authors are Keivan Rezaei, Kiarash Banihashem, Atoosa Chegini and Soheil Feizi. There is no Bhattacharjee. PMLR prints the title as "Run-off Election" (arXiv: "Run-Off Election"). PMLR 202:29030-29050.
2. **Collapsing "within a bounded window by default" (item 11; REVIEW_2026-11-24.md line 107).** The review says Elasticsearch and OpenSearch collapse within a bounded window of top hits by default. For an ordinary query, neither engine's documentation says so: both describe collapse as keeping the top document per key, with from and size counting collapsed results and no window parameter. The bounded window is real in three documented places: OpenSearch's hybrid query, which by default keeps the top `size` documents and then deduplicates them, so it can return fewer than `size` groups; Elasticsearch's top-level kNN search, which per an Elastic engineering blog (2023, not reference documentation) collapses only the global top k neighbours; and Vespa's `collapsefield`, which re-queries a bounded, growing window. Solr's collapse and grouping, and Vespa's grouping, work over all matches, but Solr collapses per shard. Section 11 has the URLs, quotes and defaults.
3. **Semantic Chameleon (item 6).** Broadly right, but the defense the paper presents is hybrid BM25 plus vector retrieval, and per-query min-max normalization is how it fuses the two scores. The paper credits the effect to the BM25 component and does not argue for min-max over other fusions. Single author: Scott Thornton.
4. **Sung et al. (item 7).** Right that BM25 statistics are frozen as a control (vocabulary, IDF and average document length fitted to the clean corpus; LSA is fitted once too). Their "Hybrid" is reciprocal rank fusion of BM25 and LSA, not min-max.
5. **Dwork and Roth page range (item 10).** The work's own front matter and citation line print 9(3-4):211-407. Crossref lists 211-487, and the authors' copy runs to page 277, which fits 211-487. The JSON below follows the printed 211-407; pick one before submission.
6. **Existing refs_audit.md, illusory row.** It says the majority condition replaces six clean documents with five paraphrases. The paper's minority condition is one poisoned plus six non-target documents, and its majority condition is the poisoned document, five paraphrases and one non-target document, so five of the six non-target documents are replaced.
7. **Evidence Laundering DOI.** The Anthology page prints the DOI as 10.18653/2026.emnlp-main.509 (no "v1/"). It is recorded as printed; the Anthology URL is used in the JSON.

### Short answer to item 11

| Engine and feature | Window | Default | Source |
|---|---|---|---|
| Elasticsearch `collapse` on an ordinary query | none described; from and size count collapsed results | n/a | escollapse |
| Elasticsearch top-level kNN with `collapse` | global top k neighbours | k as set (example k = 3 gave 1 hit) | esknnblog (blog, Dec 2023) |
| Elasticsearch RRF retriever (fusion, not collapse) | each child's top `rank_window_size` | 10 | esrrf |
| OpenSearch `collapse` on an ordinary query | none described; from and size apply to groups | n/a | oscollapse |
| OpenSearch hybrid query with `collapse` | top `size` documents, then dedup | `size` (10) | oshybridcollapse, ospagination |
| OpenSearch hybrid, distinct groups (3.10) or fusion mode | fusion candidate window (inferred from two pages; see Section 11) | 100 per subquery; neural k 10 | osfusion |
| Solr collapsing query parser | whole result set, per shard | n/a | solrcollapse |
| Solr result grouping | whole result set | rows 10 groups, group.limit 1 | solrgrouping |
| Vespa `collapsefield` | bounded re-queries in the container | extrafactor 2.0, at most 4 retries (source code) | vespaquery, vespadiversity |
| Vespa grouping | all matches | max 10 groups and 10 hits; precision factor 2.0 | vespagrouping, vespaquery |

---

## 1. Conitzer, Anonymity-Proof Voting Rules (WINE 2008)

**(a) Verified entry.** Vincent Conitzer. "Anonymity-Proof Voting Rules." In *Internet and Network Economics* (Fourth Workshop on Internet and Network Economics, WINE 2008, Shanghai), eds. Christos Papadimitriou and Shuzhong Zhang, Lecture Notes in Computer Science 5385, Springer, 2008, pp. 295-306. DOI 10.1007/978-3-540-92185-1_36. Opened: Crossref record of the chapter and of the book, Duke Scholars record, author copy at https://www.cs.cmu.edu/~conitzer/anonymityWINE08.pdf. An earlier version appeared in Dagstuhl Seminar Proceedings 07271 (2007), pp. 1-15.

**(b) JSON.**

```json
{"key": "conitzer", "short": "Conitzer, 2008", "authors": "V. Conitzer", "year": 2008, "title": "Anonymity-Proof Voting Rules", "venue": "Internet and Network Economics (WINE 2008), Lecture Notes in Computer Science 5385, Springer", "url": "https://doi.org/10.1007/978-3-540-92185-1_36", "pages": "295-306"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| conitzer | https://doi.org/10.1007/978-3-540-92185-1_36 (Client Challenge, not bypassed) ; https://link.springer.com/chapter/10.1007/978-3-540-92185-1_36 (sign-in redirect, not followed) ; https://api.crossref.org/works/10.1007/978-3-540-92185-1_36 ; https://api.crossref.org/works/10.1007/978-3-540-92185-1 ; https://scholars.duke.edu/publication/766164 ; https://scholars.duke.edu/publication/1231514 ; https://drops.dagstuhl.de/entities/document/10.4230/DagSemProc.07271.4 ; https://www.cs.cmu.edu/~conitzer/ ; https://www.cs.cmu.edu/~conitzer/anonymityWINE08.pdf | WINE 2008, LNCS 5385, pp. 295-306. Proof: Crossref gives the title, sole author, pages 295-306, container "Lecture Notes in Computer Science / Internet and Network Economics", 2008, editors Papadimitriou and Zhang; Duke Scholars gives "5385 LNCS" and 295/306 with the same DOI; Conitzer's list gives WINE-08, pp. 295-306, Shanghai. | Neutral voting rules in which no voter gains by abstaining or by casting extra votes under false names form a very limited class. | Abstract (definitions of false-name-proof and anonymity-proof, and the characterization); Sec. 1, second page (an agent can open multiple accounts the center cannot link); Sec. 1, third page (neutral defined; the class is very limited, so the result is mostly negative). | "The resulting class of voting rules is very limited" | OK |

**(d) What it shows and how it differs.** Conitzer characterizes the randomized, anonymous, neutral voting rules that are false-name-proof (no voter gains by casting more than one vote under different identifiers) and satisfy participation: with some probability the rule picks an alternative uniformly at random, and otherwise it draws a random pair and picks the alternative every vote prefers, flipping a coin if the votes disagree. It is the social-choice form of our point that inserted votes cannot be bounded without identities, and it uses the same neutrality (symmetry across alternatives) as our exact limit. The difference is in the adversary and the goal: his manipulator is a strategic voter with unlimited free identities and the requirement is incentive compatibility on every profile, whereas we bound an attacker by f sources it cannot forge and ask which answers any neutral rule can certify on one ranked list, so neither result implies the other.

---

## 2. Jia, Liu, Cao and Gong, Certified Robustness of Nearest Neighbors (AAAI 2022)

**(a) Verified entry.** Jinyuan Jia, Yupei Liu, Xiaoyu Cao, Neil Zhenqiang Gong. "Certified Robustness of Nearest Neighbors against Data Poisoning and Backdoor Attacks." *Proceedings of the AAAI Conference on Artificial Intelligence* 36(9), 2022, pp. 9575-9583. DOI 10.1609/aaai.v36i9.21191. arXiv:2012.03765 (v3, 2 Dec 2021). Opened: https://arxiv.org/abs/2012.03765, https://arxiv.org/html/2012.03765v3, Crossref record. The AAAI page was behind a bot check.

**(b) JSON.**

```json
{"key": "jiaknn", "short": "Jia et al., 2022", "authors": "J. Jia, Y. Liu, X. Cao, N. Z. Gong", "year": 2022, "title": "Certified Robustness of Nearest Neighbors against Data Poisoning and Backdoor Attacks", "venue": "Proceedings of the AAAI Conference on Artificial Intelligence 36(9)", "url": "https://doi.org/10.1609/aaai.v36i9.21191", "pages": "9575-9583"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| jiaknn | https://arxiv.org/abs/2012.03765 ; https://arxiv.org/html/2012.03765v3 ; https://api.crossref.org/works/10.1609/aaai.v36i9.21191 ; https://ojs.aaai.org/index.php/AAAI/article/view/21191 (Anubis bot check, not bypassed) | AAAI 2022, Proc. AAAI 36(9):9575-9583, published 28 Jun 2022. Proof: Crossref record with the same title and four authors; the arXiv comment says the paper is to appear at AAAI 2022. Text read: arXiv v3. | For kNN classifiers certified against training-set poisoning, each poisoned example corrupts at most one of the k voters, and ties are broken by an order of clean examples that the poisoned ones cannot change. | Sec. 1 (each poisoned example leads to one corrupted voter in kNN and rNN, against several in bagging and DPA); Sec. 2 (threat model: modify, add or remove examples); Sec. 3, "Certifying the predicted label of a testing input" (hash-based ranking for ties) and Theorem 1 (certified while the poisoning size is at most the ceiling of (s_a - s_b + 1[a>b])/2, minus 1); Sec. 4 (MNIST and CIFAR10). | "such ranking between clean training examples does not depend on poisoned ones" | OK |

**(d) What it shows and how it differs.** Jia et al. show that kNN and radius-NN are a majority vote over the training examples nearest a test input, that each poisoned example changes at most one of those votes (one neighbour in, one out), and that this gives a deterministic certificate which beat bagging and DPA on MNIST and CIFAR10; to make the certificate hold they rank clean examples by a hash for tie-breaking, so the clean order does not depend on the poisoned examples. This is the closest structural precedent for a certified vote over a top k that an attacker changes by insertion, and their tie-breaking rule is a form of our insertion-stability condition, so we should not present counting over a top k as new. The difference is the unit and the ranking: a training example is one voter by construction and its distance under a fixed metric does not depend on other points, whereas in RAG one planted document becomes several voters through chunking, and fusion or live index statistics can reorder clean passages when a document is added. Their budget also covers modification and removal, while ours counts insertion.

---

## 3. Wang, Levine and Feizi, Lethal Dose Conjecture on Data Poisoning (NeurIPS 2022)

**(a) Verified entry.** Wenxiao Wang, Alexander Levine, Soheil Feizi. "Lethal Dose Conjecture on Data Poisoning." *Advances in Neural Information Processing Systems 35* (NeurIPS 2022, Main Conference Track), pp. 1776-1789. DOI 10.52202/068431-0130. arXiv:2208.03309 (v3). Opened: https://proceedings.neurips.cc/paper_files/paper/2022/hash/0badcb4e95306df76a719409155e46e8-Abstract-Conference.html, arXiv abstract and HTML v3.

**(b) JSON.**

```json
{"key": "lethaldose", "short": "Wang et al., 2022", "authors": "W. Wang, A. Levine, S. Feizi", "year": 2022, "title": "Lethal Dose Conjecture on Data Poisoning", "venue": "Advances in Neural Information Processing Systems 35 (NeurIPS)", "url": "https://proceedings.neurips.cc/paper_files/paper/2022/hash/0badcb4e95306df76a719409155e46e8-Abstract-Conference.html", "pages": "1776-1789"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| lethaldose | https://proceedings.neurips.cc/paper_files/paper/2022/hash/0badcb4e95306df76a719409155e46e8-Abstract-Conference.html ; https://arxiv.org/abs/2208.03309 ; https://arxiv.org/html/2208.03309v3 | NeurIPS 2022, NeurIPS 35, pp. 1776-1789. Proof: the NeurIPS proceedings page lists the three authors, volume 35, first and last page 1776 and 1789, and the DOI. | Wang et al. conjecture how much poisoning any defense can tolerate, and verify it in several cases. | Abstract (conjecture; verified in multiple cases; DPA and FA asymptotically optimal); Sec. 1 (adversary knows the clean distribution and can insert and remove); Sec. 4.1 (formal statement); Sec. 7.1 (DPA as a majority vote over disjoint hash partitions, Theorem 3). | "only $\Theta(N/n)$ poisoned samples can be tolerated while ensuring accuracy" | OK |

**(d) What it shows and how it differs.** The conjecture says that if the most data-efficient learner needs n clean samples for an accurate prediction, then in a training set of N any defense tolerates only Θ(N/n) poisoned samples; the authors prove it for specific tasks (bijection uncovering, instance memorization, Gaussian classification), give a distribution-discrimination view, and conclude that DPA and FA are asymptotically optimal, which they use to double and triple DPA's certified robustness on CIFAR-10 and GTSRB with augmented base learners. Like our exact limit it bounds every defense rather than one rule. The difference is that theirs is asymptotic, concerns learning from a poisoned training set, and lets the adversary insert and remove samples with knowledge of the clean distribution, while ours is an exact condition on one ranked list, holds only for neutral aggregators that see one vote per source, and counts insertion.

---

## 4. Rezaei, Banihashem, Chegini and Feizi, Run-off Election (ICML 2023)

**(a) Verified entry.** Keivan Rezaei, Kiarash Banihashem, Atoosa Chegini, Soheil Feizi. "Run-off Election: Improved Provable Defense against Data Poisoning Attacks." *Proceedings of the 40th International Conference on Machine Learning*, PMLR 202, 2023, pp. 29030-29050. arXiv:2302.02300 (v3, accepted to ICML 2023; arXiv spells "Run-Off"). Opened: https://proceedings.mlr.press/v202/rezaei23a.html, arXiv abstract and HTML v3. **The brief's "Rezaei, Bhattacharjee (?)" is wrong.**

**(b) JSON.**

```json
{"key": "runoff", "short": "Rezaei et al., 2023", "authors": "K. Rezaei, K. Banihashem, A. Chegini, S. Feizi", "year": 2023, "title": "Run-off Election: Improved Provable Defense against Data Poisoning Attacks", "venue": "Proceedings of the 40th International Conference on Machine Learning (ICML), PMLR 202", "url": "https://proceedings.mlr.press/v202/rezaei23a.html", "pages": "29030-29050"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| runoff | https://proceedings.mlr.press/v202/rezaei23a.html ; https://arxiv.org/abs/2302.02300 ; https://arxiv.org/html/2302.02300v3 | ICML 2023, PMLR 202:29030-29050. Proof: PMLR page and its BibTeX list the four authors, pages, volume 202 and the ICML proceedings. | Partition ensembles bound how many base models one sample can reach, and a run-off between the two leading classes can certify more than a majority vote. | Abstract (two rounds; certified accuracy up by up to 3-4 points, and 12-27 points with a boosted DPA); Sec. 1 (in DPA each poisoned sample can affect at most one model); Sec. 3.1 (Round 2 counts each model's logit preference between the top two classes; ties go to the smaller class index); Sec. 3.2 (FA spreads each bucket to d partitions); Sec. 3.3 (a poisoned sample in bucket i affects only the models its bucket is spread to). | "a second, Run-Off election is held between the top two classes" | NEEDS FIX (authors in the brief; the entry here is correct) |

**(d) What it shows and how it differs.** Rezaei et al. replace the majority vote of DPA and FA ensembles with a two-round election whose second round, between the two classes with the most first-round votes, counts every base model's preference read from its logits, and they certify this rule; it certifies more than majority voting because models that voted for neither leading class still count in the run-off. They also make explicit how many voters one poisoned sample reaches: one in DPA, and in FA every model its bucket is spread to, which the certificate accounts for. Two differences matter for us. ROE's second round uses information beyond one vote per voter (and breaks ties by class index), so our limit for neutral aggregators that see one vote per source does not cover it, and a RAG analogue would need each isolated passage to state a preference between the two leading answers. And in partition ensembles the number of voters a sample reaches is fixed by the hash, whereas chunking makes it grow with the length of the planted document.

---

## 5. Zhou et al., Evidence Laundering (EMNLP 2026)

**(a) Verified entry.** Ruihua Zhou, Hao Huang, Yijie Zheng, JiaTang Luo, Yunpeng Li, Yuling Liu, Dan Du. "Evidence Laundering: Deep Research Agents Mistake Correlated Sources for Independent Evidence." *Proceedings of the 2026 Conference on Empirical Methods in Natural Language Processing*, Budapest, Hungary, October 2026, Association for Computational Linguistics, pp. 11682-11693. Anthology ID 2026.emnlp-main.509; DOI as printed: 10.18653/2026.emnlp-main.509. Opened: https://aclanthology.org/2026.emnlp-main.509/ and the PDF.

**(b) JSON.**

```json
{"key": "laundering", "short": "Zhou et al., 2026", "authors": "R. Zhou, H. Huang, Y. Zheng, J. Luo, Y. Li, Y. Liu, D. Du", "year": 2026, "title": "Evidence Laundering: Deep Research Agents Mistake Correlated Sources for Independent Evidence", "venue": "EMNLP", "url": "https://aclanthology.org/2026.emnlp-main.509/", "pages": "11682-11693"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| laundering | https://aclanthology.org/2026.emnlp-main.509/ ; https://aclanthology.org/2026.emnlp-main.509.pdf | EMNLP 2026 main conference, pp. 11682-11693. Proof: Anthology page (volume, editors, pages, Bibkey zhou-etal-2026-evidence) and the PDF's running page numbers. | Research agents often credit paraphrased pages from one origin about as much as independent-looking ones. | Abstract; Sec. 1 (links the problem to Dong et al. 2009); Sec. 2 (the gate sees only page text and visible metadata); Sec. 7.1 and Algorithm 2 (gate over a BM25 pool of M = 15, passes K = 5); Table 7 (masked skeleton leaves 1.03 effective sources in the laundered cluster, 4.94 and 5.00 in the controls); Sec. 7.4 (independently written false pages: recall 0.0765, 11 of 17 clusters not collapsed); Limitations. | "agents often assign laundered clusters credence comparable to the apparent independence control" | OK |

**(d) What it shows and how it differs.** On matched synthetic corpora that present one false claim as a single page, as a paraphrased cluster from one origin, or as independent-looking pages with retrieval exposure held fixed, deep research agents often give the laundered cluster credence comparable to the independent-looking control and become more willing to publish the claim; a post-retrieval gate that clusters pages by masked writing skeletons and keeps one page per cluster reduces this, but it collapses few clusters once the false pages are written independently. It is the uncertified, agent-level counterpart of our unit mismatch, and it names the same classic source (Dong et al.). The differences: they have no source identity and estimate it from page content, which an adaptive writer defeats by their own Sec. 7.4, and they measure credence and publish decisions; we assume identities fixed at ingestion and prove a guarantee given them, and our forged-title result shows what happens when that assumption fails. Their gate also groups within a fixed pool of 15 BM25 candidates, which is the kind of pool our candidate-pool result shows a long document can fill.

---

## 6. Thornton, Semantic Chameleon (arXiv 2603.18034)

**(a) Verified entry.** Scott Thornton. "Semantic Chameleon: Corpus-Dependent Poisoning Attacks and Defenses in RAG Systems." arXiv:2603.18034 [cs.CR], v1, 10 March 2026, 10 pages. Opened: https://arxiv.org/abs/2603.18034 and https://arxiv.org/html/2603.18034v1. The HTML front matter carries an ACM template line naming the Workshop on Artificial Intelligence and Security (November 2026, Salt Lake City); arXiv gives no journal reference and I opened no proceedings record, so it is cited as a preprint.

**(b) JSON.**

```json
{"key": "chameleon", "short": "Thornton, 2026", "authors": "S. Thornton", "year": 2026, "title": "Semantic Chameleon: Corpus-Dependent Poisoning Attacks and Defenses in RAG Systems", "venue": "arXiv preprint", "url": "https://arxiv.org/abs/2603.18034"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| chameleon | https://arxiv.org/abs/2603.18034 ; https://arxiv.org/html/2603.18034v1 | arXiv preprint, v1 only (10 Mar 2026), single author. | Hybrid retrieval with per-query min-max fusion has been proposed as a poisoning defense. | Abstract (hybrid BM25 plus vector retrieval as an architectural defense; recommends alpha at most 0.5); Sec. 5.2, Phase 3 and Eq. 4 (scores min-max normalized per query, alpha 0.3, 0.5, 0.7); Sec. 6.2 and Table 6 (co-retrieval 38% to 0% over 50 attacks); Sec. 6.2.2 (joint sparse and dense optimization recovers 20-44%). | "using per-query min-max normalization to ensure scores are comparable" | OK (see nuance in "Read first", item 3) |

**(d) What it shows and how it differs.** Against a gradient-optimized two-document (sleeper and trigger) attack on 67,941 Security Stack Exchange documents, hybrid retrieval that adds per-query min-max normalized BM25 and vector scores cuts co-retrieval from 38% to 0% across 50 attacks at every tested weight, while an attacker who optimizes for both channels recovers 20-44%; the paper credits the BM25 component and does not study certificates. Our measurement is of a different property, whether clean passages keep their order when one passage is added, so the two results are compatible: min-max fusion can lower an attack's retrieval rate and still let one planted chunk change certified answers, which is why a certified pipeline should not use it. With Sung et al. (item 7), this is one of two papers that test poisoning under hybrid retrieval, so the paper should not say that none does.

---

## 7. Sung et al., Reliability Stress Testing of RAG Retrieval (arXiv 2611.04264)

**(a) Verified entry.** Janet Sung, Kainan Zhou, Gangzhen Qian, Hang Xiao, Lu Yi. "Reliability Stress Testing of RAG Retrieval under Query-Relevant Corpus Poisoning." arXiv:2611.04264 [cs.AI], v1, 3 November 2026. Opened: https://arxiv.org/abs/2611.04264 and https://arxiv.org/html/2611.04264v1.

**(b) JSON.**

```json
{"key": "sung", "short": "Sung et al., 2026", "authors": "J. Sung, K. Zhou, G. Qian, H. Xiao, L. Yi", "year": 2026, "title": "Reliability Stress Testing of RAG Retrieval under Query-Relevant Corpus Poisoning", "venue": "arXiv preprint", "url": "https://arxiv.org/abs/2611.04264"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| sung | https://arxiv.org/abs/2611.04264 ; https://arxiv.org/html/2611.04264v1 | arXiv preprint, v1 only (3 Nov 2026); five authors as listed. | Frozen BM25 statistics, fitted to the clean corpus, appear as an experimental control. | Sec. IV opening (clean-corpus statistics stay fixed to isolate the effect of added documents); Sec. IV-A (BM25 vocabulary, IDF and average document length fitted to the clean corpus; LSA fitted once; Hybrid is RRF with constant 60 over the top 100 BM25 and LSA candidates, keeping 50 before the top 10). | "poison documents are scored under those frozen statistics" | OK |

**(d) What it shows and how it differs.** On 623 BEIR queries from SciFact and NFCorpus, five query-targeted documents per query cut classical-retriever nDCG@10 by 40.2-61.5% in isolated-target stress, with full-query anchoring explaining most of the BM25 loss; the study stops at retrieval and evaluates no generation or certificate. It freezes BM25 and LSA statistics so that comparisons isolate the added documents, which is the same choice our insertion-stable pipeline needs. The difference is the purpose: for them frozen statistics are a measurement control, while we argue they are a requirement for the per-source certificate and measure what live statistics do (a ten-chunk document reordered clean sources, though no certified answer changed). Their hybrid is RRF, which our measurements also find not insertion-stable, though far less so than min-max.

---

## 8. Dong, Berti-Equille and Srivastava, Integrating Conflicting Data (PVLDB 2009)

**(a) Verified entry.** Xin Luna Dong, Laure Berti-Equille, Divesh Srivastava. "Integrating Conflicting Data: The Role of Source Dependence." *Proceedings of the VLDB Endowment* 2(1), 2009, pp. 550-561 (VLDB '09, Lyon, France). DOI 10.14778/1687627.1687690. Opened: Crossref record, the VLDB paper page, and https://vldb.org/pvldb/vol2/vldb09-pvldb47.pdf.

**(b) JSON.**

```json
{"key": "dong", "short": "Dong et al., 2009", "authors": "X. L. Dong, L. Berti-Equille, D. Srivastava", "year": 2009, "title": "Integrating Conflicting Data: The Role of Source Dependence", "venue": "Proceedings of the VLDB Endowment 2(1)", "url": "https://doi.org/10.14778/1687627.1687690", "pages": "550-561"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| dong | https://api.crossref.org/works/10.14778/1687627.1687690 ; https://www.vldb.org/pvldb/volumes/2/paper/Integrating%20Conflicting%20Data%3A%20The%20Role%20of%20Source%20Dependence ; https://vldb.org/pvldb/vol2/vldb09-pvldb47.pdf | PVLDB 2(1):550-561, August 2009. Proof: Crossref (title and subtitle, three authors, volume 2, issue 1, pages 550-561) and the VLDB paper page linking the PDF; the PDF footer gives VLDB '09, Lyon. | In truth discovery, copying lets a false value win a naive vote. | Abstract (a false value can spread through copying); Sec. 1 (voting should ignore copied information, and three reasons this is hard); Sec. 1, Example 1.1 and Table 1 (S4 and S5 copy S3, and naive voting decides three researchers wrongly). | "a naive voting would consider them as the majority and so make wrong decisions" | OK |

**(d) What it shows and how it differs.** Dong et al. show that when sources copy one another, majority voting over sources can choose a false value, and they estimate dependence with a Bayesian model driven by shared values, especially shared false ones, iterated with truth discovery and extended with source accuracy. It is the oldest version of "copies are not independent votes", and Evidence Laundering cites it for that. The difference is that they infer dependence statistically from overlap across many objects in one snapshot, in a setting without an attacker trying to hide the copying, and give no worst-case guarantee; for chunks of one document the dependence is known at ingestion and needs no inference. Copying between articles, which our Limitations leave open, is exactly the problem they address, so they belong next to that limitation as well.

---

## 9. McMahan, Ramage, Talwar and Zhang, Learning Differentially Private Recurrent Language Models (ICLR 2018)

**(a) Verified entry.** H. Brendan McMahan, Daniel Ramage, Kunal Talwar, Li Zhang. "Learning Differentially Private Recurrent Language Models." International Conference on Learning Representations (ICLR 2018), poster. OpenReview id BJ0hF1Z0b. arXiv:1710.06963 (v3, ICLR 2018 camera-ready). Opened: arXiv abstract and HTML v3, the ICLR 2018 poster schedule and event page.

**(b) JSON.**

```json
{"key": "mcmahan", "short": "McMahan et al., 2018", "authors": "H. B. McMahan, D. Ramage, K. Talwar, L. Zhang", "year": 2018, "title": "Learning Differentially Private Recurrent Language Models", "venue": "International Conference on Learning Representations (ICLR)", "url": "https://openreview.net/forum?id=BJ0hF1Z0b"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| mcmahan | https://arxiv.org/abs/1710.06963 ; https://arxiv.org/html/1710.06963v3 ; https://iclr.cc/Conferences/2018/Schedule?type=Poster ; https://iclr.cc/Conferences/2018/Schedule?showEvent=187 ; https://openreview.net/forum?id=BJ0hF1Z0b (challenge, not bypassed) ; https://api.openreview.net/notes?id=BJ0hF1Z0b (challenge, not bypassed) | ICLR 2018 poster. Proof: the official ICLR 2018 schedule lists the paper with the four authors in the Tuesday afternoon posters, and its event page links to the OpenReview forum BJ0hF1Z0b; arXiv v3 is marked as the ICLR camera-ready. | Because example-level privacy weakens over the many examples of one user, McMahan et al. define privacy over users rather than examples. | Sec. 1: example-level adjacency in prior work, one user contributes many examples, footnote 2 (group privacy would cost a prohibitive epsilon, so they address user-level privacy directly), Definition 2 (user-adjacent datasets differ by all examples of one user). | "one user may contribute many thousands of examples to the training data" | OK |

**(d) What it shows and how it differs.** McMahan et al. train LSTM language models with user-level differential privacy by adding user-level protection to federated averaging, defining adjacent datasets as differing in all examples of one user, because one user contributes many examples and reaching user-level privacy through group privacy would be prohibitively costly; they find little loss in accuracy given enough users. It is the standard example of a guarantee restated in the unit one party controls, which is what moving our budget from passages to sources does. The difference is that it is a privacy guarantee for a randomized training algorithm, the user partition is given by the federated data, and nothing in it concerns voting, retrieval or an attacker who chooses how many units to create, so it supports an analogy and not a result we use.

---

## 10. Dwork and Roth, The Algorithmic Foundations of Differential Privacy (2014)

**(a) Verified entry.** Cynthia Dwork, Aaron Roth. "The Algorithmic Foundations of Differential Privacy." *Foundations and Trends in Theoretical Computer Science* 9(3-4), 2014. Pages 211-407 as printed in the work's front matter and citation line; Crossref lists 211-487 (see "Read first", item 5). DOI 10.1561/0400000042. Opened: Crossref record, https://www.cis.upenn.edu/~aaroth/privacybook.html and the authors' copy https://www.cis.upenn.edu/~aaroth/Papers/privacybook.pdf.

**(b) JSON.**

```json
{"key": "dworkroth", "short": "Dwork and Roth, 2014", "authors": "C. Dwork, A. Roth", "year": 2014, "title": "The Algorithmic Foundations of Differential Privacy", "venue": "Foundations and Trends in Theoretical Computer Science 9(3-4)", "url": "https://doi.org/10.1561/0400000042", "pages": "211-407"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| dworkroth | https://doi.org/10.1561/0400000042 (resolves to emerald.com, Cloudflare challenge, not bypassed) ; https://www.nowpublishers.com/article/Details/TCS-042 (same redirect and challenge) ; https://api.crossref.org/works/10.1561/0400000042 ; https://www.cis.upenn.edu/~aaroth/privacybook.html ; https://www.cis.upenn.edu/~aaroth/Papers/privacybook.pdf | FnT TCS 9(3-4), 2014. Proof: the authors' copy prints the journal, volume, issue numbers, year, pages 211-407 and the DOI on its first page and in its citation line; Crossref agrees on title, authors, journal, 9(3-4), 2014 and DOI but lists pages 211-487. | A differential privacy guarantee for one record weakens linearly with group size. | Sec. 2.3, the paragraph ending p. 19 (group privacy follows from Definition 2.4, strength drops linearly), Theorem 2.2 on p. 20 ((epsilon,0)-DP implies (k epsilon,0)-DP for groups of size k), footnote 1 on p. 20 (for (epsilon,delta) the delta term becomes k e^{(k-1)epsilon} delta). | "the strength of the privacy guarantee drops linearly with the size of the group" | OK (page range to settle) |

**(d) What it shows and how it differs.** Theorem 2.2 states that any (ε,0)-differentially private mechanism is (kε,0)-differentially private for groups of size k, and the footnote notes that for (ε,δ) the δ term grows much faster. Our statement that a cap of c chunks per source gives a guarantee only at budget cf is the same loss for a certificate stated per passage when the attacker's unit spans several passages. The difference is that differential privacy bounds how much the output distribution can change, while our certificate is deterministic and the loss comes from counting, so the citation supports an analogy rather than any step of a proof.

---

## 11. Field collapsing in Elasticsearch, OpenSearch, Apache Solr and Vespa

**(a) Verified pages** (all opened 24 Nov 2026; "latest" resolved to OpenSearch 3.10 and Solr 10.1; the Elasticsearch pages carry 9.0+ metadata).

- Elastic. "Collapse search results." Elasticsearch Reference. https://www.elastic.co/docs/reference/elasticsearch/rest-apis/collapse-search-results (the old guide URL redirects here).
- Mayya Sharipova, Benjamin Trent. "Introducing kNN Query: An expert way to do kNN search." Elasticsearch Labs blog, 7 December 2023. https://www.elastic.co/search-labs/blog/knn-query-elasticsearch (an Elastic engineering blog, not reference documentation).
- Elastic. "RRF retriever." Elasticsearch Reference. https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever. Also read for context: the standard retriever page and the knn query reference (https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-knn-query), which gives k per shard defaulting to the request size and num_candidates defaulting to 1.5 k (or 1.5 size) but does not discuss collapse.
- OpenSearch Project. "Collapse search results." https://docs.opensearch.org/latest/search-plugins/searching-data/collapse-search/ (the old /search-plugins/collapse-search/ URL redirects here).
- OpenSearch Project. "Collapsing hybrid query results" (introduced 3.1; distinct groups introduced 3.10). https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/collapse/
- OpenSearch Project. "Fusion mode" (introduced 3.10). https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/fusion-mode/
- OpenSearch Project. "Paginating hybrid query results." https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/pagination/
- Apache Software Foundation. "Collapse and Expand Results." Apache Solr Reference Guide 10.1. https://solr.apache.org/guide/solr/latest/query-guide/collapse-and-expand-results.html
- Apache Software Foundation. "Result Grouping." Apache Solr Reference Guide 10.1. https://solr.apache.org/guide/solr/latest/query-guide/result-grouping.html
- Vespa.ai. "Query API Reference." https://docs.vespa.ai/en/reference/api/query.html (redirected from /en/reference/query-api-reference.html).
- Vespa.ai. "Result Diversity." https://docs.vespa.ai/en/querying/result-diversity.html
- Vespa.ai. "Grouping and aggregation." https://docs.vespa.ai/en/querying/grouping.html (redirected from /en/grouping.html).
- Source check, not documentation: https://raw.githubusercontent.com/vespa-engine/vespa/master/container-search/src/main/java/com/yahoo/prelude/searcher/FieldCollapsingSearcher.java and https://raw.githubusercontent.com/vespa-engine/vespa/master/container-disc/src/main/resources/configdefinitions/container.qr-searchers.def

**(b) JSON.**

```json
{"key": "escollapse", "short": "Elastic, 2026", "authors": "Elastic", "year": 2026, "title": "Collapse search results", "venue": "Elasticsearch Reference (9.x)", "url": "https://www.elastic.co/docs/reference/elasticsearch/rest-apis/collapse-search-results"}
{"key": "esknnblog", "short": "Sharipova and Trent, 2023", "authors": "M. Sharipova, B. Trent", "year": 2023, "title": "Introducing kNN Query: An expert way to do kNN search", "venue": "Elasticsearch Labs blog", "url": "https://www.elastic.co/search-labs/blog/knn-query-elasticsearch"}
{"key": "esrrf", "short": "Elastic, 2026", "authors": "Elastic", "year": 2026, "title": "RRF retriever", "venue": "Elasticsearch Reference (9.x)", "url": "https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever"}
{"key": "oscollapse", "short": "OpenSearch Project, 2026", "authors": "OpenSearch Project", "year": 2026, "title": "Collapse search results", "venue": "OpenSearch documentation (3.10)", "url": "https://docs.opensearch.org/latest/search-plugins/searching-data/collapse-search/"}
{"key": "oshybridcollapse", "short": "OpenSearch Project, 2026", "authors": "OpenSearch Project", "year": 2026, "title": "Collapsing hybrid query results", "venue": "OpenSearch documentation (3.10)", "url": "https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/collapse/"}
{"key": "osfusion", "short": "OpenSearch Project, 2026", "authors": "OpenSearch Project", "year": 2026, "title": "Fusion mode", "venue": "OpenSearch documentation (3.10)", "url": "https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/fusion-mode/"}
{"key": "ospagination", "short": "OpenSearch Project, 2026", "authors": "OpenSearch Project", "year": 2026, "title": "Paginating hybrid query results", "venue": "OpenSearch documentation (3.10)", "url": "https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/pagination/"}
{"key": "solrcollapse", "short": "Apache Software Foundation, 2026", "authors": "Apache Software Foundation", "year": 2026, "title": "Collapse and Expand Results", "venue": "Apache Solr Reference Guide (10.1)", "url": "https://solr.apache.org/guide/solr/latest/query-guide/collapse-and-expand-results.html"}
{"key": "solrgrouping", "short": "Apache Software Foundation, 2026", "authors": "Apache Software Foundation", "year": 2026, "title": "Result Grouping", "venue": "Apache Solr Reference Guide (10.1)", "url": "https://solr.apache.org/guide/solr/latest/query-guide/result-grouping.html"}
{"key": "vespaquery", "short": "Vespa.ai, 2026", "authors": "Vespa.ai", "year": 2026, "title": "Query API Reference", "venue": "Vespa documentation", "url": "https://docs.vespa.ai/en/reference/api/query.html"}
{"key": "vespadiversity", "short": "Vespa.ai, 2026", "authors": "Vespa.ai", "year": 2026, "title": "Result Diversity", "venue": "Vespa documentation", "url": "https://docs.vespa.ai/en/querying/result-diversity.html"}
{"key": "vespagrouping", "short": "Vespa.ai, 2026", "authors": "Vespa.ai", "year": 2026, "title": "Grouping and aggregation", "venue": "Vespa documentation", "url": "https://docs.vespa.ai/en/querying/grouping.html"}
```

The "latest" URLs will move as versions change; before submission, swap in versioned URLs if the paper cites a specific release.

**(c) Audit rows.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| escollapse | https://www.elastic.co/docs/reference/elasticsearch/rest-apis/collapse-search-results ; https://www.elastic.co/guide/en/elasticsearch/reference/current/collapse-search-results.html (redirect) | Official Elasticsearch Reference page, metadata 9.0+. | On an ordinary query, Elasticsearch's collapse keeps the top document per key, and the page describes no candidate window. | Opening paragraph; callout on the example ("from" is the offset of the first collapsed result); warning (total hits count matching documents without collapsing); note (collapse applies to hits, not aggregations); "Rescore collapse results" (rescorers run per shard on each key's top document; route a key to one shard). | "The collapsing is done by selecting only the top sorted document per collapse key." | OK |
| esknnblog | https://www.elastic.co/search-labs/blog/knn-query-elasticsearch ; https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-knn-query | Elasticsearch Labs blog by two Elastic engineers, 7 Dec 2023 (written for the 8.12 knn query). Not reference documentation; the current knn query reference does not discuss collapse. | Elastic's blog states that top-level kNN search collapses only the global top k neighbours, so one key that fills the top k returns one hit. | Section on collapsing with kNN: top-level kNN takes the global top 3 in the DFS phase and passes them to collapse; the knn query passes each shard's num_candidates (10 in the example) to collapse and returns 3 distinct hits. | "passes them to collapse in the query phase. We will get only 1 hit" | OK (blog, 2023) |
| esrrf | https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever ; https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/standard-retriever | Official Elasticsearch Reference pages, 9.x. | Elasticsearch's RRF retriever fuses only each child retriever's top rank_window_size results, 10 by default. | Parameter table, rank_window_size (size of each result set; must be at least size; defaults to 10); standard retriever, collapse parameter (top document per key). | "This value determines the size of the individual result sets per query." | OK |
| oscollapse | https://docs.opensearch.org/latest/search-plugins/searching-data/collapse-search/ ; https://docs.opensearch.org/latest/search-plugins/collapse-search/ (redirect) | Official OpenSearch documentation, 3.10. | On an ordinary query, OpenSearch's collapse returns the top document per group and from and size count groups. | Opening paragraphs (keyword or numeric single-valued field; no scroll or rescore); "Collapse with search_after" (from and size apply to groups); note after the example (total hits are pre-collapse). | "The from and size parameters apply to the collapsed groups" | OK |
| oshybridcollapse | https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/collapse/ | Official OpenSearch documentation, 3.10; collapse for hybrid queries introduced in 3.1. | By default, OpenSearch's hybrid query collapses only the top size hits it would return, so it can return fewer than size groups. | Considerations list; "Returning distinct groups" (introduced 3.10: index.neural_search.hybrid_collapse_distinct_groups_enabled returns up to size distinct groups, gives each group its best score per subquery, and normalizes over the representatives). | "OpenSearch keeps the top size documents and then deduplicates them" | OK |
| osfusion | https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/fusion-mode/ | Official OpenSearch documentation, 3.10; fusion mode introduced in 3.10 and enabled by default. | In fusion mode each subquery contributes at most window_size results (default 100), a neural subquery without k returns at most 10 per shard or segment, and collapse applies to the combined results. | Parameter table (window_size default 100; normalization default min_max; combination default arithmetic_mean); "Candidate window size"; "Window size limits"; opening of the collapse page for "applies to the combined results". | "OpenSearch collects up to window_size results for each subquery across all shards" | OK |
| ospagination | https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/pagination/ | Official OpenSearch documentation, 3.10 (pagination introduced 2.19). | OpenSearch's documentation itself notes that the order of hybrid results after normalization depends on how many results each subquery retrieves. | "The impact of pagination_depth on hybrid search results" (pagination_depth sets results per subquery per shard; size defaults to 10). | "which can ultimately change the result order after normalization" | OK |
| solrcollapse | https://solr.apache.org/guide/solr/latest/query-guide/collapse-and-expand-results.html | Official Apache Solr Reference Guide, 10.1. | Solr's collapsing parser is a post filter over the whole result set, but it collapses within each shard, so one group's documents must be routed to one shard. | Opening section (collapsing happens per core or shard; co-locate with document routing); "Collapsing Query Parser" (post filter on the result set after q and fq). | "Collapsing happens on each core/shard, not in a distributed sense." | OK |
| solrgrouping | https://solr.apache.org/guide/solr/latest/query-guide/result-grouping.html | Official Apache Solr Reference Guide, 10.1. | Solr's result grouping returns rows groups (default 10) with group.limit documents each (default 1). | Parameter list (rows, group.limit); the note preferring Collapse and Expand; "Distributed Result Grouping Caveats" (group.ngroups and group.facet need co-location). | "The number of groups to return." | OK |
| vespaquery | https://docs.vespa.ai/en/reference/query-api-reference.html (redirect) ; https://docs.vespa.ai/en/reference/api/query.html | Official Vespa documentation. | Vespa's collapsefield drops hits whose field value already appeared in a higher-ranked hit; collapsesize defaults to 1, and grouping defaults to 10 groups and 10 hits with precision factor 2.0. | "Grouping and Aggregation" parameter table: collapsefield, collapsesize, collapse.summary, grouping.defaultMaxGroups, grouping.defaultMaxHits, grouping.globalMaxGroups, grouping.defaultPrecisionFactor. | "already present in a higher-ranked hit will be filtered out" | OK |
| vespadiversity | https://docs.vespa.ai/en/querying/result-diversity.html | Official Vespa documentation. | Vespa documents collapsefield as a final step in the container that suits results with few duplicates, and recommends the diversity element or grouping when there may be many. | Sections "Diversity" (rank-profile diversity with min-groups, applied before second-phase ranking), "Grouping" (runs after second-phase ranking across all nodes), "Collapsefield". | "a cheap option when results only contains a small number of duplicates on average" | OK |
| vespagrouping | https://docs.vespa.ai/en/grouping.html (redirect) ; https://docs.vespa.ai/en/querying/grouping.html | Official Vespa documentation. | Vespa grouping takes all matches of the query as input, with max limiting groups and precision setting how many groups each content node returns for the merge. | "Run Grouping" (logical specification over all matches, executed distributed); "Ordering and Limiting Groups" (max, precision, defaultMaxGroups, defaultPrecisionFactor). | "A grouping statement takes the list of all matches to a query as input" | OK |

**(d) What the documentation shows, and why it matters for us.**

*Elasticsearch.* On an ordinary query the reference describes collapse as keeping the top-sorted document per key, with from giving the offset of the first collapsed result and total hits counting matching documents before collapsing. Its note that collapsing applies to the top hits only contrasts returned hits with aggregations; it is not a window parameter, and the page has no window or default size for collapse. With rescore, rescorers run per shard on each key's top document and the page recommends routing each key to one shard. The bounded window appears with kNN: Elastic's 2023 blog says top-level kNN search first takes the global top k neighbours and passes only those to collapse, so in its example k = 3 neighbours from one brand produce a single hit, while the knn query collapses each shard's num_candidates. For hybrid search, the RRF retriever fuses each child's top rank_window_size results, 10 by default, so grouping by source after fusion sees only the documents inside those windows.

*OpenSearch.* Ordinary-query collapse works like Elasticsearch's, with from and size applied to groups, and cannot be combined with scroll or rescore. The hybrid query is different: since 3.1 it supports collapse, and by default it keeps the top size documents and deduplicates them, so a long document whose chunks fill the top size hits collapses to one group and the response returns fewer groups, which is our candidate-pool failure as documented behavior. Since 3.10, an index setting returns up to size distinct groups instead; the collapse page says that in fusion mode collapse applies to the combined results, and the fusion page says each subquery contributes at most window_size results (default 100) and a neural subquery without k returns at most 10 per shard, so grouping presumably cannot reach past that window, though no page states this in one sentence. The pagination page also says that changing how many results each subquery retrieves can change the order after normalization, which is the dependence on the candidate set that our min-max result measures.

*Solr.* The collapsing query parser is a post filter over the result set that follows q and fq, so it groups over all matches, but it collapses within each core or shard; unless all chunks of one source are routed to one shard, a long document spread over shards gets one group head per shard and can still cast several votes. Result grouping also covers the result set and returns rows groups (default 10) with group.limit documents each (default 1); the guide recommends Collapse and Expand instead.

*Vespa.* Grouping takes all matches of the query as input and runs after second-phase ranking across all nodes, with max limiting the returned groups (default 10) and precision setting how many groups each content node sends to the merge (default factor 2.0). collapsefield is different: the documentation places it in the container as the final processing step and calls it cheap only when results contain few duplicates, recommending the rank-profile diversity element or grouping otherwise. The searcher's source (not its documentation) shows why: it requests (offset + hits + 1) × extrafactor hits, multiplies the request by extrafactor while too few distinct hits remain, and gives up after maxQueries = 4 retries, with extrafactor 2.0 by default in container.qr-searchers.def. By my reading of that loop, a 10-hit page examines at most the top 682 hits (requests of 22, 44, 88, 176 and 352), so the window is large but bounded.

*For the paper.* "Grouping at the index" over all matches, which our Appendix found safe up to 150 chunks, corresponds to ordinary-query collapse in Elasticsearch and OpenSearch, Solr's collapse with routing by source, and Vespa grouping. The documented bounded windows are OpenSearch's hybrid collapse (size by default), Elasticsearch's top-level kNN with collapse (k, per Elastic's blog), RRF and fusion windows before any grouping (10 in Elasticsearch, 100 in OpenSearch), and Vespa's collapsefield. For the planned real-engine check, OpenSearch's hybrid query with collapse and default settings is the configuration that should reproduce the candidate-pool failure.

---

## 12a. Ghassabi et al., Illusory Truth or Salient Anomaly? (arXiv 2610.41012)

**(a) Verified entry.** Mehrdad Ghassabi, Audrina Ebrahimi, Sadra Hakim, Hamidreza Baradaran Kashani, Zahra Zojaji, Amin Milani Fard. "Illusory Truth or Salient Anomaly? Model-Dependent Responses to Repeated Poisoned Passages in RAG-Style Contexts." arXiv:2610.41012 [cs.CL], v3, 17 November 2026 (v1 29 October 2026). Opened: https://arxiv.org/abs/2610.41012 and https://arxiv.org/html/2610.41012v3. The JSON entry already in references_main.json matches exactly.

**(b) JSON.**

```json
{"key": "illusory", "short": "Ghassabi et al., 2026", "authors": "M. Ghassabi, A. Ebrahimi, S. Hakim, H. B. Kashani, Z. Zojaji, A. M. Fard", "year": 2026, "title": "Illusory Truth or Salient Anomaly? Model-Dependent Responses to Repeated Poisoned Passages in RAG-Style Contexts", "venue": "arXiv preprint", "url": "https://arxiv.org/abs/2610.41012"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| illusory | https://arxiv.org/abs/2610.41012 ; https://arxiv.org/html/2610.41012v3 | arXiv preprint, v3 (17 Nov 2026); six authors as in the existing JSON. | Repeating one poisoned claim as paraphrases in a fixed context changes how often models detect it, in opposite directions for different models, and the authors ask whether systems that combine passages treat such paraphrases as distinct evidence. | Abstract (four models, 200 SciFact claims, seven-document contexts, detection rates); Sec. 2, "Robust aggregation and context position" (does not evaluate RobustRAG; the distinct-evidence question); Sec. 3, "Poison provenance and paraphrase generation" (the paraphrases share one source); Sec. 5 and Limitations (six target documents in the majority condition, fewer clean documents, longer contexts; no retriever). | "whether several paraphrases of one source assertion are treated as distinct evidence" | OK |

**(d) What it finds and how it relates to us.** In paired seven-document contexts, replacing five of the six non-target documents with five paraphrases of the poisoned one raises poison detection for Apertus-8B (45.5% to 66.0%) and Aya-Expanse-8B (4.0% to 15.5%) and lowers it for Mistral-Nemo (80.0% to 47.5%) and Gemma-3-12B-IT (25.0% to 9.5%), all significant, and the authors caution that the majority condition also has six target documents, fewer clean ones and longer text, so the effect cannot be put down to repetition alone. They study a reader that sees all the repetitions at once, whereas under isolate-then-vote each repeated passage is counted as its own vote whatever the reader thinks of the others, which is exactly what our template documents exploit by repeating one claim across chunks; counting per source fixes this for chunks of one document, but not for paraphrases published as separate sources.

---

## 12b. Model card for the MiniLM-L6 cross-encoder

**(a) Verified entry.** Sentence Transformers (Hugging Face organization `cross-encoder`, shown as "Sentence Transformers - Cross-Encoders"). "cross-encoder/ms-marco-MiniLM-L6-v2" model card. Hugging Face. First commit 15 April 2021; card last modified 9 August 2026 (commit 233902d). The older name our code loads, cross-encoder/ms-marco-MiniLM-L-6-v2, redirects to this repository, and the Hub API resolves it to the same id. Opened: https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2 and the pages listed in the row.

**(b) JSON.**

```json
{"key": "minilmce", "short": "Sentence Transformers, 2021", "authors": "Sentence Transformers", "year": 2021, "title": "ms-marco-MiniLM-L6-v2 (model card)", "venue": "Hugging Face", "url": "https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2"}
```

**(c) Audit row.**

| key | URLs opened | verified venue and proof | claim we would make | location of support in the source | verbatim quote (<=14 words) | status |
|---|---|---|---|---|---|---|
| minilmce | https://huggingface.co/cross-encoder/ms-marco-MiniLM-L-6-v2 (redirects) ; https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2 ; https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/raw/main/README.md ; https://huggingface.co/api/models/cross-encoder/ms-marco-MiniLM-L-6-v2 ; https://huggingface.co/api/models/cross-encoder/ms-marco-MiniLM-L6-v2 ; https://huggingface.co/api/models/cross-encoder/ms-marco-MiniLM-L6-v2/commits/main ; https://huggingface.co/api/organizations/cross-encoder/overview | Hugging Face model card. Proof: the Hub API gives id cross-encoder/ms-marco-MiniLM-L6-v2 for both names, 22,714,113 parameters, library sentence-transformers; the commit list starts with the initial upload on 15 Apr 2021. | Sec. 4, L100: the MiniLM-L6 reranker is a cross-encoder trained on MS MARCO passage ranking. | Card, first paragraph (training task) and performance table (NDCG@10 74.30 on TREC DL 19, MRR@10 39.01 on MS MARCO dev); Hub API (parameters, base model tag); commit history (first upload). | "This model was trained on the MS Marco Passage Ranking task." | OK |

**(d) What it gives the paper.** It supplies the citation the existing audit asked for (P9 in refs_audit.md): the card states the training task, the Hub gives the parameter count that makes BGE "the larger" reranker, and the commit history settles the year as 2021 (the Hub's createdAt of 2 March 2022 is later than the first commit). Cite it next to MS MARCO at L100, for example "the MiniLM-L6 cross-encoder \citep{minilmce} trained on MS MARCO \citep{msmarco}".

---

## All new JSON entries in one array

These are the entries above, validated as JSON, with no key already in references_main.json except illusory, whose existing entry is identical.

```json
[
 {"key": "conitzer", "short": "Conitzer, 2008", "authors": "V. Conitzer", "year": 2008, "title": "Anonymity-Proof Voting Rules", "venue": "Internet and Network Economics (WINE 2008), Lecture Notes in Computer Science 5385, Springer", "url": "https://doi.org/10.1007/978-3-540-92185-1_36", "pages": "295-306"},
 {"key": "jiaknn", "short": "Jia et al., 2022", "authors": "J. Jia, Y. Liu, X. Cao, N. Z. Gong", "year": 2022, "title": "Certified Robustness of Nearest Neighbors against Data Poisoning and Backdoor Attacks", "venue": "Proceedings of the AAAI Conference on Artificial Intelligence 36(9)", "url": "https://doi.org/10.1609/aaai.v36i9.21191", "pages": "9575-9583"},
 {"key": "lethaldose", "short": "Wang et al., 2022", "authors": "W. Wang, A. Levine, S. Feizi", "year": 2022, "title": "Lethal Dose Conjecture on Data Poisoning", "venue": "Advances in Neural Information Processing Systems 35 (NeurIPS)", "url": "https://proceedings.neurips.cc/paper_files/paper/2022/hash/0badcb4e95306df76a719409155e46e8-Abstract-Conference.html", "pages": "1776-1789"},
 {"key": "runoff", "short": "Rezaei et al., 2023", "authors": "K. Rezaei, K. Banihashem, A. Chegini, S. Feizi", "year": 2023, "title": "Run-off Election: Improved Provable Defense against Data Poisoning Attacks", "venue": "Proceedings of the 40th International Conference on Machine Learning (ICML), PMLR 202", "url": "https://proceedings.mlr.press/v202/rezaei23a.html", "pages": "29030-29050"},
 {"key": "laundering", "short": "Zhou et al., 2026", "authors": "R. Zhou, H. Huang, Y. Zheng, J. Luo, Y. Li, Y. Liu, D. Du", "year": 2026, "title": "Evidence Laundering: Deep Research Agents Mistake Correlated Sources for Independent Evidence", "venue": "EMNLP", "url": "https://aclanthology.org/2026.emnlp-main.509/", "pages": "11682-11693"},
 {"key": "chameleon", "short": "Thornton, 2026", "authors": "S. Thornton", "year": 2026, "title": "Semantic Chameleon: Corpus-Dependent Poisoning Attacks and Defenses in RAG Systems", "venue": "arXiv preprint", "url": "https://arxiv.org/abs/2603.18034"},
 {"key": "sung", "short": "Sung et al., 2026", "authors": "J. Sung, K. Zhou, G. Qian, H. Xiao, L. Yi", "year": 2026, "title": "Reliability Stress Testing of RAG Retrieval under Query-Relevant Corpus Poisoning", "venue": "arXiv preprint", "url": "https://arxiv.org/abs/2611.04264"},
 {"key": "dong", "short": "Dong et al., 2009", "authors": "X. L. Dong, L. Berti-Equille, D. Srivastava", "year": 2009, "title": "Integrating Conflicting Data: The Role of Source Dependence", "venue": "Proceedings of the VLDB Endowment 2(1)", "url": "https://doi.org/10.14778/1687627.1687690", "pages": "550-561"},
 {"key": "mcmahan", "short": "McMahan et al., 2018", "authors": "H. B. McMahan, D. Ramage, K. Talwar, L. Zhang", "year": 2018, "title": "Learning Differentially Private Recurrent Language Models", "venue": "International Conference on Learning Representations (ICLR)", "url": "https://openreview.net/forum?id=BJ0hF1Z0b"},
 {"key": "dworkroth", "short": "Dwork and Roth, 2014", "authors": "C. Dwork, A. Roth", "year": 2014, "title": "The Algorithmic Foundations of Differential Privacy", "venue": "Foundations and Trends in Theoretical Computer Science 9(3-4)", "url": "https://doi.org/10.1561/0400000042", "pages": "211-407"},
 {"key": "escollapse", "short": "Elastic, 2026", "authors": "Elastic", "year": 2026, "title": "Collapse search results", "venue": "Elasticsearch Reference (9.x)", "url": "https://www.elastic.co/docs/reference/elasticsearch/rest-apis/collapse-search-results"},
 {"key": "esknnblog", "short": "Sharipova and Trent, 2023", "authors": "M. Sharipova, B. Trent", "year": 2023, "title": "Introducing kNN Query: An expert way to do kNN search", "venue": "Elasticsearch Labs blog", "url": "https://www.elastic.co/search-labs/blog/knn-query-elasticsearch"},
 {"key": "esrrf", "short": "Elastic, 2026", "authors": "Elastic", "year": 2026, "title": "RRF retriever", "venue": "Elasticsearch Reference (9.x)", "url": "https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever"},
 {"key": "oscollapse", "short": "OpenSearch Project, 2026", "authors": "OpenSearch Project", "year": 2026, "title": "Collapse search results", "venue": "OpenSearch documentation (3.10)", "url": "https://docs.opensearch.org/latest/search-plugins/searching-data/collapse-search/"},
 {"key": "oshybridcollapse", "short": "OpenSearch Project, 2026", "authors": "OpenSearch Project", "year": 2026, "title": "Collapsing hybrid query results", "venue": "OpenSearch documentation (3.10)", "url": "https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/collapse/"},
 {"key": "osfusion", "short": "OpenSearch Project, 2026", "authors": "OpenSearch Project", "year": 2026, "title": "Fusion mode", "venue": "OpenSearch documentation (3.10)", "url": "https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/fusion-mode/"},
 {"key": "ospagination", "short": "OpenSearch Project, 2026", "authors": "OpenSearch Project", "year": 2026, "title": "Paginating hybrid query results", "venue": "OpenSearch documentation (3.10)", "url": "https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/pagination/"},
 {"key": "solrcollapse", "short": "Apache Software Foundation, 2026", "authors": "Apache Software Foundation", "year": 2026, "title": "Collapse and Expand Results", "venue": "Apache Solr Reference Guide (10.1)", "url": "https://solr.apache.org/guide/solr/latest/query-guide/collapse-and-expand-results.html"},
 {"key": "solrgrouping", "short": "Apache Software Foundation, 2026", "authors": "Apache Software Foundation", "year": 2026, "title": "Result Grouping", "venue": "Apache Solr Reference Guide (10.1)", "url": "https://solr.apache.org/guide/solr/latest/query-guide/result-grouping.html"},
 {"key": "vespaquery", "short": "Vespa.ai, 2026", "authors": "Vespa.ai", "year": 2026, "title": "Query API Reference", "venue": "Vespa documentation", "url": "https://docs.vespa.ai/en/reference/api/query.html"},
 {"key": "vespadiversity", "short": "Vespa.ai, 2026", "authors": "Vespa.ai", "year": 2026, "title": "Result Diversity", "venue": "Vespa documentation", "url": "https://docs.vespa.ai/en/querying/result-diversity.html"},
 {"key": "vespagrouping", "short": "Vespa.ai, 2026", "authors": "Vespa.ai", "year": 2026, "title": "Grouping and aggregation", "venue": "Vespa documentation", "url": "https://docs.vespa.ai/en/querying/grouping.html"},
 {"key": "illusory", "short": "Ghassabi et al., 2026", "authors": "M. Ghassabi, A. Ebrahimi, S. Hakim, H. B. Kashani, Z. Zojaji, A. M. Fard", "year": 2026, "title": "Illusory Truth or Salient Anomaly? Model-Dependent Responses to Repeated Poisoned Passages in RAG-Style Contexts", "venue": "arXiv preprint", "url": "https://arxiv.org/abs/2610.41012"},
 {"key": "minilmce", "short": "Sentence Transformers, 2021", "authors": "Sentence Transformers", "year": 2021, "title": "ms-marco-MiniLM-L6-v2 (model card)", "venue": "Hugging Face", "url": "https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2"}
]
```

---

## Further related work (appendix paragraph, 180 words)

```latex
\paragraph{Further related work.} For $k$-nearest-neighbor classifiers certified against training-set poisoning, each poisoned example corrupts at most one of the $k$ voters, and ties are broken by an order of clean examples that the poisoned ones cannot change \citep{jiaknn}, a form of insertion stability. Partition ensembles bound how many base models one sample can reach, a run-off between the two leading classes can certify more than a majority vote \citep{runoff}, and \citet{lethaldose} conjecture how much poisoning any defense tolerates. A differential privacy guarantee for one record weakens linearly with group size \citep{dworkroth}, which is why \citet{mcmahan} define privacy over users rather than examples. Neutral voting rules that no voter can exploit by abstaining or by voting under false names form a very limited class \citep{conitzer}. In truth discovery, copying lets a false value win a naive vote \citep{dong}, and research agents often credit paraphrased pages from one origin about as much as independent-looking ones \citep{laundering}. Hybrid retrieval with per-query min-max fusion has been proposed as a poisoning defense \citep{chameleon}, frozen BM25 statistics appear as an experimental control \citep{sung}, and OpenSearch's hybrid query by default collapses only the top hits it would return \citep{oshybridcollapse}.
```

Support, sentence by sentence: jiaknn rows (Sec. 1 and Sec. 3; "a form of insertion stability" is our reading of their tie-breaking rule against the definition in Sec. 6 of main.tex); runoff (Sec. 1, 3.2, 3.3 and abstract) and lethaldose (abstract); dworkroth (Theorem 2.2) and mcmahan (Sec. 1, footnote 2); conitzer (abstract and Sec. 1); dong (Example 1.1) and laundering (abstract); chameleon (Sec. 5.2 and abstract), sung (Sec. IV-A) and oshybridcollapse ("Returning distinct groups").

## Short version for Section 8 (main text)

```latex
Choosing the unit in which a guarantee is stated has precedents in certified nearest-neighbor voting, where each poisoned example corrupts at most one voter \citep{jiaknn}, in user-level differential privacy \citep{mcmahan}, in false-name-proof voting \citep{conitzer}, and in work on copied sources \citep{dong,laundering}. Hybrid retrieval with per-query min-max fusion has been proposed as a poisoning defense \citep{chameleon}, though it is not insertion-stable (Section~\ref{sec:sources}).
```

The first sentence fits at the end of the paragraph "The unit of the budget" (L208), after the Pandey et al. comparison, so the novelty boundary stated there stays as it is. The second fits the paragraph "Poisoning with chunks and several documents" (L210) or the end of "Rank fusion and score normalization" (L155). If space allows, the existing P7 sentence on illusory from refs_audit.md can go in the same paragraph; with the correction in "Read first", item 6, its wording holds.
