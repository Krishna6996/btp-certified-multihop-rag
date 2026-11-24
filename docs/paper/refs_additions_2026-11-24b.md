# Reviewer-requested references: verification record (24 November 2026, second pass)

Every source below was opened on 24 November 2026. Each section records what was opened. Quotes are verbatim, at most 14 words, one per source, and each was checked by exact string match against the text fetched from a URL named in its section. PDFs were read through their extracted text. Matching collapses whitespace only (marked STRICT); NORM means ligature characters (fi, fl, ff) were also expanded; DEHYPH means a hyphen at a line break was also joined ("increas- ing" read as "increasing"). Two sources are image scans: the NIST volume for Fox and Shaw carries an OCR text layer, and the quote was matched against that layer; the Cowles scan of Arrow has no text layer, so the page was OCR'd with Tesseract and the quote was also read on the page image. Landing pages behind bot checks were not bypassed; each such work was verified through another official page, as its section says. No other repository file was edited.

Already in references_main.json and not repeated here: Bruch et al. 2023 (key `bruch`; only the reviewer's claim is checked, item 20), Jia et al. 2022 (key `jiaknn`; author list confirmed, item 22), Dong et al. 2009 (`dong`), Run-off Election (`runoff`) and Lethal Dose (`lethaldose`).

## Read first

### Works not fully verified

1. **May 1952 (item 23): fact NOT verified.** The bibliographic details are confirmed by the Econometric Society's article page and Crossref, but I could not open the text: JSTOR served a "Client Challenge" and the Society's own archive shows "Log In To View Full Content". I therefore cannot confirm the reviewer's list of conditions (anonymity, neutrality, positive responsiveness) or May's own names for them. Check them in the paper (five pages) before citing, in particular whether May states a further condition beyond these three. The JSON entry is included because its details are verified.
2. **Broder 1997 (item 15): fact checked against a third-party copy only.** Crossref confirms the details. IEEE Xplore refused automated access (empty HTTP 202), and I found no author or publisher copy. The quote comes from a copy on a Princeton course page, an unpaginated version without the IEEE header, so it may differ from the printed pages 21 to 29.
3. **Arrow (item 24): quote checked by OCR and by eye.** The Cowles Foundation PDF is an image scan with no text layer. Tesseract matched the first 11 words of the quote exactly and read the final italic S as "8S"; I read the line on the page image.

### Pages that refused automated access (not bypassed)

OpenReview (DPA: redirected to openreview.net/challenge); AAAI OJS (bagging: Anubis bot check); ACM Digital Library (tried once, for Montague and Aslam: Cloudflare "Just a moment"); IEEE Xplore (Broder, Yin et al., HNSW: empty HTTP 202); ScienceDirect (Fagin et al.: CAPTCHA); JSTOR (May: Client Challenge); DBLP (tried once, for AIRWeb page numbers: Anubis bot check). Each work was verified through Crossref, the conference site, arXiv or an author copy instead.

### Where the reviewers' descriptions are wrong or loose

1. **DPA title (item 2).** The paper's own title page and the ICLR 2021 site print "Deep Partition Aggregation: Provable Defenses against General Poisoning Attacks" (plural). The brief's singular "Defense" follows arXiv's metadata. Use the plural.
2. **Zhong et al. corpus (item 4).** Not only a Wikipedia corpus. The main experiments use BEIR's Natural Questions corpus (Wikipedia, 2,681,468 passages) and MS MARCO (8,841,823 passages), with transfer to seven other BEIR corpora (finance, Quora, science and others). The rest of the description holds: the attack inserts up to 500 adversarial passages against dense retrievers (Contriever, Contriever-ms, DPR-nq, DPR-mul, ANCE; also ColBERT).
3. **Shafran et al. (item 5).** Right in substance. The paper's own wording is that the system generates a response that does not answer the query (ostensibly for lack of information or for safety); Sec. 5 states the goal as inducing it to refuse. Each blocker is made for one target query.
4. **TrustRAG (item 7).** The first author is Huichi Zhou, with eight authors in v2 and v3 (v1 listed five). The title changed: v1 and v2 read "TrustRAG: Enhancing Robustness and Trustworthiness in RAG", v3 (22 May 2025) "... in Retrieval-Augmented Generation". arXiv's listing puts Yue Chen before Zhenhao Li, but the v3 PDF byline puts Zhenhao Li first; the JSON follows the PDF. I found no published version (no arXiv journal reference, the project page's BibTeX is an arXiv @article, and the authors' ACL Anthology page has no TrustRAG entry), so it is cited as a preprint. The fact holds: K-means with k = 2 over document embeddings.
5. **Fox and Shaw (item 8).** Right, but three cautions. (a) A different TREC-3 paper with the same title, by Shaw and Fox (NIST SP 500-225), also exists; the Comb methods first appear in the TREC-2 one, which says its TREC-1 combinations used only ranks. (b) The volume is dated March 1994, while Crossref dates its component DOIs 1993, the conference year. (c) The paper defines six methods (CombMAX, CombMIN, CombSUM, CombANZ, CombMNZ, CombMED), not two.
6. **Montague and Aslam (item 9).** Loose. The paper's names are Standard (shift min to 0, scale max to 1), Sum, and ZMUV (zero mean, unit variance). The authors argue against the min-max one because it is highly sensitive to outliers, and propose Sum and ZMUV instead.
7. **Callan (item 11).** The SIGIR '94 proceedings were published by Springer London, not ACM (DOI 10.1007/978-1-4471-2099-5_31, pp. 302-310). The brief gave no fact.
8. **MMR (item 14).** As typeset, the parenthesis after λ closes only after the Sim2 term, so read literally λ multiplies both terms. That literal reading contradicts the paper's own statement that λ = 0 gives a maximal diversity ranking, which fits λ·Sim1 - (1-λ)·max Sim2. A 2017 SIGIR Forum reprint (51(2):209-210) exists; cite the 1998 paper.
9. **HNSW (item 16).** The paper does say it, in prose (Sec. 4) and in Algorithm 1. Insertion also adds the new element to its neighbours' lists even when no pruning happens. The paper does not support deletion; it lists element updates and removal as future work.
10. **Bruch et al. (item 20).** Confirmed. The per-query maximum is taken over U_k(q), the union of the retrieved candidate sets, so it still depends on which documents are retrieved. Where no theoretical minimum exists (their Tas-B model), they fall back to plain min-max.
11. **Finite Aggregation (item 21).** Right. PMLR prints the second author as "Alexander J Levine". Its "short" label, "Wang et al., 2022", is the same as the existing `lethaldose` entry's (same three authors, same year), so in-text citations will need 2022a and 2022b.
12. **Arrow (item 24).** Independence of irrelevant alternatives is Condition 3 in Chapter III, Section 3 of the 1951 monograph (pp. 26-27). All three options the brief names exist. I recommend the 1951 monograph because it is the one whose text I checked; the 1950 JPE article was confirmed only through Crossref.
13. **Weller et al. (item 25).** Their method is query augmentation plus Confidence from Answer Redundancy (CAR). Majority vote over the augmented questions' answers is a baseline, which they attribute to Pan et al. (2023) and outperform. It is a short paper (EACL Volume 2), and the defense carries no guarantee.
14. **Pan et al. (item 26).** Reading over more passages is not one of their defenses: they found that giving the reader more passages had little or even a negative effect on the damage (Sec. 5, Figure 3), and they conclude that diluting misinformation with more context does not work. Their defenses are misinformation detection, vigilant prompting, and a reader ensemble, a divide-and-vote scheme that splits the passages into k groups, reads each group and takes a majority vote. The PDF byline gives William Yang Wang; the Anthology metadata gives William Wang.
15. **No fact given (items 3, 11, 13, 18, 19).** I supplied the paper's core claim and quoted it.

---

## 1. Levine and Feizi, (De)Randomized Smoothing (NeurIPS 2020)

**Details as printed.** Alexander Levine, Soheil Feizi. "(De)Randomized Smoothing for Certifiable Defense against Patch Attacks." Advances in Neural Information Processing Systems 33 (NeurIPS 2020), pp. 6465-6475. arXiv:2002.10733 (v3, comment "NeurIPS 2020").

**Opened.** https://proceedings.neurips.cc/paper_files/paper/2020 (index); https://proceedings.neurips.cc/paper_files/paper/2020/hash/47ce0875420b2dbacfc5535f94e68433-Abstract.html; https://proceedings.neurips.cc/paper_files/paper/2020/file/47ce0875420b2dbacfc5535f94e68433-Paper.pdf; arXiv API record.

**Quote.** "the adversary can only alter the output of" (Sec. 2.2, sentence before Theorem 1; STRICT).

**Supports.** An m×m patch intersects only (m+s-1)^2 of the s×s blocks (or m+s-1 of the width-s columns), so it can change at most that many base-classifier votes, and Theorems 1 and 2 certify when the top class leads every other by more than twice that count (plus a tie-break term).

## 2. Levine and Feizi, Deep Partition Aggregation (ICLR 2021)

**Details as printed.** Alexander Levine, Soheil Feizi. "Deep Partition Aggregation: Provable Defenses against General Poisoning Attacks." International Conference on Learning Representations (ICLR 2021), poster, proceedings on OpenReview (forum YUGG2tFuPM). arXiv:2006.14768 (v2, 18 Mar 2021; PDF header "Published as a conference paper at ICLR 2021"). No page numbers.

**Opened.** https://iclr.cc/Conferences/2021/Schedule?type=Poster; https://iclr.cc/Conferences/2021/Schedule?showEvent=2867; https://iclr.cc/virtual/2021/poster/2867; https://openreview.net/forum?id=YUGG2tFuPM (redirected to the challenge page, not bypassed); https://arxiv.org/pdf/2006.14768v2; arXiv API record.

**Quote.** "adding a new sample, will only change the contents of one partition" (Sec. 1, the sentence stating the paper's key insight; STRICT).

**Supports.** A deterministic hash of the sample alone fixes its partition (Sec. 3.2, Eq. 1), so inserting or removing one sample changes one partition and hence at most one of the k base classifiers' votes, and Theorem 1 certifies up to floor((n_c - max over c' of (n_c' + 1[c' < c]))/2) insertions or deletions.

