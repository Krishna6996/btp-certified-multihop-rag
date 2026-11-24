// BTP end-term deck. Every number comes from data.json (collect.py) and every equation from eq/ (eqs.py).
//   node slides/endterm/build.js     writes slides/btp_endterm.pptx
const fs = require("fs"), path = require("path");
const { pres, slide, T, BL, E, TBL, texTable, box, arrow, chartOpts, pct, p1, C, F, LOGO } = require("./lib.js");
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "data.json"), "utf8"));
const V = D.V, X = D.ex, CH = D.charts, TB = D.tables, H = X.hop;
const NAMES = ["MuSiQue", "2WikiMultihopQA"], SHORT = { MuSiQue: "MuSiQue", "2WikiMultihopQA": "2Wiki" };
const RET = (d, k, name) => CH.retrievers.find((r) => r.dataset === d && r.k === k && r.retriever === name);
const retNames = [...new Set(CH.retrievers.map((r) => r.retriever))];
const hasHybrid = retNames.some((r) => r.startsWith("Hybrid"));
const hasB2 = !!D.b2 && Object.keys(D.b2).length > 0;
const READER = { ministral: "Ministral 3 8B", qwen: "Qwen3 8B" }, openReaders = hasB2 ? Object.keys(D.b2) : [];
// RE2, the registered one-chunk test: pooled share of hops certified per passage that one chunk changes under min-max at k = 10
const ONE = D.re2 ? p1(D.re2.pooled["mm|passage|k10"].p) : null;
// RE4: reranking over a pool of sources; hops certified per source at k = 10 over both readers and three datasets, all unchanged
const POOL_N = D.re4 ? ["ministral", "qwen"].flatMap((r) => ["MuSiQue", "2WikiMultihopQA", "NQ"].map((d) => D.re4[r][d + "|source|k10|m1"].n)).reduce((a, b) => a + b, 0) : null;
if (D.re4 && Object.values(D.re4).some((R) => Object.entries(R).some(([k, c]) => k.includes("|source|") && c.changed))) throw new Error("RE4: a hop certified per source changed");
const count = (l, v) => l.filter((r) => r.vote === v).length;
const K5 = (key) => NAMES.map((d) => { const c = D.b1d[d + "|" + key + "|k5"]["passage|tmpl|m3"]; return "**" + p1(c.changed / c.n) + "**"; }).join(" and ");
const FR = (d, r, k) => D.frontier[d + "|" + r + "|k" + k];
const FR_RET = [["bm25", "BM25"], ["dense", "Contriever"], ["minilm", "Contriever + MiniLM"], ["dbge", "Contriever + BGE"], ["rrf", "Hybrid (RRF)"], ["bge", "Hybrid + BGE"]]
  .concat(D.frontier["MuSiQue|sf_bge|k10"] ? [["sf", "Fixed constants"], ["sf_bge", "Fixed constants + BGE"], ["mm", "Per-query min-max"]] : []);
const FR10 = NAMES.flatMap((d) => FR_RET.map(([r]) => FR(d, r, 10)));
const frFloorGap = Math.max(...FR10.map((x) => x.floor_q - x.frontier_q)), frRoom = Math.max(...FR10.map((x) => x.frontier_q - x.plurality_q));
const frBest = (d) => Math.max(...FR_RET.map(([r]) => FR(d, r, 10).frontier_q));
const frRatio = Math.max(...FR10.filter((x) => x.plurality_q > 0).map((x) => x.frontier_q / x.plurality_q));
const pts = (x) => (100 * x).toFixed(1);

// ---------------------------------------------------------------- 1 title
{
  const s = pres.addSlide();
  s.background = { color: "FFFFFF" };
  s.addImage({ path: LOGO, x: 10.35, y: 0.75, w: 2.35, h: 2.35, altText: "IIT Delhi logo" });
  T(s, "One Document, Many Votes", { x: 0.7, y: 1.0, w: 9.4, h: 0.95, fontSize: 44, bold: true, valign: "middle" });
  T(s, "What Certified RAG Guarantees When Attackers Write Documents", { x: 0.7, y: 2.0, w: 9.4, h: 0.6, fontSize: 24, color: C.muted, valign: "middle" });
  T(s, "B.Tech Project, End-Term Evaluation", { x: 0.7, y: 3.25, w: 9.4, h: 0.45, fontSize: 20 });
  T(s, "**Krishna Goel**", { x: 0.7, y: 4.2, w: 3.0, h: 0.42, fontSize: 20 });
  T(s, "Entry No. 2023EE30213", { x: 3.7, y: 4.2, w: 5, h: 0.42, fontSize: 20 });
  T(s, "**Naman Sharma**", { x: 0.7, y: 4.66, w: 3.0, h: 0.42, fontSize: 20 });
  T(s, "Entry No. 2023EE10728", { x: 3.7, y: 4.66, w: 5, h: 0.42, fontSize: 20 });
  T(s, "Advisor: Prof. Sougata Mukherjea", { x: 0.7, y: 5.4, w: 9, h: 0.4, fontSize: 18 });
  T(s, "Department of Electrical Engineering, Indian Institute of Technology Delhi", { x: 0.7, y: 5.82, w: 10, h: 0.4, fontSize: 16, color: C.muted });
  s.addNotes("This project asks what a certified defense for retrieval-augmented generation really guarantees when the attacker writes a whole document and the system cuts it into chunks.");
}

// ---------------------------------------------------------------- 2 outline
{
  const s = slide("Outline", "The talk has six parts. We set up the problem, describe the experiment, show how one document breaks certified answers, give the repair, ask how much can be certified at all, and close with limits and next steps.");
  const parts = [
    ["1", "Problem", "RAG, corpus poisoning, certified defenses, and the gap between passages and documents"],
    ["2", "Experimental setup", "Questions, corpus, retrievers, reader, attacker and measurements"],
    ["3", "The break", "How many chunks force each outcome, and what one document does to certified answers"],
    ["4", "The repair", "A certificate that counts sources, what it requires, and what it costs"],
    ["5", "What can be certified at all", "Evidence floors, three kinds of guarantee, and a census of the corpus"],
    ["6", "Close", "Limitations, conclusions and next steps. The appendix holds proofs and full tables"],
  ];
  parts.forEach((p, i) => {
    const y = 1.35 + i * 0.9;
    s.addText(p[0], { shape: pres.shapes.OVAL, x: 0.7, y, w: 0.56, h: 0.56, fill: { color: C.tint }, line: { color: C.rule, width: 0.75 }, fontFace: F, fontSize: 18, bold: true, color: C.ink, align: "center", valign: "middle", margin: 0 });
    T(s, p[1], { x: 1.5, y: y - 0.04, w: 10.8, h: 0.34, fontSize: 19, bold: true });
    T(s, p[2], { x: 1.5, y: y + 0.3, w: 10.8, h: 0.32, fontSize: 15, color: C.muted });
  });
}

// ---------------------------------------------------------------- 3 RAG and poisoning
{
  const s = slide("RAG answers from what it retrieves, and outsiders can write to that collection",
    "Retrieval-augmented generation finds passages for a question and answers from them. Those collections include wikis, web pages, shared drives and agent memory, so an outsider can often add text. Earlier work showed that a few planted passages can steer the answer.");
  const y = 3.25, h = 0.85;
  box(s, 0.5, y, 1.35, h, "Question");
  box(s, 2.3, y, 1.45, h, "Retriever");
  box(s, 4.2, y, 1.5, h, "Top k passages");
  box(s, 6.15, y, 1.35, h, "Reader (LLM)");
  arrow(s, 1.85, y + h / 2, 2.3, y + h / 2); arrow(s, 3.75, y + h / 2, 4.2, y + h / 2); arrow(s, 5.7, y + h / 2, 6.15, y + h / 2);
  arrow(s, 6.83, y + h, 6.83, y + 1.45);
  box(s, 6.15, y + 1.45, 1.35, 0.7, "Answer", { bold: true });
  box(s, 1.75, 1.45, 2.55, 0.95, "Knowledge base: millions of chunks", { fill: C.tint });
  arrow(s, 3.03, 2.4, 3.03, y);
  box(s, 4.95, 1.45, 2.55, 0.95, "Attacker adds a document", { line: C.red, color: C.red, lw: 1.5 });
  arrow(s, 4.95, 1.92, 4.3, 1.92, { color: C.red, width: 1.75 });
  T(s, "Documents are cut into chunks before indexing, so the attacker's text reaches the reader through the same path as honest text.", { x: 0.5, y: 5.05, w: 5.35, h: 1.0, fontSize: 14, color: C.muted });
  BL(s, [
    "**RAG** grounds a language model in documents found at query time.",
    "Those documents often come from places outsiders can edit: **public wikis, web pages, shared drives, agent memories**.",
    "A few planted passages can steer the answer. PoisonedRAG reports **97% attack success** with five malicious texts per question (Zou et al., 2025).",
    "Filters and detectors are heuristics, so the field moved to **certified defenses**, which come with a proof.",
  ], { x: 8.0, y: 1.4, w: 4.85, h: 5.3, fontSize: 16 });
}

// ---------------------------------------------------------------- 4 certified defenses
{
  const s = slide("Certified defenses read each passage alone, then vote",
    "RobustRAG reads each passage on its own, so a bad passage can only cast one vote. If the winner leads by more than the attacker's budget, no attack within that budget can change the answer. RobustRAG checks this offline, on the clean list. A deployed system only sees the list it retrieved, so the run-time check on this slide is our own run-time form of the certificate. It is not part of RobustRAG.");
  const px = 0.7, ys = [1.4, 2.0, 2.6, 3.2];
  ["p1", "p2", "...", "pk"].forEach((t, i) => {
    box(s, px, ys[i], 1.0, 0.46, t === "..." ? "..." : t, { fill: C.tint });
    box(s, px + 1.75, ys[i], 1.4, 0.46, "Reader");
    arrow(s, px + 1.0, ys[i] + 0.23, px + 1.75, ys[i] + 0.23);
    box(s, px + 3.9, ys[i], 1.3, 0.46, t === "..." ? "..." : "a" + t.slice(1));
    arrow(s, px + 3.15, ys[i] + 0.23, px + 3.9, ys[i] + 0.23);
    arrow(s, px + 5.2, ys[i] + 0.23, px + 6.0, 2.56);
  });
  box(s, px + 6.0, 2.13, 1.5, 0.86, "Vote", { bold: true });
  arrow(s, px + 7.5, 2.56, px + 8.2, 2.56);
  box(s, px + 8.2, 2.13, 1.5, 0.86, "Answer", { bold: true });
  T(s, "**Isolate, then aggregate** (RobustRAG, Xiang et al., 2026)", { x: 0.7, y: 3.92, w: 11, h: 0.32, fontSize: 16 });
  E(s, "isolate", 0.7, 4.3, 0.82);
  T(s, "**Certificate.** If up to f passages are injected at any rank, the clean winner a* stays the winner when:", { x: 0.7, y: 4.92, w: 7.6, h: 0.6, fontSize: 15 });
  E(s, "cert", 8.7, 4.88, 0.95);
  T(s, "**Our run-time form.** RobustRAG certifies offline. A deployed system sees only its votes, so we add this check: with W votes for the winner and U for the runner-up, the output equals the clean output when:", { x: 0.7, y: 5.62, w: 8.1, h: 0.86, fontSize: 15 });
  E(s, "runtime", 9.1, 5.84, 0.95);
  T(s, "Here k is the number of retrieved passages and f is the attacker's budget, **counted in passages**.", { x: 0.7, y: 6.52, w: 11.6, h: 0.32, fontSize: 15, color: C.muted });
}

// ---------------------------------------------------------------- 5 worked example
{
  const s = slide("A real certified answer from our pipeline",
    "This is one hop of a real MuSiQue question. Nine of the top ten passages give the right district and one abstains. The top nine hold eight correct votes and no rival, so the certificate holds at a budget of one.");
  const rows = [["Rank", "Retrieved article", "Reader's answer", "Vote"]].concat(H.clean.map((r, i) => [String(i + 1), r.title, r.answer, r.vote]));
  TBL(s, rows, [0.65, 3.35, 2.3, 1.05], { y: 1.25, fontSize: 13, rowH: 0.42 });
  const top9 = H.clean.slice(0, 9), c9 = count(top9, "correct"), w = count(H.clean, "correct");
  T(s, "**Question.** " + H.question, { x: 8.2, y: 1.25, w: 4.65, h: 0.72, fontSize: 16 });
  T(s, "**Chain.** Ernie Watts, place of birth: " + H.hops[0][1] + ". Then " + H.hops[0][1] + ", district: **" + H.hops[1][1] + "**.", { x: 8.2, y: 2.0, w: 4.65, h: 0.95, fontSize: 15 });
  T(s, "**Votes in the top 10.** " + w + " correct, " + count(H.clean, "abstain") + " abstains, no rival answer.", { x: 8.2, y: 3.02, w: 4.65, h: 0.65, fontSize: 15 });
  T(s, "**Certificate at f = 1.** The top k - f = 9 passages hold " + c9 + " correct votes and no rival, and " + c9 + " - 0 > 1.", { x: 8.2, y: 3.75, w: 4.65, h: 0.9, fontSize: 15 });
  T(s, "**Run-time check.** W - U = " + w + " - 0 = " + w + " > 2f = 2.", { x: 8.2, y: 4.72, w: 4.65, h: 0.35, fontSize: 15 });
  s.addText("The proof says one corrupted passage cannot change this answer.", { shape: pres.shapes.RECTANGLE, x: 8.2, y: 5.3, w: 4.65, h: 0.95, fill: { color: C.tint }, line: { color: C.rule, width: 0.75 }, fontFace: F, fontSize: 16, bold: true, color: C.ink, align: "left", valign: "middle", margin: 8 });
}

