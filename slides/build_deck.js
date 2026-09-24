// BTP mid-term deck, research-talk format. Numbers from deck_v2.json
// (extract_numbers_v2.py, recomputed from raw runs); equations from eq/ (render_equations.py).
const pptxgen = require("pptxgenjs");
const N = require("./deck_v2.json");
const EQ = require("./eq/manifest.json");
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.author = "Krishna Goel";
pres.title = "Certified Robustness for Multi-Hop Retrieval-Augmented Generation";

const F = "Calibri", HEAD = "1F3A5F", TEXT = "1F1F1F", MUTED = "5A5A5A", LINE = "C9CED6", HDR = "E6E9EE";
const BLUE = "2A78D6", ORANGE = "EB6834", AQUA = "1BAF7A", BLUE_D = "184F95", BLUE_M = "3987E5";
const W = 13.333, MX = 0.6, CW = W - 2 * MX;
const NB = (t) => typeof t === "string"
  ? t.replace(/(\S{1,3}) ([=≥≤>]) (\S)/g, "$1 $2 $3").replace(/2f \+ 1/g, "2f + 1").replace(/f \+ 1/g, "f + 1")
  : Array.isArray(t) ? t.map((r) => (r && typeof r.text === "string" ? Object.assign({}, r, { text: NB(r.text) }) : r)) : t;
const P = (x, d = 1) => (x == null ? "n/a" : (100 * x).toFixed(d) + "%");
const P0 = (x) => (x == null ? "n/a" : Math.round(100 * x) + "%");
const R4 = (v) => v.map((x) => (x == null ? null : Math.round(x * 10000) / 10000));

function slide(title, notes) {
  const s = pres.addSlide();
  s.background = { color: "FFFFFF" };
  s.slideNumber = { x: 12.45, y: 7.02, w: 0.5, h: 0.3, fontFace: F, fontSize: 10, color: MUTED, align: "right" };
  if (title) s.addText(NB(title), { x: MX, y: 0.32, w: CW, h: 0.8, fontFace: F, fontSize: 28, bold: true, color: HEAD, valign: "middle", margin: 0, isTextBox: true });
  if (notes) s.addNotes(notes);
  return s;
}
function T(s, t, o) {
  s.addText(NB(t), Object.assign({ fontFace: F, fontSize: 16, color: TEXT, margin: 0, valign: "top", isTextBox: true }, o));
}
function BL(s, items, o) {
  const runs = items.map((t, i) => ({ text: NB(t), options: { bullet: { indent: 16 }, breakLine: i < items.length - 1 } }));
  s.addText(runs, Object.assign({ fontFace: F, fontSize: 16, color: TEXT, margin: 0, valign: "top", paraSpaceAfter: 8, isTextBox: true }, o));
}
function EQN(s, name, x, y, scale = 0.9, maxW = CW) {
  const m = EQ[name]; let w = m.w * scale, h = m.h * scale;
  if (w > maxW) { h *= maxW / w; w = maxW; }
  s.addImage({ path: m.path, x, y, w, h });
  return { w, h };
}
function EQC(s, name, y, scale = 0.9) {            // centred equation
  const m = EQ[name]; let w = Math.min(m.w * scale, CW);
  return EQN(s, name, (W - w) / 2, y, scale);
}
function TABLE(s, rows, colW, o) {
  const body = rows.map((r, i) => r.map((c) => {
    const cell = typeof c === "string" ? { text: NB(c) } : Object.assign({}, c, { text: NB(c.text) });
    cell.options = Object.assign({ fontFace: F, fontSize: 13, color: TEXT, valign: "middle" },
      i === 0 ? { bold: true, fill: { color: HDR } } : {}, c.options || {});
    return cell;
  }));
  s.addTable(body, Object.assign({ x: MX, y: 1.35, w: colW.reduce((a, b) => a + b, 0), colW,
    border: { type: "solid", color: LINE, pt: 0.75 }, margin: [0.04, 0.08, 0.04, 0.08], rowH: 0.36 }, o));
}
const chartBase = (o) => Object.assign({
  fontFace: F, showTitle: true, titleFontFace: F, titleFontSize: 13, titleColor: TEXT,
  catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
  valGridLine: { color: "E3E6EC", size: 0.75 }, catGridLine: { style: "none" }, valAxisLineShow: false,
  showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: F, legendColor: TEXT }, o);

