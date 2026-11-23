# Blind review, security and robustness reviewer (24 November 2026)

This reviewer saw only the 15-page ACL draft from the external packet (the draft before the review pass), with no repository, log or web access. It is reproduced as written. Line and table numbers refer to that earlier draft. One claim rested on the reviewer's recollection and was checked afterwards against the source: RobustRAG does certify offline only, and it does present majority voting, as a warm-up aggregator for multiple-choice questions.

## 1. Paper summary

Certified RAG defenses budget the attacker in retrieved passages, but attackers write documents, which a chunker turns into many passages. On 300 two-hop questions each from MuSiQue and 2WikiMultihopQA over the 21M-passage DPR Wikipedia index, the paper plants one document per certified hop into an isolate-then-vote pipeline: five 100-word chunks change 93.2%/100.0% of hops certified at f=1, k=10, and ten make a margin check certify the attacker's answer. It restates the certificate with one vote per source (Theorem 1), shows that this needs source-level collection, an order-preserving ranker and unforgeable identity, and tests common fixes. An LLM-driven "census" estimates that three supporting articles exist on both hops for 39.3%/26.3% of questions.

## 2. Summary of strengths

- Honest where it counts: L185-187 and L250-253 say the passage certificate is not violated, and Table 13 reports that RobustRAG's own web-search data mostly satisfies its budget at page level.
- The order-preservation result (L390-414) is the least obvious and most reusable finding: rank fusion, per-list min-max scaling and live BM25 statistics reorder clean passages when a document is added; constant-scaled score fusion does not.
- Useful negative results: prose defeats near-duplicate filtering and MMR (Table 10); a fixed pool and a forged title defeat naive source counting (Table 3).
- Four retrieval stacks, three readers, k to 50, f to 3.
- The numbers reconcile (Section 5), and failed predictions are reported.

## 3. Summary of weaknesses

1. **The headline is not about a published defense (abstract, Section 2, Tables 1, 9).** Plurality voting and check (2) carry no citation; as I recall, RobustRAG certifies offline and ships neither, so "the defense's own run-time check" is the authors' construction. The published aggregator they do test (reimplemented, thresholds unreported) resists far better on its own certified hops: 42.9%/48.6% lost at five chunks against 93.2%/100.0%, and 31.6%/34.5% against 94.7%/100.0% at k=20. The abstract quotes only plurality; ReliabilityRAG, PRA-RAG and RAGSentinel are named and never run. Fix: run released code for both RobustRAG aggregators and two other defenses, and lead with those.

2. **The attack is outside the certified model and the fair baseline is missing.** A certificate at f=1 must fail against m>1 passages; Observation 1 is counting. The body says so, but the title, abstract and conclusion read as a break, and "change only its unit" (L155-157) hides that the unit is the budget. A defender needs the coverage of a passage certificate at budget c under a cap of c beside a source certificate at f=1; the capped result (L449-454) gives no denominators. Support is also thin: two chunks change 35.0%/43.2%, so much of the effect is two-vote certificates in a pipeline with 23-40% clean accuracy.

3. **Attacker knowledge is understated (L161-166, L219-222).** For 66/234 and 76/243 hops the target is a wrong answer the reader already gave in that ranking, contradicting "does not query the retriever or the reader". The attacker also knows the exact sub-question (it is the title on every chunk) and the 100-word boundaries. Fix: say so; test paraphrased queries.

4. **The repair is validated by tautology and its identity assumption fails here (Section 6).** "0 of 180" under one vote per source follows from Theorem 1 and tests only the code. Whoever can plant one Wikipedia article can plant several, so by the paper's own reading of f (L425-426) articles are not publishers. The reranker claim (L385-389) is unproven: a top-100 candidate pool is the fixed pool L373-381 warns about, and removing "the last first-stage candidate" covers one displaced passage, not ten. Fix: prove the two-stage case; run a multi-source attacker.

5. **No new theory.** Theorem 1 is condition (1) with "source" for "passage"; Theorem 2 is disclaimed. Deep Partition Aggregation and record-level versus user-level privacy, where this unit mismatch is standard, go uncited.

6. **"Certified" is under-specified (Tables 10, 12).** Section 2 says a certified answer can be wrong, yet Table 10's unexplained "Clean answer correct" row reads 100.0, and Table 12's caption says correct votes are grouped by containment against gold while wrong ones are not. If gold aliases define vote classes, check (2) cannot run at run time. Fix: state the grouping rule; count certified-but-wrong hops.