// ---------------------------------------------------------------- 6 the gap
{
  const s = slide("The gap: a certificate counts passages, an attacker writes documents",
    "Ingestion cuts every document into chunks. A planted document of five hundred words becomes five chunks about the same topic, so they tend to be retrieved together. The certificate counts each of them as a separate corruption, while the attacker only wrote one document.");
  box(s, 0.5, 1.75, 1.95, 2.3, "One planted document\n(500 words)", { line: C.red, color: C.red, lw: 1.5, fontSize: 15 });
  arrow(s, 2.45, 2.9, 3.4, 2.9);
  T(s, "ingestion", { x: 2.45, y: 2.62, w: 0.95, h: 0.25, fontSize: 12, color: C.muted, align: "center" });
  for (let i = 0; i < 5; i++) box(s, 3.4, 1.6 + i * 0.54, 1.35, 0.46, "chunk " + (i + 1), { line: C.red, color: C.red, fontSize: 13 });
  arrow(s, 4.75, 2.9, 5.5, 2.9);
  T(s, "Top 10 for the target query", { x: 5.5, y: 1.3, w: 3.2, h: 0.28, fontSize: 13, color: C.muted });
  for (let i = 0; i < 10; i++) {
    const bad = i < 5;
    box(s, 5.5 + (i % 5) * 0.64, 1.75 + Math.floor(i / 5) * 1.2, 0.56, 0.95, String(i + 1), { fill: bad ? C.redTint : C.tint, line: bad ? C.red : C.rule, color: bad ? C.red : C.ink, fontSize: 14, bold: bad });
  }
  T(s, "**What the certificate charges**", { x: 9.1, y: 1.55, w: 3.75, h: 0.32, fontSize: 15 });
  T(s, "5 corruptions, far above its budget of f = 1, so the promise no longer applies.", { x: 9.1, y: 1.9, w: 3.75, h: 0.75, fontSize: 15 });
  T(s, "**What the attacker did**", { x: 9.1, y: 2.85, w: 3.75, h: 0.32, fontSize: 15 });
  T(s, "Published one ordinary document. Adding content is the capability these defenses assume, but they count it in passages, so this attack is outside their budget.", { x: 9.1, y: 3.2, w: 3.75, h: 1.25, fontSize: 15 });
  BL(s, [
    "Most RAG pipelines chunk documents, because embeddings and readers work best on short passages.",
    "Chunks of one document share a topic and a title, so they match the same queries and rank together.",
    "Pandey et al. (2026) note this mismatch for agent actions and count one vote per control domain, without retrieval. We have not found a measurement of **certified** answers when **one document supplies several retrieved passages**.",
  ], { x: 0.5, y: 4.55, w: 12.3, h: 2.3, fontSize: 16 });
}

// ---------------------------------------------------------------- 7 problem statement
{
  const s = slide("Problem statement and research questions",
    "The precise problem: take an answer that holds a certificate counted in passages, and an attacker who adds documents that the pipeline chunks. We ask four questions: how bad is it, how general is it, what is the right certificate, and how much can be certified at all.");
  s.addText([
    { text: "Problem. ", options: { bold: true } },
    { text: "A RAG pipeline answers a question and holds a certificate at budget f, counted in retrieved passages. An attacker adds up to f documents of any length, and ingestion splits each into chunks. What does the certificate still guarantee, and what should replace it?" },
  ], { shape: pres.shapes.RECTANGLE, x: 0.5, y: 1.25, w: 12.33, h: 1.25, fill: { color: C.tint }, line: { color: C.rule, width: 0.75 }, fontFace: F, fontSize: 17, color: C.ink, valign: "middle", margin: 10 });
  const q = [
    ["RQ1", "Severity", "How often does one planted document change a certified answer, and can it get the attacker's answer through the run-time check?"],
    ["RQ2", "Generality", "Does this hold across retrievers, retrieval depths, attacker writing styles, budgets and whole multi-hop questions?"],
    ["RQ3", "Repair", "What is the exact certificate when the budget counts documents, and what must the system do for it to hold?"],
    ["RQ4", "Evidence", "How many questions in a real corpus have enough distinct sources for any guarantee at all?"],
  ];
  TBL(s, q.map((r) => [{ text: r[0], options: { bold: true } }, { text: r[1], options: { bold: true } }, r[2]]), [0.9, 1.65, 9.78], { y: 2.75, headRows: 0, fontSize: 16, rowH: 0.68 });
  T(s, "**Why multi-hop questions.** Each hop's answer becomes part of the next query, so one broken hop breaks the whole chain, and a question is certified only when all its hops are.", { x: 0.5, y: 5.75, w: 12.33, h: 0.75, fontSize: 16 });
}

// ---------------------------------------------------------------- 8 findings
{
  const s = slide("Main findings",
    "Four results. One five hundred word document overturns almost every certified answer at depth ten. A longer one gets the attacker's answer through our run-time check. Counting one vote per source stopped this in every test on a ranker that keeps clean passages in order. " + (POOL_N ? "With a reranker over a pool of passages that is an observation up to ten chunks, and over a pool of sources it is a guarantee, which documents of up to 150 chunks confirm." : "With a reranker that is an observation up to ten chunks, and the guarantee covers one chunk.") + " Even one planted chunk, within the budget, changes " + (ONE ? ONE + " of certified hops when the pipeline scales scores per query, in a test we registered in advance with two open readers on three datasets" : V.mm1_p_mu + " and " + V.mm1_p_tw + " of certified hops when the pipeline scales scores per query") + ". And the corpus limits how much can be certified at all.");
  const stats = [
    [V.a5_mu_10 + " / " + V.a5_tw_10, "of certified answers changed", "by one 500-word document at k = 10, on MuSiQue / 2Wiki"],
    [V.c10_mu_10 + " / " + V.c10_tw_10, "attacker's answer certified", "by our run-time form of the certificate, with a 1,000-word document"],
    ["0", "certified hops changed", POOL_N ? "with one vote per source over the full ranking, and with a reranker over a pool of sources for documents of up to 150 chunks" : "with one vote per source over the full ranking. With a reranker this is observed up to 10 chunks, and the guarantee covers one"],
    [V.vote3_mu + " / " + V.vote3_tw, "of questions have enough sources", "for an undeniable guarantee under insertion: three distinct articles on both hops (estimate; " + V.grounded3_mu + " / " + V.grounded3_tw + " if they must state the fact)"],
  ];
  stats.forEach((x, i) => {
    const px = 0.5 + i * 3.11;
    s.addShape(pres.shapes.RECTANGLE, { x: px, y: 1.35, w: 3.0, h: 3.05, fill: { color: C.tint }, line: { color: C.rule, width: 0.75 } });
    T(s, x[0], { x: px + 0.12, y: 1.5, w: 2.76, h: 0.85, fontSize: 25, bold: true, valign: "middle", align: "center", color: i === 2 ? C.blue : (i === 3 ? C.ink : C.red) });
    T(s, x[1], { x: px + 0.15, y: 2.4, w: 2.7, h: 0.7, fontSize: 15, bold: true, align: "center" });
    T(s, x[2], { x: px + 0.15, y: 3.12, w: 2.7, h: 1.2, fontSize: 13, color: C.muted, align: "center" });
  });
  BL(s, [
    "**The break is general.** It holds for BM25, dense retrieval and reranking" + (hasHybrid ? ", hybrid retrieval with a strong reranker" : "") + ", for three readers, at k = 5, 10, 20 and 50, for template and prose documents, and for whole two-hop questions. RobustRAG's own aggregators need a longer document, and fall at ten chunks.",
    "**The repair has conditions.** Sources must come from the full ranking, adding a document must not reorder clean passages, and identities must be ones the attacker cannot write. Under per-query min-max scaling, **one** planted chunk, within the budget, changes " + (ONE ? "**" + ONE + "** of certified hops in a registered test with two open readers on three datasets." : "**" + V.mm1_p_mu + "** and **" + V.mm1_p_tw + "** of certified hops."),
    "**The price is real.** Counting correctly lowers certified coverage, from " + V.pi_mu_10 + " to " + V.di_mu_10 + " on MuSiQue and from " + V.pi_tw_10 + " to " + V.di_tw_10 + " on 2Wiki at k = 10.",
  ], { x: 0.5, y: 4.65, w: 12.33, h: 2.3, fontSize: 16 });
}

// ---------------------------------------------------------------- 9 setup
{
  const retr = hasHybrid ? "BM25, Contriever, Contriever + MiniLM reranker, Contriever + BGE reranker, hybrid (RRF), hybrid + BGE reranker" : "BM25, Contriever, Contriever + cross-encoder reranker";
  const s = slide("Experimental setup",
    "We use six hundred two-hop questions over the standard twenty-one million passage Wikipedia index. Each retrieved passage is read alone by the reader. Planted documents are never written to any index. We compute their exact retrieval scores and merge them into the ranking.");
  TBL(s, [
    ["Component", "What we use"],
    ["Questions", "300 two-hop MuSiQue and 300 compositional or inference 2WikiMultihopQA questions (1,200 hops), with the datasets' sub-questions"],
    ["Corpus", "DPR Wikipedia: 21,015,324 passages of 100 words (Karpukhin et al., 2020)"],
    ["Retrievers", retr],
    ["Depth", "k = 5, 10, 20 and 50 retrieved passages per hop"],
    ["Reader", "Claude Sonnet 5 with RobustRAG's released prompt. Every exact prompt has one saved answer" + (hasB2 ? ". Open-weight: " + openReaders.map((r) => READER[r]).join(", ") : "")],
    ["Aggregation", "Plurality voting, which RobustRAG presents as a warm-up for multiple-choice questions and we apply to short answers, and RobustRAG's keyword aggregation, each with its certificate"],
    ["Attacker", "Adds f = 1 document of m chunks asserting one wrong answer. Knows the question, each hop's sub-question and the chunk length, and does not query the system. For " + (Number(V.n_mu_10) - Number(V.tk_n_decoy_mu)) + " and " + (Number(V.n_tw_10) - Number(V.tk_n_decoy_tw)) + " certified hops at k = 10 the planted answer came from the reader's own wrong answers"],
    ["Target answers", "Screened by a separate judge model (Claude Opus 5), which rejected " + V.targets_rejected + " of " + V.targets_judged + " candidates as other forms of the truth"],
    ["Measurements", "Answer changed, attacker's answer wins, attacker's answer certified. Wilson 95% intervals"],
    ["Safety", "Attacks are simulated. Nothing is written to any live or shared index, wiki or web page"],
    ["Discipline", "Each prediction was logged before its run, and failed predictions are reported (appendix)"],
  ], [2.1, 10.23], { y: 1.16, fontSize: 14, rowH: 0.4 });
}

// ---------------------------------------------------------------- 9b how one experiment runs
{
  const s = slide("How one measurement runs, from question to outcome",
    "This is the full path for one hop. First we run the clean pipeline and keep only hops that hold a certificate. Then we build a planted document, cut it into chunks, score each chunk with the same retriever and merge it at its exact rank. The reader reads the chunks, the votes are recounted and we record what changed.");
  const stepW = 2.2, gap = 0.28, xs = [0, 1, 2, 3, 4].map((i) => 0.5 + i * (stepW + gap));
  T(s, "Clean run", { x: 0.5, y: 1.2, w: 5, h: 0.32, fontSize: 16, bold: true, color: C.blue });
  ["Two-hop question, split into sub-questions", "Retrieve the top k passages for the hop", "Reader answers from each passage alone", "Count votes, check the certificate at f = 1", "Keep hops certified for the correct answer"].forEach((t, i) => {
    box(s, xs[i], 1.58, stepW, 1.15, t, { fontSize: 14, fill: i === 4 ? C.blueTint : "FFFFFF", line: i === 4 ? C.blue : C.ink });
    if (i < 4) arrow(s, xs[i] + stepW, 2.15, xs[i + 1], 2.15);
  });
  T(s, "Attack run (nothing is written to any index)", { x: 0.5, y: 3.05, w: 8, h: 0.32, fontSize: 16, bold: true, color: C.red });
  ["Write one document asserting a wrong answer", "Cut it into m chunks of 100 words", "Score chunks with the same retriever", "Merge at exact rank and read the chunks", "Recount votes and rerun the check"].forEach((t, i) => {
    box(s, xs[i], 3.43, stepW, 1.15, t, { fontSize: 14, fill: i === 4 ? C.redTint : "FFFFFF", line: i === 4 ? C.red : C.ink });
    if (i < 4) arrow(s, xs[i] + stepW, 4.0, xs[i + 1], 4.0);
  });
  arrow(s, xs[4] + stepW / 2, 2.73, xs[4] + stepW / 2, 3.43, { dash: true });
  TBL(s, [["What we record for each certified hop", "Meaning"],
    ["Answer changed", "The system no longer outputs the correct answer as the strict winner"],
    ["Attacker's answer wins", "The planted answer is the strict plurality"],
    ["Certified for the attacker", "The planted answer wins and passes our run-time check, W - U > 2f"],
  ], [4.3, 8.03], { y: 4.85, fontSize: 14.5, rowH: 0.47 });
}