## 3. Jia, Cao and Gong, Intrinsic Certified Robustness of Bagging (AAAI 2021)

**Details as printed.** Jinyuan Jia, Xiaoyu Cao, Neil Zhenqiang Gong. "Intrinsic Certified Robustness of Bagging against Data Poisoning Attacks." Proceedings of the AAAI Conference on Artificial Intelligence 35(9), 2021, pp. 7961-7969 (published 18 May 2021). DOI 10.1609/aaai.v35i9.16971. arXiv:2008.04495 (v7, comment "Accepted by AAAI'21").

**Opened.** https://api.crossref.org/works/10.1609/aaai.v35i9.16971 (and a Crossref title search); https://ojs.aaai.org/index.php/AAAI/article/view/16971 (Anubis bot check, not bypassed); https://arxiv.org/pdf/2008.04495v7; arXiv API record.

**Quote.** "bagging with an arbitrary base learning algorithm provably predicts the same label" (abstract; STRICT).

**Supports.** The same label is certified while the number of modified, deleted or inserted training examples stays under a threshold, which is tight without assumptions on the base learner (Theorem 2); because the label probabilities are estimated by Monte Carlo, the paper notes its Certify procedure can output a wrong size, so the certificate is probabilistic, unlike DPA's.

## 4. Zhong, Huang, Wettig and Chen, Poisoning Retrieval Corpora (EMNLP 2023)

**Details as printed.** Zexuan Zhong, Ziqing Huang, Alexander Wettig, Danqi Chen. "Poisoning Retrieval Corpora by Injecting Adversarial Passages." Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing, Singapore, December 2023, Association for Computational Linguistics, pp. 13764-13775. DOI 10.18653/v1/2023.emnlp-main.849.

**Opened.** https://aclanthology.org/2023.emnlp-main.849/; https://aclanthology.org/2023.emnlp-main.849.pdf; arXiv API record (2310.19156v1).

**Quote.** "attack for dense retrievers, in which adversarial passages are inserted into the corpus" (Sec. 6, Conclusions; DEHYPH: "cor- pus").

