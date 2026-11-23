# Blind review, retrieval and NLP reviewer (24 November 2026)

This reviewer saw only the 15-page ACL draft from the external packet (the draft before the review pass), with no repository, log or web access. It is reproduced as written. Line and table numbers refer to that earlier draft.

## 1. Paper summary

RobustRAG-style certificates bound the number f of corrupted retrieved passages, but attackers write documents, and chunking turns one document into several passages. On 300 two-hop questions each from MuSiQue and 2WikiMultihopQA over the 21M-passage DPR Wikipedia index, with a per-passage LLM reader and plurality voting, one planted document of five to ten 100-word chunks overturns nearly every answer certified at f=1, k=10 and passes a run-time margin check. One vote per source restores a certificate (Theorem 1) if sources are grouped over the full ranking, the ranker keeps clean passages in order, and identities are unforgeable. A corpus census estimates how often 2f+1 independent articles per hop exist.

## 2. Summary of strengths

- The unit mismatch (budget in passages, attacker in documents) is clear, correct and useful, and the paper admits it lies outside the published threat model (lines 185-187).
- The retrieval-side conditions are the most original part: grouping after a fixed pool, first-stage displacement under a reranker, RRF and per-query min-max reordering clean passages, live IDF. Each maps to an engineering rule.
- Candour: failed predictions, three first-run bugs, reader non-determinism and unfavourable facts (Table 13, lines 549-559) are all reported.
- I recomputed over 50 quoted values and ten Wilson intervals, and every traceable one matches. I found no error in Observation 1 or either theorem.

## 3. Summary of weaknesses

1. **The headline is nearly a pigeonhole fact (Section 3, Table 1, Figure 1).** Once m chunks outrank clean passages and the reader repeats them, Observation 1 fixes the outcome, and Figure 1 traces its bounds. What is empirical is that query-stuffed chunks rank first (BM25 "In top k" = 100.0, if I read that undefined column correctly). Table 3's "Pool" column and every per-source "0" are likewise unit tests of Theorem 1. Fix: present them as verification and study where the premise fails (unknown queries, reader resistance, intermediate lengths).

2. **Not multi-hop RAG as usually evaluated (Section 4).** Sub-questions are gold decompositions, hop 2 apparently uses the gold bridge, and the planted text and title are built from the exact retrieval query (Appendix A), so "does not query the retriever" understates attacker knowledge. Table 1 is in effect 1,200 single-hop oracle queries; only Table 2 chains hops (n = 42 to 66). Clean accuracy is 30 to 38%. Lines 551-559 imply about 79/300 MuSiQue and 52/300 2Wiki questions are answered closed-book, so BM25 at k=10 adds under four points on MuSiQue. The best stack retrieves an answer-bearing passage on 78.5/76.8% of hops yet answers 39.7/39.3% of questions, with no concatenated-context baseline or EM/F1. Chunks are 100 words only, and k=5 appears only in Table 6. Fix: see Section 8.

3. **"Certified" is ambiguous and unstable.** Section 2 says a certified answer can be wrong, yet Observation 1(a), Table 9 and Table 10's "Clean answer correct = 100.0" treat certified hops as correct. The reader changes 2.1% of votes on re-reading, so at k=10 roughly one hop in five would see a vote differ if flips are independent; caching hides this. Wrong answers worded differently are not merged into one rival (Table 12 caption), which inflates margins. Fix: define the set, report how many certificates survive a fresh read, describe answer normalisation.

4. **"The defense's own run-time check" (abstract; a third of Table 1).** Check (2) carries no citation, and to my knowledge RobustRAG certifies offline. If (2) is the authors' construction, "certifies the attacker" is measured on a mechanism no published defense ships. RobustRAG's keyword aggregation loses only 31.6/34.5% at k=20 and 13.3% at k=50 (Table 9), with at most ten chunks tested and thresholds unstated. Fix: cite the check or own it, and test keyword and decoding aggregation at m >= k/2.

5. **Retrieval-side evidence is thin (Section 6).** RRF: 3/168, 2/120, 2/243, 1/151. Reranker displacement: 1/250. Live statistics: reordering on 6/180 and 5/147, no answer changed. These are existence proofs given only in prose, with fusion parameters unstated; "breaks the condition outright" overstates them. Only min-max (14/165, 12/112) is a rate. "Full ranking" is undefined for Contriever (exact top 200) and the reranker (top 100), both fixed pools, and lines 387-389 cover one displaced candidate, not m. Bruch et al. (2023) on fusion normalisation is uncited. Fix: one table with intervals, parameters, and curves over pool size and document length.