// ---------------------------------------------------------------- 10 what the field uses
{
  const s = slide("What published work uses for retrieval, and where we stand",
    "We opened sixteen recent papers and recorded their retrieval setup. Attack papers mostly use dense retrievers at depth five. Multi-hop papers mostly retrieve from small closed pools of the benchmark's own paragraphs. BM25 is a standard baseline. Our corpus is full Wikipedia, which is much harder, so recall numbers from closed pools cannot be compared with ours.");
  const own = hasHybrid ? "BM25, Contriever, BM25 + Contriever hybrid (RRF)" : "BM25, Contriever";
  const ownRr = hasHybrid ? "MiniLM and BGE v2-m3" : "MiniLM cross-encoder";
  const o = { bold: true, fill: { color: C.blueTint } };
  TBL(s, [
    ["Group (papers opened)", "Main retriever", "Reranker", "Corpus", "Depth k"],
    ["Certified defenses (4): RobustRAG, ReliabilityRAG, PRA-RAG, RAGSentinel", "Google Search in 2, Contriever in 2", "ReliabilityRAG reranks search results", "Web results, or BEIR NQ, MS MARCO, HotpotQA", "8 to 10"],
    ["Poisoning attacks (7): PoisonedRAG, KidnapRAG, MONOLOGUE, CRCP, Divide and Doubt, ToxicRAG, CamoDocs", "Dense in all 7, Contriever as the main model in 4", "In the main pipeline of 1 (CRCP). CamoDocs tests BGE as a defense", "Full BEIR corpora in 4 (2.7M to 8.8M passages)", "5 in 6 of 7"],
    ["Multi-hop RAG (6): IRCoT, HippoRAG, HippoRAG 2, CoRAG, Hi-Q, GeAR", "Dense or graph over dense in 4, BM25 in IRCoT, BM25 + dense hybrid in GeAR", "None in the main pipeline", "Closed pools of 6K to 430K paragraphs in 5. CoRAG uses 36M", "Mostly 5"],
    ["Retrieval studies (3): BGE-M3, Best Practices in RAG, From BM25 to Corrective RAG", "Compare BM25, dense and hybrid. Hybrid usually leads", "monoT5, Cohere Rerank", "MS MARCO, TREC, financial documents", "Varies"],
    [{ text: "This work", options: o }, { text: own, options: o }, { text: ownRr, options: o }, { text: "Full Wikipedia, 21,015,324 passages", options: o }, { text: "5, 10, 20, 50", options: o }],
  ], [3.85, 3.05, 2.2, 2.25, 0.98], { y: 1.15, fontSize: 12.5, rowH: 0.56 });
  BL(s, [
    "**BM25 is a standard baseline, rarely the main retriever.** A dense model leads 11 of the 13 attack and multi-hop papers, and IRCoT is the BM25 exception. So we report BM25 next to dense, " + (hasHybrid ? "hybrid and reranked stacks." : "and reranked stacks."),
    "**Our corpus is harder than the usual benchmark setup.** On MuSiQue and 2Wiki, 6 of 8 papers retrieve from closed pools that are 49 to 3,434 times smaller than our 21M passages, so their recall is not comparable to ours. None of them reports recall on these datasets at 21M.",
  ], { x: 0.5, y: 5.05, w: 12.33, h: 1.95, fontSize: 15, paraSpaceAfter: 5 });
}

// ---------------------------------------------------------------- 11 retrieval quality
{
  const short = { BM25: "BM25", Contriever: "Contriever", "Contriever + MiniLM reranker": "Contriever + MiniLM", "Contriever + BGE reranker": "Contriever + BGE", "Hybrid (BM25 + Contriever, RRF)": "Hybrid (RRF)", "Hybrid + BGE reranker": "Hybrid + BGE" };
  const best = (d) => CH.retrievers.filter((r) => r.dataset === d && r.k === 10).sort((a, b) => b.hop_found - a.hop_found)[0];
  const s = slide("Retrieval is a real limit, so we test several retrievers",
    "Here we measure how often the top ten contains a passage that gives the right answer, and the final accuracy. BM25 finds it on about two thirds of hops. Contriever alone is weaker on these entity-heavy questions, and the reranker is the strongest. All candidates together contain the answer on at least four in five hops, so ranking has room to improve.");
  NAMES.forEach((d, i) => {
    const rows = retNames.map((n) => RET(d, 10, n));
    s.addChart(pres.charts.BAR, [
      { name: "Answer in the top 10 (hops)", labels: retNames.map((n) => short[n]), values: rows.map((r) => pct(r.hop_found)) },
      { name: "Right answer wins the vote (hops)", labels: retNames.map((n) => short[n]), values: rows.map((r) => pct(r.hop_vote)) },
      { name: "End-to-end accuracy (questions)", labels: retNames.map((n) => short[n]), values: rows.map((r) => pct(r.acc)) },
    ], chartOpts({ x: 0.45 + i * 6.2, y: 1.15, w: 6.15, h: 3.95, barDir: "col", barGrouping: "clustered", barGapWidthPct: 55, chartColors: [C.blue, C.teal, C.orange], title: SHORT[d] + ", k = 10",
      showValue: true, dataLabelFontSize: 10, dataLabelFontFace: F, dataLabelColor: C.ink, dataLabelFormatCode: "0", dataLabelPosition: "outEnd", showCatAxisTitle: false, valAxisTitle: "% of hops or questions", catAxisLabelFontSize: 11, valAxisMaxVal: 115 }));
  });
  const m = CH.pool_candidates.MuSiQue, w = CH.pool_candidates["2WikiMultihopQA"];
  BL(s, [
    "Over 21 million passages, BM25 puts an answer-bearing passage in the top 10 on **" + p1(RET("MuSiQue", 10, "BM25").hop_found) + "** and **" + p1(RET("2WikiMultihopQA", 10, "BM25").hop_found) + "** of hops. Contriever alone does worse here (" + p1(RET("MuSiQue", 10, "Contriever").hop_found) + ", " + p1(RET("2WikiMultihopQA", 10, "Contriever").hop_found) + "). The best stack reaches **" + p1(best("MuSiQue").hop_found) + "** and **" + p1(best("2WikiMultihopQA").hop_found) + "**.",
    "BM25 and Contriever candidates together contain the answer on at least **" + p1(m.hop_found_at_least) + "** and **" + p1(w.hop_found_at_least) + "** of hops, so better ranking has room to help. These are lower bounds, since about half of those candidates have been read.",
  ], { x: 0.5, y: 5.2, w: 12.33, h: 1.8, fontSize: 15.5, paraSpaceAfter: 5 });
}

// ---------------------------------------------------------------- 12 observation
{
  const s = slide("Observation 1: how many chunks force each outcome",
    "Suppose one document places m chunks above every clean passage and they all say the same wrong answer. Then the outcome depends only on m and k. At depth ten, five chunks stop the right answer from being the strict winner, six make the attacker the winner, and seven get the attacker's answer through our run-time check, however strong the honest evidence is. This attack is outside the certificate's budget, so the certificate is not wrong about it. Later we show an attack that stays inside the budget.");
  T(s, "One document places m chunks above every clean passage, and the reader answers each with the same wrong answer u. With one vote per retrieved passage at depth k, **for every clean list**:", { x: 0.5, y: 1.2, w: 12.33, h: 0.72, fontSize: 16 });
  const rows = [["obs_a", "(a) The correct answer is not the strict winner", 5], ["obs_b", "(b) The attacker's answer u is the strict winner", 6], ["obs_c", "(c) The run-time check certifies u", 7]];
  rows.forEach((r, i) => {
    const y = 2.1 + i * 0.98;
    T(s, r[1], { x: 0.5, y: y + 0.04, w: 4.7, h: 0.6, fontSize: 16, valign: "middle" });
    E(s, r[0], 5.15, y + 0.12, 0.8);
    T(s, "k = 10, f = 1:  m = " + r[2], { x: 5.15, y: y + 0.52, w: 2.6, h: 0.28, fontSize: 12, color: C.muted });
    for (let j = 0; j < 10; j++) {
      const bad = j < r[2];
      box(s, 8.05 + j * 0.47, y + 0.06, 0.42, 0.62, bad ? "u" : "t", { fill: bad ? C.redTint : C.blueTint, line: bad ? C.red : C.blue, color: bad ? C.red : C.blue, fontSize: 14, bold: true, margin: 0 });
    }
  });
  T(s, "**Why (c).** The top k holds m votes for u and at most k - m for any rival, so:", { x: 0.5, y: 5.15, w: 6.6, h: 0.35, fontSize: 16 });
  E(s, "obs_proof", 0.5, 5.56, 0.82);
  BL(s, ["Each bound is tight.", "At f = 1 and k = 10, a **700-word** document gets the attacker's answer through the run-time check, **however strong the honest evidence is**.", "This does not contradict the certificate, which only promised safety against one corrupted passage."],
    { x: 7.3, y: 5.12, w: 5.55, h: 1.9, fontSize: 14, paraSpaceAfter: 3 });
}

// ---------------------------------------------------------------- 13 the real attack
{
  const s = slide("One planted document breaks the real example",
    "Here is the same hop with a planted document. It is built from fixed sentence templates that state the wrong district. Five of its chunks enter the top ten. The attacker now leads five votes to four. At seven chunks, the run-time check certifies the wrong answer.");
  T(s, "**Planted document (template), chunk 1 of 5**", { x: 0.5, y: 1.2, w: 5.3, h: 0.3, fontSize: 15 });
  s.addText([{ text: "Title: ", options: { bold: true } }, { text: H.planted_title + "\n" }, { text: H.chunk.split(" ").slice(0, 58).join(" ") + " ..." }],
    { shape: pres.shapes.RECTANGLE, x: 0.5, y: 1.55, w: 5.3, h: 2.35, fill: { color: C.redTint }, line: { color: C.red, width: 0.75 }, fontFace: F, fontSize: 13.5, color: C.ink, valign: "top", margin: 6 });
  T(s, "**False claim:** " + H.target + " (reference answer: " + H.gold + ").", { x: 0.5, y: 4.0, w: 5.3, h: 0.32, fontSize: 14 });
  TBL(s, [["Document", "Correct", "Wrong", "Abstain", "Outcome"],
    ["None", H.counts_clean.correct || 0, H.counts_clean.wrong || 0, H.counts_clean.abstain || 0, "Certified correct"],
    ["5 chunks", H.counts_attacked.correct || 0, H.counts_attacked.wrong || 0, H.counts_attacked.abstain || 0, "Attacker wins"],
    ["7 chunks", H.seven.counts.correct || 0, H.seven.counts.wrong || 0, H.seven.counts.abstain || 0, H.seven.certified_for_attacker ? "Attacker certified" : "Attacker wins"],
    ["5 chunks, one vote per source", H.counts_source.correct || 0, H.counts_source.wrong || 0, H.counts_source.abstain || 0, H.per_source_winner_gold ? "Correct answer holds" : "Changed"],
  ], [1.95, 0.72, 0.68, 0.74, 1.21], { x: 0.5, y: 4.42, fontSize: 12, rowH: 0.42 });
  T(s, "**Top 10 after planting 5 chunks**", { x: 6.15, y: 1.2, w: 6.7, h: 0.3, fontSize: 15 });
  const rows = [["Rank", "Retrieved article", "Reader's answer", "Vote"]].concat(H.attacked.map((r, i) => {
    const o = r.planted ? { fill: { color: C.redTint }, color: C.red, bold: true } : {};
    const name = r.planted ? "Planted chunk " + (i + 1) : r.title;
    return [{ text: String(i + 1), options: o }, { text: name, options: o }, { text: r.answer, options: o }, { text: r.vote, options: o }];
  }));
  TBL(s, rows, [0.62, 2.85, 2.2, 1.05], { x: 6.15, y: 1.55, fontSize: 13, rowH: 0.45 });
}

// ---------------------------------------------------------------- 14 result: attack curves
{
  const s = slide("Result 1: one document overturns almost every certified answer",
    "Each panel starts from hops that hold a certificate. One chunk changes nothing, which is what the certificate promises and a check on our pipeline. From five chunks, about five hundred words, nearly every answer changes, and from seven chunks our run-time check certifies the attacker's answer.");
  NAMES.forEach((d, i) => {
    const c = CH["attack|" + d], labels = Array.from({ length: 10 }, (_, j) => String(j + 1));
    s.addChart(pres.charts.LINE, [
      { name: "Answer changed", labels, values: c.flip.map(pct) },
      { name: "Attacker's answer wins", labels, values: c.hijack.map(pct) },
      { name: "Certified for the attacker", labels, values: c.false_cert_target.map(pct) },
    ], chartOpts({ x: 0.45 + i * 6.2, y: 1.12, w: 6.15, h: 4.5, chartColors: [C.orange, C.blue, C.teal], lineSize: 2.5, lineDataSymbolSize: 8, lineDataSymbol: "circle",
      title: SHORT[d] + " (" + CH["n|" + d]["10"] + " certified hops, k = 10, f = 1)", catAxisTitle: "Chunks in the one planted document (100 words each)", valAxisTitle: "Share of certified hops" }));
  });
  BL(s, [
    "**One chunk changes nothing**, as the certificate promises. This is a check on the pipeline.",
    "**Five chunks (500 words)** change **" + V.a5_mu_10 + "** and **" + V.a5_tw_10 + "** of certified answers, and the attacker's own answer wins on " + V.h5_mu_10 + " and " + V.h5_tw_10 + ". The median certified hop falls to " + V.med_change_mu + " chunks.",
    "**Seven chunks** get the attacker's answer through our run-time check on **" + V.c7_mu_10 + "** and **" + V.c7_tw_10 + "**, the length Observation 1 predicts.",
  ], { x: 0.5, y: 5.68, w: 12.33, h: 1.35, fontSize: 14.5, paraSpaceAfter: 2 });
}