**Supports.** The attacker perturbs discrete tokens so that a few passages match many training queries and inserts them into the corpus; main experiments use BEIR's NQ (Wikipedia) and MS MARCO corpora, attack five dense retrievers plus ColBERT, and transfer to seven other corpora (see "Read first", item 2).

## 5. Shafran, Schuster and Shmatikov, Machine Against the RAG (USENIX Security 2025)

**Details as printed.** Avital Shafran, Roei Schuster, Vitaly Shmatikov. "Machine Against the RAG: Jamming Retrieval-Augmented Generation with Blocker Documents." 34th USENIX Security Symposium (USENIX Security 25), Seattle, WA, August 2025, pp. 3787-3806. ISBN 978-1-939133-52-6.

**Opened.** https://www.usenix.org/conference/usenixsecurity25/presentation/shafran; https://www.usenix.org/system/files/usenixsecurity25-shafran.pdf; arXiv API record (2406.05870v4).

**Quote.** "After a single blocker is added to the database" (Sec. 1; STRICT).

**Supports.** The same sentence says the blocker is retrieved with clean documents and makes the RAG system produce a response that does not answer the query, ostensibly for lack of information or for safety; Sec. 5 states the goal as making the system refuse, and each blocker targets one query.

## 6. Gyöngyi and Garcia-Molina, Web Spam Taxonomy (AIRWeb 2005)