6. **The repair relocates the problem.** Whoever can add one document can usually add several, and one Wikipedia editor can edit many articles, so "article" is not the attacker's unit by the paper's own argument (lines 424-426). What survives is 9.7/6.7% of questions. Fix: state the guarantee per authenticated publisher and what authentication a deployment needs.

7. **Census validity (Section 7).** The judge is unvalidated ("not yet") and of the reader's model family. The lexical rule's recall is measured against passages the pipeline already found. The near-duplicate row changes nothing, so it does not test independence. The abstract quotes 39.3/26.3, which includes answers from memory; the grounded figures are 25.3/12.0. The "ceiling" is about ten times what is achieved (4.7/2.3). Fix: human labels, recall from an independent candidate source, grounded figures in the abstract.

8. **Sampling and focus.** "First 300 eligible" MuSiQue questions, "eligible" undefined; two-hop only; intervals treat a question's two hops as independent; n changes with k. Three papers share eight pages, many results exist only as number pairs in prose, and Appendices C to I are bare headings. Fix: random sample, clustered intervals, the cuts in Section 9.

## 4. Experimental design checks

- **Table 1.** No intervals; "In top k" is undefined; no 1-chunk or 7-chunk column although the text relies on both; Clean acc. is per question, the rest per hop. "Answer changed" counts ties that output nothing; the targeted effects are 83.8/95.1 and 48.7/56.4. Missing: a common hop subset across k and abstentions per row. Worth checking: 24 to 54% of hops certified at k=10 fall to two chunks, so the correct answer often holds only two or three votes. Show the vote histogram.
- **Figure 1.** Adequate; no interval bands; it restates Observation 1.
- **Table 2.** Intervals given, n small. The 2Wiki drop from 94.5 to 89.1 is three questions. "0 wins" follows from the theorem.
- **Table 3.** Three denominators in one table. The forged-title denominator is missing (apparently 43/180 and 66/147), as are that document's length and how the attacker learns the title.
- **Table 4.** The interval covers question sampling only, not judge or recall error.
- **Table 9.** Add m >= k/2 at k = 20 and 50.
- **Table 10.** The near-duplicate filter leaves 20 to 36% changed by templates, rising from five to ten chunks, so planted chunks survive it. Report how many.
- **Lines 535-541.** The f+1 rule's 13.7/14.0% uses targets drawn first from wrong answers the reader already gives, so an agreeing honest passage exists by construction. On the attacked hops it was 3.6/5.0% and the registered prediction failed (C2-P1); the main text omits this. If check (2) is sound here, its 0.2/0.7% can only be hops whose clean output already was the target. Say so.

## 5. Internal consistency

**Matching** (prose against tables and appendices): 93.2/100.0; 97.0/100.0; 83.8/95.1; 93.6/100.0 at seven chunks; 73.6/89.5; 89.3/84.8; 93.2/99.2; 93.3/98.7; 147/135; 88.7/93.4; 926 as the Table 7 sum; 98.1/99.3; 31.6/34.5; 97.6/89.1; 93 and 96 documents; 90.3 [82.6, 94.8]; 659 = 338+321; 180/180; 23.9/44.9; 14.0 to 9.7 and 18.3 to 6.7; 0.7 to 4.7; 20.1/29.6; 24.4/40.3; 60.7/73.7 as complements of Table 4; 54.7/32.3; 13.7 [11.1, 16.6]; 26.6/9.5; 36 of 46 predictions. No numerical mismatch found.

**Not traceable to any table:** 168/167 blind targets; 332 of 991; 4.2% abstentions; hybrid 93.0/100.0; 11 and 6 exposed hops; every fusion count (3/168, 2/120, 2/243, 1/151, 14/165, 12/112, 236/150); 79.3/77.5; 31.3/39.6% repeated-article votes; 96.3/89.9% recall; 72 and 41 hops.