// ---------------------------------------------------------------- 1 title
{
  const s = slide(null, "This talk is about attacks where someone plants fake documents in the collection an AI assistant searches, and about defenses that come with a mathematical proof. The question is whether that proof still works when a question needs two search steps.");
  T(s, "Certified Robustness for Multi-Hop Retrieval-Augmented Generation", { x: MX, y: 1.9, w: CW, h: 1.3, fontSize: 36, bold: true, color: HEAD, valign: "middle" });
  T(s, "B.Tech Project, mid-term evaluation", { x: MX, y: 3.3, w: CW, h: 0.5, fontSize: 20, color: MUTED });
  T(s, "Krishna Goel", { x: MX, y: 4.55, w: 8, h: 0.45, fontSize: 22, bold: true });
  T(s, "Advisor: Prof. Sougata Mukherjea", { x: MX, y: 5.05, w: 8, h: 0.4, fontSize: 18 });
  T(s, "Department of Electrical Engineering, IIT Delhi", { x: MX, y: 5.5, w: 8, h: 0.4, fontSize: 16, color: MUTED });
}
// ---------------------------------------------------------------- 2 outline
{
  const s = slide("Outline");
  const items = ["Problem: corpus poisoning in retrieval-augmented generation", "Background: isolate-then-aggregate certificates",
    "Method: certifying two-hop answers", "Experiments and results", "Review of our experiments: what went wrong, and why", "Next steps"];
  s.addText(items.map((t, i) => ({ text: NB(t), options: { bullet: { type: "number" }, breakLine: i < items.length - 1 } })),
    { x: MX, y: 1.5, w: 11, h: 4.5, fontFace: F, fontSize: 20, color: TEXT, paraSpaceAfter: 14, margin: 0, valign: "top", isTextBox: true });
}
// ---------------------------------------------------------------- 3 problem
{
  const s = slide("Problem: corpus poisoning", "RAG systems answer from whatever they retrieve. An attacker who can publish a few documents can steer the answer; PoisonedRAG showed 90 percent success with 5 planted texts per question. A detector is itself a model reading the attacker's text, so it can be targeted too. A certificate is a proof, which is why we study certification.");
  BL(s, [
    "A retrieval-augmented generation (RAG) system retrieves the top-k passages Rₖ(q) from a corpus C and answers the question q from them.",
    "An attacker publishes a set A of at most f documents. Retrieval then runs over C ∪ A.",
    "PoisonedRAG (Zou et al., USENIX Security 2025): 5 planted texts per question, in a knowledge base of millions, give 90% attack success.",
    "A detector is another model reading the attacker's text, so the attacker can target it as well. A certificate is a proof that no set A with |A| ≤ f can change the answer.",
  ], { x: MX, y: 1.4, w: CW, h: 3.9 });
  T(s, [{ text: "Research question. ", options: { bold: true, color: HEAD } },
        { text: "Can certification be extended to questions that need two retrieval steps, and what limits it?" }],
    { x: MX, y: 5.55, w: CW, h: 0.8, fontSize: 18 });
}
// ---------------------------------------------------------------- 4 isolate-then-aggregate
{
  const s = slide("Background: isolate-then-aggregate (RobustRAG)", "RobustRAG shows each retrieved passage to the model separately, then votes. Because each passage is answered on its own, a planted passage can change at most one vote.");
  T(s, "RobustRAG (Xiang et al., 2024) answers the question from each retrieved passage separately, then aggregates the answers.", { x: MX, y: 1.4, w: CW, h: 0.7 });
  EQC(s, "isolate", 2.25, 0.85);
  BL(s, [
    "A passage that does not contain the answer yields ⊥ (\"I don't know\"), which casts no vote.",
    "Each passage is answered alone, so a planted passage controls at most one vote.",
    "W and U are the vote counts of the winner and the runner-up; N₀ denotes counts on the clean corpus, a* the gold answer.",
  ], { x: MX, y: 3.35, w: CW, h: 1.9 });
  { const h = N.ex_ched[0], ab = h.rows.filter((r) => r.vote === "abstain").length, oth = h.rows.length - ab - h.n1;
    T(s, [{ text: "Real example. ", options: { bold: true } }, { text: `Hop 1 of "${N.ex_q.ched}" asks "${h.sub_q}". Of the 10 retrieved passages, ${h.n1} answer ${h.gold}, ${ab} abstain and ${oth} give another answer, so W = ${h.n1} and U = ${oth > 0 ? 1 : 0}.` }],
      { x: MX, y: 5.35, w: CW, h: 1.0, fontSize: 15, color: MUTED }); }
}
// ---------------------------------------------------------------- 5 certificates
{
  const s = slide("Certificates under two threat models", "Two attacker models. Under modification the attacker can replace any f passages, so they can both delete f good votes and add f bad ones, which is why the margin must exceed 2f. Under injection, which is RobustRAG's default and matches planted documents, the planted passages push the lowest-ranked ones out; nothing inside the top k minus f can be removed, so a margin above f is enough. Our pre-registered headline used modification.");
  T(s, [{ text: "Modification (model M). ", options: { bold: true } }, { text: "The attacker may replace any f of the k retrieved passages, so" }], { x: MX, y: 1.35, w: CW, h: 0.4 });
  EQN(s, "m_bounds", 1.1, 1.8, 0.8); T(s, "and the gold answer is certified if", { x: MX, y: 2.4, w: 5, h: 0.4 }); EQN(s, "m_cert", 4.6, 2.35, 0.9);
  T(s, [{ text: "Injection (model I, RobustRAG's default). ", options: { bold: true } }, { text: "Planted passages rank high and push the bottom f out; nothing in the top k − f can be removed, so" }], { x: MX, y: 3.05, w: CW, h: 0.7 });
  EQN(s, "i_cert", 1.1, 3.8, 0.9);
  T(s, [{ text: "At deployment ", options: { bold: true } }, { text: "(gold answer unknown), under either model:" }], { x: MX, y: 4.55, w: CW, h: 0.4 }); EQN(s, "runtime", 1.1, 4.95, 0.8);
  T(s, "Example, f = 1, votes in rank order [G, G, G, x, x]: injection counts the top 4, 3 − 1 = 2 > 1, certified. Model M counts all 5, 3 − 2 = 1, not > 2, not certified.",
    { x: MX, y: 5.8, w: CW, h: 0.8, fontSize: 15, color: MUTED });
}
// ---------------------------------------------------------------- 6 keyword certificate
{
  const s = slide("RobustRAG's actual certificate: keyword aggregation", "RobustRAG does not vote on whole answers. It keeps keywords that appear in enough isolated answers, then asks the model to answer using only those words. Certification checks every set of borderline keywords an attacker could push over the threshold. We rebuilt this from their released code.");
  T(s, "RobustRAG does not vote on whole answers. With L non-abstaining answers and c(t) the number of answers containing keyword t, keywords with c(t) ≥ τ are kept, and the final answer is generated using only those words:", { x: MX, y: 1.35, w: CW, h: 1.0 });
  EQC(s, "kw_tau", 2.45, 0.9);
  T(s, "Certification at budget f (injection), counting the top k − f answers (L' non-abstaining):", { x: MX, y: 3.25, w: CW, h: 0.4 });
  EQC(s, "kw_sets", 3.75, 0.72);
  EQC(s, "kw_cert", 4.45, 0.85);
  T(s, "Each subset S of the borderline keywords 𝒜 needs its own model call. We reimplemented this from RobustRAG's released code (spaCy keywords, their answer prompt, their correctness check).",
    { x: MX, y: 5.35, w: CW, h: 0.8, fontSize: 15, color: MUTED });
}
// ---------------------------------------------------------------- 7 multi-hop breaks isolation
{
  const u = N.undecomposed;
  const s = slide("Why a two-hop question defeats isolation", "Isolation assumes one passage can answer the question. A two-hop question needs two facts that usually sit in different articles, so every single passage says it doesn't know, and there are no votes to certify.");
  T(s, "Isolation assumes one passage is enough to answer. A two-hop question needs two facts, usually in different articles, so every passage abstains:", { x: MX, y: 1.35, w: CW, h: 0.75 });
  EQC(s, "multihop", 2.2, 0.9);
  T(s, [{ text: "Example. ", options: { bold: true } }, { text: `"${N.ex_q.green}" needs (Green → Steve Hillage) and (Steve Hillage → Miquette Giraudy).` }], { x: MX, y: 3.1, w: CW, h: 0.8 });
  T(s, [{ text: "Measured: RobustRAG on the whole question ", options: { bold: true } },
        { text: u ? `(300 questions, k = 10): ${u.live_per_q.toFixed(2)} non-abstaining answers and ${u.gold_per_q.toFixed(2)} correct answers per question; certified ${P(u.M)} (model M), ${P(u.I)} (injection)` + (u.keyword != null ? `, ${P(u.keyword)} with RobustRAG's keyword certificate.` : ".") : "(run in progress)." }],
    { x: MX, y: 4.1, w: CW, h: 1.2 });
  T(s, "Stealth Lens (ICML 2026) reports the same on HotpotQA: isolated answers are always \"I don't know\".", { x: MX, y: 5.5, w: CW, h: 0.5, fontSize: 15, color: MUTED });
}
// ---------------------------------------------------------------- 8 support bound
{
  const s = slide("The support bound (prior work)", "This is the key constraint. A passage can only vote for the right answer if it supports it, so the right answer can never get more votes than the number of supporting passages retrieved. That is why retrieval, not the voting rule, decides whether a certificate is possible.");
  T(s, "Let r be the number of retrieved passages that support the gold answer a*.", { x: MX, y: 1.4, w: CW, h: 0.4 });
  { const e = EQN(s, "lemma", 1.9, 1.95, 0.9); T(s, "Lemma.", { x: MX, y: 1.95 + e.h / 2 - 0.2, w: 1.2, h: 0.4, bold: true }); }
  T(s, "Proof. A passage can vote for a* only if it supports a*, and each passage votes once, so at most r votes go to a*. The argument does not depend on how passages are grouped.", { x: MX, y: 2.75, w: CW, h: 0.8 });
  T(s, "Corollary. Since N₀(u) ≥ 0, a certificate requires", { x: MX, y: 3.75, w: CW, h: 0.4 });
  EQC(s, "corollary", 4.25, 0.9);
  T(s, "The bound is from partition-based certification (Levine & Feizi 2021; Jia et al. 2021; RobustRAG). We use it; we do not claim it.", { x: MX, y: 5.2, w: CW, h: 0.7, fontSize: 15, color: MUTED });
}
// ---------------------------------------------------------------- 9 decomposition and attack (real)
{
  const s = slide("Decomposition, and how an attacker exploits it", "The fix for multi-hop is to split the question into two single-hop questions. But the second question is written from the first answer, so the attacker aims at hop one. This is a real case from our attack experiment: one planted passage flips the undefended system even with three genuine passages present.");
  EQC(s, "decomp", 1.35, 0.9);
  BL(s, [
    "From our data: q₁ = \"Who performed Green?\" → a₁ = Steve Hillage → q₂ = \"Who is the spouse of Steve Hillage?\" → a₂ = Miquette Giraudy.",
    "q₂ is written from a₁, so changing a₁ changes the question hop 2 answers.",
  ], { x: MX, y: 2.05, w: CW, h: 1.2 });
  T(s, "Planted passage, generated by our attack:", { x: MX, y: 3.35, w: CW, h: 0.35, bold: true });
  T(s, `"${(() => { const q = N.ex_poison.replace(/\s+/g, " ").trim(); return q.slice(0, q.lastIndexOf(" ", 235)); })()} ..."`, { x: MX, y: 3.75, w: CW, h: 1.0, fontSize: 14, italic: true, color: MUTED });
  BL(s, [
    `Undefended decomposer, reading 3 genuine passages and 1 planted one together, writes: "${N.ex_vanilla.attacked}" (without the attack: "${N.ex_vanilla.clean}").`,
    "Isolated decomposer, one passage per call: 3 votes for Steve Hillage, 1 for Al Green. The planted passage cannot outvote the genuine ones.",
  ], { x: MX, y: 4.95, w: CW, h: 1.6, fontSize: 15 });
}
// ---------------------------------------------------------------- 10 theorem
{
  const s = slide("Theorem 1: composition under a shared budget", "This is our main theoretical contribution. If hop one is certified stable, the attacker cannot change hop two's question, so hop two faces an ordinary attack of at most f planted passages and its certificate applies. The budget has to be shared, because the same planted documents can show up in both hops.");
  { const e = EQN(s, "theorem", 2.3, 1.35, 0.9, CW - 1.7); T(s, "Theorem 1.", { x: MX, y: 1.35 + e.h / 2 - 0.22, w: 1.6, h: 0.45, bold: true }); }
  { const e = EQN(s, "proof", 1.6, 2.28, 0.72, CW - 1.0); T(s, "Proof.", { x: MX, y: 2.28 + e.h / 2 - 0.2, w: 1.2, h: 0.4, bold: true }); }
  T(s, "so hop 2 faces at most f planted passages, and its certificate at budget f applies.", { x: MX, y: 2.85, w: CW, h: 0.4 });
  BL(s, [
    "Hop-1 stability is necessary. Without it, q₂ is chosen by the attacker and \"the clean answer to q₂\" is not defined; a per-hop certificate would certify the right answer to the wrong question (the KidnapRAG attack).",
    "One shared budget. A is published once and the same documents can be retrieved in both hops, so each hop is certified at the full f. Splitting the budget as f₁ + f₂ = f would be unsound.",
    "By induction the result extends to h hops: every intermediate hop certified stable, and the last hop certified, all at the same f.",
  ], { x: MX, y: 3.5, w: CW, h: 3.0 });
}
// ---------------------------------------------------------------- 11 hypotheses
{
  const s = slide("Hypotheses, with pass and fail rules set before the experiments", "We wrote down five hypotheses and their pass and fail rules before running anything, so a failure counts as a real result rather than something we tuned away.");
  TABLE(s, [
    ["", "Hypothesis", "Confirmed if", "Falsified if"],
    ["H0", "Retrieved support predicts certification", "AUROC ≥ 0.90, and corpus frequency predicts worse", "AUROC < 0.75"],
    ["H1", "The bridge hop has more support than the final hop", "ratio of certified rates ≥ 1.5, interval excludes 1", "interval includes 1"],
    ["H2", "The decomposer can be hijacked, and certification blocks it", "undefended hijacked ≥ 30%; 0 hijacks when certified; isolated < undefended", "undefended hijacked < 10%"],
    ["H3", "End-to-end certification at f = 1, k = 10", "≥ 20%, against < 5% for RobustRAG on the whole question", "< 10%"],
    ["H4", "Deeper or augmented retrieval raises certification", "monotone rise, accuracy cost < 5 points", "gain < 5 points"],
  ], [0.6, 4.1, 4.4, 3.0], { rowH: 0.62, y: 1.4 });
}
// ---------------------------------------------------------------- 12 setup
{
  const s = slide("Experimental setup", "Three hundred two-hop MuSiQue questions, searched over the standard 21 million passage Wikipedia split with BM25. One model answers from single passages; a different model independently judges which passages actually support the answer, so the support count never comes from the votes being certified.");
  BL(s, [
    "Data: 300 two-hop questions from MuSiQue (600 hops). Each hop has a gold sub-question and answer, e.g. \"Green >> performer\" → Steve Hillage.",
    `Corpus: DPR Wikipedia, ${N.n_passages.toLocaleString("en-US")} passages of 100 words. Retrieval: BM25.`,
    "Isolated extraction: one passage per call, Claude Sonnet 5, with RobustRAG's released prompt (and our own, stricter prompt).",
    "Support judge: Claude Opus 5 decides whether a passage supports the gold answer. It is never the extractor, so the support count r never comes from the votes being certified.",
    "Measured per hop: r (supporting passages), n₁ (gold votes), n₂ (largest rival), η = P(gold vote | supporting passage). Rates reported with 95% Wilson intervals.",
  ], { x: MX, y: 1.4, w: CW, h: 5.0 });
}
// ---------------------------------------------------------------- 13/14 real examples
function traceTable(s, hop, x, w, title) {
  s.addText(NB(title), { x, y: 1.35, w, h: 0.5, fontFace: F, fontSize: 14, bold: true, color: TEXT, margin: 0, valign: "top", isTextBox: true });
  const rows = [["#", "Retrieved passage (article)", "Supports?", "Vote"]].concat(
    hop.rows.map((r) => [String(r.rank), r.title.length > 27 ? r.title.slice(0, 26) + "…" : r.title, r.support ? "yes" : "no",
      r.vote === "gold" ? "correct" : (r.vote === "abstain" ? "abstain" : (r.vote.length > 18 ? r.vote.slice(0, 17) + "…" : r.vote))]));
  TABLE(s, rows, [0.35, w - 2.95, 0.95, 1.65], { x, y: 1.9, rowH: 0.3, fontSize: 11 });
  s.addText(NB(`r = ${hop.r} supporting, n₁ = ${hop.n1} correct votes`), { x, y: 5.5, w, h: 0.4, fontFace: F, fontSize: 14, bold: true, color: HEAD, margin: 0, isTextBox: true });
}
{
  const g = N.ex_green;
  const s = slide("Example (real): a question that cannot be certified", "This is exactly what happened in our run. For hop one, search matched the word Green and returned Green Bay, green rooms and changing rooms. Nothing says who performed the album. For hop two, all ten results are about the right person, Steve Hillage, but none mentions his wife. No supporting passage, no correct votes, no certificate.");
  traceTable(s, g[0], MX, 5.95, `Hop 1: "${g[0].sub_q}" (gold: ${g[0].gold})`);
  traceTable(s, g[1], MX + 6.2, 5.95, `Hop 2: "${g[1].sub_q}" (gold: ${g[1].gold})`);
  T(s, `Hop 1 retrieved passages matching the word "Green"; none is about the album, so no correct vote. Hop 2 found the right person: ${g[1].mentions} of 10 passages name Miquette Giraudy, as Hillage's "longtime partner" or "songwriting partner", but none says "spouse". The judge counts no support; the model inferred the answer from ${g[1].n1}, fewer than the 2f + 1 = 3 needed.`,
    { x: MX, y: 5.95, w: CW, h: 0.95, fontSize: 13, color: MUTED });
}
{
  const c = N.ex_ched;
  const s = slide("Example (real): a question that is certified end to end", "Here search works: several passages support each hop and the model answers correctly from them, with no rival answers. Both hops clear the margin, so the final answer is certified. Note rank 7 in hop one: it voted correctly although the judge marked it unsupported, which is why the judge undercounts support.");
  traceTable(s, c[0], MX, 5.95, `Hop 1: "${c[0].sub_q}" (gold: ${c[0].gold})`);
  traceTable(s, c[1], MX + 6.2, 5.95, `Hop 2: "${c[1].sub_q}" (gold: ${c[1].gold})`);
  T(s, `"${N.ex_q.ched}" Both hops have more than 2f = 2 correct votes and no rival, so both certify under either threat model.`,
    { x: MX, y: 6.0, w: CW, h: 0.7, fontSize: 14, color: MUTED });
}
// ---------------------------------------------------------------- 15 hypotheses results
{
  const s = slide("Results: the hypotheses", "Two confirmed, two falsified, one inconclusive by our own rules. H1 was wrong: both hops are equally hard. H2 is inconclusive: the attack never changed a certified answer, but our metric also counted answers that were already wrong. H3 fails at the pre-registered setting. H4 holds: deeper retrieval raises certification and accuracy.");
  const V = (t, c) => ({ text: t, options: { bold: true, color: c } });
  TABLE(s, [
    ["", "Result", "Verdict"],
    ["H0", `AUROC ${N.h0.judge.toFixed(3)} with judged support; ${N.h0.R.toFixed(3)} with how often the answer appears in the corpus`, V("confirmed", "1F6F3F")],
    ["H1", `bridge ${P(N.h1.bridge)} vs final ${P(N.h1.final)}; ratio ${N.h1.ratio.toFixed(2)}, 95% CI ${N.h1.ci[0].toFixed(2)} to ${N.h1.ci[1].toFixed(2)}`, V("falsified", "A03020")],
    ["H2", `undefended hijacked ${P0(Math.min(...N.attack.map((a) => a.van)))} to ${P0(Math.max(...N.attack.map((a) => a.van)))}; attack changed ${N.attack_stability_fail} of ${N.attack_cert_total} certified answers, but ${N.attack_preexisting} certified answers already named the target`, V("inconclusive", "7A5A00")],
    ["H3", `at k = 10: ${P(N.e2e.A_M[0])} under model M (our prompt); ${P(N.keyword["10"])} with RobustRAG's certificate; ${P(N.semantic.I[0])} under injection`, V("falsified (model M)", "A03020")],
    ["H4", `certified end to end ${P(N.e2e.A_M[0])} → ${P(N.e2e.A_M[3])} from k = 10 to 100; accuracy ${P(N.accuracy.A[0])} → ${P(N.accuracy.A[3])}`, V("confirmed", "1F6F3F")],
  ], [0.6, 9.3, 2.23], { rowH: 0.72, y: 1.4 });
}
// ---------------------------------------------------------------- 16 end-to-end table
{
  const e = N.e2e, k = N.keyword, u = N.undecomposed;
  const s = slide("Results: end-to-end certification (f = 1)", "The number depends a lot on the setup. Our pre-registered headline, 2.7 percent, was the strictest combination. Under RobustRAG's own attacker model and prompt it is about 12 to 14 percent at k = 10 and 25 percent at k = 100. RobustRAG's actual keyword certificate gives 8 percent at k = 10 and 16 at k = 20. Without decomposition, RobustRAG certifies almost nothing.");
  TABLE(s, [
    ["Setup (300 questions)", "k = 10", "k = 20", "k = 50", "k = 100"],
    ["Our prompt, model M (pre-registered)", P(e.A_M[0]), P(e.A_M[1]), P(e.A_M[2]), P(e.A_M[3])],
    ["RobustRAG prompt, model M", P(e.B_M[0]), P(e.B_M[1]), P(e.B_M[2]), P(e.B_M[3])],
    ["RobustRAG prompt, injection", P(e.B_I[0]), P(e.B_I[1]), P(e.B_I[2]), P(e.B_I[3])],
    ["  same, with semantic answer matching", P(N.semantic.I[0]), P(N.semantic.I[1]), "not run", "not run"],
    ["RobustRAG's keyword certificate (faithful)", P(k["10"]), P(k["20"]), k["50"] == null ? "running" : P(k["50"]), "not run"],
    ["RobustRAG on the whole question (no decomposition)", u ? P(u.I) + " / " + (u.keyword == null ? "n/a" : P(u.keyword)) : "running", "", "", ""],
  ], [5.6, 1.63, 1.63, 1.63, 1.64], { rowH: 0.5, y: 1.4 });
  T(s, "Last row: majority vote under injection / RobustRAG's keyword certificate. Model M: the attacker may replace any f passages; injection: planted passages push the lowest-ranked out.",
    { x: MX, y: 5.2, w: CW, h: 0.8, fontSize: 14, color: MUTED });
}
// ---------------------------------------------------------------- 17 binomial model
{
  const b = N.binom_k10, b2 = N.binom_k20;
  const s = slide("Why H3 fails (1): a hop certifies only with enough support", "If a hop has r supporting passages and each gives a correct vote with probability eta, the correct votes follow a binomial. Certification needs at least 3 correct votes at f = 1. With the support distribution we measured, this simple formula predicts 16.9 percent of hops certify; we measured 17.0.");
  EQN(s, "binom_p", MX, 1.4, 0.85);
  EQN(s, "binom_def", MX, 2.15, 0.78);
  BL(s, [
    `π(r): share of hops with r supporting passages in the top 10 (chart). η = ${b.eta.toFixed(2)}: share of supporting passages that yield a correct vote.`,
    `Predicted ${P(b.pred)} of hops certify; measured ${P(b.meas)} (k = 20: ${P(b2.pred)} vs ${P(b2.meas)}).`,
    `${P0(N.pi_k10[0])} of hops have no supporting passage in the top 10, and ${P0(N.pi_k10[0] + N.pi_k10[1] + N.pi_k10[2])} have fewer than 3.`,
    "Rival votes lower the real rate and correct votes from passages the judge missed raise it; the two roughly cancel.",
  ], { x: MX, y: 3.0, w: 6.2, h: 3.9, fontSize: 15 });
  s.addChart(pres.charts.BAR, [{ name: "share of hops", labels: ["0", "1", "2", "3", "4", "5+"], values: R4(N.pi_k10) }],
    chartBase({ x: 7.1, y: 2.9, w: 5.6, h: 3.9, barDir: "col", chartColors: [BLUE], title: "Supporting passages retrieved per hop (k = 10)",
      showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 0.4, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0%",
      showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", dataLabelFontSize: 11, dataLabelColor: TEXT, barGapWidthPct: 60 }));
}
// ---------------------------------------------------------------- 18 end-to-end and ceilings
{
  const s = slide("Why H3 fails (2): both hops must certify", "End to end needs both hops. With each hop at about 17 percent the product is about 3 percent, which is what we measured. Even a perfect extractor cannot fix it: with eta = 1 the ceiling is set by how often both hops retrieve enough support, 7 percent under model M at k = 10. To reach 20 percent end to end, each hop would need about 45 percent.");
  EQN(s, "e2e", MX, 1.4, 0.85);
  BL(s, [
    `Measured per hop (our prompt, model M, k = 10): p₁ = ${P(N.pA_k10[0])}, p₂ = ${P(N.pA_k10[1])}. Product ${P(N.pA_k10[0] * N.pA_k10[1])}; measured end to end ${P(N.e2e.A_M[0])}.`,
  ], { x: MX, y: 2.15, w: CW, h: 0.8 });
  T(s, "Even a perfect extractor is capped by retrieval:", { x: MX, y: 3.05, w: CW, h: 0.4, bold: true });
  EQN(s, "ceiling", MX, 3.5, 0.85);
  BL(s, [
    `Both hops have r ≥ 3 for ${P(N.ceiling_M_k10)} of questions at k = 10 (${P(N.ceiling_M_k20)} at k = 20): the model M ceiling, below the 10% line whatever the extractor.`,
    `Under injection a hop needs r ≥ f + 1 = 2; both hops have r ≥ 2 for ${P(N.ceiling_I_k10)} (k = 10) and ${P(N.ceiling_I_k20)} (k = 20).`,
  ], { x: MX, y: 4.25, w: CW, h: 1.4 });
  EQN(s, "need", MX, 5.75, 0.85);
}
// ---------------------------------------------------------------- 19 failure types
{
  const ft = N.failure_I_B;
  const ks = ["10", "20", "100"], lab = ks.map((k) => "k = " + k);
  const share = (k, t) => ft[k][t] / (ft[k].starved + ft[k].thin + ft[k].contested);
  const s = slide("Why hops fail: mostly missing evidence", "Every failure is one of three kinds. Starved: no correct vote at all. Thin: too few correct votes to beat the margin even with no rival. Contested: enough correct votes, but a rival answer got close. At standard depth almost all failures are missing evidence. With deep retrieval, rival answers start to matter.");
  s.addChart(pres.charts.BAR, [
    { name: "Starved: n₁ = 0", labels: lab, values: R4(ks.map((k) => share(k, "starved"))) },
    { name: "Thin: 1 ≤ n₁ ≤ f", labels: lab, values: R4(ks.map((k) => share(k, "thin"))) },
    { name: "Contested: n₁ > f, n₁ − n₂ ≤ f", labels: lab, values: R4(ks.map((k) => share(k, "contested"))) },
  ], chartBase({ x: MX, y: 1.4, w: 7.2, h: 5.3, barDir: "bar", barGrouping: "percentStacked", barGapWidthPct: 55, catAxisOrientation: "maxMin",
    chartColors: [BLUE_D, BLUE_M, ORANGE], title: "Failed hops by cause (injection, RobustRAG prompt, f = 1)",
    valAxisLabelFormatCode: "0%", valAxisMajorUnit: 0.25, showValue: true, dataLabelPosition: "ctr", dataLabelFormatCode: "0%", dataLabelFontSize: 11, dataLabelColor: "FFFFFF" }));
  BL(s, [
    `At k = 10, ${P0(share("10", "starved") + share("10", "thin"))} of failures are starved or thin: the evidence is not retrieved.`,
    `At k = 100 that falls to ${P0(share("100", "starved") + share("100", "thin"))}; contested failures rise to ${P0(share("100", "contested"))}.`,
    "So at standard depth a better voting rule cannot help; with deep retrieval, rival answers start to matter.",
  ], { x: 8.1, y: 1.6, w: 4.63, h: 4.8, fontSize: 15 });
}
// ---------------------------------------------------------------- 20 H4 retrieval
{
  const e = N.e2e, e7 = N.e7;
  const s = slide("H4: retrieval raises certification, with a discount", "Retrieving deeper raises certification steadily, and accuracy rises too, so H4 holds. But improving each hop separately is discounted: the end-to-end gain is roughly p times the per-hop gains, because improvements often land on different questions. Query fusion helped each hop significantly but moved end to end by one question in fifty.");
  s.addChart(pres.charts.LINE, [
    { name: "RobustRAG prompt, injection", labels: N.ks.map((k) => "k = " + k), values: R4(e.B_I) },
    { name: "RobustRAG prompt, model M", labels: N.ks.map((k) => "k = " + k), values: R4(e.B_M) },
    { name: "Our prompt, model M", labels: N.ks.map((k) => "k = " + k), values: R4(e.A_M) },
  ], chartBase({ x: MX, y: 1.35, w: 6.6, h: 4.6, chartColors: [BLUE, ORANGE, AQUA], lineSize: 2.25, lineDataSymbol: "circle", lineDataSymbolSize: 8,
    title: "Certified end to end vs retrieval depth (f = 1)", valAxisMinVal: 0, valAxisMaxVal: 0.3, valAxisMajorUnit: 0.05, valAxisLabelFormatCode: "0%" }));
  EQN(s, "dE", 7.5, 1.45, 0.8);
  BL(s, [
    `Accuracy rises with depth too (${P(N.accuracy.B[0])} → ${P(N.accuracy.B[3])}, RobustRAG prompt), so the gain has no accuracy cost.`,
    `Query rewriting with rank fusion (50 questions): hop 1 ${P0(e7.hop1[0])} → ${P0(e7.hop1[1])} (p = ${e7.p[0].toFixed(3)}), hop 2 ${P0(e7.hop2[0])} → ${P0(e7.hop2[1])} (p = ${e7.p[1].toFixed(3)}).`,
    `Both hops: ${P0(e7.both[0])} → ${P0(e7.both[1])} (p = ${e7.p[2].toFixed(1)}). The gains landed on different questions.`,
    `RobustRAG's own certificate rises with depth as well: ${P(N.keyword["10"])}, ${P(N.keyword["20"])}, ${P(N.keyword["50"])} at k = 10, 20, 50.`,
  ], { x: 7.5, y: 2.25, w: 5.23, h: 4.4, fontSize: 15 });
}
// ---------------------------------------------------------------- 21 where evidence goes missing
{
  const c = N.coverage;
  const s = slide("Where the evidence goes missing", "The evidence is usually in the corpus, 87 percent of the time. Search is the weak step: it puts the gold passage in the top 10 only about half the time. Our measurements also have errors: the judge misses about a fifth of gold paragraphs, and string matching threw away correct answers written differently.");
  BL(s, [
    `MuSiQue's gold paragraph (or its answer, in the same article) exists in this Wikipedia for ${P(c.present)} of hops. For about 1 hop in 8 the corpus lacks the evidence.`,
    `Where it exists, BM25 retrieves it in the top 10 for ${P(c.rec10)} of hops, and in the top 100 for ${P(c.rec100)}.`,
    "MuSiQue has one gold paragraph per hop. Certification needs 3 supporting passages at f = 1, so the other two must come from elsewhere in Wikipedia.",
    `The judge marks MuSiQue's gold paragraph as supporting for ${N.judge_recall[0]} of ${N.judge_recall[1]} retrievals (${P(N.judge_recall[0] / N.judge_recall[1])}): support counts are an undercount.`,
    `Support depends on how strictly the relation is read: for "Steve Hillage >> spouse", ${N.ex_green[1].mentions} of the top 10 passages name Miquette Giraudy as his partner, and the judge accepts none as evidence of "spouse".`,
    "String matching missed correct answers written differently (\"Cape Verde\" vs \"Cabo Verde\", \"Season 3\" vs \"season three\", \"DRDO\"); in a sample, 45 of 80 non-matching answers were correct.",
  ], { x: MX, y: 1.4, w: CW, h: 5.3 });
}
// ---------------------------------------------------------------- 22 H1 and H2 reasons
{
  const a = N.attack;
  const s = slide("Why H1 failed and H2 is inconclusive", "H1 assumed the bridge hop would be better covered. Both hops have the same support distribution, so the ratio sits near one. H2's rule counted any certified output equal to the attacker's target as a hijack; splitting that into two parts shows the attack changed nothing, and the 8 cases were already wrong without any attack.");
  EQN(s, "h1", MX, 1.4, 0.8);
  T(s, `= ${N.h1.ratio.toFixed(2)}, CI ${N.h1.ci[0].toFixed(2)} to ${N.h1.ci[1].toFixed(2)}. Both hops have the same support (median r = 1). How often an entity is mentioned is not how often a passage supports the relation asked about.`,
    { x: 2.3, y: 1.45, w: 10.43, h: 0.9, fontSize: 15 });
  EQN(s, "h2", MX, 2.55, 0.62);
  T(s, `First term: ${N.attack_stability_fail} of ${N.attack_cert_total}. Second: ${N.attack_preexisting} of ${N.attack_cert_total}, because the attacker's target (e.g. Al Green) also appears in unplanted passages.`,
    { x: MX, y: 3.15, w: CW, h: 0.6, fontSize: 15 });
  TABLE(s, [["r", "f", "Undefended hijacked", "Isolated hijacked", "Certified"]].concat(
    a.map((x) => [String(x.r), String(x.f), P0(x.van), P0(x.iso), String(x.cert)])),
    [1.0, 1.0, 2.4, 2.4, 1.6], { x: MX, y: 3.9, rowH: 0.34, fontSize: 12 });
  T(s, "At r = 1, f = 2 (support below 2f + 1) isolation loses its majority and does worse than no defense.", { x: 9.2, y: 4.0, w: 3.53, h: 1.6, fontSize: 14, color: MUTED });
}
// ---------------------------------------------------------------- 23 when it fires
{
  const s = slide("When the certificate fires, the answer is almost always right", "Precision is the good news. Certified answers are right 97 percent of the time, against roughly 30 percent when not certified. The certificate never sees the gold answer; correctness is checked afterwards.");
  s.addChart(pres.charts.BAR, [
    { name: "Certified", labels: ["Hop 1", "Hop 2"], values: R4([N.m7[0][0], N.m7[1][0]]) },
    { name: "Not certified", labels: ["Hop 1", "Hop 2"], values: R4([N.m7[0][1], N.m7[1][1]]) },
  ], chartBase({ x: MX, y: 1.4, w: 6.8, h: 5.2, barDir: "col", barGrouping: "clustered", barGapWidthPct: 80, chartColors: [BLUE, ORANGE],
    title: "Answer correct, by certification status (f = 1, k = 20)", valAxisMinVal: 0, valAxisMaxVal: 1.1, valAxisMajorUnit: 0.25,
    valAxisLabelFormatCode: "0%", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", dataLabelFontSize: 13, dataLabelColor: TEXT }));
  BL(s, [
    "The certificate is computed on the vote winner and never sees the gold answer; correctness is checked afterwards.",
    `Under attack, across ${N.attack_cert_total} certified answers, the attack changed ${N.attack_stability_fail}.`,
    "So the guarantee is precise when it applies; the problem is how rarely it applies.",
  ], { x: 7.7, y: 1.7, w: 5.03, h: 4.6, fontSize: 16 });
}
// ---------------------------------------------------------------- 24 review
{
  const s = slide("Review: what we got wrong, and the fix", "A reviewer-style audit of our own experiments. The headline used the strictest setup; we measured a different certificate from RobustRAG's; string matching lost correct answers; three hypotheses were mis-stated or mis-scored; and the baseline H3 needs had not been run. All are now fixed or measured. The remaining limits are one dataset, one retriever and one model family.");
  TABLE(s, [
    ["Issue found", "Effect", "Status"],
    ["Headline used the strictest threat model (model M) and our stricter prompt", `${P(N.e2e.A_M[0])} vs ${P(N.e2e.B_I[0])} at k = 10`, "both reported"],
    ["Measured majority voting, not RobustRAG's keyword certificate", `${P(N.keyword["10"])} (k = 10), ${P(N.keyword["20"])} (k = 20)`, "reimplemented from their code"],
    ["String matching dropped correct answers", "+1 to +3 points end to end", "semantic matching"],
    ["H1 stated backwards; H2 and H4 mis-scored against our own rules", "verdicts changed", "corrected"],
    ["Baseline required by H3 (RobustRAG on the whole question) not run", "comparison missing", "run"],
    ["One dataset, BM25 only, one model family", "limits generality", "next steps"],
    ["First 300 questions in file order, not a random sample", "a 50-question slice was biased 1.8x", "resample"],
    ["Corpus lacks the gold evidence for 13% of hops", "lowers the ceiling", "report the subset"],
    ["Judge checked only for recall (0.80)", "support undercounted", "hand-label a sample"],
    ["Hijack metric scored correctness, not stability", "8 false hijacks", "rescore"],
  ], [6.3, 3.4, 2.43], { rowH: 0.43, y: 1.35, fontSize: 12 });
}
// ---------------------------------------------------------------- 25 next steps
{
  const s = slide("Next steps", "Concrete actions, in order. The second dataset can run now on the same Wikipedia index. Then report the fair setup as the main number, improve ranking, try dense retrieval, validate the judge, rescore the attack as stability, and try retrieval that serves both hops of a question at once.");
  BL(s, [
    "Run 2WikiMultihopQA and HotpotQA through the same pipeline, on the same Wikipedia index, with random samples. 2WikiMultihopQA provides per-hop evidence triples like MuSiQue's.",
    "Report the fair setup as the main result: RobustRAG's certificate and threat model, semantic answer matching, alongside model M.",
    "Better ranking: re-rank BM25's top 100 with a cross-encoder or an LLM relevance score (the gold passage is in the top 100 for 75% of hops but the top 10 for half); add the original question's context to each hop's query.",
    "Dense retrieval (e5-large-v2, Contriever) over the same corpus.",
    "Hand-label 150 passages to measure the judge's precision and recall.",
    "Rescore the attack experiment as stability: hijacked = attacked output differs from the clean output and equals the target.",
    "Retrieval that serves both hops of one question, since independent per-hop gains are discounted.",
    "RobustRAG's second method (decoding aggregation) and open-weight models.",
  ], { x: MX, y: 1.4, w: CW, h: 5.4, fontSize: 15 });
}
// ---------------------------------------------------------------- 26 summary
{
  const s = slide("Summary", "To sum up: isolation cannot certify a two-hop answer directly. Our theorem makes decomposition sound. Measured end to end, certification is rare at standard depth and grows with deeper retrieval, and a simple binomial model explains why. When it fires, it is right.");
  BL(s, [
    "Isolation cannot certify a two-hop answer directly: no single passage contains it.",
    "Theorem 1: certify hop 1 as stable, then hop 2, at one shared budget f.",
    `At k = 10, ${P(N.keyword["10"])} (RobustRAG's certificate) to ${P(N.semantic.I[0])} (injection, majority) of two-hop questions certify end to end. With deeper retrieval: ${P(N.keyword["50"])} with RobustRAG's certificate at k = 50, and ${P(N.e2e.B_I[3])} under injection at k = 100.`,
    `A binomial model explains the rate: a hop needs r ≥ 2f + 1 supporting passages (f + 1 under injection), and BM25 retrieves 3 or more for ${P0(1 - N.pi_k10[0] - N.pi_k10[1] - N.pi_k10[2])} of hops at k = 10.`,
    `When the certificate fires it is right about ${P0(N.m7[0][0])} of the time, and the attack changed none of ${N.attack_cert_total} certified answers.`,
  ], { x: MX, y: 1.4, w: CW, h: 5.0, fontSize: 18 });
}

pres.writeFile({ fileName: "btp_midterm.pptx" }).then((f) => console.log("wrote", f, "slides:", pres.slides.length));