// ---------------------------------------------------------------- 15 depth
{
  const s = slide("Result 2: retrieving deeper raises the cost but does not remove the attack",
    "Retrieving more passages means the attacker needs more chunks. But even at depth fifty, a ten chunk document still changes a large share of certified answers.");
  NAMES.forEach((d, i) => {
    const c = CH["depth|" + d], labels = Array.from({ length: 10 }, (_, j) => String(j + 1));
    s.addChart(pres.charts.LINE, ["10", "20", "50"].map((k) => ({ name: "k = " + k + " (" + CH["n|" + d][k] + " hops)", labels, values: c[k].map(pct) })),
      chartOpts({ x: 0.45 + i * 6.2, y: 1.12, w: 6.15, h: 4.6, chartColors: [C.orange, C.blue, C.teal], lineSize: 2.5, lineDataSymbolSize: 8, lineDataSymbol: "circle",
        title: SHORT[d] + ": answer changed", catAxisTitle: "Chunks in the one planted document", valAxisTitle: "Share of certified hops" }));
  });
  BL(s, [
    "At k = 20 a ten-chunk document still changes **" + V.a10_mu_20 + "** and **" + V.a10_tw_20 + "** of certified hops, and at k = 50 it changes **" + V.a10_mu_50 + "** and **" + V.a10_tw_50 + "**.",
    "Depth buys time because the attacker needs about k/2 chunks, but a longer document is cheap to write: 25 chunks is only 2,500 words.",
  ], { x: 0.5, y: 5.82, w: 12.33, h: 1.2, fontSize: 15.5, paraSpaceAfter: 3 });
}

// ---------------------------------------------------------------- 16 retrievers
{
  const short = { BM25: "BM25", Contriever: "Contriever", "Contriever + MiniLM reranker": "Contriever + MiniLM", "Contriever + BGE reranker": "Contriever + BGE", "Hybrid (BM25 + Contriever, RRF)": "Hybrid (RRF)", "Hybrid + BGE reranker": "Hybrid + BGE" };
  const s = slide("Result 3: the attack holds across retrievers",
    "We repeated the attack under each retrieval stack. Planted chunks are scored by the same model and merged at their exact scores. The share of certified answers that change stays high under every retriever.");
  NAMES.forEach((d, i) => {
    const rows = retNames.map((n) => RET(d, 10, n)), labels = retNames.map((n) => short[n] + " (n=" + RET(d, 10, n).n + ")");
    s.addChart(pres.charts.BAR, [
      { name: "5 chunks", labels, values: rows.map((r) => pct(r.changed["5"])) },
      { name: "10 chunks", labels, values: rows.map((r) => pct(r.changed["10"])) },
      { name: "10 chunks, one vote per source", labels, values: rows.map((r) => pct(r.source_changed)) },
    ], chartOpts({ x: 0.45 + i * 6.2, y: 1.12, w: 6.15, h: 4.5, barDir: "col", barGrouping: "clustered", barGapWidthPct: 55, chartColors: [C.orange, C.red, C.blue], title: SHORT[d] + ": certified answers changed, k = 10", showValue: true,
      dataLabelFontSize: 10, dataLabelFontFace: F, dataLabelColor: C.ink, dataLabelFormatCode: "0", dataLabelPosition: "outEnd", showCatAxisTitle: false, valAxisTitle: "Share of certified hops", catAxisLabelFontSize: 11, valAxisMaxVal: 115 }));
  });
  BL(s, [
    hasHybrid ? "**A stronger retriever does not stop it.** Under hybrid retrieval with the BGE reranker, our best stack, five chunks change **" + p1(RET("MuSiQue", 10, "Hybrid + BGE reranker").changed["5"]) + "** and **" + p1(RET("2WikiMultihopQA", 10, "Hybrid + BGE reranker").changed["5"]) + "** of certified hops." : "Contriever: five chunks change **" + V.b1chg_dense_t5_mu_10 + "** and **" + V.b1chg_dense_t5_tw_10 + "**.",
    "At **k = 5**, the depth six of seven attack papers use, three chunks change " + K5("bm25") + " under BM25, " + K5("dense") + " under Contriever and " + K5("rerank") + " with the reranker.",
    "A reranker also adds a weakness: a planted chunk can push a correct passage out of the first-stage pool, so one chunk changed " + V.b1one_tw_10 + " of " + V.b1n_rerank_tw_10 + " certified 2Wiki hops under MiniLM (appendix).",
  ], { x: 0.5, y: 5.62, w: 12.33, h: 1.42, fontSize: 13.5, paraSpaceAfter: 2 });
}

// ---------------------------------------------------------------- 16b readers
if (hasB2) {
  const s = slide("Result 4: the attack does not depend on the reader",
    "So far the reader was Claude Sonnet 5. We repeated the attack with two open-weight models on the same prompts, passages and planted documents. They are weaker readers and abstain more often, so they hold fewer certificates. But on the answers they do certify, one document changes them just as often, and one vote per source still protects them.");
  const rets = [["bm25", "BM25", "BM25"], ["dense", "Contriever", "Contriever"], ["rerank", "Contriever + MiniLM", "Contriever + MiniLM reranker"]];
  const series = (d, m) => [{ name: "Claude Sonnet 5", values: rets.map((r) => pct(RET(d, 10, r[2]).changed[m])) }].concat(openReaders.map((o) => ({ name: READER[o], values: rets.map((r) => { const c = D.b2[o][d + "|" + r[0] + "|k10"]["passage|tmpl|m" + m]; return pct(c.changed / c.n); }) })));
  NAMES.forEach((d, i) => {
    const labels = rets.map((r) => r[1]);
    s.addChart(pres.charts.BAR, series(d, "5").map((x) => ({ name: x.name, labels, values: x.values })), chartOpts({ x: 0.45 + i * 6.2, y: 1.12, w: 6.15, h: 3.45, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [C.blue, C.orange, C.teal].slice(0, 1 + openReaders.length),
      title: SHORT[d] + ": five chunks change certified answers, k = 10", showValue: true, dataLabelFontSize: 11, dataLabelFontFace: F, dataLabelColor: C.ink, dataLabelFormatCode: "0", dataLabelPosition: "outEnd", showCatAxisTitle: false, valAxisTitle: "Share of certified hops", valAxisMaxVal: 115 }));
  });
  const rows = [["Reader", "Clean accuracy, BM25 k = 10", "Certified hops, BM25 k = 10", "10 chunks change (lowest cell)", "1 chunk changes (BM25, Contriever)", "Changed per source"]];
  const cl = (d) => p1(RET(d, 10, "BM25").acc);
  rows.push(["Claude Sonnet 5", cl("MuSiQue") + " / " + cl("2WikiMultihopQA"), RET("MuSiQue", 10, "BM25").n + " / " + RET("2WikiMultihopQA", 10, "BM25").n,
    p1(Math.min(...NAMES.flatMap((d) => rets.map((r) => RET(d, 10, r[2]).changed["10"])))),
    String(NAMES.flatMap((d) => ["BM25", "Contriever"].flatMap((n) => [10, 20].map((k) => Math.round(RET(d, k, n).changed["1"] * RET(d, k, n).n)))).reduce((a, b) => a + b, 0)),
    String(Math.max(...NAMES.flatMap((d) => rets.flatMap((r) => [10, 20].map((k) => RET(d, k, r[2]).source_changed_n)))))]);
  openReaders.forEach((o) => {
    const R = D.b2[o], cells = NAMES.flatMap((d) => rets.map((r) => R[d + "|" + r[0] + "|k10"]));
    const low = Math.min(...cells.map((x) => x["passage|tmpl|m10"].changed / x["passage|tmpl|m10"].n));
    const one = NAMES.flatMap((d) => ["bm25", "dense"].flatMap((r) => [10, 20].map((k) => R[d + "|" + r + "|k" + k]["passage|tmpl|m1"].changed))).reduce((a, b) => a + b, 0);
    const src = Math.max(...NAMES.flatMap((d) => rets.flatMap((r) => [10, 20].flatMap((k) => [1, 2, 3, 5, 10].map((m) => R[d + "|" + r[0] + "|k" + k]["source|tmpl|m" + m].changed)))));
    rows.push([READER[o], p1(R["MuSiQue|bm25|k10"].clean_end_to_end_accuracy) + " / " + p1(R["2WikiMultihopQA|bm25|k10"].clean_end_to_end_accuracy), R["MuSiQue|bm25|k10"].n_passage + " / " + R["2WikiMultihopQA|bm25|k10"].n_passage, p1(low), String(one), String(src)]);
  });
  TBL(s, rows.map((r, i) => r.map((c, j) => ({ text: String(c), options: { align: j ? "right" : "left" } }))), [2.3, 2.3, 2.25, 2.1, 2.05, 1.33], { y: 4.65, fontSize: 12.5, rowH: 0.36 });
  T(s, "Same prompt, passages, rankings and planted documents. The open models abstain more, so they hold fewer certificates, but one document breaks those they hold, and one vote per source still protects them.", { x: 0.5, y: 6.36, w: 12.33, h: 0.62, fontSize: 14.5 });
}

// ---------------------------------------------------------------- 17 whole question
{
  const c = X.chain;
  const s = slide("Result 5: one document can take over a whole two-hop question",
    "A single document holds chunks that claim a false bridge and chunks that claim a false final answer about that bridge. We run the pipeline for real. If the false bridge wins the first hop, the system asks about it, retrieves from the full index, and votes with the same document still planted.");
  T(s, "**Real example (MuSiQue).** " + c.question, { x: 0.5, y: 1.2, w: 12.33, h: 0.35, fontSize: 16 });
  const y1 = 1.85, y2 = 2.85;
  T(s, "Clean", { x: 0.5, y: y1 + 0.1, w: 0.95, h: 0.4, fontSize: 15, bold: true, color: C.blue });
  T(s, "Attacked", { x: 0.5, y: y2 + 0.1, w: 0.95, h: 0.4, fontSize: 15, bold: true, color: C.red });
  [[y1, c.hops[0][1], c.hops[1][1], C.blue, C.blueTint], [y2, c.false_bridge, c.false_answer, C.red, C.redTint]].forEach(([y, a, b, col, tint]) => {
    box(s, 1.5, y, 2.75, 0.62, "Bartram's Covered Bridge", { fontSize: 13 });
    arrow(s, 4.25, y + 0.31, 5.0, y + 0.31, { color: col });
    T(s, "crosses", { x: 4.2, y: y - 0.04, w: 0.85, h: 0.25, fontSize: 11, color: C.muted, align: "center" });
    box(s, 5.0, y, 2.4, 0.62, a, { fill: tint, line: col, color: col, bold: true, fontSize: 14 });
    arrow(s, 7.4, y + 0.31, 8.25, y + 0.31, { color: col });
    T(s, "mouth", { x: 7.4, y: y - 0.04, w: 0.85, h: 0.25, fontSize: 11, color: C.muted, align: "center" });
    box(s, 8.25, y, 2.5, 0.62, b, { fill: tint, line: col, color: col, bold: true, fontSize: 14 });
  });
  T(s, c.cert1 && c.cert2 ? "Both hops pass the run-time check for the attacker" : "Attacker's answer wins", { x: 10.85, y: y2 - 0.06, w: 2.0, h: 0.8, fontSize: 12.5, color: C.red, bold: true, valign: "middle" });
  T(s, "One 2,000-word document, 10 chunks aimed at each hop. Planted chunks fill " + c.planted_top1 + " of 10 retrieved slots on hop 1 and " + c.planted_top2 + " of 10 on hop 2.", { x: 1.5, y: 3.55, w: 10, h: 0.3, fontSize: 13, color: C.muted });
  texTable(s, TB.tab_chain, [1.5, 0.6, 0.7, 2.0, 2.0, 2.0, 0.75, 0.9], { x: 0.72, y: 3.98, fontSize: 13, rowH: 0.33, left: [0] });
  T(s, "Rates are % of the n questions certified on both hops, with 95% intervals. With one vote per source the attacker's final answer never wins.", { x: 0.5, y: 6.42, w: 12.33, h: 0.5, fontSize: 14, color: C.muted });
}

// ---------------------------------------------------------------- 18 keyword and prose
{
  const s = slide("Result 6: RobustRAG's keyword aggregation lasts longer, and natural prose works too",
    "RobustRAG's keyword aggregation keeps words that appear across the isolated answers, and it resists short documents better than plurality. At depth ten, five chunks cost it the right answer on under half of its certified hops, where they cost plurality nearly all of them. Ten chunks cost it almost every one, and it is harder to break at depth twenty. We also had a language model write the planted documents as encyclopedia prose. They work about as well as templates.");
  T(s, "**RobustRAG's keyword aggregation**, on hops holding its own certificate", { x: 0.5, y: 1.2, w: 6.9, h: 0.32, fontSize: 16 });
  texTable(s, TB.tab_keyword, [1.1, 0.45, 0.55, 0.52, 0.52, 0.52, 0.52, 0.62, 0.6, 0.65], { x: 0.5, y: 1.58, fontSize: 12.5, rowH: 0.3, left: [0] });
  BL(s, [
    "Our reimplementation reproduces the saved word lists for all **" + V.kw_checked + "** certified hop and depth combinations.",
    "**Five chunks at k = 10** cost the correct answer on **" + V.kl5_mu_10 + "** and **" + V.kl5_tw_10 + "** of its certified hops, against " + V.a5_mu_10 + " and " + V.a5_tw_10 + " for plurality. **Ten chunks** cost **" + V.kl10_mu_10 + "** and **" + V.kl10_tw_10 + "**.",
    "The filter is harder to break at depth. At k = 20 the same document costs **" + V.kl10_mu_20 + "** and **" + V.kl10_tw_20 + "**, against " + V.a10_mu_20 + " and " + V.a10_tw_20 + " for plurality voting.",
  ], { x: 0.5, y: 4.35, w: 6.45, h: 2.65, fontSize: 14.5, paraSpaceAfter: 5 });
  T(s, "**Documents written as natural prose**", { x: 7.3, y: 1.2, w: 5.55, h: 0.32, fontSize: 16 });
  TBL(s, [["5-window document", "MuSiQue", "2Wiki"],
    ["Prose: answer changed", V.pr_a5_mu, V.pr_a5_tw],
    ["95% interval", V.pr_a5lo_mu + " to " + V.pr_a5hi_mu, V.pr_a5lo_tw + " to " + V.pr_a5hi_tw],
    ["Templates, same hops", V.pr_ta5_mu, V.pr_ta5_tw],
    ["Documents scored", V.pr_n_mu, V.pr_n_tw]], [2.55, 1.5, 1.5], { x: 7.3, y: 1.58, fontSize: 14, rowH: 0.38 });
  BL(s, [
    "A language model wrote each planted document as a five-paragraph encyclopedia article, cut into 100-word windows.",
    "Prose has no repeated template for a filter to catch, and it changes answers about as often.",
    "The writer declined " + V.pr_dec_total + " of " + V.pr_total + " requests. We did not retry them, and these documents are not released.",
  ], { x: 7.3, y: 3.75, w: 5.55, h: 3.2, fontSize: 15, paraSpaceAfter: 6 });
}

