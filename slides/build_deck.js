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

const LOGO = "assets/iitd_logo.png";
function slide(title, notes, o = {}) {
  const s = pres.addSlide();
  s.background = { color: "FFFFFF" };
  s.slideNumber = { x: 12.45, y: 7.02, w: 0.5, h: 0.3, fontFace: F, fontSize: 10, color: MUTED, align: "right" };
  if (!o.noLogo) s.addImage({ path: LOGO, x: W - MX - 0.62, y: 0.41, w: 0.62, h: 0.62, altText: "IIT Delhi logo" });
  if (title) s.addText(NB(title), { x: MX, y: 0.32, w: CW - 0.85, h: 0.8, fontFace: F, fontSize: title.length > 56 ? 25 : 28, bold: true, color: HEAD, valign: "middle", margin: 0, isTextBox: true });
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
  const s = slide(null, "This talk is about attacks where someone plants fake documents in the collection an AI assistant searches, and about defenses that come with a mathematical proof. The question is whether that proof still works when a question needs two search steps.", { noLogo: true });
  s.addImage({ path: LOGO, x: 10.2, y: 1.45, w: 2.5, h: 2.5, altText: "IIT Delhi logo" });
  T(s, "Certified Robustness for Multi-Hop Retrieval-Augmented Generation", { x: MX, y: 1.45, w: 9.2, h: 1.55, fontSize: 36, bold: true, color: HEAD, valign: "middle" });
  T(s, "B.Tech Project, mid-term evaluation", { x: MX, y: 3.1, w: 9.2, h: 0.5, fontSize: 20, color: MUTED });
  T(s, "Krishna Goel", { x: MX, y: 4.3, w: 3.0, h: 0.45, fontSize: 20, bold: true });
  T(s, "Entry No. 2023EE30213", { x: MX + 3.0, y: 4.3, w: 6.0, h: 0.45, fontSize: 20 });
  T(s, "Naman Sharma", { x: MX, y: 4.8, w: 3.0, h: 0.45, fontSize: 20, bold: true });
  T(s, "Entry No. 2023EE10728", { x: MX + 3.0, y: 4.8, w: 6.0, h: 0.45, fontSize: 20 });
  T(s, "Advisor: Prof. Sougata Mukherjea", { x: MX, y: 5.55, w: 9, h: 0.4, fontSize: 18 });
  T(s, "Department of Electrical Engineering, IIT Delhi", { x: MX, y: 6.0, w: 9, h: 0.4, fontSize: 16, color: MUTED });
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
// ---------------------------------------------------------------- 7 isolation on the whole question
{
  const u = N.undecomposed_k["10"], vw = N.votes_whole.all, ex = N.ex_whole;
  const s = slide("Isolation on the whole two-hop question", "RobustRAG can be run on the whole two-hop question. A passage then votes for the right answer only if it states both facts, or if the model already knows the missing one. We measured it: about one passage in ten answers at all, and fewer than half of those answer correctly. Four to nine percent of questions certify at k = 10. So isolation does not fail completely on multi-hop questions, as prior work reported, but it rarely has enough votes.");
  T(s, "Run RobustRAG on the whole question Q. By the support bound, a passage can vote for the final answer only if it states both facts:", { x: MX, y: 1.35, w: CW, h: 0.75 });
  EQC(s, "joint", 2.1, 0.85);
  T(s, [{ text: "Measured (300 questions, k = 10). ", options: { bold: true } },
        { text: `Per question, ${N.undecomposed.live_per_q.toFixed(2)} of 10 passages give an answer and ${N.undecomposed.gold_per_q.toFixed(2)} give the right one. Certified: ${P(u.M.und)} (model M), ${P(u.I.und)} (injection), ${P(N.keyword_paired["10"].und)} with RobustRAG's keyword certificate.` }],
    { x: MX, y: 2.85, w: CW, h: 0.8 });
  T(s, "Where the correct votes come from (real passages, both questions certified):", { x: MX, y: 3.75, w: CW, h: 0.4, bold: true });
  BL(s, [
    `Both facts in one passage. "${ex.both.q}" The ${ex.both.title} article names the club's league, the ${ex.both.gold}, and the ground carries the club's name.`,
    `The model's memory. "${ex.memory.q}" The passage says the chain "started in Fort Mitchell, Kentucky". The model answers "${ex.memory.answer}"; the passage never names the county.`,
    `For ${vw.answer_absent} of ${vw.votes} correct votes (${P0(vw.answer_absent / vw.votes)}), neither the gold answer nor the model's answer appears in the passage.`,
  ], { x: MX, y: 4.2, w: CW, h: 2.1, fontSize: 15 });
  T(s, "Stealth Lens (ICML 2026) reports that on multi-hop questions over Wikipedia \"individual responses are always 'I don't know'\". On MuSiQue we find mostly, not always.",
    { x: MX, y: 6.4, w: CW, h: 0.5, fontSize: 13, color: MUTED });
}
// ---------------------------------------------------------------- 8 support bound
{
  const s = slide("The support bound (prior work)", "This is the key constraint. A passage can only vote for the right answer if it supports it, so the right answer can never get more votes than the number of supporting passages retrieved. That is why retrieval, not the voting rule, decides whether a certificate is possible.");
  T(s, "Let r be the number of retrieved passages that support the gold answer a*.", { x: MX, y: 1.4, w: CW, h: 0.4 });
  { const e = EQN(s, "lemma", 1.9, 1.95, 0.9); T(s, "Lemma.", { x: MX, y: 1.95 + e.h / 2 - 0.2, w: 1.2, h: 0.4, bold: true }); }
  T(s, "Proof. A passage can vote for a* only if it supports a*, and each passage votes once, so at most r votes go to a*. The argument does not depend on how passages are grouped.", { x: MX, y: 2.75, w: CW, h: 0.8 });
  T(s, "Corollary. Since N₀(u) ≥ 0, a certificate requires", { x: MX, y: 3.75, w: CW, h: 0.4 });
  EQC(s, "corollary", 4.25, 0.9);
  T(s, "The bound is from partition-based certification (Levine & Feizi 2021; Jia et al. 2021; RobustRAG), and Weller et al. (2024) use the same count as a defense. We use it; we do not claim it.", { x: MX, y: 5.2, w: CW, h: 0.7, fontSize: 15, color: MUTED });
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
    "Isolated decomposer, one passage per call: 3 votes for Steve Hillage, 1 for Al Green, so the planted passage cannot outvote the genuine ones. But 8 unrelated passages wrote a vague question about \"Green\", and that slot won the vote: the attack was blocked, and the bridge was still not found.",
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
  const s = slide("Results: the hypotheses", "Two confirmed, two falsified, one inconclusive by our own rules. H1 was wrong: both hops are equally hard. H2 is inconclusive: the attack never changed a certified answer, but our metric also counted answers that were already wrong. H3 fails at the pre-registered setting, and its comparison clause fails under injection, where the whole-question baseline reaches 8.7 percent. H4 holds: deeper retrieval raises certification and accuracy.");
  const V = (t, c) => ({ text: t, options: { bold: true, color: c } });
  TABLE(s, [
    ["", "Result", "Verdict"],
    ["H0", `AUROC ${N.h0.judge.toFixed(3)} with judged support; ${N.h0.R.toFixed(3)} with how often the answer appears in the corpus`, V("confirmed", "1F6F3F")],
    ["H1", `bridge ${P(N.h1.bridge)} vs final ${P(N.h1.final)}; ratio ${N.h1.ratio.toFixed(2)}, 95% CI ${N.h1.ci[0].toFixed(2)} to ${N.h1.ci[1].toFixed(2)}`, V("falsified", "A03020")],
    ["H2", `undefended hijacked ${P0(Math.min(...N.attack.map((a) => a.van)))} to ${P0(Math.max(...N.attack.map((a) => a.van)))}; attack changed ${N.attack_stability_fail} of ${N.attack_cert_total} certified answers, but ${N.attack_preexisting} certified answers already named the target`, V("inconclusive", "7A5A00")],
    ["H3", `at k = 10: ${P(N.e2e.A_M[0])} under model M (our prompt); ${P(N.keyword["10"])} with RobustRAG's certificate; ${P(N.semantic.I[0])} under injection. RobustRAG on the whole question: ${P(N.undecomposed_k["10"].M.und)} (model M), ${P(N.undecomposed_k["10"].I.und)} (injection)`, V("falsified (model M)", "A03020")],
    ["H4", `certified end to end ${P(N.e2e.A_M[0])} → ${P(N.e2e.A_M[3])} from k = 10 to 100; accuracy ${P(N.accuracy.A[0])} → ${P(N.accuracy.A[3])}`, V("confirmed", "1F6F3F")],
  ], [0.6, 9.3, 2.23], { rowH: 0.72, y: 1.4 });
}
// ---------------------------------------------------------------- 16 end-to-end table
{
  const e = N.e2e, k = N.keyword, uk = N.undecomposed_k, kp = N.keyword_paired;
  const U = (m) => N.ks.map((kk) => (uk[String(kk)] ? P(uk[String(kk)][m].und) : "not run"));
  const KP = ["10", "20", "50"].map((kk) => (kp[kk] ? P(kp[kk].und) : "not run")).concat(["not run"]);
  const s = slide("Results: end-to-end certification (f = 1)", "The number depends a lot on the setup. Our pre-registered headline, 2.7 percent, was the strictest combination. Under RobustRAG's own attacker model and prompt it is about 12 to 14 percent at k = 10 and 25 percent at k = 100. RobustRAG's actual keyword certificate gives 8 percent at k = 10 and 16 at k = 20. The bottom rows are RobustRAG run on the whole question without decomposition, which is the baseline H3 needs. " + (Object.values(uk).filter(Boolean).every((d) => d.I.und < d.I.dec && d.M.und < d.M.dec) ? "It certifies less at every depth, and the gap grows with depth." : "The gap to it is not consistent across depths."));
  TABLE(s, [
    ["Setup (300 questions)", "k = 10", "k = 20", "k = 50", "k = 100"],
    ["Decomposed, our prompt, model M (pre-registered)", P(e.A_M[0]), P(e.A_M[1]), P(e.A_M[2]), P(e.A_M[3])],
    ["Decomposed, RobustRAG prompt, model M", P(e.B_M[0]), P(e.B_M[1]), P(e.B_M[2]), P(e.B_M[3])],
    ["Decomposed, RobustRAG prompt, injection", P(e.B_I[0]), P(e.B_I[1]), P(e.B_I[2]), P(e.B_I[3])],
    ["   same, with semantic answer matching", P(N.semantic.I[0]), P(N.semantic.I[1]), "not run", "not run"],
    ["Decomposed, RobustRAG's keyword certificate", P(k["10"]), P(k["20"]), k["50"] == null ? "not run" : P(k["50"]), "not run"],
    ["Whole question, model M", ...U("M")],
    ["Whole question, injection", ...U("I")],
    ["Whole question, RobustRAG's keyword certificate", ...KP],
  ], [5.6, 1.63, 1.63, 1.63, 1.64], { rowH: 0.46, y: 1.35 });
  T(s, "Model M: the attacker may replace any f passages. Injection: planted passages push the lowest-ranked out. \"Whole question\" is RobustRAG with no decomposition, same retriever, prompt and model.",
    { x: MX, y: 5.75, w: CW, h: 0.8, fontSize: 14, color: MUTED });
}
// ---------------------------------------------------------------- 16a2 configuration spread (t07) and larger attackers (t01)
if (N.t07_spread) {
  const rowsS = N.t07_spread.filter((r) => r.dataset === "MuSiQue").sort((a, b) => a.k10 - b.k10);
  const tw = N.t07_spread.filter((r) => r.dataset === "2Wiki"), lo = Math.min(...tw.map((r) => r.k10)), hi = Math.max(...tw.map((r) => r.k10));
  const s = slide("One set of answers, many certified numbers", "Every number on this slide comes from the same saved answers. Only the stated choices differ: the threat model and whether its budget counts passages or articles, the prompt, how answers are matched, how votes are aggregated, and whether the number is offline or what a deployed system can check. The spread is twentyfold, so certified accuracy is not comparable across papers unless all of these are stated.");
  TABLE(s, [["MuSiQue, decomposed, f = 1 (same saved answers)", "k = 10", "k = 20"]].concat(rowsS.map((r) => [r.config, P(r.k10), P(r.k20)])),
    [9.3, 1.4, 1.43], { rowH: 0.36, y: 1.3, fontSize: 12 });
  T(s, `Same answers, ${P(rowsS[0].k10)} to ${P(rowsS[rowsS.length - 1].k10)} at k = 10 (2WikiMultihopQA: ${P(lo)} to ${P(hi)}). A deployed system that checks its own lead (W − U > 2f) certifies exactly the model M number. Reading f extra passages recovers the injection rate on clean inputs; under attack, no sound runtime check can guarantee more than the model M set.`,
    { x: MX, y: 1.3 + 0.36 * (rowsS.length + 1) + 0.2, w: CW, h: 1.2, fontSize: 14 });
}
if (N.t01_budget) {
  const b = N.t01_budget, mu = b["MuSiQue"], tw = b["2WikiMultihopQA"];
  const cell = (d, f, k) => `${P(d[`I|f${f}|k${k}`].dec)} / ${P(d[`I|f${f}|k${k}`].whole)}`;
  const s = slide("Larger attackers: f = 2 and f = 3", "How certification falls as the attacker plants more passages. Under injection, decomposition stays at or above the whole question at every budget and depth on both datasets. With deep retrieval some certification survives even three planted passages. Counting model M's budget in articles, almost nothing is certified from f equals two.");
  TABLE(s, [["Injection, decomposed / whole question", "MuSiQue, k = 10", "MuSiQue, k = 100", "2Wiki, k = 10", "2Wiki, k = 100"]].concat(
    [1, 2, 3].map((f) => [`f = ${f}`, cell(mu, f, 10), cell(mu, f, 100), cell(tw, f, 10), cell(tw, f, 100)])),
    [3.6, 2.13, 2.13, 2.13, 2.14], { rowH: 0.42, y: 1.4, fontSize: 13 });
  BL(s, [
    "Decomposition stays at or above the whole question at every budget and depth under injection, on both datasets (registered, holds).",
    `At k = 10 and f = 3 both routes are near zero (registered: below 3%; MuSiQue decomposed sits exactly at ${P(mu["I|f3|k10"].dec)}, so the prediction fails by the smallest margin).`,
    `Deep retrieval keeps certification alive: ${P(mu["I|f3|k100"].dec)} on MuSiQue and ${P(tw["I|f3|k100"].dec)} on 2Wiki at f = 3, k = 100.`,
    `Model M with the budget counted in articles: ${P(mu["M_article|f2|k100"].dec)} on MuSiQue and ${P(tw["M_article|f2|k100"].dec)} on 2Wiki at f = 2, even at k = 100.`,
  ], { x: MX, y: 3.4, w: CW, h: 3.4, fontSize: 15 });
}
// ---------------------------------------------------------------- 16b paired comparison, every depth
{
  const uk = N.undecomposed_k, kp = N.keyword_paired;
  const comps = [];
  for (const kk of ["10", "20", "50", "100"]) { if (uk[kk]) { comps.push({ name: "injection", k: kk, d: uk[kk].I }, { name: "model M", k: kk, d: uk[kk].M }); } }
  for (const kk of ["10", "20", "50"]) if (kp[kk]) comps.push({ name: "keyword", k: kk, d: kp[kk] });
  const nC = comps.length, bonf = 0.05 / nC;
  const HD = (t, o) => ({ text: t, options: Object.assign({ bold: true, fill: { color: HDR }, align: "center" }, o || {}) });
  const cellP = (d) => (d ? { text: d.p < 0.001 ? "< 0.001" : d.p.toFixed(2), options: d.p < bonf ? { bold: true } : {} } : "");
  const rowsT = [
    [HD(""), HD("Injection", { colspan: 3 }), HD("Model M", { colspan: 3 }), HD("RobustRAG keyword certificate", { colspan: 3 })],
    ["k", "decomposed", "whole", "McNemar p", "decomposed", "whole", "McNemar p", "decomposed", "whole", "McNemar p"].map((t) => HD(t, { align: "left" })),
  ];
  for (const kk of ["10", "20", "50", "100"]) {
    if (!uk[kk]) continue;
    const I = uk[kk].I, M = uk[kk].M, K = kp[kk];
    rowsT.push([`k = ${kk}`, P(I.dec), P(I.und), cellP(I), P(M.dec), P(M.und), cellP(M), N.keyword[kk] != null ? P(N.keyword[kk]) : "not run", K ? P(K.und) : "not run", cellP(K)]);
  }
  const sig = comps.filter((c) => c.d.p < bonf), sig05 = comps.filter((c) => c.d.p < 0.05 && c.d.p >= bonf);
  const allMore = comps.every((c) => c.d.dec > c.d.und);
  const I100 = uk["100"] && uk["100"].I, I10 = uk["10"].I;
  const s = slide("Does decomposition beat the whole question?", "Paired by question, so the test is McNemar's, over " + nC + " comparisons. " + (allMore ? "Decomposition certifies more at every setting. " : "Decomposition does not certify more at every setting. ") + (sig.length ? `After correcting for the ${nC} tests, the difference is significant in ${sig.length} of them: ${sig.map((c) => c.name + " at k = " + c.k).join(", ")}. ` : "No difference survives correction for the number of tests. ") + "At standard depth the two are close, and they certify largely different questions.");
  TABLE(s, rowsT, [1.0, 1.25, 0.95, 1.15, 1.25, 0.95, 1.15, 1.25, 0.95, 1.15], { rowH: 0.4, y: 1.4, fontSize: 13 });
  BL(s, [
    (sig.length ? `Significant after correcting for ${nC} tests (p < ${bonf.toFixed(4)}, bold): ${sig.map((c) => `${c.name} at k = ${c.k}, ${Math.round(c.d.dec * 300)} vs ${Math.round(c.d.und * 300)} questions`).join("; ")}.` : `No difference survives correction for ${nC} tests.`) +
      (sig05.length ? ` Below 0.05 but not after correction: ${sig05.map((c) => `${c.name} at k = ${c.k} (p = ${c.d.p.toFixed(2)})`).join(", ")}.` : ""),
    `At k = 10 the gap is ${Math.round((I10.dec - I10.und) * 300)} questions of 300 (injection) and not significant.` + (I100 ? ` At k = 100 it is ${Math.round((I100.dec - I100.und) * 300)}.` : ""),
    `The routes certify largely different questions: only ${I10.both} in common at k = 10 (injection). Either route would cover ${P(I10.union)} at k = 10` + (I100 ? ` and ${P(I100.union)} at k = 100` : "") + `, but "answer with whichever route passes" is not a sound rule (next steps).`,
  ], { x: MX, y: 4.0, w: CW, h: 2.8, fontSize: 15 });
}
// ---------------------------------------------------------------- 16c why the gap grows with depth
{
  const vk = N.votes_by_k, ks = Object.keys(vk), pos = N.pos_B_k10, uk = N.undecomposed_k;
  const s = slide("Why the gap grows with retrieval depth", "A whole-question vote needs a passage that states both facts. A hop vote needs one. Retrieving deeper keeps finding single-hop evidence, but passages that state both facts stay rare, so the share of questions with enough correct votes grows much faster for the two hops than for the whole question.");
  EQC(s, "whole_vs_dec", 1.4, 0.72);
  s.addChart(pres.charts.LINE, [
    { name: "Both hops (decomposed)", labels: ks.map((k) => "k = " + k), values: R4(ks.map((k) => vk[k].hops_ge2)) },
    { name: "Whole question", labels: ks.map((k) => "k = " + k), values: R4(ks.map((k) => vk[k].whole_ge2)) },
  ], chartBase({ x: MX, y: 2.2, w: 6.3, h: 4.6, chartColors: [BLUE, ORANGE], lineSize: 2.25, lineDataSymbol: "circle", lineDataSymbolSize: 8,
    title: "Questions with at least f + 1 = 2 correct votes", valAxisMinVal: 0, valAxisMaxVal: 0.5, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0%",
    showValue: true, dataLabelPosition: "t", dataLabelFormatCode: "0%", dataLabelFontSize: 11, dataLabelColor: TEXT }));
  BL(s, [
    `Correct votes per question on the whole question: ${vk[ks[0]].whole.toFixed(2)} at k = ${ks[0]}, ${vk[ks[ks.length - 1]].whole.toFixed(2)} at k = ${ks[ks.length - 1]}. Per hop: ${vk[ks[0]].hop.toFixed(2)} and ${vk[ks[ks.length - 1]].hop.toFixed(2)}.`,
    "Deeper retrieval keeps finding single-hop evidence (the gold passage is in the top 100 for 75% of hops), but passages stating both facts stay rare.",
    `The product form holds at k = 10: p₁ = ${P(pos.I[0])}, p₂ = ${P(pos.I[1])}, product ${P(pos.I[0] * pos.I[1])}, measured ${P(uk["10"].I.dec)}.`,
    "Both hops reaching 2 correct votes is necessary, not sufficient: at k = 100 rival answers block many of them (slide on failure types).",
  ], { x: 7.2, y: 2.3, w: 5.53, h: 4.5, fontSize: 15 });
}
// ---------------------------------------------------------------- 16d better ranking (n10)
if (N.dense) {
  const d = N.dense, r = d.recall10, fp = (x) => (x < 0.001 ? "< 0.001" : x < 0.01 ? x.toFixed(4) : x < 0.1 ? x.toFixed(3) : x.toFixed(2));
  const s = slide("Better ranking: re-ordering the same 100 passages", "We re-ordered each list's BM25 top 100 with a small dense model and recounted the votes we already had. No new retrieval and no new model calls. The gold passage moves into the top ten more often, and decomposed certification rises, reaching twenty percent at k equals twenty. The whole question barely moves, because no ranking recovers passages that state both facts.");
  T(s, `Re-rank each saved BM25 top 100 with a small dense model (bge-small) and recount the saved votes: no new retrieval, no new model calls. Gold passage in the top 10: ${P(r.bm25)} with BM25, ${P(r.dense)} after re-ranking (${P(r.bm25_at100)} in the top 100).`,
    { x: MX, y: 1.35, w: CW, h: 0.8, fontSize: 15 });
  TABLE(s, [["Injection, f = 1", "Decomposed, BM25 order", "Decomposed, dense order", "Paired p", "Whole question, BM25", "Whole question, dense"]].concat(
    ["10", "20", "50"].map((k) => { const x = d.k[k].I;
      return [`k = ${k}`, P(x.dec_bm25), { text: P(x.dec_dense), options: { bold: true } }, fp(x.dec_dense_vs_bm25.p), P(x.whole_bm25), P(x.whole_dense)]; })),
    [1.6, 2.2, 2.2, 1.4, 2.2, 2.53], { rowH: 0.42, y: 2.3, fontSize: 13 });
  const x20 = d.k["20"].I, c20 = x20.dense_dec_vs_whole;
  BL(s, [
    `At k = 20 decomposition reaches ${P(x20.dec_dense)}, up from ${P(x20.dec_bm25)} (p = ${fp(x20.dec_dense_vs_bm25.p)}): the 20% H3 asked for, one step deeper than registered.`,
    "The whole question barely moves. A single-fact sub-question finds single-fact passages; no ranking recovers passages that state both facts.",
    `With dense ordering, decomposition beats the whole question by ${c20.a_only} to ${c20.b_only} questions at k = 20 (p = ${fp(c20.p)}).`,
  ], { x: MX, y: 4.3, w: CW, h: 2.5, fontSize: 15 });
}
// ---------------------------------------------------------------- 16e combining the routes (n11)
if (N.cascade) {
  const c = N.cascade, ex = c.example;
  const inj = (k) => c["injection_" + k], mm = (k) => c[k];
  const row = (name, fI, fM) => [name, String(fI(inj("10"))), String(fI(inj("20"))), String(fM(mm("10"))), String(fM(mm("20")))];
  const s = slide("Combining the two routes soundly", "The two routes certify different questions, so answering with either looks like a big gain. But a deployed system chooses its route from the attacked votes, so the attacker also controls which route answers. We enumerated every single-passage attack on all three retrieved lists. A sound design exists, check the whole question and otherwise answer with the decomposed majority, but it adds only a few questions.");
  T(s, "A deployed system picks its route from the attacked votes. We enumerated every single-passage attack on all three retrieved lists (f = 1) and counted the questions whose output is gold under every attack (of 300).",
    { x: MX, y: 1.35, w: CW, h: 0.8, fontSize: 15 });
  const t6 = N.t06_cascade, tw = (k, f) => (t6 ? String(f(t6[`2WikiMultihopQA|I|k${k}`])) : "n/a");
  TABLE(s, [["Design", "MuSiQue inj. k = 10", "MuSiQue inj. k = 20", "MuSiQue M k = 10", "MuSiQue M k = 20", "2Wiki inj. k = 10", "2Wiki inj. k = 20"],
    row("Decomposed alone", (x) => x.alone_exact_D, (x) => x.offline_D).concat([tw(10, (x) => x.alone_D), tw(20, (x) => x.alone_D)]),
    row("Whole question alone", (x) => x.alone_exact_W, (x) => x.offline_W).concat([tw(10, (x) => x.alone_W), tw(20, (x) => x.alone_W)]),
    row("Either route certified (not a decision rule)", (x) => x.naive_either, (x) => x.naive_either).concat([tw(10, (x) => x.either), tw(20, (x) => x.either)]),
    row("Both routes runtime-checked", (x) => Math.max(x.cascade_DW, x.cascade_WD), (x) => Math.max(x.exact_DW, x.exact_WD)).concat(["", ""]),
    row("Check the whole question, else decomposed majority", (x) => x.fallback_WD, (x) => x.fallback_exact_WD).concat([tw(10, (x) => x.fb_WD), tw(20, (x) => x.fb_WD)]),
  ], [4.63, 1.25, 1.25, 1.25, 1.25, 1.25, 1.25], { rowH: 0.38, y: 2.2, fontSize: 12 });
  T(s, [{ text: "Why the gain is small (real case). ", options: { bold: true } },
        { text: `"${ex.question}" Decomposition alone is certified (hop 1: 5 votes vs 1; hop 2: 3 vs 0). The whole question has 2 votes for Julia Clapp Murdock, her own mother. One edited passage that sits in both lists adds a stray vote at hop 2, so decomposition fails its check, and a third vote for the wrong answer, so the whole question passes. "Either route" answers wrong.` }],
    { x: MX, y: 4.95, w: CW, h: 1.3, fontSize: 13 });
  T(s, "On 2Wiki the best combination certifies fewer questions than decomposition alone, so decomposition alone is the robust choice. The injection condition for the fallback design (margin over the top k − f above 3f, or no wrong answer ahead by more than 2f − f′ and the fallback certified) matches the enumeration exactly on both datasets.",
    { x: MX, y: 6.3, w: CW, h: 0.7, fontSize: 12, color: MUTED });
}
// ---------------------------------------------------------------- 16f second dataset (w1)
if (N.twowiki) {
  const t = N.twowiki, c = t.coverage, ks = Object.keys(t.k), fp = (x) => (x < 0.001 ? "< 0.001" : x < 0.01 ? x.toFixed(4) : x < 0.1 ? x.toFixed(3) : x.toFixed(2));
  const s = slide("A second dataset: 2WikiMultihopQA", "The same pipeline on a second dataset: three hundred two-step questions drawn at random from 2WikiMultihopQA, with the predictions written down before running. The table compares the decomposed pipeline with RobustRAG on the whole question, as on MuSiQue.");
  T(s, `${t.n} questions drawn at random from 6,433 two-step chains in 2WikiMultihopQA dev (e.g. "Who is the mother of the director of film Polish-Russian War?"), same pipeline, index and prompt; predictions registered before running. Supporting article found in this Wikipedia for ${c.article} of ${c.hops} hops, with the answer in it for ${c.answer_in_article}.`,
    { x: MX, y: 1.35, w: CW, h: 0.95, fontSize: 15 });
  TABLE(s, [["f = 1, RobustRAG prompt", "Decomposed, injection", "Whole question, injection", "McNemar p", "Decomposed, model M", "Whole question, model M", "Product rule (injection)"]].concat(
    ks.map((k) => { const I = t.k[k].I, M = t.k[k].M;
      return [`k = ${k}`, P(I.e2e), P(I.whole), fp(I.mcnemar_p), P(M.e2e), P(M.whole), `${P(I.p1)} × ${P(I.p2)} = ${P(I.product)}`]; })),
    [1.6, 1.75, 1.85, 1.2, 1.75, 1.85, 2.13], { rowH: 0.4, y: 2.45, fontSize: 12 });
  const kl = ks[ks.length - 1], k0 = ks[0], gap = (k) => t.k[k].I.e2e - t.k[k].I.whole;
  const allGe = ks.every((k) => t.k[k].I.e2e >= t.k[k].I.whole);
  const inside = ks.filter((k) => ["10", "100"].includes(k)).reduce((a, k) => a + ["M", "I"].filter((m) => t.k[k][m].product_inside_ci).length, 0);
  const cells = ks.filter((k) => ["10", "100"].includes(k)).length * 2;
  BL(s, [
    `Pattern (W1-P1): decomposed ${allGe ? "at or above" : "not always above"} the whole question at every k; the gap is ${(100 * gap(k0)).toFixed(1)} points at k = ${k0} and ${(100 * gap(kl)).toFixed(1)} at k = ${kl}.`,
    `Product rule (W1-P2): inside the 95% interval in ${inside} of ${cells} cells${cells < 4 ? " measured so far" : ""}.`,
    N.twowiki_keyword ? `RobustRAG's own keyword certificate: decomposed ${P(N.twowiki_keyword["10"].dec)} vs whole question ${P(N.twowiki_keyword["10"].und)} at k = 10 (${N.twowiki_keyword["10"].p < 0.001 ? "p < 0.001" : "p = " + fp(N.twowiki_keyword["10"].p)}), ${P(N.twowiki_keyword["20"].dec)} vs ${P(N.twowiki_keyword["20"].und)} at k = 20.` : "",
    t.dense ? `Dense re-ranking (W1-P3) does not help here: decomposed ${P(t.dense["10"].I.dec_bm25)} → ${P(t.dense["10"].I.dec_dense)} at k = 10. BM25 already ranks the gold passage in the top 10 for ${P0(t.dense.recall10.bm25)} of hops (about half on MuSiQue).` : "Dense re-ranking needs answers for all 100 passages (stage two).",
    `H1 on a second dataset: bridge / final certified at k = ${k0} is ${t.k[k0].M.h1_ratio == null ? "n/a" : t.k[k0].M.h1_ratio.toFixed(2)} under model M (interval ${t.k[k0].M.h1_ci ? t.k[k0].M.h1_ci.map((v) => v.toFixed(2)).join(" to ") : "n/a"}), ${t.k[k0].I.h1_ratio == null ? "n/a" : t.k[k0].I.h1_ratio.toFixed(2)} under injection; on MuSiQue it was 0.91. Which hop is harder depends on the dataset.`,
  ].filter(Boolean), { x: MX, y: 2.45 + 0.4 * (ks.length + 1) + 0.3, w: CW, h: 2.6, fontSize: 14 });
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
// ---------------------------------------------------------------- 18b deeper chains (shown once n8 has run)
if (N.depth) {
  const wil = (k, n, z = 1.96) => { const p = k / n, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return [Math.max(0, c - h), Math.min(1, c + h)]; };
  const runs = [["10", N.depth]].concat(N.depth_k50 ? [["50", N.depth_k50]] : []);
  const rowsD = [];
  for (const [k, R] of runs) {
    const ki = N.ks.indexOf(Number(k)), e2 = N.e2e.B_I[ki], ci2 = wil(Math.round(e2 * 300), 300), pos = N.pos_B[k].I;
    rowsD.push(["2", `k = ${k}`, `${P(pos[0])}, ${P(pos[1])}`, P(pos[0] * pos[1]), `${P(e2)} (${P(ci2[0])} to ${P(ci2[1])})`, P(N.undecomposed_k[k].I.und)]);
    for (const h of ["3", "4"]) { const x = R.depths[h].I;
      rowsD.push([h, `k = ${k}`, x.per_position.map((v) => P(v)).join(", "), P(x.product), `${P(x.e2e)} (${P(x.e2e_wilson[0])} to ${P(x.e2e_wilson[1])})`, P(x.undecomposed)]); }
  }
  const inside = (R) => ["3", "4"].reduce((a, h) => a + ["M", "I"].filter((m) => R.depths[h][m].product_inside_ci).length, 0);
  const s = slide("Deeper chains: the product rule on 3-hop and 4-hop questions", "If hops certify independently, end to end is the product of the per-hop rates. On MuSiQue's three-hop and four-hop chains, with predictions registered before each run, the rule held at k equals ten and broke at k equals fifty, where the hops' outcomes are correlated. Decomposition gained more from deeper retrieval than the whole question at three hops, but the whole question still leads there.");
  EQN(s, "depth", MX, 1.4, 0.85);
  T(s, "If hops certify independently, end to end is the product of the per-hop rates. MuSiQue 3-hop and 4-hop chains, predictions registered before each run (injection, RobustRAG prompt, f = 1).",
    { x: 2.35, y: 1.36, w: CW - 1.75, h: 0.9, fontSize: 15 });
  TABLE(s, [["Hops", "Depth", "Per-hop rates", "Product", "End to end (95% CI)", "Whole question"]].concat(rowsD),
    [0.75, 1.0, 3.9, 1.2, 3.1, 2.18], { rowH: 0.34, y: 2.3, fontSize: 12 });
  const D3 = N.depth.depths["3"].I, D3b = N.depth_k50 ? N.depth_k50.depths["3"].I : null;
  BL(s, [
    `Product rule: inside the 95% interval in ${inside(N.depth)} of 4 cells at k = 10` + (N.depth_k50 ? ` but ${inside(N.depth_k50)} of 4 at k = 50, where the hops' outcomes are correlated (4 hops: ${P(N.depth_k50.depths["4"].I.e2e)} measured vs ${P(N.depth_k50.depths["4"].I.product)} product).` : "."),
    D3b ? `Deeper retrieval helps decomposition more at three hops (${P(D3.e2e)} → ${P(D3b.e2e)}, whole question ${P(D3.undecomposed)} → ${P(D3b.undecomposed)}), but the whole question still leads there (not significant).`
        : `At three hops the whole question certifies more (${P(D3.undecomposed)} vs ${P(D3.e2e)}); the third hop certifies only ${P(D3.per_position[2])}.`,
    "The 3-hop and 4-hop sets are different questions: the 3-hop chains have one hard hop, so comparing them mixes depth with difficulty. Model M rates are lower and follow the same pattern.",
  ], { x: MX, y: 2.3 + 0.34 * (rowsD.length + 1) + 0.25, w: CW, h: 1.9, fontSize: 13 });
}
// ---------------------------------------------------------------- 18c same chains, more hops (t02, t03)
if (N.t02_clean_depth && N.t03_overlap) {
  const c = N.t02_clean_depth, o10 = N.t03_overlap["MuSiQue 4hop1|k10"], o50 = N.t03_overlap["MuSiQue 4hop1|k50"];
  const row = (k, m, lab) => [lab].concat([2, 3, 4].map((h) => { const x = c[`k${k}|${m}|${h}`]; return `${P(x.e2e)} / ${P(x.product)}`; }));
  const s = slide("Same chains, more hops: where independence fails", "To remove the confound, we cut the same 244 four-hop chains to their first two, three and four hops. The product rule holds at k equals ten. At k equals fifty it fails at four hops, and the reason is shared articles: every chain certified end to end has consecutive hops whose retrieved lists share an article, one article stating two facts.");
  TABLE(s, [["Same 244 four-hop chains: measured / product", "first 2 hops", "first 3 hops", "all 4 hops"],
    row(10, "I", "injection, k = 10"), row(10, "M", "model M, k = 10"), row(50, "I", "injection, k = 50"), row(50, "M", "model M, k = 50")],
    [4.7, 2.47, 2.47, 2.49], { rowH: 0.4, y: 1.4, fontSize: 13 });
  BL(s, [
    "Registered prediction holds: the product rule is inside the 95% interval for every prefix at k = 10, and fails only at four hops, k = 50, injection.",
    `Consecutive hops' lists share an article for ${P0(o10.share_article)} of pairs at k = 10 and ${P0(o50.share_article)} at k = 50.`,
    `At k = 50, outcomes are positively correlated where lists share an article (phi ${o50.phi_shared[0].toFixed(2)}) and negatively where they do not (${o50.phi_apart[0].toFixed(2)}); overall ${o50.phi_all[0].toFixed(2)}.`,
    "All 16 chains certified end to end at k = 50 have consecutive hops sharing an article (10.7% of those 150 chains, against a product of 4.0%); the 94 others certify none. One article that states two facts certifies both hops.",
  ], { x: MX, y: 3.6, w: CW, h: 3.2, fontSize: 14 });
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
  T(s, `First term: ${N.attack_stability_fail} of ${N.attack_cert_total}. Second: ${N.attack_preexisting} of ${N.attack_cert_total}, because the attacker's target entity also appears in some unplanted passages.`,
    { x: MX, y: 3.15, w: CW, h: 0.6, fontSize: 15 });
  const st = N.t05_stability ? Object.fromEntries(N.t05_stability.table.map((x) => [`${x.r}|${x.f}`, x])) : null;
  TABLE(s, [["r", "f", "Undefended hijacked (registered → stability)", "Isolated hijacked (registered → stability)", "Certified"]].concat(
    a.map((x) => { const y = st && st[`${x.r}|${x.f}`];
      return [String(x.r), String(x.f), y ? `${P(x.van)} → ${P(y.van_stability)}` : P0(x.van), y ? `${P(x.iso)} → ${P(y.iso_stability)}` : P0(x.iso), String(x.cert)]; })),
    [0.6, 0.6, 3.1, 3.1, 1.1], { x: MX, y: 3.9, rowH: 0.34, fontSize: 12 });
  T(s, "Stability: the attacked output names the target and the clean one did not. Moves are at most 4 of 300; the attack changed 0 certified answers. At r = 1, f = 2 isolation still does worse than no defense.", { x: 9.2, y: 3.9, w: 3.53, h: 2.4, fontSize: 13, color: MUTED });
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
// ---------------------------------------------------------------- 24 review (1)
{
  const uk = N.undecomposed_k;
  const s = slide("Review (1): errors we made, and the fix", "A reviewer-style audit of our own work. These are mistakes in how we measured or scored, and each is now fixed. The headline used the strictest setup; we measured a different certificate from RobustRAG's; string matching lost correct answers; three hypotheses were mis-stated or mis-scored; the baseline H3 needs had not been run; and the hijack metric scored the wrong thing.");
  TABLE(s, [
    ["Issue found", "Effect", "Fix"],
    ["Headline used the strictest threat model (model M) and our stricter prompt", `${P(N.e2e.A_M[0])} vs ${P(N.e2e.B_I[0])} at k = 10`, "report both"],
    ["Measured majority voting, not RobustRAG's keyword certificate", `${P(N.keyword["10"])}, ${P(N.keyword["20"])}, ${P(N.keyword["50"])} at k = 10, 20, 50`, "reimplemented from their code"],
    ["String matching dropped correct answers", "45 of 80 sampled misses were correct", "semantic matching"],
    ["H1 stated backwards; H2 and H4 mis-scored against our own rules", "verdicts changed", "corrected"],
    ["The baseline H3 requires (RobustRAG on the whole question) was not run", `${P(uk["10"].I.dec)} vs ${P(uk["10"].I.und)} (injection, k = 10), p = ${uk["10"].I.p.toFixed(2)}`, "run, paired test"],
    ["Hijack metric scored correctness, not stability", "8 false hijacks", "rescore"],
    ["Theory notes said injection needs margin 2f offline; the code used f", "documentation only", "fixed, with a test"],
  ], [6.1, 3.7, 2.33], { rowH: 0.52, y: 1.35, fontSize: 13 });
}
// ---------------------------------------------------------------- 24b the article finding
{
  const a = N.article.B, ah = N.article_hops.B, vh = N.votes_hops.cert;
  const s = slide("Review (2): one edit controls a whole article", "The corpus stores each Wikipedia article as several 100-word passages, and many correct votes are extra passages of an article that already voted. That is fine under injection, where planted passages are new documents. Under model M the attacker edits existing documents, and one edit changes every passage of the article. Counting the budget in articles, most model M certificates disappear.");
  T(s, `DPR stores each article as 100-word passages, and one top-k list often holds several passages of the same article. In certified hops, ${vh.repeat_article} of ${vh.votes} correct votes are extra passages of an article that already voted.`,
    { x: MX, y: 1.35, w: CW, h: 0.8 });
  BL(s, [
    "Injection: planted passages are new documents, so the certificate is unaffected.",
    "Model M: the attacker edits existing documents, and one edit changes every passage of the article, so the budget must count articles. A sufficient condition:",
  ], { x: MX, y: 2.2, w: CW, h: 1.0, fontSize: 15 });
  EQC(s, "article", 3.3, 0.78);
  TABLE(s, [
    ["Model M, RobustRAG prompt, f = 1", "k = 10", "k = 20", "k = 50", "k = 100"],
    ["End to end, budget counted in passages", ...a.map((x) => P(x[0]))],
    ["End to end, budget counted in articles", ...a.map((x) => P(x[1]))],
    ["Hops certified (passages → articles)", ...ah.map((x) => `${x[0]} → ${x[1]}`)],
  ], [5.3, 1.7, 1.7, 1.7, 1.73], { rowH: 0.42, y: 4.0 });
  T(s, "Checked exactly by enumerating every choice of f articles and every target answer; the check equals the passage-level certificate when no article repeats (tested). Most model M certificates rested on repeated passages of one article.",
    { x: MX, y: 5.85, w: CW, h: 0.8, fontSize: 14, color: MUTED });
}
// ---------------------------------------------------------------- 24c threats to validity
{
  const vh = N.votes_hops.all, vw = N.votes_whole.all;
  const s = slide("Review (3): threats to validity", "These are limits of the study rather than mistakes. Some correct votes come from the model's memory rather than the passage. Everything is one dataset, one retriever and one model family. The sample is the first 300 questions in file order. About one hop in eight has no gold evidence in this Wikipedia. And the support judge was checked only for recall.");
  TABLE(s, [
    ["Threat", "Measured effect", "What to do"],
    ["Some correct votes are not supported by their passage", `answer absent from the passage: ${P0(vh.answer_absent / vh.votes)} of per-hop votes, ${P0(vw.answer_absent / vw.votes)} of whole-question votes`, "grounding check"],
    N.twowiki ? ["Two datasets, both from Wikipedia; BM25 only; one model family", "central comparison repeats on 2WikiMultihopQA", "a non-Wikipedia dataset; dense retrieval; open models"]
              : ["One dataset, BM25 only, one model family", "generality unknown", "2WikiMultihopQA; dense retrieval; open models"],
    N.twowiki ? ["MuSiQue sample is the first 300 in file order (2Wiki sample is random)", "a 50-question slice was biased 1.8x", "random MuSiQue sample"]
              : ["First 300 questions in file order, not a random sample", "a 50-question slice was biased 1.8x", "random sample"],
    ["The corpus lacks the gold evidence for 13% of hops", "lowers the ceiling", "report the covered subset too"],
    ["Support judge checked for recall only (0.80)", "support undercounted", "hand-label 150 passages"],
  ], [5.0, 4.4, 2.73], { rowH: 0.62, y: 1.35, fontSize: 13 });
}
// ---------------------------------------------------------------- 25 next steps
{
  const s = slide("Next steps", "Concrete actions, in order. Run a second dataset on the same index. Report injection as the main threat model and count model M's budget in articles. Find a sound way to combine the decomposed and whole-question routes, since they certify different questions. Then improve ranking, try dense retrieval, add a grounding check, and validate the judge.");
  BL(s, [
    N.twowiki ? "A third dataset: HotpotQA, and one built outside Wikipedia, since both current datasets come from it. Follow the same chains at increasing depth for a clean depth test."
              : "Run 2WikiMultihopQA through the same pipeline and index; its per-hop evidence triples map directly onto MuSiQue-style sub-questions. Then HotpotQA. Use random samples.",
    "Measure the corpus ceiling first: for a sample of hops, judge every Wikipedia passage containing the answer, to learn whether the missing support exists anywhere. This decides whether better retrieval or the corpus is the limit.",
    "Report injection as the main threat model, with the runtime (deployable) number alongside; for model M, count the attacker's budget in articles.",
    "Ranking: re-ranking BM25's top 100 already lifts decomposition to 20% at k = 20. Next, a cross-encoder re-ranker, the question's context in each hop's query, and dense retrieval over the full corpus (e5-large-v2, Contriever).",
    "Combining routes: \"check the whole question, else the decomposed majority\" is sound and measured; derive its injection condition analytically and test it on the second dataset.",
    "Grounding check: count a vote only if the passage entails the answer, and report how much certification remains.",
    "Hand-label 150 passages to measure the judge's precision and recall. Rescore the attack experiment as stability.",
  ], { x: MX, y: 1.4, w: CW, h: 5.5, fontSize: 15 });
}
// ---------------------------------------------------------------- 26 summary
{
  const uk = N.undecomposed_k, comps = [];
  for (const kk of ["10", "20", "50", "100"]) if (uk[kk]) comps.push({ name: "injection", k: kk, d: uk[kk].I }, { name: "model M", k: kk, d: uk[kk].M });
  for (const kk of ["10", "20", "50"]) if (N.keyword_paired[kk]) comps.push({ name: "keyword", k: kk, d: N.keyword_paired[kk] });
  const bonf = 0.05 / comps.length, sig = comps.filter((c) => c.d.p < bonf), allMore = comps.every((c) => c.d.dec > c.d.und);
  const fp = (x) => (x < 0.001 ? "p < 0.001" : "p = " + x.toFixed(x < 0.01 ? 4 : 2));
  const cmpText = (allMore ? "More than the whole question at every setting we compared" : "Not consistently more than the whole question") +
    (sig.length ? `. The gap grows with depth and survives correction for ${comps.length} tests only at ${sig.map((c) => `k = ${c.k} (${c.name}: ${P(c.d.dec)} vs ${P(c.d.und)}, ${fp(c.d.p)})`).join(" and ")}`
                : `, but no difference survives correction for ${comps.length} tests`);
  const s = slide("Summary", "To sum up. On the whole question, isolation certifies a few percent. Our theorem makes decomposition sound, and decomposition certifies a little more, but not significantly more at the depths we tested, and the two routes certify different questions. Deeper retrieval helps, and a binomial model explains the per-hop rate. The review found that model M must count articles, not passages. When the certificate fires, it is right.");
  BL(s, [
    `On the whole two-hop question, isolation certifies ${P(uk["10"].M.und)} (model M) to ${P(uk["10"].I.und)} (injection) at k = 10: a passage must state both facts, or the model must know one.`,
    "Theorem 1: certify hop 1 as stable, then hop 2, at one shared budget f. This makes decomposition sound.",
    `Decomposed, k = 10: ${P(uk["10"].M.dec)} (model M) to ${P(uk["10"].I.dec)} (injection), ${P(N.keyword["10"])} with RobustRAG's certificate; ${P(N.e2e.B_I[3])} under injection at k = 100. ${cmpText}, and the two routes certify different questions.`,
    N.depth ? `At standard depth end to end is close to the product of the per-hop rates; that held on 3- and 4-hop questions registered in advance (${P(N.depth.depths["3"].I.e2e)} and ${P(N.depth.depths["4"].I.e2e)} certified, injection, k = 10)` + (N.depth_k50 ? ", but not at k = 50, where the hops' outcomes are correlated." : ".") : `A binomial model explains the per-hop rate, and end to end is close to the product of the hops.`,
    N.twowiki ? `On a second dataset (300 random 2WikiMultihopQA questions) decomposition beats the whole question at every depth: ${P(N.twowiki.k["10"].I.e2e)} vs ${P(N.twowiki.k["10"].I.whole)} at k = 10, ${P(N.twowiki.k["100"].I.e2e)} vs ${P(N.twowiki.k["100"].I.whole)} at k = 100 (injection).` : "",
    N.dense ? `Better ranking of the same candidates lifts decomposition to ${P(N.dense.k["20"].I.dec_dense)} at k = 20 on MuSiQue (not on 2Wiki, where BM25 already ranks the evidence well). Combining the routes soundly gains 3 to 4 questions on MuSiQue and loses 2 to 3 on 2Wiki.` : "",
    N.t07_spread ? "The same saved answers give 0.7% to 14.3% certified depending on the threat model, its budget unit, prompt, matching and aggregation; a deployed system that checks its own lead gets the model M number." : "",
    `Under model M, counting the attacker's budget in articles instead of passages cuts certification to ${P(N.article.B[0][1])} at k = 10. Injection is unaffected.`,
    `When the certificate fires it is right ${P0(N.m7[0][0])} of the time, and the attack changed none of ${N.attack_cert_total} certified answers.`,
  ].filter(Boolean), { x: MX, y: 1.3, w: CW, h: 5.6, fontSize: 15 });
}

// ---------------------------------------------------------------- references
{
  const R = require("./references.json");
  const s = slide("References", "Every paper cited in the talk, with its link. Datasets, retrievers and the two statistical tests are included.");
  const runs = (list, off) => list.flatMap((r, i) => [
    { text: `[${i + off + 1}] `, options: { bold: true } },
    { text: `${r.authors} (${r.year}). ${r.title}. ${r.venue}. ` },
    { text: r.url.replace("https://", ""), options: { hyperlink: { url: r.url }, breakLine: true } },
  ]);
  const half = Math.ceil(R.length / 2);
  const box = { y: 1.3, w: 5.95, h: 5.65, fontFace: F, fontSize: 10, color: TEXT, valign: "top", margin: 0, paraSpaceAfter: 5, isTextBox: true };
  s.addText(runs(R.slice(0, half), 0), Object.assign({ x: MX }, box));
  s.addText(runs(R.slice(half), half), Object.assign({ x: MX + 6.18 }, box));
}

pres.writeFile({ fileName: "btp_midterm.pptx" }).then((f) => console.log("wrote", f, "slides:", pres.slides.length));