7. **The census (Section 7)** rests on a lexical candidate rule that misses 10.1% of known correct votes, a 200-passage cap, an unvalidated judge from the reader's model family, articles that are not independent, and datasets built from single supporting paragraphs. "Independent" should be "distinct". The within-depth figure, 4.7%/2.3% (L494-498), matters more than the ceiling. Fix: human labels on a few hundred passages.

8. **Statistics and reporting.** Table 1 has no intervals, and hops cluster within questions. The f+1-rule prediction failed on its registered population (C2-P1: 3.6%/5.0%), was re-registered on all 600 hops (C2b), and only that version reaches the text. Thresholds are loose ("at least 70%" for 93-100%), and 17 of 23 early predictions were committed with their results.

9. **One corpus, one chunk size.** With 512-token chunks a 500-word document is one or two passages. Fix: vary chunk size; add a non-Wikipedia corpus.

## 4. Mathematics

I find all three statements correct, with gaps in what is stated.

Check (2) is sound: with a <= f inserted passages the clean margin is at least W - U - 2a.

**Observation 1.** Correct, including tightness for even and odd k. Unstated: m <= k; no planted chunk abstains (Figure 1 concedes 4.2% do); (c) is vacuous once f >= ceil(k/2). "The outcome then depends only on m and k" is false below the thresholds, and "the correct answer" should be "any answer other than u".

**Theorem 1.** Correct. Sufficiency: min(|L|, k-a) - |P| <= f-a, so a rival holds at most n_u(P)+f votes. Necessity: f top-ranked documents voting u leave exactly P. Unstated assumptions: (i) u ranges over all answers, including those with no clean vote, so the max is at least 0 (otherwise a lone uncontested vote passes); (ii) each added document is one fresh, unforgeable source; (iii) clean votes are deterministic, although L211-216 reports 1.8% are not; (iv) f <= k. The statement is harder than necessary: P is the first min(|L|, k-f) clean sources, and "full ranking" is an implementation requirement, not a hypothesis. It does not cover the reranked pipeline (weakness 4).

**Theorem 2.** Both cases of the proof are correct (the insertion case should remove min(f, s) supporters). It gives necessity only. The edit clause is loose for the defense studied: under plurality, the world with s-2f votes for a* and 2f for u lies within f edits of the attacked observation, so a check no editor can block needs s >= 4f+1, five sources at f=1. L484-486 says "three" without restricting to insertion, and Table 4's "5+" row is never discussed. "No sound run-time certifier can certify" should read "every sound certifier must abstain".

## 5. Internal consistency

Prose agrees with the tables on: 93.2/100.0; 97.0/100.0; 83.8/95.1; 93.6/100.0; 73.6/89.5; 89.3/84.8; 93.2/99.2; 93.3/98.7; 88.7/93.4; 926 = 154+206+241+148+177; 98.1/99.3; 31.6/34.5; 97.6% = 41/42; 89.1% = 49/55; 93+96 = 200-11; 20.1/29.6; 90.3/99.0; 24.4/40.3; 14.0 to 9.7; 18.3 to 6.7; 23.9% = 43/180; 44.9% = 66/147; 60.7/73.7; 659 = 338+321; 90.5% = 152/168; 13.7% = 82/600; 36 of 46. Seven Wilson intervals reproduce (84/93, 95/96, 35/42, 118/300, 79/300, 82/600, 9/500).

Mismatches:
- L161-163 against L219-222 (weakness 3).
- Table 7 claims "every population" but omits the fusion populations (168/120, 243/151, 165/112, 236/150), the dense and open-weight n, and the capped-list hops.
- "Reports all of them" (L244), yet IDs skip: no T3, no B3-B5, C3-P4 without C3-P1 to P3. Were those predictions?
- A1-P1 registers 150 chunks; L377 and Table 3 report 100.
- The k=50 forged-title rates fit denominators 246/168 (the pool population), not 248/171; none is stated.
- L678-681 says the writer model is described in Sections 4 and 5; it is never named, nor is the first cross-encoder.
- L163-166 cites Section 4; the result is in Section 5.

Untraceable: 93.0%/100.0% (hybrid stack), 31.3%/39.6% (repeated-article votes), 4.2% abstention, "1 of 250", "11 and 6" exposed hops, 79.3%/77.5%, "72 and 41 hops", "332 of 991".