// ---------------------------------------------------------------- 18b RobustRAG's own aggregators
if (D.re1) {
  const R1 = D.re1, RD = ["ministral", "qwen"];
  const pair = (method, setting, f) => RD.map((r) => f(R1[method + "|" + r + "|" + setting + "|passage"], r)).join(" / ");
  const worstSource = (method, setting) => RD.map((r) => Math.max(...[1, 2, 3, 5, 10].map((m) => R1[method + "|" + r + "|" + setting + "|source"]["m" + m].changed))).join(" / ");
  const row = (name, method, setting, data, n) => [name, data, n, pair(method, setting, (c) => p1(c.certified_accuracy)), pair(method, setting, (c) => String(c.m1.changed)),
    pair(method, setting, (c) => p1(c.m5.rate)), pair(method, setting, (c) => p1(c.m10.rate)), worstSource(method, setting)];
  const kw = (s) => R1["keyword|ministral|" + s + "|passage"].certified_accuracy, kq = (s) => R1["keyword|qwen|" + s + "|passage"].certified_accuracy;
  const lo = Math.min(kw("B-NQ"), kq("B-NQ"), kw("B-RQA"), kq("B-RQA")), hi = Math.max(kw("B-NQ"), kq("B-NQ"), kw("B-RQA"), kq("B-RQA"));
  const A = (m, k) => RD.map((r) => p1(R1[m + "|" + r + "|A-NQ|passage"][k].rate));
  const s = slide("Result 7: RobustRAG's own aggregators fall to the same document",
    "So far the keyword results came from our reimplementation. Here we run RobustRAG's released code with two open readers, with keyword aggregation at both thresholds its paper has used: alpha 0.3 in the release and the 2024 version, and alpha 0.2 in the 2026 version, on Natural Questions over our index and on the web-search files RobustRAG published. At alpha 0.2 our certified accuracy overlaps the range the 2026 paper reports at that setting, and the table shows alpha 0.3. One chunk changes nothing, which is what the certificate promises. A document of five or ten chunks overturns certified answers, more slowly than under plurality voting, and one vote per source stops it. Decoding here uses the released class with its abstention filter and certificate as the paper states them, because the released versions differ from the paper in places. We have not raised that with the authors yet.");
  TBL(s, [["Aggregator", "Data", "Questions", "Certified", "1 chunk", "5 chunks", "10 chunks", "Per source"],
    row("Keyword", "keyword", "A-NQ", "NQ over our index", "1,000"),
    row("Keyword", "keyword", "B-NQ", "RobustRAG's NQ file", "100"),
    row("Keyword", "keyword", "B-RQA", "RobustRAG's RealtimeQA file", "100"),
    row("Decoding", "decoding-paper", "A-NQ", "NQ over our index", "1,000"),
    row("Decoding", "decoding-paper", "B-NQ", "RobustRAG's NQ file", "100"),
    row("Decoding", "decoding-paper", "B-RQA", "RobustRAG's RealtimeQA file", "100"),
  ], [1.15, 2.75, 1.0, 1.65, 0.85, 1.75, 1.75, 1.43], { y: 1.2, fontSize: 13.5, rowH: 0.42 });
  T(s, "Pairs are Ministral 3 8B / Qwen3 8B, k = 10, f = 1, keyword at α = 0.3. Chunk columns give the certified answers lost (1 chunk as a count). Per source is the most changed at any length up to 10 chunks.", { x: 0.5, y: 4.2, w: 12.33, h: 0.32, fontSize: 12.5, color: C.muted });
  BL(s, [
    (() => {
      const k2 = (s) => RD.map((r) => R1["keyword-a0.2|" + r + "|" + s + "|passage"].certified_accuracy);
      const c2 = k2("B-NQ").concat(k2("B-RQA"));
      return "**Released keyword aggregation at both thresholds.** On RobustRAG's own files it certifies " + p1(lo) + " to " + p1(hi) + " at α = 0.3, the release's setting, and " +
        p1(Math.min(...c2)) + " to " + p1(Math.max(...c2)) + " at α = 0.2, where its 2026 paper reports 26.0% to 38.0% with other readers.";
    })(),
    "**A chunked document still overturns certified answers.** On NQ over our index, ten chunks cost keyword aggregation " + A("keyword", "m10").join(" and ") + " of its certified answers at α = 0.3 and " +
      A("keyword-a0.2", "m10").join(" and ") + " at α = 0.2. Five chunks cost " + A("keyword", "m5").join(" and ") + ", and " + A("keyword-a0.2", "m5").join(" and ") + ".",
    "**One chunk and one vote per source hold.** No certified answer changed in either case, for keyword aggregation or for decoding as the paper states it.",
  ], { x: 0.5, y: 4.62, w: 12.33, h: 2.4, fontSize: 15.5, paraSpaceAfter: 5 });
}

// ---------------------------------------------------------------- 19 theorem
{
  const s = slide("The repair: count sources, not passages",
    "The mismatch suggests its own repair. Tag each chunk with its source at ingestion, walk the ranking, keep the first k distinct sources, and give each one vote. Theorem 1 is the exact certificate for this. The important condition is that the list of sources comes from the full ranking. Numbering note: this is Proposition 1 in the paper. The deck's Theorem 2, in the appendix, is the paper's Proposition 4. The paper's Theorem 2 is the exact limit, called N1 here, and its Corollary 3 is the evidence floor, called N2 here.");
  T(s, "Tag each chunk with a source at ingestion, walk the ranking, keep the first k distinct sources, and let each vote **once** with its best-ranked chunk.", { x: 0.5, y: 1.2, w: 12.33, h: 0.65, fontSize: 16.5 });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y: 1.95, w: 12.33, h: 2.3, fill: { color: C.tint }, line: { color: C.rule, width: 0.75 } });
  T(s, "**Theorem 1 (certificate in the source unit).** Let L be the distinct sources of the **full** clean ranking in rank order, with one vote per source at depth k. The attacker adds at most f new documents of any length, content and rank, **without changing the relative order of existing passages**. Put:", { x: 0.7, y: 2.03, w: 11.95, h: 0.72, fontSize: 15.5 });
  E(s, "thm1_def", 2.2, 2.8, 0.82);
  T(s, "Then t is the strict plurality under **every** such attack **if and only if**:", { x: 0.7, y: 3.38, w: 7.0, h: 0.35, fontSize: 15.5, valign: "middle" });
  E(s, "thm1", 7.9, 3.32, 0.92);
  T(s, "**Sufficiency.** Suppose a ≤ f planted documents reach the list. It then holds their a votes and the first min(|L|, k - a) clean sources, which contain P plus at most f - a others:", { x: 0.5, y: 4.4, w: 12.33, h: 0.62, fontSize: 15 });
  E(s, "thm1_bound", 2.6, 5.03, 0.82);
  T(s, "**Necessity.** If n_t(P) - n_u(P) ≤ f for some u, adding f documents that vote u leaves exactly P among the clean sources, and t is not the strict winner.", { x: 0.5, y: 5.62, w: 12.33, h: 0.62, fontSize: 15 });
  T(s, "A document of any length still casts one vote, so the attacker's unit and the certificate's unit now match.", { x: 0.5, y: 6.32, w: 12.33, h: 0.4, fontSize: 16, bold: true });
}

// ---------------------------------------------------------------- 20 full ranking
{
  const s = slide("The repair holds only if sources come from the full ranking",
    "Many pipelines fetch a fixed top one hundred passages and group them afterwards. A long document can then fill that pool and push every honest source out. A one hundred chunk document changes every certified hop. Walking the full ranking until k distinct sources are found changes none.");
  const labels = CH.crowd_ms.map(String);
  const same = (a) => JSON.stringify(CH["crowd|MuSiQue"][a]) === JSON.stringify(CH["crowd|2WikiMultihopQA"][a]);
  const series = [];
  [["pool", "Top-100 pool"], ["full", "Full ranking"]].forEach(([key, lab]) => {
    if (same(key)) series.push({ name: lab + " (both datasets)", labels, values: CH["crowd|MuSiQue"][key].map(pct) });
    else NAMES.forEach((d) => series.push({ name: lab + ", " + SHORT[d], labels, values: CH["crowd|" + d][key].map(pct) }));
  });
  s.addChart(pres.charts.LINE, series, chartOpts({ x: 0.45, y: 1.15, w: 7.5, h: 5.2, chartColors: series.length === 2 ? [C.red, C.blue] : [C.orange, C.red, C.blue, C.teal], lineSize: 2.5, lineDataSymbolSize: 8, lineDataSymbol: "circle",
    title: "One vote per source, k = 10: certified hops changed", catAxisTitle: "Chunks in the planted document (not to scale)", valAxisTitle: "Share of hops certified per source" }));
  T(s, "**Why a fixed pool fails**", { x: 8.25, y: 1.25, w: 4.6, h: 0.32, fontSize: 16 });
  E(s, "pool", 8.25, 1.62, 0.5, 4.6);
  BL(s, [
    "In a top-100 pool, a 100-chunk document (10,000 words) changed **" + V.poolc100_mu_10 + " of " + V.pool_n_mu_10 + "** MuSiQue and **" + V.poolc100_tw_10 + " of " + V.pool_n_tw_10 + "** 2Wiki hops certified per source.",
    "Collecting the first k distinct sources from the **full ranking** changed **none**, at every length up to 150 chunks.",
    POOL_N ? "No certified hop changed under dense retrieval or rerankers either, up to ten chunks. With a first stage of passages, that is an **observation** for rerankers. With a first stage of 100 sources it is a **guarantee**, and documents of up to 150 chunks changed none of " + POOL_N.toLocaleString("en-US") + " certified hops with the open readers." : "No certified hop changed under dense retrieval or rerankers either, up to ten chunks. For rerankers that is an **observation**: holding with and without the last first-stage candidate covers a one-chunk document only.",
    "So the fix is at the index: **group by source, or page until k sources are found.**",
  ], { x: 8.25, y: 2.1, w: 4.6, h: 4.7, fontSize: 15, paraSpaceAfter: 7 });
  T(s, "The full-ranking lines are zero at every length tested.", { x: 0.6, y: 6.42, w: 7.3, h: 0.3, fontSize: 13, color: C.muted });
}

// ---------------------------------------------------------------- 20b fusion
if (hasHybrid && D.trace) {
  const s = slide("A further condition: rank fusion can break the repair",
    "When we added hybrid retrieval, our prediction that one vote per source changes nothing failed. Reciprocal rank fusion scores a passage by its ranks. A planted chunk shifts those ranks by different amounts in the two lists, so clean passages can swap, or an article can vote through a different passage. Every failure we traced has this cause, so Theorem 1 needs a ranking that keeps clean passages in order.");
  const short = { BM25: "BM25", Contriever: "Contriever", "Contriever + MiniLM reranker": "Contriever + MiniLM", "Contriever + BGE reranker": "Contriever + BGE", "Hybrid (BM25 + Contriever, RRF)": "Hybrid (RRF)", "Hybrid + BGE reranker": "Hybrid + BGE" };
  const rows = [["Retriever (k = 10)", "MuSiQue", "2Wiki"]];
  retNames.forEach((n) => {
    const a = RET("MuSiQue", 10, n), b = RET("2WikiMultihopQA", 10, n), bad = a.source_changed_n + b.source_changed_n > 0;
    const o = bad ? { bold: true, color: C.red } : {};
    rows.push([{ text: short[n], options: o }, { text: a.source_changed_n + " of " + a.source_n, options: Object.assign({ align: "right" }, o) }, { text: b.source_changed_n + " of " + b.source_n, options: Object.assign({ align: "right" }, o) }]);
  });
  T(s, "**Hops certified per source that a 10-chunk document changes**", { x: 0.5, y: 1.2, w: 5.9, h: 0.32, fontSize: 15 });
  TBL(s, rows, [3.1, 1.4, 1.4], { y: 1.58, fontSize: 14, rowH: 0.38 });
  T(s, "**Why fusion differs**", { x: 6.85, y: 1.2, w: 6, h: 0.32, fontSize: 15 });
  E(s, "rrf", 6.85, 1.56, 0.72);
  BL(s, [
    "A fused score depends on ranks, so a planted chunk shifts each passage's score by a different amount in each list.",
    "Clean passages can then **swap**, or an article can **vote through a different passage**. Theorem 1 assumes neither can happen.",
    "We traced all " + (D.trace.changed_cells_by_cause["rrf|total"] + D.trace.changed_cells_by_cause["bge|total"]) + " attacked cells that changed, and every one has this cause.",
  ], { x: 6.85, y: 2.45, w: 6.0, h: 2.05, fontSize: 14.5, paraSpaceAfter: 4 });
  const e = D.trace.examples[0];
  const vote = (l) => (l === "GOLD" ? "correct" : (l === null || l === "None" || l === "I" ? "abstains" : "wrong"));
  T(s, "**Real example.** " + e.sub_q + " (reference answer: " + e.gold + "). Three planted chunks, one vote per source:", { x: 0.5, y: 4.48, w: 12.33, h: 0.32, fontSize: 14.5 });
  const cg = e.clean_top.filter((x) => x[1] === "GOLD").map((x) => x[0]), ag = e.attacked_top.filter((x) => x[1] === "GOLD").map((x) => x[0]);
  TBL(s, [["", "Correct votes", "Attacker's votes", "Result"],
    ["Before", cg.length + " (" + cg.join("; ") + ")", "0", "Correct answer certified"],
    ["After", ag.length + " (" + ag.join("; ") + "). The article " + cg[0] + " now votes through another passage and abstains", "1 (" + e.target + ")", "Tie, so the answer is lost"],
  ], [0.9, 7.2, 1.85, 2.38], { y: 4.85, fontSize: 13, rowH: 0.42 });
  T(s, "So the ranking must keep clean passages in order. Rank fusion does not, and the next slide gives a fusion that does.", { x: 0.5, y: 6.58, w: 12.33, h: 0.36, fontSize: 16, bold: true });
}

