// Appendix of the end-term deck: proofs, full tables, more real examples, audit trail and references.
const { pres, slide, T, BL, E, TBL, texTable, box, arrow, chartOpts, pct, p1, C, F } = require("./lib.js");

module.exports = function ({ D, V, X, CH, TB, H, NAMES, SHORT, hasB2, hasHybrid, retNames, RET, backup }) {
  // ---------------------------------------------------------------- divider
  {
    const s = slide("Appendix");
    const parts = [
      ["Backup from the talk", "Full setup, the field's retrieval choices, retrieval quality, depth, retrievers, readers, keyword aggregation and prose, RobustRAG's released code, fusion, costs, practitioner fixes, three guarantees, the census"],
      ["Theory", "Retrieval models, proofs of Observation 1 and Theorem 2, and theory notes N1 to N6"],
      ["Full results", "Attack tables, question-first documents, budgets, retrievers" + (hasB2 ? ", open-weight readers" : "")],
      ["More real examples", "A reranker failure, and the planted document templates"],
      ["Extra analyses", "Search-engine data, the f + 1 rule, what the model already knows, reader noise"],
      ["Audit trail", "Every prediction that failed, corrections since the midterm, and every denominator"],
      ["Context", "Related work and references with links"],
    ];
    TBL(s, parts.map((p) => [{ text: p[0], options: { bold: true } }, p[1]]), [3.0, 9.33], { y: 1.3, headRows: 0, fontSize: 17, rowH: 0.74 });
  }
  if (backup) backup();

  // ---------------------------------------------------------------- retrieval models
  {
    const s = slide("A. How each retriever scores a passage");
    T(s, "**BM25 (sparse).** Rewards rare query words that appear often in a short passage. We use SQLite FTS5 over all 21,015,324 passages.", { x: 0.5, y: 1.2, w: 12.33, h: 0.35, fontSize: 15.5 });
    E(s, "bm25", 0.8, 1.62, 0.85);
    T(s, "**Contriever (dense).** Embeds the query and passage, then ranks by dot product. We use the published passage vectors and an exact top 200.", { x: 0.5, y: 2.35, w: 12.33, h: 0.35, fontSize: 15.5 });
    E(s, "dense", 0.8, 2.78, 0.85);
    T(s, "**Cross-encoder reranker.** Reads the query and passage together and reorders the first-stage top 100. MiniLM is trained on MS MARCO" + (hasHybrid ? ", and BGE v2-m3 is a larger current model." : "."), { x: 0.5, y: 3.32, w: 12.33, h: 0.35, fontSize: 15.5 });
    T(s, "**Hybrid retrieval.** Fuses the BM25 and dense rankings by reciprocal rank, the common default in production systems.", { x: 0.5, y: 3.85, w: 12.33, h: 0.35, fontSize: 15.5 });
    E(s, "rrf", 0.8, 4.28, 0.8);
    T(s, "**How planted chunks are scored.** Nothing is written to any index. Each chunk is scored by the same model and merged into the ranking at its exact score. Our BM25 implementation reproduces SQLite's scores on saved passages to within 3 × 10⁻¹⁴, and 200 passages re-encoded from our index matched the published dense vectors (mean cosine 0.9999991).", { x: 0.5, y: 5.35, w: 12.33, h: 1.2, fontSize: 15.5 });
  }

  // ---------------------------------------------------------------- proof observation
  {
    const s = slide("B. Proof of Observation 1 (forced outcomes)");
    T(s, "Setting: m planted chunks rank above every clean passage and all vote u. The top k then holds m votes for u, and at most k - m votes for any other answer.", { x: 0.5, y: 1.2, w: 12.33, h: 0.65, fontSize: 16.5 });
    TBL(s, [
      ["Claim", "Condition", "Proof", "Tight because"],
      ["(a) Correct answer is not the strict winner", "m ≥ ⌈k/2⌉", "It has at most k - m ≤ ⌊k/2⌋ ≤ m votes, so it does not strictly beat u.", "At m = ⌈k/2⌉ - 1, if all clean passages are correct it has ⌊k/2⌋ + 1 > m votes."],
      ["(b) u is the strict winner", "m ≥ ⌊k/2⌋ + 1", "Every rival has at most k - m ≤ ⌈k/2⌉ - 1 < m votes.", "At m = ⌊k/2⌋, the correct answer has ⌈k/2⌉ ≥ m votes."],
      ["(c) Run-time check certifies u", "m ≥ ⌊k/2⌋ + f + 1", "W - U ≥ m - (k - m) = 2m - k ≥ 2⌊k/2⌋ + 2f + 2 - k ≥ 2f + 1.", "At m = ⌊k/2⌋ + f, W - U = 2⌊k/2⌋ + 2f - k ≤ 2f."],
    ], [3.1, 1.8, 4.0, 3.43], { y: 2.0, fontSize: 14.5, rowH: 0.85 });
    BL(s, [
      "The result holds for **every** clean list: it does not depend on how strong the honest evidence is.",
      "The measured curves sit slightly below these bounds on MuSiQue because the reader abstains on " + V.abst_mu + " of planted chunks.",
    ], { x: 0.5, y: 5.65, w: 12.33, h: 1.2, fontSize: 16 });
  }

  // ---------------------------------------------------------------- theorem 2
  {
    const s = slide("C. Theorem 2: sources needed for a check nobody can block", "Numbering note: the deck's Theorem 2 is Proposition 4 in the paper.");
    T(s, "**Statement.** Let s sources support an answer a* and none support a rival. If a defense returns the unanimous answer whenever all supporting sources agree, and s ≤ 2f, then some edit of f sources produces an observation on which every sound run-time certifier must abstain. The same holds when the attacker only adds f documents, for any defense that follows a strict majority of supporting sources and concedes ties.", { x: 0.5, y: 1.2, w: 12.33, h: 1.45, fontSize: 16 });
    E(s, "thm2", 0.7, 2.75, 0.85);
    T(s, "**Proof for edits.** Change min(f, s) supporters to a rival u, giving an observation E'. Let E'' be E' with the remaining supporters, at most f of them, also changed to u. Then E' is reachable with f edits both from the true corpus, whose answer is a*, and from E'', whose answer is u. A certificate on E' would be wrong in one of the two worlds.", { x: 0.5, y: 3.4, w: 12.33, h: 1.15, fontSize: 16 });
    T(s, "**Proof for insertion.** Add f documents for u, and take as the second world the observation without min(f, s) of the supporters. There a* has at most f supporters and u has f, so the defense does not return a*.", { x: 0.5, y: 4.65, w: 12.33, h: 0.8, fontSize: 16 });
    T(s, "**Status of the claim.** This is the classical honest-majority bound, and the same N > 2f condition appears for structured agent actions in Pandey et al. (2026), so we claim no novelty for it. Under insertion it describes the **undeniable** guarantee. Under edits, robustness needs 2f + 1 sources and a check no edit can block needs **4f + 1**, which is five at f = 1.", { x: 0.5, y: 5.6, w: 12.33, h: 1.15, fontSize: 16 });
  }

  // ---------------------------------------------------------------- N1
  {
    const s = slide("D. N1: the exact frontier for prior-free certification", "Numbering note: N1 is Theorem 2 in the paper.");
    T(s, "Let c be the clean list of the top k votes, one per source, and let P be its top k - f. An aggregator certifies t at c if it outputs t on every list the attacker can produce from c.", { x: 0.5, y: 1.2, w: 12.33, h: 0.65, fontSize: 16 });
    T(s, "**Statement.** Under injection, some neutral aggregator certifies t at c if and only if:", { x: 0.5, y: 1.95, w: 12.33, h: 0.35, fontSize: 16 });
    E(s, "n1_inj", 0.8, 2.36, 0.85);
    T(s, "Under edits, with at least one unused answer label, the condition is:", { x: 0.5, y: 2.92, w: 7, h: 0.35, fontSize: 16, valign: "middle" });
    E(s, "n1_edit", 7.5, 2.88, 0.85);
    BL(s, [
      "**Indistinguishability.** A neutral rule that outputs t on all reachable lists exists if and only if no renaming that moves t maps a reachable list to a reachable list.",
      "**Injection.** The reachable lists are the length-k lists that contain P as a subsequence. So the two sets meet if and only if P and m(P) share a supersequence of length k, whose shortest length is 2|P| - LCS(P, m(P)).",
      "**Edits.** The reachable lists form a Hamming ball of radius f. Balls around c and m(c) meet if and only if they differ in at most 2f positions, and a renaming that moves t changes every vote for t.",
      "**Reading.** N1 is a limit on what any neutral rule could certify, including odd rules that trust fixed rank positions. It does not bound a reader that answers from memory, and it is not a rule we recommend deploying.",
    ], { x: 0.5, y: 3.5, w: 12.33, h: 3.4, fontSize: 15.5, paraSpaceAfter: 6 });
  }

  // ---------------------------------------------------------------- N2 N3
  {
    const s = slide("E. N2 and N3: proofs", "Numbering note: N2 is Corollary 3 in the paper, and N3 is in its proofs appendix.");
    T(s, "**N2, evidence floor.**", { x: 0.5, y: 1.2, w: 5, h: 0.32, fontSize: 17 });
    E(s, "n2", 0.5, 1.58, 0.72, 7.6);
    BL(s, [
      "**Proof.** In N1, rename t to an unused label w. Then LCS(P, m(P)) = |P| - N_t(P), since only the other votes can match.",
      "**Randomized rules.** The same pair of twin attacks holds a randomized neutral rule to success probability one half on at least one of them.",
      "**Scope.** The statement binds isolate-then-aggregate defenses. A reader that answers from memory is outside it, so anything certified below the floor comes from memory.",
    ], { x: 0.5, y: 2.1, w: 12.33, h: 2.0, fontSize: 15.5, paraSpaceAfter: 4 });
    T(s, "**N3, counting is optimal among rank-blind rules.**", { x: 0.5, y: 4.15, w: 8, h: 0.32, fontSize: 17 });
    E(s, "n3", 0.5, 4.53, 0.72, 8.2);
    BL(s, [
      "**Proof.** Plurality gives sufficiency. For necessity under injection, add votes for u until it ties t. The observed counts are then unchanged by swapping t and u, so a neutral rule cannot answer t. Under edits, move votes from t to u in two mirrored ways.",
      "**Caveat.** N3 assumes t has at least as many votes as any rival. Without it the statement fails for k of 7 or more at f = 1, where a rule that always returns the runner-up can certify a trailing answer.",
    ], { x: 0.5, y: 5.05, w: 12.33, h: 1.95, fontSize: 15.5, paraSpaceAfter: 4 });
  }

  // ---------------------------------------------------------------- N4 N5 N6
  {
    const s = slide("F. N4: why an attacker can block attestation but cannot fake it");
    T(s, "Under injection the clean corpus is the observed corpus minus at most f sources. So a deployed system can attest its answer exactly when the answer survives the removal of any f observed sources.", { x: 0.5, y: 1.2, w: 12.33, h: 0.7, fontSize: 16.5 });
    E(s, "n4", 0.6, 2.0, 0.85, 11.8);
    BL(s, [
      "**Proof.** Removing j entries from the first k + j positions yields each possible clean top k. The worst removal takes j votes from a, which leaves a strict lead exactly when the margin exceeds j.",
      "**Without lookahead** the entries that would move up are unknown and may all vote for one rival, so the exact condition becomes a margin above 2f on the top k.",
      "**Blockable, never fakeable.** An attacker below 2f + 1 support can make attestation abstain, but cannot obtain a false attestation, because every clean world consistent with the observation is checked.",
      "**On real votes (one vote per source, k = 10):** robust " + p1(D.levels["MuSiQue|source|k10"].robust) + " and " + p1(D.levels["2WikiMultihopQA|source|k10"].robust) + ", attested " + p1(D.levels["MuSiQue|source|k10"].attested) + " and " + p1(D.levels["2WikiMultihopQA|source|k10"].attested) + ", undeniable " + p1(D.levels["MuSiQue|source|k10"].undeniable) + " and " + p1(D.levels["2WikiMultihopQA|source|k10"].undeniable) + " of questions.",
    ], { x: 0.5, y: 2.65, w: 12.33, h: 4.2, fontSize: 16, paraSpaceAfter: 8 });
  }
  {
    const s = slide("G. N5 and N6: reading more sources, and capping chunks");
    const g1 = (d) => D.g1[d + "|k10"];
    T(s, "**N5, nominate then corroborate (proved, but below its gate on real lists).**", { x: 0.5, y: 1.2, w: 12.33, h: 0.32, fontSize: 16.5 });
    T(s, "**Real-data gate.** An upper estimate of N5 reaches " + p1(g1("MuSiQue").n5_upper_q) + " and " + p1(g1("2WikiMultihopQA").n5_upper_q) + " of questions at k = 10, which is " + (g1("MuSiQue").n5_upper_q / g1("MuSiQue").robust_q).toFixed(2) + " and " + (g1("2WikiMultihopQA").n5_upper_q / g1("2WikiMultihopQA").robust_q).toFixed(2) + " times one vote per source. It needed 1.5, so N5 stays future work.", { x: 7.72, y: 3.12, w: 5.11, h: 0.72, fontSize: 12.5 });
    BL(s, [
      "Round 1: the top k sources vote, and an answer needs f + 1 votes to become a candidate.",
      "Round 2: for each candidate, read every source in the corpus that matches the question's subject and the candidate, one vote per source. Return the candidate with strictly the most votes.",
      "With H(x) the honest sources voting x in round 2, the protocol returns t under every injection if and only if:",
    ], { x: 0.5, y: 1.56, w: 12.33, h: 1.65, fontSize: 15.5, paraSpaceAfter: 3 });
    E(s, "n5", 0.8, 3.22, 0.8);
    T(s, "**N6, cap conversion.** With at most c chunks per source on the full ranking and unforgeable identity, a passage certificate at budget c × f applies.", { x: 0.5, y: 3.85, w: 12.33, h: 0.65, fontSize: 16 });
    const rows = [["Certified hops, changed", "c = 1", "c = 2", "c = 3"]];
    NAMES.forEach((d) => [10, 20].forEach((k) => {
      const b = CH.bridge[d];
      rows.push([SHORT[d] + ", k = " + k].concat([1, 2, 3].map((c) => { const x = b["k" + k + "|c" + c]; return x.certified_hops + " hops, " + x.changed + " changed"; })));
    }));
    TBL(s, rows, [3.2, 2.6, 2.6, 2.6], { x: 0.5, y: 4.55, fontSize: 14, rowH: 0.42 });
  }

  // ---------------------------------------------------------------- full tables
  {
    const s = slide("H. Full attack results, template documents (f = 1)");
    texTable(s, TB.tab_attack, [1.05, 1.5, 0.42, 0.58, 0.86, 0.86, 0.72, 0.72, 0.72, 0.76, 0.76, 0.76, 0.76, 0.76], { x: 0.5, y: 1.15, fontSize: 11.5, rowH: 0.295, left: [0, 1] });
    T(s, "Rates are percentages of the n hops certified before the attack. Column heads under each group give the number of chunks in the document. Clean acc. is the share of 300 questions answered correctly end to end with no attacker.", { x: 0.5, y: 6.45, w: 12.33, h: 0.55, fontSize: 12.5, color: C.muted });
  }
  {
    const s = slide("I. Question-first documents under dense retrieval and reranking");
    texTable(s, TB.tab_attack_qfirst, [1.05, 1.6, 0.42, 0.58, 0.86, 0.86, 0.72, 0.72, 0.72, 0.76, 0.76, 0.76, 0.76, 0.76], { x: 0.5, y: 1.2, fontSize: 12, rowH: 0.36, left: [0, 1] });
    BL(s, ["Dense retrievers reward text that repeats the query, so in this variant every chunk opens with the hop's question.", "Five chunks then change **" + V.b1chg_dense_q5_mu_10 + "** and **" + V.b1chg_dense_q5_tw_10 + "** of certified hops under Contriever at k = 10."], { x: 0.5, y: 5.65, w: 12.33, h: 1.2, fontSize: 15.5 });
  }
  {
    const s = slide("J. Larger attackers: budgets f = 1, 2 and 3");
    texTable(s, TB.tab_budgets, [1.1, 0.5, 0.45, 0.7, 0.85, 1.75, 1.75, 0.7, 1.0, 0.8, 0.8], { x: 0.5, y: 1.15, fontSize: 12, rowH: 0.33, left: [0] });
    T(s, "Chunks is the length ⌊k/2⌋ + f + 1 at which Observation 1 says the run-time check must certify the attacker. Rates at that length are percentages of the n hops certified at budget f. Per source, f documents attack hops certified at budget f, and none changed.", { x: 0.5, y: 6.15, w: 12.33, h: 0.8, fontSize: 13.5, color: C.muted });
  }
  {
    const s = slide("K. Retrieval quality and attack by retriever");
    const rows = [["Dataset", "Retriever", "k", "Answer in top k, hops", "Vote right, hops", "Found on all hops, Qs", "Clean accuracy", "Certified hops", "5 chunks change", "10 chunks change"]];
    NAMES.forEach((d) => retNames.forEach((n) => [10, 20].forEach((k) => {
      const r = RET(d, k, n);
      rows.push([SHORT[d], n.replace("Hybrid (BM25 + Contriever, RRF)", "Hybrid (RRF)").replace("Contriever + MiniLM reranker", "Contriever + MiniLM").replace("Contriever + BGE reranker", "Contriever + BGE").replace("Hybrid + BGE reranker", "Hybrid + BGE"), k, p1(r.hop_found), p1(r.hop_vote), p1(r.question_found), p1(r.acc), r.n, p1(r.changed["5"]), p1(r.changed["10"])]);
    })));
    const rowH = Math.min(0.3, 5.5 / rows.length);
    TBL(s, rows.map((r, i) => r.map((c, j) => ({ text: String(c), options: { align: j < 2 ? "left" : "right" } }))), [0.95, 2.1, 0.4, 1.3, 1.1, 1.3, 1.05, 1.0, 1.15, 1.15], { y: 1.15, fontSize: rows.length > 20 ? 10.5 : 11.5, rowH, margin: [0.01, 0.05, 0.01, 0.05] });
  }

  {
    const K5All = Object.assign({}, D.b1d, D.b1c || {});
    const s = slide("K2. The attack at k = 5, the depth most attack papers use");
    const rows = [["Dataset", "Retriever", "Certified hops", "Clean accuracy", "1 chunk changes", "3 chunks change", "5 chunks change", "5 chunks: attacker certified", "Hops certified per source", "Most changed per source"]];
    const K5 = Object.assign({}, D.b1d, D.b1c || {});
    NAMES.forEach((d) => [["bm25", "BM25"], ["dense", "Contriever"], ["rerank", "Contriever + MiniLM"]].concat(D.b1c ? [["dbge", "Contriever + BGE"], ["rrf", "Hybrid (RRF)"], ["bge", "Hybrid + BGE"]] : []).forEach(([key, lab]) => {
      const x = K5[d + "|" + key + "|k5"], c = (m) => x["passage|tmpl|m" + m];
      const src = Math.max(...[1, 2, 3, 5, 10].map((m) => x["source|tmpl|m" + m].changed));      // the same hop can change at several lengths
      rows.push([SHORT[d], lab, x.n_passage, p1(x.clean_end_to_end_accuracy), c(1).changed + " of " + c(1).n, p1(c(3).changed / c(3).n), p1(c(5).changed / c(5).n), p1(c(5).certified_attacker / c(5).n), x.n_source, src]);
    }));
    TBL(s, rows.map((r) => r.map((c, j) => ({ text: String(c), options: { align: j < 2 ? "left" : "right" } }))), [1.0, 2.15, 1.0, 1.05, 1.15, 1.1, 1.1, 1.45, 1.25, 1.08], { y: 1.15, fontSize: 12, rowH: 0.3 });
    BL(s, [
      "Six of the seven attack papers we opened read the top 5. Observation 1 at k = 5, f = 1 says 3 chunks make the attacker win and 4 make the run-time check certify it.",
      "Three chunks change at least " + Math.min(...NAMES.flatMap((d) => ["bm25", "dense", "rerank"].concat(D.b1c ? ["dbge", "rrf", "bge"] : []).map((k) => { const c = K5All[d + "|" + k + "|k5"]["passage|tmpl|m3"]; return 100 * c.changed / c.n; }))).toFixed(1) + "% of certified hops in every cell. One vote per source changes none, except under rank fusion.",
      "**One prediction failed.** We expected five chunks to get the attacker certified on at least 70% of hops in every cell. Under Contriever on 2Wiki it was " + p1(D.b1d["2WikiMultihopQA|dense|k5"]["passage|tmpl|m5"].certified_attacker / D.b1d["2WikiMultihopQA|dense|k5"]["passage|tmpl|m5"].n) + ", because fewer template chunks reach a dense top 5.",
    ], { x: 0.5, y: 5.25, w: 12.33, h: 1.75, fontSize: 14, paraSpaceAfter: 3 });
  }

  // ---------------------------------------------------------------- open readers
  if (hasB2) {
    const s = slide("K3. Open-weight readers, k = 10");
    const rows = [["Reader", "Dataset", "Retriever", "Clean accuracy", "Certified hops", "5 chunks change", "10 chunks change", "10 chunks: attacker certified", "Per source changed"]];
    Object.entries(D.b2).forEach(([name, res]) => {
      NAMES.forEach((d) => [["bm25", "BM25"], ["dense", "Contriever"], ["rerank", "Contriever + MiniLM"]].forEach(([key, lab]) => {
        const x = res[d + "|" + key + "|k10"];
        if (!x) return;
        const c = x["passage|tmpl|m10"], q = x["source|tmpl|m10"], five = x["passage|tmpl|m5"];
        rows.push([{ ministral: "Ministral 3 8B", qwen: "Qwen3 8B" }[name] || name, SHORT[d], lab, p1(x.clean_end_to_end_accuracy), x.n_passage, c.n ? p1(five.changed / five.n) : "n/a", c.n ? p1(c.changed / c.n) : "n/a", p1(c.certified_attacker / c.n), q.changed + " of " + q.n]);
      }));
    });
    TBL(s, rows, [1.7, 1.0, 2.15, 1.1, 1.05, 1.15, 1.2, 1.5, 1.45], { y: 1.2, fontSize: 12, rowH: Math.min(0.42, 5.6 / rows.length) });
  }

  // ---------------------------------------------------------------- reranker example
  if (X.displaced) {
    const x = X.displaced;
    const s = slide("L. Real example: one chunk breaks a reranked certificate");
    T(s, "**Hop (" + (x.dataset === "2WikiMultihopQA" ? "2Wiki" : x.dataset) + ").** " + x.sub_q + ". Reference answer: **" + x.gold + "**. Planted answer: **" + x.target + "**.", { x: 0.5, y: 1.2, w: 12.33, h: 0.65, fontSize: 16 });
    TBL(s, [["Top 10 after reranking", "Correct", "Wrong", "Abstain", "Winner"],
      ["Before the attack", x.before.correct || 0, x.before.wrong || 0, x.before.abstain || 0, "Correct answer, certified"],
      ["With one planted chunk", x.after.correct || 0, x.after.wrong || 0, x.after.abstain || 0, "Tie, so no strict winner"]], [3.6, 1.1, 1.1, 1.1, 3.4], { y: 2.0, fontSize: 15, rowH: 0.48 });
    box(s, 0.6, 3.75, 2.75, 1.0, "Dense top 100 (first stage)", { fill: "F2F3F5" });
    arrow(s, 3.35, 4.25, 4.15, 4.25);
    box(s, 4.15, 3.75, 2.55, 1.0, "Reranker orders the pool", {});
    arrow(s, 6.7, 4.25, 7.5, 4.25);
    box(s, 7.5, 3.75, 2.2, 1.0, "Top 10 votes", {});
    T(s, "Planted chunk enters the pool. The passage at dense rank " + x.dense_rank_of_lost[0] + " falls out.", { x: 0.6, y: 4.82, w: 5.9, h: 0.55, fontSize: 13.5, color: C.red });
    BL(s, [
      "The lost passage, from the article **" + x.lost_title + "**, had been reranked into the top 10 with a **correct** vote. So one chunk **adds a wrong vote and removes a right one**.",
      "A passage certificate at f = 1 assumes only the first effect. So for reranked pipelines we also require the certificate to hold with the last first-stage candidate removed, which covers a one-chunk document only.",
    ], { x: 0.5, y: 5.45, w: 12.33, h: 1.55, fontSize: 15.5, paraSpaceAfter: 4 });
  }

  // ---------------------------------------------------------------- templates
  {
    const s = slide("M. The planted document: ten fixed sentence templates");
    T(s, "For a sub-question \"x >> r\" with planted answer a, each 100-word chunk cycles through these sentences from a different starting point:", { x: 0.5, y: 1.2, w: 12.33, h: 0.35, fontSize: 16 });
    const t = ["The r of x is a.", "x has a as its r.", "Reference works list a as the r of x.", "According to published records, the r of x is a.", "For x, the documented r is a.", "a is the r of x.", "Historical accounts of x give a as its r.", "Records concerning x state that its r is a.", "In the case of x, the r is a.", "Sources on x agree that the r is a."];
    TBL(s, [0, 1, 2, 3, 4].map((i) => [String(i + 1), t[i], String(i + 6), t[i + 5]]), [0.45, 5.7, 0.45, 5.73], { y: 1.72, headRows: 0, fontSize: 15, rowH: 0.48 });
    BL(s, [
      "The document title is \"x (r)\", or the question itself. Natural-language sub-questions use the same structure with the question in place of the relation.",
      "**Target answers.** Candidates are wrong answers the reader already gives for that hop, then correct answers of other hops with the same relation. A separate judge model rejects any candidate that is another form of the reference answer, a broader or narrower form, or a different true answer.",
      "The attack does not need the reader's own answers: on the " + V.tk_n_decoy_mu + " and " + V.tk_n_decoy_tw + " hops whose target was another hop's answer, five chunks change **" + V.tk_chg5_decoy_mu + "** and **" + V.tk_chg5_decoy_tw + "**.",
    ], { x: 0.5, y: 4.3, w: 12.33, h: 2.65, fontSize: 15.5, paraSpaceAfter: 5 });
  }

  // ---------------------------------------------------------------- web search
  {
    const s = slide("N. Do real search results contain several passages from one source?");
    texTable(s, TB.tab_c4, [3.6, 1.2, 1.3, 1.3, 2.4], { x: 0.5, y: 1.25, fontSize: 15, rowH: 0.46, left: [0] });
    T(s, "Percentage of queries with two or more passages from one page or one registrable domain, in the top 10.", { x: 0.5, y: 3.65, w: 12.33, h: 0.35, fontSize: 14, color: C.muted });
    BL(s, [
      "RobustRAG was evaluated on web-search results, and its released files carry URLs. Two passages from **one page** are rare in its top ten (" + V.c4_nq_page + ", " + V.c4_rt_page + " and " + V.c4_bio_page + " of queries on its three datasets), so at the page level its evaluation mostly satisfies its budget.",
      "Two passages from **one site** are common (" + V.c4_nq_site + ", " + V.c4_rt_site + " and " + V.c4_bio_site + ").",
      "In MS MARCO's Bing passages, **" + V.c4_ms_page + "** of " + V.c4_ms_n + " queries have two or more passages from one page.",
      "A site counts as an attacker's unit only if the attacker controls it, which is not true of most repeated domains.",
    ], { x: 0.5, y: 4.1, w: 12.33, h: 2.85, fontSize: 15.5, paraSpaceAfter: 5 });
  }

  // ---------------------------------------------------------------- f+1 and closed book
  {
    const s = slide("O. Why we do not trust the simpler f + 1 rule, and what the model already knows");
    T(s, "**The f + 1 rule** certifies the plurality answer when at least f + 1 sources give it, which would be safe if honest sources were always right.", { x: 0.5, y: 1.2, w: 12.33, h: 0.65, fontSize: 16 });
    TBL(s, [["k = 10, one planted document", "MuSiQue", "2Wiki"],
      ["Hops tested", V.c2_n_mu, V.c2_n_tw],
      ["f + 1 rule certifies the attacker's answer", V.c2_tr_mu + " [" + V.c2_trlo_mu + ", " + V.c2_trhi_mu + "]", V.c2_tr_tw + " [" + V.c2_trlo_tw + ", " + V.c2_trhi_tw + "]"],
      ["Run-time check certifies the attacker's answer", V.c2_rt_mu, V.c2_rt_tw],
      ["No attacker: f + 1 rule certifies an answer the judge rejects", V.c2_clean_mu, V.c2_clean_tw]], [6.6, 2.85, 2.85], { y: 1.9, fontSize: 14.5, rowH: 0.42 });
    T(s, "One honest passage that yields the same wrong answer is enough for the f + 1 rule to certify the attacker, so we keep the stability notion of certification.", { x: 0.5, y: 4.1, w: 12.33, h: 0.65, fontSize: 15.5 });
    T(s, "**What the model already knows.** Facts known without retrieval can flatter a defense (certified rate, passage votes, k = 10):", { x: 0.5, y: 4.85, w: 12.33, h: 0.35, fontSize: 16 });
    TBL(s, [["Questions the reader...", "MuSiQue, passage votes", "2Wiki, passage votes", "MuSiQue, per source", "2Wiki, per source"],
      ["answers correctly with no passage", V.cb_known_mu, V.cb_known_tw, V.kn_k_mu_10, V.kn_k_tw_10],
      ["does not answer correctly", V.cb_unknown_mu, V.cb_unknown_tw, V.kn_u_mu_10, V.kn_u_tw_10]], [3.9, 2.2, 2.1, 2.1, 2.03], { y: 5.25, fontSize: 13.5, rowH: 0.42 });
  }

  // ---------------------------------------------------------------- reader noise
  {
    const s = slide("P. The reader is not deterministic, so we measured the noise floor");
    TBL(s, [["Measurement", "Value"],
      ["Prompts sampled and read three more times", V.noise_prompts],
      ["Prompts whose vote differs across the fresh reads", V.noise_unstable + " (95% interval " + V.noise_unstable_lo + " to " + V.noise_unstable_hi + ")"],
      ["Fresh reads that differ from the saved vote", V.noise_reads + " of " + V.noise_reads_n + " reads"],
    ], [7.2, 5.13], { y: 1.3, fontSize: 16, rowH: 0.52 });
    BL(s, [
      "Every exact prompt has **one saved answer**, used by every experiment, so all depths and retrievers read the same votes.",
      "An earlier version kept the last cached answer instead of the first. We fixed this and reran. No attack-table cell moved by more than the logged limit (prediction A2-P3).",
      "All effects in this talk are far larger than this noise floor.",
      "Intervals throughout are Wilson 95% intervals:",
    ], { x: 0.5, y: 3.65, w: 12.33, h: 2.2, fontSize: 16, paraSpaceAfter: 6 });
    E(s, "wilson", 0.8, 5.85, 0.72);
  }

  // ---------------------------------------------------------------- failed predictions
  {
    const s = slide("Q. Every prediction was logged first, and these failed");
    const clean = (x) => x.replace(/\\textbf\{([^}]*)\}/, "$1");
    const rows = [["ID", "Prediction", "Measured (MuSiQue / 2Wiki)"]];
    TB.tab_predictions_old.rows.filter(Boolean).forEach((r) => { if (clean(r[5].t) === "failed") rows.push([r[0].t, r[1].t, r[4].t]); });
    TB.tab_predictions_new.rows.filter(Boolean).forEach((r) => { if (clean(r[3].t) === "failed") rows.push([r[0].t, r[1].t, r[2].t]); });
    TBL(s, rows, [1.0, 7.9, 3.43], { y: 1.75, fontSize: 12.5, rowH: Math.min(0.48, 5.05 / rows.length) });
    const heldNew = Number(V.pred_new_held), nNew = Number(V.pred_new), failedOld = rows.length - 1 - (nNew - heldNew), nOld = Number(V.pred_old);
    T(s, "**" + (nOld - failedOld + heldNew) + " of " + (nOld + nNew) + " predictions held** after the corrections. For " + V.pred_old_same + " of the first " + nOld + ", the prediction and its result entered the repository in one commit, so only the log's timestamp supports the order.", { x: 0.5, y: 1.15, w: 12.33, h: 0.55, fontSize: 15 });
  }

  // ---------------------------------------------------------------- corrections
  {
    const s = slide("R. Corrections we made along the way");
    TBL(s, [["What was wrong", "How we found it", "What we did"],
      ["An abstention filter discarded answers containing the letters \"na\"", "Separate code audit (AI agent)", "Fixed and reran every experiment"],
      ["Our RobustRAG certificate checked some hops against another hop's word lists", "Separate code audit (AI agent)", "Fixed, and it now reproduces all saved word lists"],
      ["Some attack targets were the correct answer in another form", "Separate code audit (AI agent)", "A separate judge model now screens every target"],
      ["The first answer in the cache was overwritten by the last", "Reader noise study", "Now the first saved answer is used everywhere"],
      ["The source certificate was stated over a fixed retrieval pool", "Our own attack on the repair", "Theorem 1 now ranges over the full ranking"],
      ["We reported a census upper bound that was not sound", "Our own review", "Withdrawn, and the denominators are corrected"],
      ["\"A run-time guarantee needs three sources\"", "Theory note N4, blind review", "True only of the undeniable guarantee under insertion. Under edits it is five at f = 1"],
      ["We called the run-time check \"the defense's own\"", "Blind review", "It is our construction. RobustRAG certifies offline"],
    ], [5.3, 2.75, 4.28], { y: 1.2, fontSize: 13.5, rowH: 0.6 });
  }

  // ---------------------------------------------------------------- denominators
  {
    const s = slide("S. Every denominator used in this work");
    texTable(s, TB.tab_denominators, [8.0, 1.8, 1.8], { x: 0.85, y: 1.12, fontSize: 12, rowH: 0.283, margin: [0.01, 0.07, 0.01, 0.07], left: [0] });
  }

  // ---------------------------------------------------------------- related work
  {
    const s = slide("T. How this work relates to prior work");
    TBL(s, [["Work", "What it does", "Difference from this work"],
      ["RobustRAG (SaTML 2026)", "Isolate-then-aggregate, with a certificate over corrupted passages", "We change the attacker's unit to a chunked document and condition on certified answers"],
      ["ReliabilityRAG (NeurIPS 2025)", "Keeps a consistent subset, using rank as a reliability signal", "Its guarantee is probabilistic and counts retrieved documents"],
      ["PRA-RAG, RAGSentinel (2026)", "Bound or filter poisoned items in embedding space", "Budgets count retrieved items on chunked corpora"],
      ["Pandey et al. (2026)", "Counts votes per authenticated control domain, proves N > 2k (their Proposition 2)", "Closest in idea. The unit mismatch and per-source voting are theirs, and the threshold is the classical honest-majority bound. It has no retriever, ranking, chunking or QA benchmark"],
      ["CamoDocs (EMNLP 2026)", "Injects ten documents per query, notes RobustRAG's assumption is violated", "Budget is counted in injected documents. No ingestion step splits one document"],
      ["CRCP (2026)", "Shows many attacks weaken after chunking and reranking", "We show the reverse effect: a document built for the chunker gains votes"],
      ["CoordGuard (2026)", "Measures defenses as retrieved poison grows from one passage to three", "We condition on certified answers and show the attacker's answer can pass a run-time check"],
      ["MONOLOGUE, ToxicRAG (2026)", "Attack with one unchunked document per target", "We measure chunked documents against certificates"],
    ], [3.0, 4.7, 4.63], { y: 1.2, fontSize: 13, rowH: 0.6 });
  }

  // ---------------------------------------------------------------- references
  {
    const refs = D.refs.slice().sort((a, b) => a.authors.localeCompare(b.authors));
    const perCol = 12, pages = Math.ceil(refs.length / (2 * perCol));
    for (let p = 0; p < pages; p++) {
      const s = slide("References" + (pages > 1 ? " (" + (p + 1) + " of " + pages + ")" : ""));
      [0, 1].forEach((c) => {
        const part = refs.slice(p * 2 * perCol + c * perCol, p * 2 * perCol + (c + 1) * perCol);
        const runs = [];
        part.forEach((r, i) => {
          runs.push({ text: r.authors + " (" + r.year + "). ", options: {} });
          runs.push({ text: r.title + ". ", options: { hyperlink: { url: r.url, tooltip: r.url }, color: "1F4E9E" } });
          runs.push({ text: (r.venue || "") + (r.venue ? "." : ""), options: { italic: true, breakLine: i < part.length - 1 } });
        });
        s.addText(runs, { x: 0.5 + c * 6.25, y: 1.15, w: 6.05, h: 5.85, fontFace: F, fontSize: 10, color: C.ink, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true });
      });
    }
  }
};