Undefined: "In top k" (Tables 1, 11); "Per source" and "Certified, 10" (Table 12); the edit certificate behind Table 3; "eligible" questions; in Tables 5-6 "lookahead check", "vote ceiling", "grounded ceiling", "attested" and "undeniable" share, "exact frontier", "nominate then corroborate", "T4 hops". Experiments G1, N1F and B1d appear only as predictions, four of which failed. Appendices C-I are headings without text.

## 6. Clarity and writing

1. Abstract: "Counting sources instead of passages restores the guarantee, but only when..." Three conditions and two reasons in one sentence.
2. Abstract: "...needed for a run-time guarantee that no attacker can block exist for 39.3% and 26.3%..." Verb far from subject; "census" and "block" undefined; percentages unlabelled.
3. L141-145: "A sound run-time certifier is a function of the observed votes that..." It ends with a corpus that "has that answer as its output"; a corpus has no output.
4. L155-157: "...and change only its unit." The unit is the budget.
5. L171: "The outcome then depends only on m and k." False as written.
6. L300-301: "...at least 88.7% and 93.4% across retrievers and datasets..." The pair means two readers here and two datasets everywhere else.
7. L399-402: "Rank fusion breaks the condition outright: ... 3 of 168 and 2 of 120 such hops..." Eight numbers; "outright" for under 2%.
8. L446-449: "...because a hop certified per passage was never certified per source." Not literally true: 75.6%/59.7% did not change.
9. L502-504: "Checked on all 1,200 hops, the rule finds 96.3% of the MuSiQue passages..." All hops or MuSiQue only?
10. L494-498: "...11.0% and 7.3% pass this check, and 4.7% and 2.3% pass it under every attack..." Six numbers, three conditions; use a table.

The "X% and Y%" pair recurs in nearly every sentence of Sections 5-7 and reads as prose generated from a results table.

Page 1: "certificate", "depth", f, k, "run-time check" and "census" are used before definition; the abstract names no defense, so "the defense's own run-time check" has no referent; "500-word" is not tied to five 100-word chunks; "certified hops" precedes the definition of a hop; the reader is not told which of four cited defenses is tested.

## 7. Scores

- **Soundness: 3.** Careful, reconciled measurements, but the general claim rests on a self-built voter, oracle attacker knowledge and an unvalidated judge.
- **Excitement: 3.** A timely warning with reusable engineering conditions; the core result is an expected out-of-model failure and the theory is restated.
- **Overall: 2.5.** Borderline Findings; 3.5 is reachable once published defenses are evaluated and the framing is corrected.
- **Confidence: 4.** I checked the proofs and numbers; I could not check the code or the many 2026 preprints cited.

## 8. What would most raise the score

First: run the document-level attacker against released implementations of published defenses (RobustRAG keyword and decoding aggregation at published thresholds, ReliabilityRAG, PRA-RAG), on RobustRAG's own web-search files with page and site as the source as well as on Wikipedia, each with a source-level variant, reporting certified coverage beside attack rates.

Then: (a) remove oracle knowledge and vary the pipeline: paraphrased queries, targets chosen without the reader for every hop, chunk sizes of 100, 256 and 512 tokens, a second corpus; (b) validate the judge and candidate rule against human labels, report the census within depth, and attack the repair with several sources, with partition-by-source aggregation as a baseline.

## 9. What to cut or move

Tables 5-6 to supplementary material; Theorem 2 and its proof to a cited remark; Observation 1 to two sentences; "Which row applies" and the closed-book paragraph to an appendix; the fusion variants to one appendix table; the list of 2026 preprints trimmed.

## 10. Ethics, anonymity, policy

- **Anonymity.** Tables 5-6 print git commit hashes, which identify the authors if the repository is or becomes public. Remove them and link an anonymised repository; "we release the templates and the scripts" has no link, so the commit-order claims cannot be checked.
- **AI use.** The disclosure is candid: an agent wrote and ran all code, built every table and drafted the text. ACL's policy on AI writing assistance discourages generated text and analysis at this scale and puts the burden on authors to show the content is correct and properly cited. The paper describes no human verification, and the "independent audit" of Appendix B is, per L676-678, two more runs of the same agent after a first run with three material bugs. Say what humans checked. The statement sits under "Acknowledgements", which the template asks authors to omit at submission; move it to its own statement and the checklist.
- Otherwise fine: nothing was written to live systems, and the false prose about real people is withheld. Dropping the 11 refused requests is a small selection effect.