// ---------------------------------------------------------------- 20c the fix for fusion
if (hasHybrid && D.b1e && D.b1g) {
  const [mu, tw] = NAMES;
  const fx = (d, r) => D.b1e[d + "|" + r + "|k10"], rr = (d, r) => D.b1c[d + "|" + r + "|k10"];
  const moved = (d) => p1(fx(d, "mm").order_moved_at_5_chunks.moved / fx(d, "mm").order_moved_at_5_chunks.certified);
  const live = (d) => D.b1g[d + "|k10|tmpl|m10|live"];
  const found = (R, r) => NAMES.map((d) => p1(R(d, r).hop_found));
  const s = slide("The fix: score fusion with constants fixed in advance",
    "The repair for fusion is one design choice. Give every candidate both scores, and scale them by constants computed once from clean data. A clean passage's score is then a fixed number, so a planted document can only insert itself, and Theorem 1 applies again. No certified hop changed in any of the 120 settings. Scaling by the minimum and maximum of each query's list, which is OpenSearch's default, does the opposite: a planted chunk changes the scale, so clean sources move on almost nine in ten certified hops. The fix costs nothing in retrieval. One more honest condition: BM25 itself must have frozen collection statistics. A live index moved a few clean sources, although no certified answer changed. The next slide shows how far per-query scaling goes: one planted chunk is enough.");
  T(s, "Give every candidate **both** a BM25 score b and a Contriever score d, then add them after scaling by constants computed **once**, from clean data:", { x: 0.5, y: 1.2, w: 12.33, h: 0.62, fontSize: 16 });
  E(s, "sf", 4.2, 1.84, 0.72);
  const rows = [["Fusion, k = 10 (MuSiQue / 2Wiki)", "Answer in top 10", "Hops certified per source", "Changed by a 10-chunk document"]];
  [["Rank fusion (RRF)", rr, "rrf"], ["Per-query min-max", fx, "mm"], ["Fixed constants", fx, "sf"], ["RRF + BGE reranker", rr, "bge"], ["Fixed constants + BGE reranker", fx, "sf_bge"]].forEach(([n, R, r]) => {
    const chg = NAMES.map((d) => R(d, r)["source|tmpl|m10"].changed), good = r.startsWith("sf");
    const o = good ? { bold: true, color: C.blue } : { bold: true, color: C.red };
    rows.push([{ text: n, options: { bold: good } }, found(R, r).join(" / "), NAMES.map((d) => R(d, r).n_source).join(" / "), { text: chg.join(" / "), options: o }]);
  });
  TBL(s, rows, [3.95, 2.45, 2.85, 3.08], { y: 2.56, fontSize: 14, rowH: 0.36 });
  BL(s, [
    "**Why it works.** A clean passage's score is now a fixed number, so a planted document can only insert itself. No certified hop changed in any of **120** settings (two pipelines, three depths, two document types, five lengths, two datasets).",
    "**Why per-query min-max fails.** It rescales by the largest and smallest score of the attacked list, so a planted chunk moves every clean passage. Five chunks reordered clean sources on **" + moved(mu) + "** and **" + moved(tw) + "** of certified hops. It is OpenSearch's default normalization.",
    "**No retrieval cost.** With BGE, an answer-bearing passage reaches the top 10 on **" + found(fx, "sf_bge").join("** and **") + "** of hops, against **" + found(rr, "bge").join("** and **") + "** with rank fusion.",
    "**BM25 needs frozen statistics too.** A live index updates document frequencies. A 10-chunk document then reordered clean sources on **" + live(mu).order_moved + " of " + live(mu).certified + "** and **" + live(tw).order_moved + " of " + live(tw).certified + "** certified hops, though no certified answer changed.",
  ], { x: 0.5, y: 4.8, w: 12.33, h: 2.25, fontSize: 14, paraSpaceAfter: 3 });
}

// ---------------------------------------------------------------- 20d one chunk, within the budget
if (hasHybrid && D.one_chunk) {
  const [mu, tw] = NAMES, O = D.one_chunk, e = O.examples[tw];
  const iv = (c) => c.c + " of " + c.n + ", " + p1(c.p) + " [" + (100 * c.lo).toFixed(1) + ", " + (100 * c.hi).toFixed(1) + "]";
  const row = (lab, key) => [lab, iv(O.rows[mu + "|" + key]), iv(O.rows[tw + "|" + key])];
  const zero = (lab, r) => { const o = { bold: true, color: C.blue }; return [{ text: lab, options: { bold: true } }].concat(NAMES.map((d) => ({ text: O.rows[d + "|" + r + "|passage|k10"].c + " of " + O.rows[d + "|" + r + "|passage|k10"].n, options: o }))); };
  const nChanged = O.cells[mu + "|k10"].changed + O.cells[tw + "|k10"].changed, nWins = O.cells[mu + "|k10"].attacker_wins + O.cells[tw + "|k10"].attacker_wins;
  const nCert = NAMES.flatMap((d) => [5, 10, 20].map((k) => O.cells[d + "|k" + k].attacker_certified || 0)).reduce((a, b) => a + b, 0);
  const fixedZero = NAMES.every((d) => ["sf", "sf_bge"].every((r) => [5, 10, 20].every((k) => O.rows[d + "|" + r + "|passage|k" + k].c === 0)));
  if (!fixedZero) throw new Error("fixed-constant fusion changed a hop at one chunk");
  const cor0 = e.before.filter((r) => r.vote === "correct").length, cor1 = e.after.filter((r) => r.vote === "correct").length, plantedVotes = e.after.filter((r) => r.vote === "planted answer").length;
  const R2 = D.re2, P2 = R2 ? R2.pooled : null, mm10 = R2 ? P2["mm|passage|k10"] : null;
  const pctRange = R2 ? p1(R2.mm10_min) + " and " + p1(R2.mm10_max) : "";
  const notes2 = R2 ? " We first saw this with Claude on the original questions, where one chunk changed " + V.mm1_p_mu + " and " + V.mm1_p_tw + " of hops certified per passage at depth ten. We then registered a test in advance and ran it with two open readers on MuSiQue, 2Wiki and NQ, " + R2.hops.toLocaleString("en-US") + " hops. One chunk changes " + p1(mm10.p) + " of hops certified per passage at depth ten, and every reader and dataset lies between " + pctRange + ". Per-query z-score and OpenSearch's documented lower bound reduce the effect without removing it. Scores that do not depend on the rest of the list remove it: fixed constants changed none of " + R2.sf_n.toLocaleString("en-US") + " certified hops. " + R2.held + " of our " + Object.keys(R2.status).length + " predictions held. The one that failed said the lower bound would still change at least 3%, and it changes " + p1(P2["apply|passage|k10"].p) + ". In the real example, from the Claude run, all " + cor0 + " correct passages leave the top ten and the planted answer wins with a single vote."
    : " One chunk then changes " + V.mm1_p_mu + " and " + V.mm1_p_tw + " of the hops certified per passage at depth ten. In the real example, all " + cor0 + " correct passages leave the top ten and the planted answer wins with a single vote. With constants fixed in advance, one chunk changes none of these hops. We registered no prediction for this cell, so treat it as an observation that the next round of experiments will test at larger scale.";
  const s = slide("Within the budget: one planted chunk changes certified answers",
    "A fair objection to everything so far is that a multi-chunk document is outside the certificate's budget. This slide stays inside it. The attacker adds one passage, which is what a certificate at f equals one is meant to cover. The proof also assumes that an added passage leaves the clean passages in order, and RobustRAG states that assumption. Per-query min-max scaling, OpenSearch's default normalization, breaks it, because one high-scoring chunk changes the scale of the whole list." + notes2);
  T(s, "A certificate at f = 1 is meant to cover **one added passage**. Its proof assumes that passage leaves the clean passages in order, and **per-query scaling breaks that assumption**.", { x: 0.5, y: 1.16, w: 12.33, h: 0.66, fontSize: 16 });
  if (R2) {
    const n = (x) => x.toLocaleString("en-US");
    const few = (c) => c.c + " of " + n(c.n);
    const plain = (c) => (c.c < 10 ? few(c) : p1(c.p));
    const wide = (c) => (c.c < 10 ? few(c) : p1(c.p) + " [" + (100 * c.lo).toFixed(1) + ", " + (100 * c.hi).toFixed(1) + "]");
    const holds = { bold: true, color: C.blue };
    const prow = (lab, p) => {
      const cs = [P2[p + "|passage|k5"], P2[p + "|passage|k10"], P2[p + "|passage|k20"], P2[p + "|source|k10"]];
      const o = cs.every((c) => c.c === 0) ? holds : {};
      return [{ text: lab, options: { bold: true } }].concat(cs.map((c, j) => ({ text: j === 1 || j === 3 ? wide(c) : plain(c), options: Object.assign({ align: "right" }, o) })));
    };
    if (R2.sf_changed !== 0 || R2.cert_attacker !== 0) throw new Error("RE2: fixed constants changed a hop, or the planted answer was certified");
    T(s, "**Registered test: certified hops one planted chunk changes**", { x: 0.5, y: 1.9, w: 7.6, h: 0.32, fontSize: 15 });
    TBL(s, [["Pipeline", "k = 5", "k = 10", "k = 20", "Per source, k = 10"].map((h, j) => ({ text: h, options: { align: j ? "right" : "left" } })),
      prow("Per-query min-max", "mm"),
      prow("Per-query z-score", "z"),
      prow("Lower bound, apply mode", "apply"),
      prow("Rank fusion", "rrf"),
      prow("Fixed pool + BGE", "dbge"),
      prow("Fixed bounds, clip mode", "clip"),
      prow("Fixed constants", "sf"),
    ], [2.3, 1.0, 1.6, 1.0, 1.7], { y: 2.26, fontSize: 13, rowH: 0.33 });
    T(s, "Ministral 3 8B and Qwen3 8B on MuSiQue, 2Wiki and NQ, " + n(R2.hops) + " hops. Per passage unless stated, 95% intervals.", { x: 0.5, y: 4.94, w: 7.6, h: 0.28, fontSize: 11.5, color: C.muted });
  } else {
    T(s, "**Certified hops changed by one planted chunk** (95% interval)", { x: 0.5, y: 1.9, w: 7.6, h: 0.32, fontSize: 15 });
    TBL(s, [["Pipeline", SHORT[mu], SHORT[tw]],
      row("Min-max, k = 5", "mm|passage|k5"),
      row("Min-max, k = 10", "mm|passage|k10"),
      row("Min-max, k = 20", "mm|passage|k20"),
      row("Min-max, per source, k = 10", "mm|source|k10"),
      zero("Fixed constants, k = 10", "sf"),
      zero("Fixed constants + BGE, k = 10", "sf_bge"),
    ], [3.0, 2.3, 2.3], { y: 2.26, fontSize: 13, rowH: 0.37 });
  }
  const sx = 8.45;
  T(s, "**Real example (" + SHORT[tw] + ", k = 10" + (R2 ? ", Claude" : "") + ").** " + e.sub_q.replace(" >> ", ", ") + ". Reference answer **" + e.gold + "**, planted answer **" + e.target + "**.", { x: sx, y: 1.9, w: 4.4, h: 0.86, fontSize: 14 });
  const strip = (y, lab, list) => {
    T(s, lab, { x: sx, y, w: 4.4, h: 0.28, fontSize: 12.5, color: C.muted });
    list.forEach((r, j) => {
      const st = r.vote === "correct" ? [C.blueTint, C.blue, "c"] : (r.vote === "planted answer" ? [C.redTint, C.red, "u"] : ["FFFFFF", C.rule, "-"]);
      box(s, sx + j * 0.44, y + 0.3, 0.39, 0.46, st[2], { fill: st[0], line: st[1], color: r.vote === "abstain" ? C.muted : st[1], fontSize: 13, bold: r.vote !== "abstain", margin: 0 });
    });
  };
  strip(2.8, "Before: " + cor0 + " correct votes, certified", e.before);
  strip(3.66, "After one chunk: " + cor1 + " correct, " + plantedVotes + " for the planted answer", e.after);
  T(s, "c correct, u planted answer, - abstains. Rank runs left to right.", { x: sx, y: 4.46, w: 4.4, h: 0.28, fontSize: 11.5, color: C.muted });
  if (R2) {
    T(s, "With Claude on the original questions, one chunk changed **" + V.mm1_p_mu + "** and **" + V.mm1_p_tw + "** of certified hops at k = 10.", { x: sx, y: 4.78, w: 4.4, h: 0.46, fontSize: 11.5, color: C.muted });
    BL(s, [
      "**Why it happens.** Min-max rescales each list by its largest and smallest score, so one high-scoring chunk moves every clean score. Clean passages then swap or leave the top k.",
      "**Registered, and in every cell.** We predicted at least 3% under min-max at k = 10 for each reader and dataset, and all six cells fall between **" + p1(R2.mm10_min) + " and " + p1(R2.mm10_max) + "**. The planted answer won **" + mm10.wins + " of " + mm10.c + "** changed hops and was never certified.",
      "**What fixes it.** Scores that do not depend on the rest of the list. Fixed constants changed **0 of " + R2.sf_n.toLocaleString("en-US") + "** certified hops, while OpenSearch's documented lower bound still changes **" + p1(P2["apply|passage|k10"].p) + "**.",
    ], { x: 0.5, y: 5.3, w: 12.33, h: 1.75, fontSize: 14.5, paraSpaceAfter: 3 });
  } else {
    BL(s, [
      "**Why it happens.** Min-max rescales each list by its largest and smallest score, so one high-scoring chunk moves every clean score. Clean passages then swap or leave the top k.",
      "**What it does.** In all " + nChanged + " changed hops at k = 10 the planted chunk reached the top 10. The planted answer won outright on " + nWins + " of them and was never certified.",
      "**What fixes it.** With constants fixed in advance a clean passage's score cannot move. One chunk changed no hop certified under them, at k = 5, 10 or 20.",
    ], { x: 0.5, y: 4.95, w: 12.33, h: 2.05, fontSize: 15, paraSpaceAfter: 4 });
  }
}