**Details as printed.** Zoltán Gyöngyi, Hector Garcia-Molina (Stanford University). "Web Spam Taxonomy." First International Workshop on Adversarial Information Retrieval on the Web (AIRWeb '05), at the 14th International World Wide Web Conference (WWW2005), 10-14 May 2005, Chiba, Japan; listed among the workshop's full papers. The workshop site serves each paper as its own PDF and prints no proceedings page numbers (the PDF is numbered 1 to 9). I could not confirm a page range from an official source; Crossref has no record and DBLP was behind a bot check.

**Opened.** https://airweb.cse.lehigh.edu/2005/; https://airweb.cse.lehigh.edu/2005/gyongyi.pdf; Crossref title search (no record); https://dblp.org/search/publ/api?q=Web%20Spam%20Taxonomy%20Gyongyi (Anubis bot check, not bypassed).

**Quote.** "the primary way of increasing the TFIDF scores is by increasing the frequency" (Sec. 3.1.1, Target Algorithms; DEHYPH: "increas- ing").

**Supports.** Spammers raise term-based (TFIDF) relevance by repeating targeted terms within a page's text fields, and Sec. 3.1.2 lists repetition of one or a few specific terms among the term-spamming techniques.

## 7. Zhou et al., TrustRAG (arXiv 2025)

**Details as printed.** Huichi Zhou, Kin-Hei Lee, Zhonghao Zhan, Zhenhao Li, Yue Chen, Zhaoyang Wang, Hamed Haddadi, Emine Yilmaz (order of the v3 PDF byline; arXiv's listing has Yue Chen before Zhenhao Li). "TrustRAG: Enhancing Robustness and Trustworthiness in Retrieval-Augmented Generation." arXiv:2501.00879 [cs.CL], v3, 22 May 2025 (v1 1 Jan 2025 and v2 12 Jan 2025 titled "TrustRAG: Enhancing Robustness and Trustworthiness in RAG"). No journal reference.

**Opened.** https://arxiv.org/abs/2501.00879v1; https://arxiv.org/abs/2501.00879v2; https://arxiv.org/abs/2501.00879v3; https://arxiv.org/pdf/2501.00879v3; arXiv API record; https://trust-rag.github.io/; https://aclanthology.org/people/huichi-zhou/.

**Quote.** "identifies malicious documents via K-means clustering" (Figure 1 caption; STRICT).

**Supports.** Stage 1 runs K-means with k = 2 on the embeddings of the retrieved documents, because documents optimized for one target cluster tightly, and uses ROUGE overlap to avoid discarding clean documents; Stage 2 checks the remainder against the model's own knowledge, and there is no certificate.

## 8. Fox and Shaw, Combination of Multiple Searches (TREC-2, 1994)

**Details as printed.** Edward A. Fox, Joseph A. Shaw (Virginia Tech). "Combination of Multiple Searches." In D. K. Harman (ed.), The Second Text REtrieval Conference (TREC-2), NIST Special Publication 500-215, National Institute of Standards and Technology, Gaithersburg, MD, March 1994, pp. 243-252. Paper DOI 10.6028/NIST.SP.500-215.vt (Crossref also lists 10.6028/NIST.SP.500-215.adhoc-vt with the same title; both resolve to the same file). The TREC-2 table of contents gives page 243 and starts the next paper at 253.

**Opened.** https://trec.nist.gov/pubs/trec2/t2_proceedings.html; https://doi.org/10.6028/NIST.SP.500-215.vt and https://doi.org/10.6028/NIST.SP.500-215.adhoc-vt (both redirect to https://trec.nist.gov/pubs/trec2/papers/ps/vpi.ps.gz, which was opened); https://doi.org/10.6028/NIST.SP.500-215 (redirects to https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication500-215.pdf, the scanned volume, opened); https://api.crossref.org/works/10.6028/nist.sp.500-215.vt; https://api.crossref.org/works/10.6028/nist.sp.500-215.adhoc-vt; Crossref title search.

**Quote.** "CombMNZ to provide higher weights to documents retrieved by multiple retrieval methods" (printed p. 246; DEHYPH, against the OCR text layer of the NIST scan).

**Supports.** Table 6 defines CombMAX, CombMIN, CombSUM (sum of a document's similarity values), CombANZ (that sum divided by the number of nonzero similarities), CombMNZ (that sum multiplied by the number of nonzero similarities) and CombMED, and the text introduces CombSUM, CombANZ and CombMNZ as three further methods tried in TREC-2, after combinations that used only ranks in TREC-1.

## 9. Montague and Aslam, Relevance Score Normalization for Metasearch (CIKM 2001)

**Details as printed.** Mark Montague, Javed A. Aslam. "Relevance Score Normalization for Metasearch." Proceedings of the Tenth International Conference on Information and Knowledge Management (CIKM '01), Atlanta, Georgia, USA, 2001, ACM, pp. 427-433. DOI 10.1145/502585.502657.

**Opened.** https://api.crossref.org/works/10.1145/502585.502657 (and a Crossref title search); https://dl.acm.org/doi/10.1145/502585.502657 (Cloudflare challenge, not bypassed); https://www.khoury.northeastern.edu/home/jaa/papers/MontagueAs01b.pdf (author copy on Aslam's page; it has no venue line, so the venue rests on Crossref).

**Quote.** "sensitive to the max and min scores given for each query" (Sec. 3, Score Normalization, on the standard norm; STRICT).

**Supports.** Table 1 defines Standard (shift min to 0, scale max to 1), Sum (shift min to 0, scale sum to 1) and ZMUV (shift mean to 0, scale variance to 1) normalization before CombSUM and CombMNZ fusion, and the authors replace the per-query min-max scheme because it depends on each query's extreme scores.

## 10. Fagin, Lotem and Naor, Optimal Aggregation Algorithms for Middleware (JCSS 2003; PODS 2001)

**Details as printed.** Ronald Fagin, Amnon Lotem, Moni Naor. "Optimal Aggregation Algorithms for Middleware." Journal of Computer and System Sciences 66(4), June 2003, pp. 614-656. DOI 10.1016/S0022-0000(03)00026-6. Preliminary version: Proceedings of the Twentieth ACM SIGMOD-SIGACT-SIGART Symposium on Principles of Database Systems (PODS 2001), Santa Barbara, May 2001, pp. 102-113, DOI 10.1145/375551.375567. Naor's publication list cites the journal version with the note "PODS 2001 issue". The entry uses the journal version.

**Opened.** https://api.crossref.org/works/10.1016/s0022-0000(03)00026-6; https://api.crossref.org/works/10.1145/375551.375567 (and a Crossref title search); https://www.sciencedirect.com/science/article/pii/S0022000003000266 (CAPTCHA, not bypassed); https://www.wisdom.weizmann.ac.il/~naor/onpub.html; https://www.wisdom.weizmann.ac.il/~naor/PAPERS/middle_agg.pdf (the authors' full version linked there); https://arxiv.org/pdf/cs/0204046v1 and arXiv API record (comment "Preliminary version appeared in ACM PODS 2001, pp. 102-113").

**Quote.** "at least k objects have been seen whose grade is at least equal to" (Sec. 4, step 2 of TA; STRICT in both the authors' full version and arXiv v1).

**Supports.** TA's stopping rule: with the threshold τ = t(x1, ..., xm), the aggregate of the last grades seen under sorted access, halt once at least k seen objects have grade at least τ, and Theorem 4.1 states that for any monotone t, TA correctly finds the top k answers (ties broken arbitrarily; TA uses both sorted and random access).

## 11. Callan, Passage-Level Evidence in Document Retrieval (SIGIR 1994)

**Details as printed.** James P. Callan. "Passage-Level Evidence in Document Retrieval." In SIGIR '94 (editors as Crossref prints them: Bruce W. Croft, C. J. van Rijsbergen), Springer London, 1994, pp. 302-310. DOI 10.1007/978-1-4471-2099-5_31. Book ISBNs 978-3-540-19889-5 and 978-1-4471-2099-5.

**Opened.** https://api.crossref.org/works/10.1007/978-1-4471-2099-5_31; https://api.crossref.org/works/10.1007/978-1-4471-2099-5; Crossref title search; https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=105 (UMass CIIR publication archive, Callan's institution at the time; a scan of the printed pages, which carry page numbers within 302 to 310).

**Quote.** "recording only the contribution provided by a document’s best passage" (Sec. 2, Ranking Passages in INQUERY; STRICT, with the source's curly apostrophe).

**Supports.** Callan scores a document by its best passage, finds window passages more effective than paragraph passages, and reports that best-passage evidence beat whole-document evidence on long Federal Register documents.

## 12. Dai and Callan, Deeper Text Understanding for IR (SIGIR 2019)

**Details as printed.** Zhuyun Dai, Jamie Callan. "Deeper Text Understanding for IR with Contextual Neural Language Modeling." Proceedings of the 42nd International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR '19), Paris, France, July 2019, pp. 985-988. DOI 10.1145/3331184.3331303. arXiv:1905.09217 (v1, comment "In proceedings of SIGIR 2019").

**Opened.** https://api.crossref.org/works/10.1145/3331184.3331303; https://arxiv.org/pdf/1905.09217v1; arXiv API record.

**Quote.** "document score is the score of the first passage (BERT-FirstP), the best passage (BERT-MaxP)" (Sec. 3, Document Search with BERT; STRICT; the source sentence begins in lower case).

**Supports.** Documents are split into overlapping passages that BERT scores independently, and BERT-MaxP takes the best passage's score as the document's score (BERT-SumP sums them).

## 13. Yin, Han and Yu, Truth Discovery with Multiple Conflicting Information Providers (TKDE 2008)

**Details as printed.** Xiaoxin Yin, Jiawei Han, Philip S. Yu. "Truth Discovery with Multiple Conflicting Information Providers on the Web." IEEE Transactions on Knowledge and Data Engineering 20(6), June 2008, pp. 796-808. DOI 10.1109/TKDE.2007.190745. A shorter KDD 2007 version exists (pp. 1048-1052, DOI 10.1145/1281192.1281309); cite the journal version.

**Opened.** https://api.crossref.org/works/10.1109/tkde.2007.190745 (and a Crossref title search); https://ieeexplore.ieee.org/document/4415269 (empty HTTP 202, not bypassed); https://hanj.cs.illinois.edu/pdf/tkde08_xyin.pdf (copy on Jiawei Han's page, in the published layout with the header "IEEE TRANSACTIONS ON KNOWLEDGE AND DATA ENGINEERING, VOL. 20, NO. 6, JUNE 2008").

**Quote.** "A fact is likely to be true if it is provided by trustworthy websites" (Sec. 1; STRICT).

**Supports.** TruthFinder computes website trustworthiness and fact confidence from each other iteratively, so a fact's support is weighted by the reliability of the sources that state it rather than by a plain count.

## 14. Carbonell and Goldstein, The Use of MMR (SIGIR 1998)

**Details as printed.** Jaime Carbonell, Jade Goldstein. "The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries." Proceedings of the 21st Annual International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR '98), Melbourne, Australia, August 1998, pp. 335-336. DOI 10.1145/290941.291025.

**Opened.** https://api.crossref.org/works/10.1145/290941.291025 (and a Crossref title search, which also returned the 2017 SIGIR Forum reprint, DOI 10.1145/3130348.3130369); https://www.cs.cmu.edu/~jgc/publication/The_Use_MMR_Diversity_Based_LTMIR_1998.pdf (scan of the printed paper with its ACM SIGIR'98 copyright block, on Carbonell's CMU page; page 1 was also rendered to read the formula).

**Quote.** "relevant to the query and contains minimal similarity to previously selected documents" (Sec. 2; STRICT against the copy's OCR text layer, and seen on the rendered page).

**Supports.** As printed, MMR ≝ Arg max over D_i in R\S of [λ(Sim1(D_i, Q) - (1-λ) max over D_j in S of Sim2(D_i, D_j))]: each step picks the unselected document that best trades relevance to the query against its highest similarity to the documents already chosen (see "Read first", item 8, on the parenthesis).

## 15. Broder, On the Resemblance and Containment of Documents (SEQUENCES 1997)

**Details as printed (Crossref).** A. Z. Broder. "On the resemblance and containment of documents." Proceedings. Compression and Complexity of SEQUENCES 1997 (Cat. No. 97TB100171), IEEE Computer Society, pp. 21-29. DOI 10.1109/SEQUEN.1997.666900. Crossref gives the event as SEQUEN-97, "Salerno, Italy", and no publication date.

**Opened.** https://api.crossref.org/works/10.1109/sequen.1997.666900 (and a Crossref title search); https://ieeexplore.ieee.org/document/666900 (empty HTTP 202, not bypassed); https://www.cs.princeton.edu/courses/archive/spring13/cos598C/broder97resemblance.pdf (third-party copy on a course page, unpaginated, no IEEE header, author at "digital Systems Research Center").

**Quote.** "A contiguous subsequence contained in D is called a shingle." (Sec. 2 of the third-party copy; STRICT against that copy only.)

**Supports.** Broder defines a document's w-shingling and the resemblance r_w(A, B) = |S(A,w) ∩ S(B,w)| / |S(A,w) ∪ S(B,w)| (and containment), estimated from small per-document sketches, to detect documents that are roughly the same.

## 16. Malkov and Yashunin, HNSW (IEEE TPAMI 2020)

**Details as printed.** Yu. A. Malkov, D. A. Yashunin. "Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs." IEEE Transactions on Pattern Analysis and Machine Intelligence 42(4), April 2020, pp. 824-836. DOI 10.1109/TPAMI.2018.2889473. Text read: arXiv:1603.09320 v4 (14 Aug 2018), in the IEEE journal manuscript template.

**Opened.** https://api.crossref.org/works/10.1109/tpami.2018.2889473 (and a Crossref title search); https://ieeexplore.ieee.org/document/8594636 (empty HTTP 202, not bypassed); https://arxiv.org/pdf/1603.09320v4; arXiv API record.

**Quote.** "then its extended connection list gets shrunk by the same algorithm" (Sec. 4, Algorithm Description; STRICT).

**Supports.** Yes, the paper says it: the sentence begins by saying this happens when a node is already full at the moment a new connection is made (Mmax per layer, Mmax0 on layer 0), and Algorithm 1 (INSERT), lines 11 to 16, adds bidirectional connections to the new element's neighbours and re-selects any neighbour's list that exceeds Mmax, so every insertion edits existing elements' neighbour lists and can drop their old links.

## 17. Sun et al., Is ChatGPT Good at Search? (EMNLP 2023)

**Details as printed.** Weiwei Sun, Lingyong Yan, Xinyu Ma, Shuaiqiang Wang, Pengjie Ren, Zhumin Chen, Dawei Yin, Zhaochun Ren. "Is ChatGPT Good at Search? Investigating Large Language Models as Re-Ranking Agents." Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing, Singapore, December 2023, Association for Computational Linguistics, pp. 14918-14937. DOI 10.18653/v1/2023.emnlp-main.923.

**Opened.** https://aclanthology.org/2023.emnlp-main.923/; https://aclanthology.org/2023.emnlp-main.923.pdf; arXiv API record (2304.09542v3, comment "EMNLP 2023").

**Quote.** "inputting a group of passages into the LLMs, each identified by a unique identifier" (Sec. 3.1, Instructional Permutation Generation; STRICT).

**Supports.** The model sees a group of passages at once and outputs their order by identifier, in the form [2] > [3] > [1], with no per-passage score, and the sliding window of Sec. 3.2 ranks the list back to front (window 20, step 10 when re-ranking 100 BM25 passages), so passages in one window are judged against each other.

## 18. Trivedi et al., IRCoT (ACL 2023)

**Details as printed.** Harsh Trivedi, Niranjan Balasubramanian, Tushar Khot, Ashish Sabharwal. "Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions." Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers), Toronto, Canada, July 2023, pp. 10014-10037. DOI 10.18653/v1/2023.acl-long.557.

**Opened.** https://aclanthology.org/2023.acl-long.557/; https://aclanthology.org/2023.acl-long.557.pdf; arXiv API record (2212.10509v2, comment "ACL'23 Camera Ready").

**Quote.** "interleaves retrieval with steps (sentences) in a CoT, guiding the retrieval with CoT" (abstract; STRICT).

**Supports.** After an initial retrieval with the question, IRCoT uses the last generated reasoning sentence as the next BM25 query and adds the retrieved paragraphs to the context (Sec. 3.1), on HotpotQA, 2WikiMultihopQA, MuSiQue and IIRC, so later retrieval depends on what was retrieved earlier.

## 19. Press et al., Self-Ask (Findings of EMNLP 2023)

**Details as printed.** Ofir Press, Muru Zhang, Sewon Min, Ludwig Schmidt, Noah A. Smith, Mike Lewis. "Measuring and Narrowing the Compositionality Gap in Language Models." Findings of the Association for Computational Linguistics: EMNLP 2023, Singapore, December 2023, pp. 5687-5711. DOI 10.18653/v1/2023.findings-emnlp.378.

**Opened.** https://aclanthology.org/2023.findings-emnlp.378/; https://aclanthology.org/2023.findings-emnlp.378.pdf; arXiv API record (2210.03350v3, comment "To appear at Findings of EMNLP 2023").

**Quote.** "the model explicitly asks itself (and answers) follow-up questions before answering the initial question" (abstract; DEHYPH: "ini- tial").

**Supports.** Self-ask decomposes a compositional question into follow-up questions, and its structured prompt lets a search engine answer the follow-ups; the paper also defines the compositionality gap and the Bamboogle dataset.

## 20. Bruch, Gai and Ingber, An Analysis of Fusion Functions for Hybrid Retrieval (claim only; key `bruch`)

**Opened.** https://arxiv.org/pdf/2210.11934v2 and arXiv API record (DOI 10.1145/3596512 in its metadata); https://api.crossref.org/works/10.1145/3596512.

**Quote.** "replacing the minimum of the set with the theoretical minimum of the function" (Sec. 4, before Eq. 4; STRICT).

**Supports.** The reviewer's description is correct: Eq. 4 defines φ_tmm(f(q,d)) = (f(q,d) - inf f(q,·)) / (M_q - inf f(q,·)), where inf is 0 for BM25 and -1 for cosine similarity, and M_q is, as in Eq. 2, the maximum score over the retrieved candidate set U_k(q), so the lower bound is fixed in advance and the maximum is per query (the fused score is called TM2C2; without a theoretical minimum they use plain min-max, M2C2).

Note on the existing entry: Crossref gives ACM TOIS 42(1), pp. 1-35, published online 18 August 2023, with the issue dated 31 January 2024; the existing year (2023) matches the online date.

## 21. Wang, Levine and Feizi, Finite Aggregation (ICML 2022)

**Details as printed.** Wenxiao Wang, Alexander J Levine, Soheil Feizi. "Improved Certified Defenses against Data Poisoning with (Deterministic) Finite Aggregation." Proceedings of the 39th International Conference on Machine Learning, PMLR 162:22769-22783, 2022 (17-23 July 2022; editors Kamalika Chaudhuri, Stefanie Jegelka, Le Song, Csaba Szepesvari, Gang Niu, Sivan Sabato).

**Opened.** https://proceedings.mlr.press/v162/wang22m.html; https://proceedings.mlr.press/v162/wang22m/wang22m.pdf.

**Quote.** "when we let a sample be utilized by more than one base classifier" (Sec. 3.2, after Theorem 2; NORM).

**Supports.** A hash h_split puts each sample in one of kd partitions and h_spread copies each partition to d of the kd training subsets, so every sample feeds d base classifiers; Theorem 2 bounds how far one inserted or removed sample can shrink the margin through the d votes it reaches, and the paper shows this certificate is at least as strong as DPA's.

## 22. Jia, Liu, Cao and Gong, Certified Robustness of Nearest Neighbors (AAAI 2022; key `jiaknn`)

**Opened.** https://api.crossref.org/works/10.1609/aaai.v36i9.21191.

**Result.** Crossref lists Jinyuan Jia, Yupei Liu, Xiaoyu Cao, Neil Zhenqiang Gong, which matches the existing entry ("J. Jia, Y. Liu, X. Cao, N. Z. Gong"). No change needed.

## 23. May, A Set of Independent Necessary and Sufficient Conditions for Simple Majority Decision (Econometrica 1952)

**Details as printed.** Kenneth O. May. "A Set of Independent Necessary and Sufficient Conditions for Simple Majority Decision." Econometrica 20(4), October 1952, pp. 680-684 (the Econometric Society page; Crossref prints the first page only). DOI 10.2307/1907651.

**Opened.** https://www.econometricsociety.org/publications/econometrica/1952/10/01/set-independent-necessary-and-sufficient-conditions-simple; https://jstor.econometricsociety.org/publications/econometrica/browse/1952/10/01/set-independent-necessary-and-sufficient-conditions-simple ("Log In To View Full Content"); https://www.jstor.org/stable/1907651 (Client Challenge, not bypassed); https://api.crossref.org/works/10.2307/1907651.

**Quote.** None: the text was not reachable.

**Supports.** Not verified (see "Read first", item 1).

## 24. Arrow, Social Choice and Individual Values (1951), for independence of irrelevant alternatives

**Details as printed.** Kenneth J. Arrow. Social Choice and Individual Values. Cowles Commission for Research in Economics, Monograph No. 12. New York: John Wiley & Sons; London: Chapman & Hall, 1951 (title page of the scan). The Cowles Foundation lists it as CFM 12.1, January 1951; the second edition (CFM 12.2, January 1963) adds "Notes on the Theory of Social Choice, 1963". Journal article on the same result: Kenneth J. Arrow, "A Difficulty in the Concept of Social Welfare", Journal of Political Economy 58(4), August 1950, pp. 328-346, DOI 10.1086/256963 (Crossref only; text not opened).

**Opened.** https://cowles.yale.edu/research/cfm-121-social-choice-and-individual-values-1st-ed; https://cowles.yale.edu/research/cfm-122-social-choice-and-individual-values-2nd-ed; https://cowles.yale.edu/sites/default/files/2022-09/m12-all.pdf (1951 edition, image scan, used for the quote); https://cowles.yale.edu/sites/default/files/2022-09/m12-2-all.pdf (1963 edition, image scan, not used); https://api.crossref.org/works/10.1086/256963.

**Quote.** "should be independent of the very existence of alternatives outside of S" (Ch. III, Sec. 3, The Independence of Irrelevant Alternatives, p. 26; checked by OCR and on the page image, see "Read first", item 3).

**Supports.** Condition 3 on p. 27 states the formal version: if every individual ranks the alternatives in an environment S the same way under two profiles, the social choice from S is the same.

## 25. Weller et al., Defending Against Disinformation Attacks in ODQA (EACL 2024)

**Details as printed.** Orion Weller, Aleem Khan, Nathaniel Weir, Dawn Lawrie, Benjamin Van Durme. "Defending Against Disinformation Attacks in Open-Domain Question Answering." Proceedings of the 18th Conference of the European Chapter of the Association for Computational Linguistics (Volume 2: Short Papers), St. Julian's, Malta, March 2024, pp. 402-417. DOI 10.18653/v1/2024.eacl-short.35.

**Opened.** https://aclanthology.org/2024.eacl-short.35/; https://aclanthology.org/2024.eacl-short.35.pdf.

**Quote.** "we rely on the intuition that redundant information often exists in large corpora" (abstract; STRICT).

**Supports.** Query augmentation retrieves a more diverse passage set, and CAR, which counts how often the predicted answer appears in the roughly 100 retrieved contexts, decides when to trust the augmented passages, giving gains of almost 20 exact-match points on NQ and TriviaQA with FiD and ATLAS, with no guarantee.

## 26. Pan et al., On the Risk of Misinformation Pollution with Large Language Models (Findings of EMNLP 2023)

**Details as printed.** Yikang Pan, Liangming Pan, Wenhu Chen, Preslav Nakov, Min-Yen Kan, William Yang Wang (PDF byline). "On the Risk of Misinformation Pollution with Large Language Models." Findings of the Association for Computational Linguistics: EMNLP 2023, Singapore, December 2023, pp. 1389-1403. DOI 10.18653/v1/2023.findings-emnlp.97.

**Opened.** https://aclanthology.org/2023.findings-emnlp.97/; https://aclanthology.org/2023.findings-emnlp.97.pdf.

**Quote.** "we apply majority voting on the resulting k candidate responses" (Sec. 5, Defense Strategies, Reader Ensemble; STRICT).

**Supports.** LLM-generated misinformation added to the retrieval corpus lowers open-domain QA performance by up to 87%, and the reader-ensemble defense splits the retrieved passages into k groups, reads each separately and takes a majority vote, while simply reading more passages did not help (see "Read first", item 14).

---

## JSON array (new entries only)

24 entries, in the format of references_main.json. No key below is already in references_main.json. `may` is included because its details are verified, but its fact is not (see "Read first", item 1). `broder`'s fact was checked only against a third-party copy.

```json
[
 {"key": "levine2020", "short": "Levine and Feizi, 2020", "authors": "A. Levine, S. Feizi", "year": 2020, "title": "(De)Randomized Smoothing for Certifiable Defense against Patch Attacks", "venue": "Advances in Neural Information Processing Systems 33 (NeurIPS)", "url": "https://proceedings.neurips.cc/paper_files/paper/2020/hash/47ce0875420b2dbacfc5535f94e68433-Abstract.html", "pages": "6465-6475"},
 {"key": "dpa", "short": "Levine and Feizi, 2021", "authors": "A. Levine, S. Feizi", "year": 2021, "title": "Deep Partition Aggregation: Provable Defenses against General Poisoning Attacks", "venue": "International Conference on Learning Representations (ICLR)", "url": "https://openreview.net/forum?id=YUGG2tFuPM"},
 {"key": "bagging", "short": "Jia et al., 2021", "authors": "J. Jia, X. Cao, N. Z. Gong", "year": 2021, "title": "Intrinsic Certified Robustness of Bagging against Data Poisoning Attacks", "venue": "Proceedings of the AAAI Conference on Artificial Intelligence 35(9)", "url": "https://doi.org/10.1609/aaai.v35i9.16971", "pages": "7961-7969"},
 {"key": "zhong", "short": "Zhong et al., 2023", "authors": "Z. Zhong, Z. Huang, A. Wettig, D. Chen", "year": 2023, "title": "Poisoning Retrieval Corpora by Injecting Adversarial Passages", "venue": "EMNLP", "url": "https://aclanthology.org/2023.emnlp-main.849/", "pages": "13764-13775"},
 {"key": "jamming", "short": "Shafran et al., 2025", "authors": "A. Shafran, R. Schuster, V. Shmatikov", "year": 2025, "title": "Machine Against the RAG: Jamming Retrieval-Augmented Generation with Blocker Documents", "venue": "34th USENIX Security Symposium (USENIX Security 25)", "url": "https://www.usenix.org/conference/usenixsecurity25/presentation/shafran", "pages": "3787-3806"},
 {"key": "webspam", "short": "Gyöngyi and Garcia-Molina, 2005", "authors": "Z. Gyöngyi, H. Garcia-Molina", "year": 2005, "title": "Web Spam Taxonomy", "venue": "First International Workshop on Adversarial Information Retrieval on the Web (AIRWeb), at WWW 2005, Chiba, Japan", "url": "https://airweb.cse.lehigh.edu/2005/gyongyi.pdf"},
 {"key": "trustrag", "short": "Zhou et al., 2025", "authors": "H. Zhou, K.-H. Lee, Z. Zhan, Z. Li, Y. Chen, Z. Wang, H. Haddadi, E. Yilmaz", "year": 2025, "title": "TrustRAG: Enhancing Robustness and Trustworthiness in Retrieval-Augmented Generation", "venue": "arXiv preprint", "url": "https://arxiv.org/abs/2501.00879"},
 {"key": "foxshaw", "short": "Fox and Shaw, 1994", "authors": "E. A. Fox, J. A. Shaw", "year": 1994, "title": "Combination of Multiple Searches", "venue": "The Second Text REtrieval Conference (TREC-2), NIST Special Publication 500-215", "url": "https://doi.org/10.6028/NIST.SP.500-215.vt", "pages": "243-252"},
 {"key": "montague", "short": "Montague and Aslam, 2001", "authors": "M. Montague, J. A. Aslam", "year": 2001, "title": "Relevance Score Normalization for Metasearch", "venue": "Proceedings of the Tenth International Conference on Information and Knowledge Management (CIKM)", "url": "https://doi.org/10.1145/502585.502657", "pages": "427-433"},
 {"key": "fagin", "short": "Fagin et al., 2003", "authors": "R. Fagin, A. Lotem, M. Naor", "year": 2003, "title": "Optimal Aggregation Algorithms for Middleware", "venue": "Journal of Computer and System Sciences 66(4)", "url": "https://doi.org/10.1016/S0022-0000(03)00026-6", "pages": "614-656"},
 {"key": "callan", "short": "Callan, 1994", "authors": "J. P. Callan", "year": 1994, "title": "Passage-Level Evidence in Document Retrieval", "venue": "SIGIR '94, Springer London", "url": "https://doi.org/10.1007/978-1-4471-2099-5_31", "pages": "302-310"},
 {"key": "maxp", "short": "Dai and Callan, 2019", "authors": "Z. Dai, J. Callan", "year": 2019, "title": "Deeper Text Understanding for IR with Contextual Neural Language Modeling", "venue": "Proceedings of the 42nd International ACM SIGIR Conference on Research and Development in Information Retrieval", "url": "https://doi.org/10.1145/3331184.3331303", "pages": "985-988"},
 {"key": "truthfinder", "short": "Yin et al., 2008", "authors": "X. Yin, J. Han, P. S. Yu", "year": 2008, "title": "Truth Discovery with Multiple Conflicting Information Providers on the Web", "venue": "IEEE Transactions on Knowledge and Data Engineering 20(6)", "url": "https://doi.org/10.1109/TKDE.2007.190745", "pages": "796-808"},
 {"key": "mmr", "short": "Carbonell and Goldstein, 1998", "authors": "J. Carbonell, J. Goldstein", "year": 1998, "title": "The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries", "venue": "Proceedings of the 21st Annual International ACM SIGIR Conference on Research and Development in Information Retrieval", "url": "https://doi.org/10.1145/290941.291025", "pages": "335-336"},
 {"key": "broder", "short": "Broder, 1997", "authors": "A. Z. Broder", "year": 1997, "title": "On the Resemblance and Containment of Documents", "venue": "Proceedings. Compression and Complexity of SEQUENCES 1997, IEEE Computer Society", "url": "https://doi.org/10.1109/SEQUEN.1997.666900", "pages": "21-29"},
 {"key": "hnsw", "short": "Malkov and Yashunin, 2020", "authors": "Y. A. Malkov, D. A. Yashunin", "year": 2020, "title": "Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs", "venue": "IEEE Transactions on Pattern Analysis and Machine Intelligence 42(4)", "url": "https://doi.org/10.1109/TPAMI.2018.2889473", "pages": "824-836"},
 {"key": "rankgpt", "short": "Sun et al., 2023", "authors": "W. Sun, L. Yan, X. Ma, S. Wang, P. Ren, Z. Chen, D. Yin, Z. Ren", "year": 2023, "title": "Is ChatGPT Good at Search? Investigating Large Language Models as Re-Ranking Agents", "venue": "EMNLP", "url": "https://aclanthology.org/2023.emnlp-main.923/", "pages": "14918-14937"},
 {"key": "ircot", "short": "Trivedi et al., 2023", "authors": "H. Trivedi, N. Balasubramanian, T. Khot, A. Sabharwal", "year": 2023, "title": "Interleaving Retrieval with Chain-of-Thought Reasoning for Knowledge-Intensive Multi-Step Questions", "venue": "ACL", "url": "https://aclanthology.org/2023.acl-long.557/", "pages": "10014-10037"},
 {"key": "selfask", "short": "Press et al., 2023", "authors": "O. Press, M. Zhang, S. Min, L. Schmidt, N. A. Smith, M. Lewis", "year": 2023, "title": "Measuring and Narrowing the Compositionality Gap in Language Models", "venue": "Findings of EMNLP", "url": "https://aclanthology.org/2023.findings-emnlp.378/", "pages": "5687-5711"},
 {"key": "finiteagg", "short": "Wang et al., 2022", "authors": "W. Wang, A. J. Levine, S. Feizi", "year": 2022, "title": "Improved Certified Defenses against Data Poisoning with (Deterministic) Finite Aggregation", "venue": "Proceedings of the 39th International Conference on Machine Learning (ICML), PMLR 162", "url": "https://proceedings.mlr.press/v162/wang22m.html", "pages": "22769-22783"},
 {"key": "may", "short": "May, 1952", "authors": "K. O. May", "year": 1952, "title": "A Set of Independent Necessary and Sufficient Conditions for Simple Majority Decision", "venue": "Econometrica 20(4)", "url": "https://doi.org/10.2307/1907651", "pages": "680-684"},
 {"key": "arrow", "short": "Arrow, 1951", "authors": "K. J. Arrow", "year": 1951, "title": "Social Choice and Individual Values", "venue": "Cowles Commission Monograph No. 12, John Wiley & Sons", "url": "https://cowles.yale.edu/research/cfm-121-social-choice-and-individual-values-1st-ed"},
 {"key": "weller", "short": "Weller et al., 2024", "authors": "O. Weller, A. Khan, N. Weir, D. Lawrie, B. Van Durme", "year": 2024, "title": "Defending Against Disinformation Attacks in Open-Domain Question Answering", "venue": "EACL (Volume 2: Short Papers)", "url": "https://aclanthology.org/2024.eacl-short.35/", "pages": "402-417"},
 {"key": "pan", "short": "Pan et al., 2023", "authors": "Y. Pan, L. Pan, W. Chen, P. Nakov, M.-Y. Kan, W. Y. Wang", "year": 2023, "title": "On the Risk of Misinformation Pollution with Large Language Models", "venue": "Findings of EMNLP", "url": "https://aclanthology.org/2023.findings-emnlp.97/", "pages": "1389-1403"}
]
```

## Added 24 November, night (with HN)

| Key | Reference | Checked against | Used for |
|---|---|---|---|
| faiss | M. Douze, A. Guzhva, C. Deng, J. Johnson, G. Szilvasy, P.-E. Mazaré, M. Lomeli, L. Hosseini, H. Jégou. The Faiss library. arXiv:2401.08281, 2024 (v4, 23 Oct 2025). | arXiv abstract page, opened 24 Nov 2026: title, nine authors in this order, v1 16 Jan 2024; no journal reference listed | The library whose HNSW index HN tests (production-engines appendix) |