**Inconsistencies:**
- Table 7 claims "every population" but omits those.
- Line 162 ("does not query ... the reader") against lines 219-221, where targets come from the reader's wrong answers.
- Documents are built for 659 hops, yet lines 536-538 attack 1,200.
- "Reports all of them" against gaps in prediction IDs (T3, C1, B3 to B5).
- T2-P7 "all remaining candidates" against 72 and 41 hops still unread.
- T4-P6 has 100% of chains broken by five chunks at one hop while 93.2% of hops change.
- 4.7/2.3 appears as "Edits, Src." and as "passes under every attack", unexplained.
- The Acknowledgements say the document-writer model is described in Section 5; it is only "a language model".

**Undefined:** "eligible"; "In top k"; "Clean answer correct" (Table 10); "exposed"; "saved word lists"; in Tables 5 and 6, lookahead/plain check, vote/grounded ceiling, attested/robust/undeniable share, nominate then corroborate, exact frontier, T4 hops. The first cross-encoder is unnamed. That pairs are MuSiQue-first is stated only in Table 5's caption.

## 6. Clarity and writing

1. "Counting sources instead of passages restores the guarantee, but only when ... and only when identities cannot be forged." Three conditions and two reasons in one sentence.
2. "...needed for a run-time guarantee that no attacker can block exist for 39.3% and 26.3% of questions." Verb far from its subject; key phrase undefined.
3. "For 168 of the 234 certified MuSiQue hops and 167 of the 243 2Wiki hops at k = 10, the wrong answer was chosen..." Four numbers inside the threat model.
4. "...11 MuSiQue and 6 2WikiMultihopQA hops certified at that depth have a passage exposed like this." Reads as a digit string.
5. "Giving every candidate both scores and scaling them by constants fixed in advance repairs this". A method in fourteen words.
6. "...9.7% and 6.7% ... 11.0% and 7.3% pass this check, and 4.7% and 2.3% pass it under every attack..." Six numbers, three new notions.
7. "Checked on all 1,200 hops, the rule finds 96.3% of the MuSiQue passages..." The scope contradicts itself.
8. "Counting correctly lowers the numbers the field reports." The field never reported these.

Sections 5 to 7 read as a results log: nearly every sentence carries a number pair and little interpretation. On page 1 a newcomer meets "certificate", f, "depth", "run-time check", "hops" and "a guarantee no attacker can block" undefined, and cannot tell which defense, reader or retriever produced 93.2%. The paper needs an overview figure (document, chunks, top ten, votes, check, beside the per-source path) and should carry the Polish-Russian War example through with real clean and attacked vote lists. Appendix A never shows an instantiated chunk.

## 7. Scores

- **Soundness: 3.** The mathematics and arithmetic hold, but oracle queries, a non-deterministic reader, an unvalidated judge and an ambiguous certified set make the empirical claims narrower than stated.
- **Excitement: 3.** A useful framing and good engineering observations; the main measurement is nearly forced and the repair rests on an identity layer left out of scope.
- **Overall: 2.5.** Above a plain resubmit on idea and honesty; below Findings on realism, validation and focus.
- **Confidence: 4.** I checked the proofs and numbers; I could not check the code or the 2026 preprints.

## 8. What would most raise the score

- **First:** rerun Tables 1 and 2 end to end with model-generated sub-queries, an attacker who sees only the original question, two or three standard chunk sizes with overlap, a deterministic open reader, at least 1,000 randomly sampled questions including three and four hops, and EM/F1 beside a concatenated-context baseline.
- **Second:** the retrieval table of weakness 5, on more hops and on a small corpus, with per-source certification defined for two-stage retrieval.
- **Third:** the judge and census validation of weakness 7.

## 9. What to cut or move

Move to the appendix: Theorem 2's proof, the blockable check, "Which row applies", the closed-book and web-search paragraphs, open-weight readers and question-first documents. Shrink the census to one paragraph. Move Tables 5 and 6 to supplementary material, keeping the failed predictions. Trim the related-work catalogue.

## 10. Ethics, anonymity, policy

- **AI use.** Disclosed specifically: the agent wrote and ran all code, built every table and figure, drafted the text, and audited both code and citations. Under ACL's policy on AI assistance this much generated text needs the AC's judgement, and nothing says what a human verified. After three first-run bugs I would require a human check of code and citations. Reader, judge and coding agent share one vendor, so "independent judge" is too strong.
- **Anonymity.** Tables 5 and 6 print repository commit hashes, searchable once the repository is public. No anonymised link is given, so the pre-registration cannot be verified. An Acknowledgements heading should not appear in a review version.
- **Ethics.** Sound: nothing was written to a live index, and the false prose about real people is withheld.