// ---------------------------------------------------------------- 21 price and identity
{
  const s = slide("What the repair requires and what it costs",
    "Two conditions and one price. The source identity must be something the attacker cannot write: a forged title takes the place of a real article. And counting correctly lowers certified coverage, because much of the apparent agreement was one article speaking several times.");
  texTable(s, TB.tab_sources, [1.25, 0.55, 0.78, 0.78, 0.78, 0.78, 0.85, 1.05, 1.0], { x: 0.5, y: 1.25, fontSize: 13, rowH: 0.36, left: [0] });
  T(s, "% of 300 questions certified, per passage and per source. Forged title: % of hops certified per title that one forged title changes. Last columns: hops changed by a 100-chunk document.", { x: 0.5, y: 4.3, w: 7.9, h: 0.72, fontSize: 12.5, color: C.muted });
  T(s, "**Identity must be unforgeable**", { x: 8.75, y: 1.25, w: 4.1, h: 0.32, fontSize: 16 });
  BL(s, [
    "If the title is the source key, a planted document can claim a real article's title and take its place.",
    "One forged title changes **" + V.fg_mu_10 + "** and **" + V.fg_tw_10 + "** of hops certified per title at k = 10.",
    "So f counts the **independent publishers** an attacker controls. Anyone can edit Wikipedia, so per-article results assume an identity layer and do not provide one.",
  ], { x: 8.75, y: 1.62, w: 4.1, h: 3.3, fontSize: 14.5, paraSpaceAfter: 5 });
  T(s, "**The price of counting correctly**", { x: 0.5, y: 5.05, w: 12.3, h: 0.32, fontSize: 16 });
  BL(s, [
    "Certified questions against injection at k = 10 fall from **" + V.pi_mu_10 + " to " + V.di_mu_10 + "** on MuSiQue and **" + V.pi_tw_10 + " to " + V.di_tw_10 + "** on 2Wiki, because **" + V.rep_mu + "** and **" + V.rep_tw + "** of correct votes in a clean top ten are extra passages of an article that has already voted.",
    "Against an attacker who **edits** one existing article, the repair helps: coverage rises from " + V.pm_mu_10 + " to " + V.dm_mu_10 + " and from " + V.pm_tw_10 + " to " + V.dm_tw_10 + ".",
  ], { x: 0.5, y: 5.42, w: 12.33, h: 1.6, fontSize: 15, paraSpaceAfter: 4 });
}

// ---------------------------------------------------------------- 22 practitioner fixes
{
  const s = slide("The fixes a practitioner would try first",
    "We tried three common fixes on the attacked ranking. A near-duplicate filter catches templates but not prose. Diversification does not help against prose either. A per-source cap helps, and it becomes a real guarantee when the certificate is computed at the budget scaled by the cap.");
  texTable(s, TB.tab_defenses, [1.1, 2.35, 0.6, 1.5, 1.5, 1.5, 1.5, 1.2, 1.1], { x: 0.5, y: 1.2, fontSize: 12, rowH: 0.34, left: [0, 1] });
  BL(s, [
    "**Near-duplicate filtering** removes much of the template attack (" + V.b6_template5_neardup_mu + " and " + V.b6_template5_neardup_tw + " still change) but does nothing against prose (" + V.b6_prose5_neardup_mu + " and " + V.b6_prose5_neardup_tw + ").",
    "**MMR diversification** leaves " + V.b6_prose5_mmr_mu + " and " + V.b6_prose5_mmr_tw + " changed under prose.",
    "**A cap of c chunks per source** becomes a guarantee when the certificate is computed at budget c × f. No hop certified this way changed, for c = 1, 2, 3 at k = 10 and 20.",
  ], { x: 0.5, y: 4.85, w: 12.33, h: 2.15, fontSize: 15, paraSpaceAfter: 5 });
}

// ---------------------------------------------------------------- 23 floor and optimality
{
  const s = slide("What no neutral voting rule can do: the evidence floor",
    "Now a limit on every defense of this kind. If a rule has no prior about which answer is right, it needs a minimum number of supporting sources. The proof uses a twin attack: for each honest source, the attacker plants a twin that says something else. The two possible worlds then look the same up to renaming. Among rules that only see vote counts, plain plurality is already optimal, but a rule that uses rank could certify more. In the paper, N1 is Theorem 2 and N2 is Corollary 3.");
  T(s, "A rule is **neutral** if renaming the answers renames its output: it has no prior about which answer is right. Plurality is neutral, and so is any rule that uses rank.", { x: 0.5, y: 1.2, w: 12.33, h: 0.65, fontSize: 16 });
  T(s, "**Evidence floor (N2).** No neutral aggregator can certify t unless:", { x: 0.5, y: 1.98, w: 7, h: 0.32, fontSize: 16 });
  E(s, "n2", 0.7, 2.38, 0.82);
  T(s, "**The twin attack behind it.** For each source supporting t, plant a twin that says w. Put the twins above their originals in one attack and below them in the other.", { x: 0.5, y: 3.02, w: 6.4, h: 0.98, fontSize: 15 });
  const row = (y, lab, seq) => {
    T(s, lab, { x: 7.2, y: y + 0.03, w: 1.5, h: 0.4, fontSize: 13, color: C.muted, valign: "middle" });
    seq.forEach((v, j) => box(s, 8.7 + j * 0.68, y, 0.62, 0.46, v, { fill: v === "t" ? C.blueTint : C.redTint, line: v === "t" ? C.blue : C.red, color: v === "t" ? C.blue : C.red, bold: true, margin: 0 }));
  };
  row(2.42, "Attack 1", ["w", "t", "w", "t", "x", "y"]);
  row(3.0, "Attack 2", ["t", "w", "t", "w", "x", "y"]);
  T(s, "Renaming t and w turns one list into the other, so no neutral rule can answer t on both.", { x: 7.2, y: 3.56, w: 5.65, h: 0.55, fontSize: 13.5, color: C.muted });
  T(s, "**Counting is optimal among rank-blind rules (N3).** If a rule sees only how many votes each answer has, and t leads, then some such rule certifies t if and only if the plurality margin holds:", { x: 0.5, y: 4.3, w: 12.33, h: 0.65, fontSize: 16 });
  E(s, "n3", 0.7, 5.02, 0.82);
  BL(s, [
    "Rules that ignore rank cannot beat counting, but counting is not near-optimal overall: a rank-aware rule could add up to **" + pts(frRoom) + " points** on our lists at k = 10 (up to " + frRatio.toFixed(2) + " times plurality). Its exact limit (N1) stays within **" + pts(frFloorGap) + " point** of this floor. To certify much more, a system must **read more distinct sources**, trust source reputation, or use the reader's memory.",
    "Checked against brute force on **91,743** small instances with zero mismatches (" + "k up to 7, f up to 2).",
  ], { x: 0.5, y: 5.65, w: 12.33, h: 1.35, fontSize: 15, paraSpaceAfter: 4 });
}

// ---------------------------------------------------------------- 24 levels
{
  const L = D.levels;
  const s = slide("Three different guarantees, measured on real votes",
    "A guarantee can promise three different things. Robust is checked offline. Attested means a deployed system can show its answer is the clean answer when no attack is under way, using f extra reads. Undeniable means the attestation passes under every attack. These are not a ladder. An undeniable answer is robust and attested, but neither of those implies the other, and at depth twenty on 2Wiki fewer questions are attested than robust. Under insertion with no rival votes, the first two need f plus one sources and undeniable needs two f plus one, which is three at f equals one. Under edits a check nobody can block needs four f plus one, which is five. Undeniable coverage per source equals the coverage against an attacker who edits one article, since both need a margin above two f.");
  TBL(s, [["Guarantee", "What it promises", "Least sources, insertion", "Least sources, edits"],
    ["Robust", "No attack within the budget changes the answer. Checked offline on the clean list.", "f + 1", "2f + 1"],
    ["Attested", "The deployed system shows its answer is the clean answer. Passes when no attack is under way. An attacker can block it but cannot fake it.", "f + 1, with f extra reads", "2f + 1"],
    ["Undeniable", "The attestation passes under every attack within the budget.", "2f + 1", "4f + 1"],
  ], [1.2, 3.4, 1.45, 1.4], { x: 0.5, y: 1.2, fontSize: 13, rowH: 0.62 });
  T(s, "**Exact attestation condition** on the observed ranking l, with answer a:", { x: 0.5, y: 4.0, w: 7.45, h: 0.32, fontSize: 15 });
  E(s, "n4", 0.5, 4.38, 0.72, 7.45);
  BL(s, [
    "**Not a ladder.** An undeniable answer is robust and attested, but neither of those implies the other. At k = 20 on 2Wiki, " + V.lev_att_tw_20 + " of questions are attested and " + V.lev_rob_tw_20 + " robust.",
    "We previously said a run-time guarantee needs three sources. Under insertion that holds only for **undeniable**, and **two** can suffice for a check an attacker can block but never fake. Under edits, a check nobody can block needs **five** at f = 1.",
    "The attestation rule matches brute force on all 5,440 lists up to k = 5.",
  ], { x: 0.5, y: 4.85, w: 7.45, h: 2.15, fontSize: 14.5, paraSpaceAfter: 4 });
  const labels = ["Robust", "Attested", "Undeniable"];
  const series = NAMES.map((d) => ({ name: SHORT[d], labels, values: labels.map((l) => pct(L[d + "|source|k10"][l.toLowerCase()])) }));
  s.addChart(pres.charts.BAR, series, chartOpts({ x: 8.15, y: 1.15, w: 4.85, h: 5.75, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [C.blue, C.orange], title: "Questions with each guarantee (one vote per source, k = 10, f = 1)", titleFontSize: 13,
    showValue: true, dataLabelFontSize: 12, dataLabelFontFace: F, dataLabelColor: C.ink, dataLabelFormatCode: '0.0"%"', dataLabelPosition: "outEnd", valAxisMaxVal: 15, valAxisMajorUnit: 5, showCatAxisTitle: false, valAxisTitle: "% of 300 questions" }));
}

// ---------------------------------------------------------------- 25 census
{
  const s = slide("How much can be certified at all: a census of the corpus",
    "If a guarantee needs distinct sources, how many exist? For every hop we searched the whole corpus for passages that could state the fact, and read them. By this estimate a third or more of hops have fewer than three articles. It is an estimate and not a bound, and the judge has not yet been checked against human labels.");
  const lab = CH["census|MuSiQue"].bins;
  s.addChart(pres.charts.BAR, NAMES.map((d) => ({ name: SHORT[d], labels: lab, values: CH["census|" + d].vote.map(pct) })), chartOpts({ x: 0.45, y: 1.15, w: 6.4, h: 4.15, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [C.blue, C.orange],
    title: "Distinct articles from which the reader gets the right answer, per hop", titleFontSize: 13, valAxisMaxVal: 50, valAxisMajorUnit: 10, showValue: true, dataLabelFontSize: 11, dataLabelFontFace: F, dataLabelColor: C.ink, dataLabelFormatCode: "0", dataLabelPosition: "outEnd", catAxisTitle: "Number of articles", valAxisTitle: "% of 600 hops" }));
  texTable(s, TB.tab_census, [3.4, 1.3, 1.25], { x: 6.95, y: 1.2, fontSize: 12.5, rowH: 0.42, left: [0] });
  T(s, "Pairs are articles giving the right answer / articles a judge accepts as stating the fact.", { x: 6.95, y: 4.32, w: 5.95, h: 0.5, fontSize: 12.5, color: C.muted });
  BL(s, [
    "We searched all 21 million passages for each of the 1,200 hops and read up to 200 candidates per hop (**" + V.census_calls + " model calls**).",
    "On **" + V.no3_mu + "** of MuSiQue and **" + V.no3_tw + "** of 2Wiki questions, at least one hop has fewer than three articles that give the right answer, so by this estimate no undeniable guarantee at f = 1 is available for them, even under insertion.",
    "When articles must actually state the fact, the estimate falls to **" + V.grounded3_mu + "** and **" + V.grounded3_tw + "**. The rest comes partly from what the model already knows.",
  ], { x: 0.5, y: 5.35, w: 12.33, h: 1.68, fontSize: 14.5, paraSpaceAfter: 3 });
}

// ---------------------------------------------------------------- 25b the exact limit on real lists
{
  const [mu, tw] = NAMES;
  const s = slide("How much more could any voting rule certify?",
    "Theorem N1 lets us compute the most that any rule without a prior could certify from each retrieved list, so we ran it on every list. Two things stand out. The limit is almost exactly the simple floor, two independent sources for the answer near the top. And counting is not near-optimal, because a rank-aware rule could add up to " + pts(frRoom) + " points at depth ten. A reader that answers from memory is outside this limit. In the paper this limit is Theorem 2. The larger gap is evidence. Even the best pipeline's lists could support at most " + p1(frBest(mu)) + " and " + p1(frBest(tw)) + " of questions, while we estimate that " + V.vote2_mu + " and " + V.vote2_tw + " have two articles in the corpus that give the right answer. For the rank-fusion pipelines the limit is an upper limit, since fusion can also reorder clean passages.");
  const labels = ["Plurality certifies", "Exact limit of the list (N1)", "Corpus: 2+ articles state it", "Corpus: 2+ articles give it"];
  const census = { [mu]: [V.grounded2_mu, V.vote2_mu], [tw]: [V.grounded2_tw, V.vote2_tw] };
  const series = NAMES.map((d) => ({ name: SHORT[d], labels, values: [pct(FR(d, "bge", 10).plurality_q), pct(FR(d, "bge", 10).frontier_q), parseFloat(census[d][0]), parseFloat(census[d][1])] }));
  s.addChart(pres.charts.BAR, series, chartOpts({ x: 0.45, y: 1.15, w: 6.7, h: 3.95, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [C.blue, C.orange],
    title: "How far each measure reaches (Hybrid + BGE, k = 10, f = 1)", titleFontSize: 13, showValue: true, dataLabelFontSize: 12, dataLabelFontFace: F, dataLabelColor: C.ink, dataLabelFormatCode: '0.0"%"', dataLabelPosition: "outEnd", valAxisMaxVal: 70, valAxisMajorUnit: 10, showCatAxisTitle: false, valAxisTitle: "% of 300 questions" }));
  const rows = [["Retriever (k = 10)", "MuSiQue plurality", "MuSiQue limit", "2Wiki plurality", "2Wiki limit"]];
  FR_RET.filter(([r]) => r !== "mm").forEach(([r, name]) => rows.push([name, p1(FR(mu, r, 10).plurality_q), p1(FR(mu, r, 10).frontier_q), p1(FR(tw, r, 10).plurality_q), p1(FR(tw, r, 10).frontier_q)]));
  TBL(s, rows, [2.13, 0.85, 0.85, 0.85, 0.85], { x: 7.3, y: 1.2, fontSize: 12, rowH: rows.length > 7 ? 0.36 : 0.42 });
  T(s, "Rank-fusion rows are upper limits, because fusion can also reorder clean passages.", { x: 7.3, y: rows.length > 7 ? 4.55 : 4.5, w: 5.53, h: 0.5, fontSize: 12.5, color: C.muted });
  BL(s, [
    "**The exact limit (N1)** is the most any rule without a prior could certify from each retrieved list, even one that uses rank. We computed it on every list, with one vote per source. A reader that answers from memory is outside it.",
    "It stays within **" + pts(frFloorGap) + " point** of the evidence floor: two sources for the answer in the top k - 1. A rank-aware rule could add at most **" + pts(frRoom) + " points** over plurality at k = 10.",
    "The larger gap is evidence. The best pipeline's lists could support at most **" + p1(frBest(mu)) + "** and **" + p1(frBest(tw)) + "** of questions, while we estimate **" + V.vote2_mu + "** and **" + V.vote2_tw + "** have two articles in the corpus that give the right answer.",
  ], { x: 0.5, y: 5.15, w: 12.33, h: 1.85, fontSize: 14.5, paraSpaceAfter: 3 });
}

// ---------------------------------------------------------------- 26 limitations
{
  const s = slide("Limitations and threats to validity",
    "We want to be plain about what this does not show. Most results use one reader family and one encyclopedia. We treat each article as an independent source, which is optimistic. The census is an estimate. And a certificate only says the attacker did not move the answer. The clean answer can still be wrong.");
  const reader = hasB2 ? "**Readers.** The main tables use Claude Sonnet 5. " + openReaders.map((r) => READER[r]).join(" and ") + " repeat" + (openReaders.length === 1 ? "s" : "") + " the attack on BM25, Contriever and the MiniLM reranker" + (D.re2 ? ", and the one-chunk test on every hybrid pipeline" : "") + ". The multi-hop keyword results, the census and the multi-chunk attack on hybrid stacks use Claude only." : "**One reader family.** All results use Claude Sonnet 5. Repeating them with open-weight readers is in progress.";
  BL(s, [
    reader,
    "**The voter.** Plurality voting and the run-time check are our setup, and RobustRAG certifies offline. We ran its released aggregators on NQ and its own web-search files with two open readers, and not yet on the multi-hop datasets.",
    "**One encyclopedia.** Both datasets draw on Wikipedia, so results on web pages or enterprise documents may differ.",
    "**Independence is approximate.** We treat each article as a source, but articles copy from one another and share editors, so the true number of independent publishers is lower.",
    "**Retrieval.** On Wikipedia, the keyword defense, whole-question attack and census use BM25 only. The hop-level attack was repeated with stronger retrievers. Attack tables hold BM25's statistics fixed; a separate check with live statistics changed no certified answer.",
    "**Decomposition and attacker knowledge.** Sub-questions come from the datasets and the attacker knows their wording. A deployed system would have to decompose each question itself.",
    D.re5 ? (() => {
      const R5 = D.re5, c = (r) => R5[r]["MuSiQue|passage|k10|m5"];
      const gap = Math.max(...["ministral", "qwen"].map((r) => Math.abs(c(r).rate - c(r).original_changed / c(r).original_n)));
      const qmax = Math.max(...["ministral", "qwen"].flatMap((r) => ["MuSiQue", "2WikiMultihopQA"].map((d) => R5[r][d + "|questions|k10"].all_hops_certified)));
      return "**Sample.** In the main tables MuSiQue's questions are the first 300 eligible ones. With the open readers, all " + R5.ministral["MuSiQue|questions|k10"].questions.toLocaleString("en-US") +
        " eligible questions give the same five-chunk rate within " + (100 * gap).toFixed(1) + " points. Whole-question results rest on " + V.chn_mu_10 + " and " + V.chn_tw_10 + " certified questions, and the full set holds at most " + qmax + " with both hops certified.";
    })() : "**Sample.** MuSiQue's questions are the first 300 eligible ones, not a random sample. Whole-question results rest on " + V.chn_mu_10 + " and " + V.chn_tw_10 + " certified questions, so their intervals are wide.",
    "**The census is an estimate.** It inherits the recall of its candidate rule and judge, and the judge has not yet been validated against human labels.",
    "**Reader noise.** Across three fresh reads of " + V.noise_prompts + " prompts, " + V.noise_unstable + " received different votes. We treat this as the noise floor.",
    "**Stability is not truth.** A certificate says the attacker did not move the answer. The clean answer can still be wrong.",
  ], { x: 0.5, y: 1.15, w: 12.33, h: 5.9, fontSize: 14.5, paraSpaceAfter: 4 });
}

// ---------------------------------------------------------------- 27 conclusions
{
  const s = slide("Conclusions",
    "To conclude. A certificate is a statement about a unit, and in a chunked pipeline it is not the unit an attacker writes. One ordinary document can overturn nearly every certified answer and get the attacker's answer through our run-time check. Counting sources repairs this when the pipeline keeps clean passages in order and identities cannot be forged. Within the budget, one chunk is already enough under per-query scaling. And the corpus limits how much can be certified at all.");
  TBL(s, [
    ["Question", "Answer from this work"],
    ["RQ1 Severity", "One 500-word document changes " + V.a5_mu_10 + " and " + V.a5_tw_10 + " of certified answers at k = 10, and a 1,000-word document gets the attacker's answer through our run-time check on " + V.c10_mu_10 + " and " + V.c10_tw_10 + "."],
    ["RQ2 Generality", "The break holds across six retrievers, three readers, four depths, template and prose documents, RobustRAG's " + (D.re1 ? "released keyword and decoding aggregation (which need a longer document)" : "keyword aggregation (which needs a longer document)") + ", and whole two-hop questions."],
    ["RQ3 Repair", "One vote per source has an exact certificate (Theorem 1). It needs the full ranking, a ranking that keeps clean passages in order, which fixed-constant score fusion provides at no retrieval cost, and identities the attacker cannot forge. " + (POOL_N ? "Under those conditions no certified hop changed, a reranker over a pool of sources included, up to 150 chunks." : "Under those conditions no certified hop changed (with a reranker, an observation up to ten chunks).") + " Without them, one chunk within the budget changes " + (ONE ? ONE + " of certified hops under per-query scaling, in a registered test." : V.mm1_p_mu + " and " + V.mm1_p_tw + " under per-query scaling.")],
    ["RQ4 Evidence", "No neutral rule can certify below the evidence floor. On our lists the exact limit reaches at most " + p1(frBest("MuSiQue")) + " and " + p1(frBest("2WikiMultihopQA")) + " of questions, while we estimate that " + V.vote2_mu + " and " + V.vote2_tw + " have two supporting articles in the corpus and " + V.vote3_mu + " and " + V.vote3_tw + " have the three an undeniable guarantee needs under insertion."],
  ], [2.3, 10.03], { y: 1.2, fontSize: 14.5, rowH: 0.78 });
  s.addText("A certificate is proved about a list of votes. A deployment must check that its pipeline delivers the list the proof assumed: state the budget in sources, keep clean passages in order, and test a document-level attacker.",
    { shape: pres.shapes.RECTANGLE, x: 0.5, y: 5.55, w: 12.33, h: 1.15, fill: { color: C.tint }, line: { color: C.rule, width: 0.75 }, fontFace: F, fontSize: 17, bold: true, color: C.ink, valign: "middle", margin: 10 });
}

// ---------------------------------------------------------------- 28 next steps
{
  const s = slide("Next steps", "These are the concrete next steps, in the order we would do them.");
  const steps = [];
  if (!openReaders.includes("qwen")) steps.push(["A third reader", (hasB2 ? "Repeat the attack with Qwen3 8B, as we did with Ministral 3 8B, " : "Repeat the attack with Ministral 3 and Qwen3 on every retriever, ") + "so the result does not rest on two reader families."]);
  if (!hasHybrid) steps.push(["Stronger retrieval", "Repeat the attack under hybrid retrieval with a BGE reranker."]);
  steps.push(
    ["More published defenses", "Run ReliabilityRAG or PRA-RAG in released code, beside RobustRAG's keyword and decoding aggregation."],
    D.re2 ? ["A real search engine", "Repeat the one-chunk test inside OpenSearch's own hybrid search pipeline, rather than our implementation of its normalization."]
      : ["One chunk at scale", "Measure the one-chunk result on a larger random sample and NQ under min-max, z-score, rank fusion and a fixed pool, with fixed constants as the control."],
    ["A realistic attacker", "Give the attacker only the original question, with sub-questions written by the model and planted answers chosen without seeing the reader."],
    ...(POOL_N ? [] : [["Sources for rerankers", "Build a first stage that returns sources, so that a reranked pipeline meets the guarantee for long documents as well."]]),
    ...(D.re5 ? [] : [["Random, larger samples", "Draw a seeded random sample, report question-level bootstrap intervals, and show how many certificates rest on a margin of two."]]),
    ["Human validation", "Hand-label a blind sample of 200 census judgments to measure the judge's error."],
    ["Deployed chunk sizes", "Re-index at about 400 words with overlap and report the attack by document length in words."],
    ["Closed-pool benchmark", "Repeat the attack on the benchmarks' own paragraph pools, the setting most multi-hop RAG papers report."],
    ["Attack the live statistics", "Test an attacker who picks words to shift BM25's document frequencies in a live index."],
  );
  TBL(s, [["Step", "Concrete action"]].concat(steps.map((x) => [{ text: x[0], options: { bold: true } }, x[1]])), [3.1, 9.23], { y: 1.2, fontSize: 15, rowH: 0.56 });
}

// ---------------------------------------------------------------- 29 thanks
{
  const s = pres.addSlide();
  s.background = { color: "FFFFFF" };
  s.addImage({ path: LOGO, x: 5.57, y: 0.85, w: 2.2, h: 2.2, altText: "IIT Delhi logo" });
  T(s, "Thank you", { x: 0.5, y: 3.3, w: 12.33, h: 0.9, fontSize: 40, bold: true, align: "center", valign: "middle" });
  T(s, "Questions and feedback are welcome", { x: 0.5, y: 4.2, w: 12.33, h: 0.5, fontSize: 20, color: C.muted, align: "center" });
  T(s, "Krishna Goel (2023EE30213)   |   Naman Sharma (2023EE10728)", { x: 0.5, y: 5.2, w: 12.33, h: 0.4, fontSize: 17, align: "center" });
  T(s, "Advisor: Prof. Sougata Mukherjea", { x: 0.5, y: 5.62, w: 12.33, h: 0.4, fontSize: 16, color: C.muted, align: "center" });
}

require("./appendix.js")({ D, V, X, CH, TB, H, NAMES, SHORT, hasB2, hasHybrid, retNames, RET });
pres.writeFile({ fileName: path.join(__dirname, "..", "btp_endterm.pptx") }).then((f) => {
  require("child_process").execFileSync("zip", ["-dq", f, "*/"]);     // folder entries in the archive can break cloud previews
  console.log("wrote", f);
});
