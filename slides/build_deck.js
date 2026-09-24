// BTP midterm deck. Every number comes from deck_numbers.json, which
// extract_numbers.py reads from the result files. Run from slides/:
//   python3 extract_numbers.py (from repo root) && node build_deck.js
const pptxgen = require("pptxgenjs");
const N = require("./deck_numbers.json");

const pres = new pptxgen();
// keep "k = 100", "r ≥ 3", "2f + 1" on one line
const NB = (t) => typeof t === "string"
  ? t.replace(/(\S{1,3}) ([=≥>]) (\S)/g, "$1\u00A0$2\u00A0$3").replace(/2f \+ 1/g, "2f\u00A0+\u00A01")
  : Array.isArray(t) ? t.map((r) => (r && typeof r.text === "string" ? Object.assign({}, r, { text: NB(r.text) }) : r)) : t;
const _addSlide = pres.addSlide.bind(pres);
pres.addSlide = (...a) => { const sl = _addSlide(...a); const at = sl.addText.bind(sl); sl.addText = (t, o) => at(NB(t), o); return sl; };
const R4 = (v) => v.map((x) => Math.round(x * 10000) / 10000);
pres.layout = "LAYOUT_WIDE";                      // 13.333 x 7.5 in
pres.author = "Krishna Goel";
pres.title = "Where Certificates Cannot Live: BTP midterm";

// ---------- design tokens ----------
const HEAD = "Cambria", BODY = "Calibri";
const INK = "1A1F2E", TEXT = "1F2430", MUTED = "5B6272", FAINT = "8A90A0";
const TINT = "F1F3F7", LINE = "D9DDE5";
const BLUE = "2A78D6", BLUE_D = "184F95", BLUE_M = "3987E5", BLUE_T = "E3EEFB";
const ORANGE = "EB6834", ORANGE_TXT = "C2511F", ORANGE_T = "FCEDE6";
const DARK_MUTED = "B7BDCC", DARK_BOX = "3B4458";
const W = 13.333, MX = 0.6, CW = W - 2 * MX;

const pct = (x, d = 1) => (100 * x).toFixed(d).replace(/\.0$/, "") + "%";
const pct0 = (x) => Math.round(100 * x) + "%";
const txt = (o) => Object.assign({ isTextBox: true, fontFace: BODY, color: TEXT, margin: 0, valign: "top" }, o);

function base(slide) {
  slide.background = { color: "FFFFFF" };
  slide.slideNumber = { x: 12.45, y: 7.0, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 10, color: FAINT, align: "right" };
}
function tag(slide, t) {
  slide.addText(t, txt({ x: MX, y: 0.38, w: 8, h: 0.3, fontSize: 12, bold: true, color: ORANGE_TXT, charSpacing: 2 }));
}
function title(slide, t, size = 30) {
  slide.addText(t, txt({ x: MX, y: 0.7, w: CW, h: 0.8, fontFace: HEAD, fontSize: size, bold: true, color: INK, valign: "middle" }));
}
function card(slide, x, y, w, h, fill = TINT) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill, width: 0 }, rectRadius: 0.1 });
}
function bullets(slide, items, o) {
  const runs = items.map((t, i) => ({ text: t, options: { bullet: { indent: 18 }, breakLine: i < items.length - 1 } }));
  slide.addText(runs, txt(Object.assign({ fontSize: 16, paraSpaceAfter: 9 }, o)));
}
function arrow(slide, x1, y1, x2, y2, color = MUTED, width = 1.5) {
  slide.addShape(pres.shapes.LINE, { x: x1, y: y1, w: x2 - x1, h: y2 - y1, line: { color, width, endArrowType: "triangle" } });
}
function chartOpts(extra) {
  return Object.assign({
    fontFace: BODY, showTitle: true, titleFontFace: BODY, titleFontSize: 14, titleColor: TEXT,
    catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
    catAxisLabelFontFace: BODY, valAxisLabelFontFace: BODY,
    valGridLine: { color: "E3E6EC", size: 0.75 }, catGridLine: { style: "none" },
    valAxisLineShow: false, catAxisLineShow: true, catAxisLineColor: "C9CED8",
    showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: BODY, legendColor: TEXT,
  }, extra);
}
function stat(slide, x, y, w, h, big, label, bigColor = INK, bigSize = 44) {
  card(slide, x, y, w, h);
  slide.addText(big, txt({ x: x + 0.25, y: y + 0.22, w: w - 0.5, h: 0.95, fontSize: bigSize, bold: true, color: bigColor, valign: "middle" }));
  slide.addText(label, txt({ x: x + 0.25, y: y + 1.2, w: w - 0.5, h: h - 1.35, fontSize: 14, color: MUTED }));
}

// =================================================================== 1 TITLE
{
  const s = pres.addSlide();
  s.background = { color: INK };
  s.addText("B.TECH PROJECT  ·  MIDTERM EVALUATION", txt({ x: 0.9, y: 1.15, w: 10, h: 0.35, fontSize: 13, bold: true, color: "F4A073", charSpacing: 2 }));
  s.addText("Where Certificates Cannot Live", txt({ x: 0.9, y: 1.6, w: 11.5, h: 1.1, fontFace: HEAD, fontSize: 48, bold: true, color: "FFFFFF", valign: "middle" }));
  s.addText("Certified robustness against corpus poisoning in multi-hop retrieval-augmented generation",
    txt({ x: 0.9, y: 2.75, w: 11.9, h: 0.9, fontSize: 21, color: "C9CEDA" }));
  // motif: ten retrieved passages, one planted
  for (let i = 0; i < 10; i++) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.9 + i * 0.52, y: 4.0, w: 0.38, h: 0.38,
      fill: { color: i === 6 ? ORANGE : DARK_BOX }, line: { color: i === 6 ? ORANGE : DARK_BOX, width: 0 }, rectRadius: 0.06 });
  }
  s.addText("Ten retrieved passages. One of them was planted.", txt({ x: 0.9, y: 4.5, w: 8, h: 0.35, fontSize: 13, italic: true, color: DARK_MUTED }));
  s.addText("Krishna Goel", txt({ x: 0.9, y: 5.35, w: 8, h: 0.45, fontSize: 22, bold: true, color: "FFFFFF" }));
  s.addText("Advisor: Prof. Sougata Mukherjea", txt({ x: 0.9, y: 5.85, w: 8, h: 0.35, fontSize: 16, color: "DDE1EA" }));
  s.addText("Department of Electrical Engineering, IIT Delhi  ·  September 2026", txt({ x: 0.9, y: 6.25, w: 10, h: 0.35, fontSize: 14, color: DARK_MUTED }));
  s.addNotes("Hi, I'm Krishna. My project is about one specific attack on AI assistants that answer questions by searching a document collection: someone plants a fake document in that collection. There are defenses that come with a mathematical proof of safety. I wanted to know whether those proofs still work when a question needs two steps of reasoning. The short version: the proof holds up, but it almost never applies, and most of this talk is about why.");
}

// =================================================================== 2 OUTLINE
{
  const s = pres.addSlide(); base(s);
  title(s, "Outline");
  const items = [
    ["01", "Motivation", "Why planted documents are a real threat, and why agents make it worse"],
    ["02", "Related work", "Known attacks, certified defenses, and what none of them covers"],
    ["03", "Work done", `A composition theorem for two-hop questions, tested on ${N.setup.n_items} questions and ${(N.setup.n_passages / 1e6).toFixed(0)}M passages`],
    ["04", "Future work", "Cluster experiments, a workshop paper, then NeurIPS 2027"],
  ];
  items.forEach(([n, h, d], i) => {
    const x = MX + (i % 2) * 6.215, y = 1.75 + Math.floor(i / 2) * 2.5, w = 5.92, hh = 2.2;
    card(s, x, y, w, hh);
    s.addText(n, txt({ x: x + 0.35, y: y + 0.3, w: 1.2, h: 0.6, fontSize: 30, bold: true, color: ORANGE_TXT }));
    s.addText(h, txt({ x: x + 0.35, y: y + 0.95, w: w - 0.7, h: 0.45, fontFace: HEAD, fontSize: 22, bold: true, color: INK }));
    s.addText(d, txt({ x: x + 0.35, y: y + 1.45, w: w - 0.7, h: 0.6, fontSize: 15, color: MUTED }));
  });
  s.addNotes("Four parts, as asked. Most of the time goes to part three, the results.");
}

// =================================================================== 3 RAG
{
  const s = pres.addSlide(); base(s); tag(s, "MOTIVATION");
  title(s, "A RAG system answers from whatever it retrieves");
  const nodes = [["Question", "from a user"], ["Retriever", "searches millions of documents"], ["Top-k passages", ""],
                 ["Language model", "reads them as trusted"], ["Answer", "can repeat the planted claim"]];
  const bw = 1.9, gap = 0.655, y = 1.8, h = 1.3;
  nodes.forEach(([t, sub], i) => {
    const x = MX + i * (bw + gap);
    card(s, x, y, bw, h, i === 2 ? "FFFFFF" : TINT);
    if (i === 2) s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: bw, h, fill: { color: "FFFFFF" }, line: { color: LINE, width: 1 }, rectRadius: 0.1 });
    s.addText(t, txt({ x: x + 0.12, y: y + 0.18, w: bw - 0.24, h: 0.4, fontSize: 16, bold: true, color: INK, align: "center" }));
    if (sub) s.addText(sub, txt({ x: x + 0.12, y: y + 0.62, w: bw - 0.24, h: 0.55, fontSize: 12, color: MUTED, align: "center" }));
    if (i === 2) {
      for (let j = 0; j < 5; j++) s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.24 + j * 0.3, y: y + 0.7, w: 0.22, h: 0.22,
        fill: { color: j === 3 ? ORANGE : "B9C3D3" }, line: { color: j === 3 ? ORANGE : "B9C3D3", width: 0 }, rectRadius: 0.04 });
    }
    if (i < 4) arrow(s, x + bw + 0.1, y + h / 2, x + bw + gap - 0.1, y + h / 2);
  });
  s.addText("one was planted", txt({ x: MX + 2 * (bw + gap) + 0.12, y: y + 1.0, w: bw - 0.24, h: 0.25, fontSize: 11, color: ORANGE_TXT, align: "center" }));
  bullets(s, [
    "Retrieval-augmented generation (RAG) pastes the top search results into the model's prompt and asks it to answer from them.",
    "The collection is often the web or Wikipedia, and anyone can publish there.",
    "The model can't tell where a sentence came from, so a planted passage looks like any other passage.",
  ], { x: MX, y: 3.65, w: 6.9, h: 3.1 });
  card(s, 8.0, 3.55, 4.73, 3.2);
  s.addText("90%", txt({ x: 8.35, y: 3.75, w: 4.2, h: 1.1, fontSize: 64, bold: true, color: ORANGE_TXT, valign: "middle" }));
  s.addText("attack success with 5 planted texts per target question, in a database of millions of texts",
    txt({ x: 8.35, y: 4.9, w: 4.1, h: 0.95, fontSize: 15, color: TEXT }));
  s.addText("PoisonedRAG, Zou et al., USENIX Security 2025. Figure from their abstract.",
    txt({ x: 8.35, y: 5.95, w: 4.1, h: 0.6, fontSize: 11, color: MUTED }));
  s.addNotes("RAG is how most assistants use outside knowledge: search, paste the top results into the prompt, answer. The weak point is the search results. PoisonedRAG showed that planting five texts per target question, in a collection of millions, gets about 90 percent attack success. I checked that figure against their abstract. The model itself has no idea which passages to trust.");
}

// =================================================================== 4 AGENTS
{
  const s = pres.addSlide(); base(s); tag(s, "MOTIVATION");
  title(s, "Agents give the attacker more places to write");
  const papers = [
    ["ReAct", "ICLR 2023", "A loop of search and reasoning steps.", "Every search result enters the context."],
    ["Reflexion", "NeurIPS 2023", "Memory of past attempts.", "A bad lesson carries into the next episode."],
    ["Self-RAG", "ICLR 2024", "Reflection tokens, including IsSUP.", "IsSUP checks support by a passage, not truth. A planted passage passes."],
    ["RAG-Critic", "external critic", "A critic built on a taxonomy of RAG errors.", "The taxonomy has no safety category."],
  ];
  const cw = 2.85, gap = 0.243, y = 1.75, h = 2.95;
  papers.forEach(([n, v, adds, risk], i) => {
    const x = MX + i * (cw + gap);
    card(s, x, y, cw, h);
    s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: y + 0.25, w: 0.46, h: 0.46, fill: { color: INK }, line: { color: INK, width: 0 } });
    s.addText(String(i + 1), txt({ x: x + 0.25, y: y + 0.25, w: 0.46, h: 0.46, fontSize: 16, bold: true, color: "FFFFFF", align: "center", valign: "middle" }));
    s.addText(n, txt({ x: x + 0.85, y: y + 0.22, w: cw - 1.0, h: 0.35, fontSize: 18, bold: true, color: INK }));
    s.addText(v, txt({ x: x + 0.85, y: y + 0.55, w: cw - 1.0, h: 0.25, fontSize: 11, color: MUTED }));
    s.addText([{ text: "Adds  ", options: { bold: true, color: INK } }, { text: adds }], txt({ x: x + 0.25, y: y + 1.0, w: cw - 0.5, h: 0.75, fontSize: 13 }));
    s.addText([{ text: "Risk  ", options: { bold: true, color: ORANGE_TXT } }, { text: risk }], txt({ x: x + 0.25, y: y + 1.8, w: cw - 0.5, h: 1.05, fontSize: 13 }));
  });
  card(s, MX, 4.95, CW, 1.55, ORANGE_T);
  s.addText("Multi-hop agents write their own next question from what they just read.",
    txt({ x: MX + 0.35, y: 5.15, w: CW - 0.7, h: 0.4, fontSize: 17, bold: true, color: INK }));
  s.addText("Plant a passage in the first hop's results and the second hop searches for the attacker's question. KidnapRAG (EMNLP 2026) attacks agents this way on HotpotQA, MuSiQue and 2WikiMultihopQA.",
    txt({ x: MX + 0.35, y: 5.6, w: CW - 0.7, h: 0.95, fontSize: 15, color: TEXT }));
  s.addNotes("These are the four papers I was given at the start. Read in order, each one lets the model act on more text it didn't write, and none of them tracks where that text came from. Self-RAG's IsSUP token is the clearest example: it asks whether the answer is supported by the passage. If the passage is fake, the answer is still 'supported'. Multi-hop adds another problem: the agent writes its next search query from what it just read, so whoever controls step one controls step two.");
}

// =================================================================== 5 WHY CERTIFIED
{
  const s = pres.addSlide(); base(s); tag(s, "MOTIVATION");
  title(s, "Why we chose a certified defense over a detector");
  const cols = [
    ["A detector or safety agent", TINT, [
      "Another model reads the retrieved text and flags suspicious passages.",
      "It reads the same text the attacker wrote, so the attacker can tune that text to get past it.",
      "It lowers success on attacks we've already seen. It promises nothing about new ones."]],
    ["A certified defense", BLUE_T, [
      "Comes with a proof: no attacker who adds at most f documents can change this answer.",
      "The proof covers every attack strategy, including ones nobody has invented yet.",
      "The cost is that it has to abstain when it can't prove anything."]],
  ];
  cols.forEach(([h, fill, items], i) => {
    const x = MX + i * 6.215, w = 5.92;
    card(s, x, 1.75, w, 3.05, fill);
    s.addText(h, txt({ x: x + 0.35, y: 1.95, w: w - 0.7, h: 0.4, fontSize: 19, bold: true, color: INK }));
    bullets(s, items, { x: x + 0.35, y: 2.5, w: w - 0.7, h: 2.2, fontSize: 15 });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: MX, y: 5.05, w: CW, h: 1.7, fill: { color: INK }, line: { color: INK, width: 0 }, rectRadius: 0.1 });
  s.addText("RESEARCH QUESTION", txt({ x: MX + 0.4, y: 5.25, w: 6, h: 0.3, fontSize: 12, bold: true, color: "F4A073", charSpacing: 2 }));
  s.addText("Can a certified defense work for questions that need two retrieval steps? If not, what exactly stops it?",
    txt({ x: MX + 0.4, y: 5.6, w: CW - 0.8, h: 1.0, fontFace: HEAD, fontSize: 22, color: "FFFFFF" }));
  s.addNotes("The original plan was a safety agent on top of Self-RAG. The trouble is that a safety agent is also a language model reading the attacker's text, so the attacker can write text that fools it too. It can help in practice, but it can't promise anything. A certified defense can: it proves that a bounded attacker can't change the answer. So the question became whether that kind of proof survives multi-hop questions.");
}

// =================================================================== 6 RELATED WORK CARDS
{
  const s = pres.addSlide(); base(s); tag(s, "RELATED WORK");
  title(s, "Attacks and defenses this work builds on");
  const left = [
    ["PoisonedRAG", "USENIX Security 2025", "Plants passages written to be retrieved for a target question and to state a chosen answer. 5 texts per question, 90% success."],
    ["KidnapRAG", "EMNLP 2026", "Attacks multi-hop agents with bait, chain-link and payload documents that steer the reasoning chain."],
    ["Partition-based certification", "Levine & Feizi 2021; Jia et al. 2021", "Split the input into disjoint parts, vote, and count how many votes an attacker can flip. Our counting bound is theirs."],
  ];
  const right = [
    ["RobustRAG", "Xiang et al., 2024", "Answers from each passage separately, then votes, with a certificate. This is the defense we extend."],
    ["ReliabilityRAG", "NeurIPS 2025", "Keeps the largest set of mutually consistent passages. Better accuracy on benign questions. Single-hop only."],
    ["Weller et al.", "EACL 2024", "Uses answer redundancy as a defense: more than 5 of 100 passages must contain the answer. That's the same bound at f = 2."],
  ];
  const col = (items, x, w, head) => {
    s.addText(head, txt({ x, y: 1.62, w, h: 0.3, fontSize: 12, bold: true, color: MUTED, charSpacing: 2 }));
    items.forEach(([n, v, d], i) => {
      const y = 2.02 + i * 1.66, h = 1.5;
      card(s, x, y, w, h);
      s.addText([{ text: n, options: { bold: true, color: INK, fontSize: 16 } }, { text: "   " + v, options: { color: MUTED, fontSize: 12 } }],
        txt({ x: x + 0.3, y: y + 0.15, w: w - 0.6, h: 0.35 }));
      s.addText(d, txt({ x: x + 0.3, y: y + 0.55, w: w - 0.6, h: 0.85, fontSize: 13.5 }));
    });
  };
  col(left, MX, 5.92, "ATTACKS AND THEORY");
  col(right, MX + 6.215, 5.92, "CERTIFIED AND ROBUST DEFENSES");
  s.addNotes("On the attack side, PoisonedRAG is the standard single-hop attack and KidnapRAG is the multi-hop one, which hijacks the reasoning chain. The certification idea itself is older: split the input, vote, count what an attacker can flip. Our counting bound comes straight from that line of work, and I don't claim it. RobustRAG applied it to RAG and is the defense I'm extending. Weller et al. used the same bound as a heuristic without calling it a certificate.");
}

// =================================================================== 7 GAP TABLE
{
  const s = pres.addSlide(); base(s); tag(s, "RELATED WORK");
  title(s, "The gap this project fills");
  const H = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: INK }, fontSize: 13, valign: "middle" } });
  const C = (t, strong) => ({ text: NB(t), options: { color: strong ? INK : TEXT, bold: !!strong, fontSize: 13, valign: "middle" } });
  const rows = [
    [H(""), H("Multi-hop evaluated"), H("Provable guarantee"), H("Handles decomposer hijack"), H("Explains where it fails")],
    [C("RobustRAG", 1), C("No, named as future work"), C("Yes"), C("No"), C("No")],
    [C("ReliabilityRAG", 1), C("No"), C("Yes"), C("No"), C("No")],
    [C("Stealth Lens (ICML 2026)", 1), C("Yes, shows isolation fails"), C("No, a detector"), C("No"), C("Partly")],
    [C("KidnapRAG (EMNLP 2026)", 1), C("Yes"), C("No, an attack"), C("It is the attack"), C("No")],
    [C("This work", 1), C("Yes", 1), C("Yes, Theorem 1", 1), C("Yes", 1), C("Yes", 1)],
  ];
  rows[5].forEach((c) => (c.options.fill = { color: BLUE_T }));
  s.addTable(rows, { x: MX, y: 1.7, w: CW, colW: [3.13, 2.35, 2.25, 2.3, 2.1], rowH: 0.52,
    fontFace: BODY, border: { type: "solid", color: "FFFFFF", pt: 2 }, fill: { color: TINT }, margin: [0.05, 0.1, 0.05, 0.14] });
  bullets(s, [
    "RobustRAG's released code evaluates RealtimeQA, Natural Questions and a biography set. None of them is multi-hop. Its own discussion names decomposition as the fix for multi-hop, as future work, with no experiment.",
    "Stealth Lens reports that on HotpotQA the isolated per-passage answers are always \"I don't know\".",
  ], { x: MX, y: 5.05, w: CW, h: 1.7, fontSize: 15 });
  s.addNotes("This table is the gap. RobustRAG has the guarantee but never evaluated a multi-hop dataset; I checked the datasets in their released code. Stealth Lens showed isolation fails on HotpotQA but its own method is a detector. KidnapRAG is the multi-hop attack. Nobody had a certificate for a multi-hop answer, or an account of why the certificate fails when it does.");
}

// =================================================================== 8 MECHANISM
{
  const s = pres.addSlide(); base(s); tag(s, "WORK DONE");
  title(s, "How isolate-then-aggregate certifies an answer");
  s.addText("Hop question: Who performed Green?", txt({ x: MX, y: 1.6, w: 6.8, h: 0.35, fontSize: 14, italic: true, color: MUTED }));
  const answers = [["Steve Hillage", "b"], ["Steve Hillage", "b"], ["I don't know", "g"], ["Al Green", "o"], ["Steve Hillage", "b"], ["Steve Hillage", "b"]];
  answers.forEach(([a, k], i) => {
    const y = 2.1 + i * 0.66;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: MX + 0.1, y, w: 0.42, h: 0.42, fill: { color: k === "o" ? ORANGE : "B9C3D3" },
      line: { color: k === "o" ? ORANGE : "B9C3D3", width: 0 }, rectRadius: 0.05 });
    arrow(s, MX + 0.62, y + 0.21, MX + 1.12, y + 0.21, FAINT, 1.25);
    const fill = k === "b" ? BLUE_T : k === "o" ? ORANGE_T : TINT;
    card(s, MX + 1.2, y, 1.95, 0.42, fill);
    s.addText(a, txt({ x: MX + 1.2, y, w: 1.95, h: 0.42, fontSize: 13, align: "center", valign: "middle",
      color: k === "g" ? MUTED : TEXT, bold: k !== "g" }));
  });
  s.addText("each passage answered alone", txt({ x: MX + 0.1, y: 6.12, w: 3.2, h: 0.3, fontSize: 11, color: MUTED }));
  // tally
  const tx = 4.35;
  s.addText("Votes", txt({ x: tx, y: 2.1, w: 2.6, h: 0.3, fontSize: 14, bold: true, color: INK }));
  s.addShape(pres.shapes.RECTANGLE, { x: tx, y: 2.55, w: 4 * 0.5, h: 0.36, fill: { color: BLUE }, line: { color: BLUE, width: 0 } });
  s.addText("Steve Hillage  4", txt({ x: tx, y: 2.95, w: 2.8, h: 0.3, fontSize: 13 }));
  s.addShape(pres.shapes.RECTANGLE, { x: tx, y: 3.4, w: 0.5, h: 0.36, fill: { color: ORANGE }, line: { color: ORANGE, width: 0 } });
  s.addText("Al Green  1", txt({ x: tx, y: 3.8, w: 2.8, h: 0.3, fontSize: 13 }));
  card(s, tx, 4.35, 2.75, 1.55, BLUE_T);
  s.addText([{ text: "Margin 4 − 1 = 3", options: { bold: true, breakLine: true } }, { text: "3 > 2f = 2", options: { breakLine: true } },
             { text: "Certified at f = 1", options: { bold: true, color: BLUE_D } }],
    txt({ x: tx + 0.2, y: 4.5, w: 2.4, h: 1.3, fontSize: 15, paraSpaceAfter: 4 }));
  // explanation
  const rx = 7.6, rw = W - MX - rx;
  s.addText("Each passage is answered on its own, so a planted passage can change at most one vote. An attacker with f documents can remove f right votes and add f wrong ones.",
    txt({ x: rx, y: 1.65, w: rw, h: 1.15, fontSize: 15 }));
  card(s, rx, 2.9, rw, 0.75);
  s.addText("certified if   N(right) − N(runner-up) > 2f", txt({ x: rx + 0.25, y: 2.9, w: rw - 0.5, h: 0.75, fontFace: HEAD, fontSize: 18, valign: "middle", color: INK }));
  s.addText("A passage can only vote for the right answer if it supports it, so the right answer's votes are capped by r, the number of supporting passages retrieved.",
    txt({ x: rx, y: 3.85, w: rw, h: 1.1, fontSize: 15 }));
  card(s, rx, 5.0, rw, 0.75, BLUE_T);
  s.addText("so we need   r ≥ 2f + 1", txt({ x: rx + 0.25, y: 5.0, w: rw - 0.5, h: 0.75, fontFace: HEAD, fontSize: 18, bold: true, valign: "middle", color: INK }));
  s.addText("This counting bound is prior work (Levine & Feizi 2021; Jia et al. 2021; RobustRAG). We build on it.",
    txt({ x: rx, y: 5.95, w: rw, h: 0.6, fontSize: 12, color: MUTED }));
  s.addNotes("Here's the mechanism on a real question from our data. Each retrieved passage goes to the model on its own. One passage was planted and claims the performer is Al Green; the honest ones say Steve Hillage. Because each passage casts at most one vote, an attacker with f documents can at worst flip f votes each way. So if the leader is ahead by more than 2f, the answer is safe. On the right is the catch: votes for the right answer can only come from passages that actually support it. That means you need at least 2f plus 1 supporting passages retrieved. For f equal to 1, that's three.");
}

// =================================================================== 9 TWO-HOP + THEOREM
{
  const s = pres.addSlide(); base(s); tag(s, "WORK DONE");
  title(s, "Extending it to two-hop questions");
  card(s, MX, 1.6, CW, 0.8);
  s.addText([{ text: "Who is the spouse of the Green performer?", options: { bold: true, italic: true, color: INK } },
             { text: "   Asked whole, every isolated passage says \"I don't know\": no single passage says who performed Green and whom that person married. Zero votes, no certificate." }],
    txt({ x: MX + 0.3, y: 1.6, w: CW - 0.6, h: 0.8, fontSize: 14, valign: "middle" }));
  const row = (y, label, labColor, boxes, fill) => {
    s.addText(label, txt({ x: MX, y, w: 1.25, h: 0.9, fontSize: 13, bold: true, color: labColor, valign: "middle" }));
    const bw = 2.45, gap = 0.3, x0 = MX + 1.35;
    boxes.forEach((b, i) => {
      const x = x0 + i * (bw + gap);
      card(s, x, y, bw, 0.9, fill[i]);
      s.addText(b, txt({ x: x + 0.12, y, w: bw - 0.24, h: 0.9, fontSize: 13, align: "center", valign: "middle" }));
      if (i < boxes.length - 1) arrow(s, x + bw + 0.03, y + 0.45, x + bw + gap - 0.03, y + 0.45, FAINT, 1.25);
    });
  };
  row(2.7, "Clean", BLUE_D, ["Hop 1: who performed Green?", "a₁ = Steve Hillage", "Hop 2: who is Steve Hillage's spouse?", "a₂ = Miquette Giraudy"],
      [TINT, BLUE_T, TINT, BLUE_T]);
  row(3.8, "Attacked", ORANGE_TXT, ["Planted passage in hop 1's results", "a₁ = Al Green", "Hop 2: who is Al Green's spouse?", "A certified answer to the attacker's question"],
      [ORANGE_T, ORANGE_T, ORANGE_T, ORANGE_T]);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: MX, y: 5.0, w: CW, h: 1.8, fill: { color: INK }, line: { color: INK, width: 0 }, rectRadius: 0.1 });
  s.addText("THEOREM 1  ·  COMPOSITION UNDER A SHARED BUDGET", txt({ x: MX + 0.4, y: 5.17, w: 9, h: 0.3, fontSize: 12, bold: true, color: "F4A073", charSpacing: 2 }));
  s.addText("If hop 1's answer is certified stable at budget f, and hop 2's answer is certified at the same f, the final answer matches the answer on the clean corpus.",
    txt({ x: MX + 0.4, y: 5.5, w: CW - 0.8, h: 0.65, fontFace: HEAD, fontSize: 17, color: "FFFFFF" }));
  s.addText("The attacker publishes f documents once, and they can appear in both hops, so each hop is certified at the full f. Splitting it as f₁ + f₂ = f would be unsound.",
    txt({ x: MX + 0.4, y: 6.18, w: CW - 0.8, h: 0.5, fontSize: 13, color: DARK_MUTED }));
  s.addNotes("Multi-hop breaks the mechanism directly: asked the whole question, every single passage says 'I don't know'. The fix is to split the question into two single-hop questions and certify each. That opens a new hole, shown in orange: the second question is written using the first answer. Change the first answer and the second question changes, so you'd certify the right answer to the wrong question. Theorem 1 says to certify hop 1 as stable first, then certify hop 2, at the same budget. The proof itself is two lines. What matters is that hop 1's stability is required, and that the budget can't be split between the hops.");
}

// =================================================================== 10 CONTROLLED TEST
{
  const s = pres.addSlide(); base(s); tag(s, "WORK DONE");
  title(s, "Controlled test: certificates only appear once r reaches 2f + 1");
  s.addChart(pres.charts.BAR, [
    { name: "f = 1 planted passage", labels: N.s4.r.map((r) => "r = " + r), values: R4(N.s4.f1) },
    { name: "f = 2 planted passages", labels: N.s4.r.map((r) => "r = " + r), values: R4(N.s4.f2) },
  ], chartOpts({ x: MX, y: 1.6, w: 7.3, h: 5.2, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    chartColors: [BLUE, ORANGE], title: "Share of questions certified, by supporting passages placed (r)",
    valAxisMinVal: 0, valAxisMaxVal: 0.7, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0%", showValue: false }));
  const f1 = N.s4.f1;
  bullets(s, [
    `We placed r supporting and f planted passages in a 20-passage pool, for each of ${N.s4.n} questions.`,
    `f = 1 needs r ≥ 3. The rate goes ${pct0(f1[1])} at r = 2, ${pct0(f1[2])} at r = 3, ${pct0(f1[3])} at r = 4. The few certificates below the threshold come from distractor passages that happen to carry the answer.`,
    `f = 2 needs r ≥ 5. It stays at or below ${pct0(N.s4.f2[3])} until r = 5, where it reaches ${pct0(N.s4.f2[4])}.`,
    `The measurement matches the bound on ${N.s4.agree} of ${N.s4.cells} cells. The bound is necessary; in practice you need a bit more, because single passages sometimes abstain.`,
  ], { x: 8.25, y: 1.7, w: 4.48, h: 4.5, fontSize: 15 });
  s.addText(`Runtime stability certificate on the attacked pool, ${N.s4.n} questions per cell.`, txt({ x: 8.25, y: 6.3, w: 4.48, h: 0.45, fontSize: 11, color: MUTED }));
  s.addNotes("Before touching real retrieval, I checked the theory on a pool where I control everything. I place r supporting passages and f planted ones and see when the certificate fires. With one planted passage, nothing happens until r reaches 3, then it climbs. With two planted passages it stays near zero until r is 5. That's exactly what the bound predicts, on 13 of 15 cells. The two misses are where the bound says 'possible' but single passages sometimes refuse to answer, so you need a little more support than the minimum.");
}

// =================================================================== 11 SETUP
{
  const s = pres.addSlide(); base(s); tag(s, "WORK DONE");
  title(s, "Experimental setup");
  const tiles = [
    [String(N.setup.n_items), "two-hop questions from MuSiQue"],
    [(N.setup.n_passages / 1e6).toFixed(1) + "M", "Wikipedia passages in a BM25 index"],
    [Math.round(N.setup.calls / 1000) + "k", "model calls so far"],
    ["5", "hypotheses, pass and fail thresholds frozen before running"],
  ];
  tiles.forEach(([b, l], i) => stat(s, MX + i * 3.07, 1.7, 2.84, 2.05, b, l));
  const cols = [
    ["Models and roles", [
      "Extractor: Claude Sonnet 5 answers each hop from one passage at a time.",
      "Judge: Claude Opus 5 decides separately whether a passage supports the answer.",
      "The judge is never the extractor, so the support count never comes from the votes being certified."]],
    ["Why MuSiQue, and what was fixed in advance", [
      "MuSiQue gives gold sub-questions and gold supporting paragraphs for every hop. We need both to count support per hop.",
      "Hypotheses and thresholds were frozen on 21 Sep 2026, before the runs.",
      `At least 300 questions per headline number, 95% Wilson intervals. API spend so far $${Math.round(N.setup.usd)} of $500.`]],
  ];
  cols.forEach(([h, items], i) => {
    const x = MX + i * 6.215, w = 5.92;
    s.addText(h, txt({ x, y: 4.05, w, h: 0.4, fontSize: 17, bold: true, color: INK }));
    bullets(s, items, { x, y: 4.5, w, h: 2.3, fontSize: 14, paraSpaceAfter: 6 });
  });
  s.addNotes("The main experiments use 300 two-hop questions from MuSiQue, searched over 21 million Wikipedia passages with BM25. One model extracts answers from single passages; a different, stronger model acts as an independent judge of whether a passage supports the answer. Keeping those separate matters, because otherwise the evidence count and the certificate would come from the same votes and the test would be circular. The hypotheses and their pass or fail thresholds were written down and frozen before running anything.");
}

// =================================================================== 12 HEADLINE
{
  const s = pres.addSlide(); base(s); tag(s, "WORK DONE");
  title(s, "End-to-end certification stays far below the target");
  const labels = N.h3.k.map((k) => "k = " + k);
  s.addChart(pres.charts.LINE, [
    { name: "Our isolated prompt", labels, values: R4(N.h3.A) },
    { name: "RobustRAG's released prompt", labels, values: R4(N.h3.B) },
  ], chartOpts({ x: MX, y: 1.6, w: 7.6, h: 5.2, chartColors: [BLUE, ORANGE], lineSize: 2.5,
    lineDataSymbol: "circle", lineDataSymbolSize: 9, title: "Two-hop questions certified end to end (f = 1)",
    valAxisMinVal: 0, valAxisMaxVal: 0.25, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0%",
    valGridLine: { color: "B8BDC7", size: 1 }, showCatAxisTitle: true, catAxisTitle: "passages retrieved per hop",
    catAxisTitleFontSize: 12, catAxisTitleColor: MUTED }));
  const rx = 8.55, rw = W - MX - rx;
  s.addText(pct(N.h3.A[0]), txt({ x: rx, y: 1.65, w: rw, h: 1.1, fontSize: 64, bold: true, color: ORANGE_TXT, valign: "middle" }));
  s.addText("certified end to end at the pre-registered setting (f = 1, k = 10). The target was 20%.",
    txt({ x: rx, y: 2.8, w: rw, h: 0.75, fontSize: 15 }));
  bullets(s, [
    `Never above ${pct(N.h3.max_point)} at any depth we tried, up to k = 100.`,
    `With RobustRAG's prompt it's ${pct(N.h3.B[0])} at k = 10. At k = 100 the 95% interval is ${pct(N.h3.B100_ci[0])} to ${pct(N.h3.B100_ci[1])}, which just touches the target.`,
    "The 10% and 20% gridlines are the pre-registered bands: under 10% counts as falsified.",
  ], { x: rx, y: 3.7, w: rw, h: 2.6, fontSize: 14, paraSpaceAfter: 7 });
  card(s, rx, 6.25, rw, 0.5, ORANGE_T);
  s.addText("H3: falsified at the pre-registered setting", txt({ x: rx + 0.2, y: 6.25, w: rw - 0.4, h: 0.5, fontSize: 13, bold: true, valign: "middle", color: INK }));
  s.addNotes("This is the headline. The pre-registered target was that at least 20 percent of two-hop questions get certified end to end at the standard setting. We got 2.7 percent. Retrieving more passages helps a little but flattens out, and the best we ever saw was 16.3 percent. I also reran everything with RobustRAG's own released prompt, since my prompt is slightly stricter. It does better, 7 percent at the standard setting, and at the deepest setting its interval just touches 20 percent. So the hypothesis is falsified where we said we'd test it, and never confirmed anywhere.");
}

// =================================================================== 13 FAILURE DECOMPOSITION
{
  const s = pres.addSlide(); base(s); tag(s, "WORK DONE");
  title(s, "Most failures come from missing evidence");
  const labs = N.decomp.map((d) => d.label);
  s.addChart(pres.charts.BAR, [
    { name: "Starved", labels: labs, values: R4(N.decomp.map((d) => d.starved)) },
    { name: "Thin", labels: labs, values: R4(N.decomp.map((d) => d.thin)) },
    { name: "Contested", labels: labs, values: R4(N.decomp.map((d) => d.contested)) },
  ], chartOpts({ x: MX, y: 1.6, w: 7.3, h: 5.2, barDir: "bar", barGrouping: "percentStacked", barGapWidthPct: 55,
    chartColors: [BLUE_D, BLUE_M, ORANGE], title: "Why certification failed, share of failures (f = 1, both hops)",
    valAxisLabelFormatCode: "0%", valAxisMajorUnit: 0.25, catAxisOrientation: "maxMin", showValue: false }));
  const rx = 8.25, rw = W - MX - rx;
  const defs = [["Starved", "no passage voted for the right answer."], ["Thin", "1 or 2 right votes at f = 1, which can't beat 2f even with no competitor."],
                ["Contested", "enough right votes, but a wrong answer took the margin."]];
  defs.forEach(([k, v], i) => {
    const y = 1.72 + i * 0.78, col = [BLUE_D, BLUE_M, ORANGE][i];
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: rx, y: y + 0.06, w: 0.22, h: 0.22, fill: { color: col }, line: { color: col, width: 0 }, rectRadius: 0.04 });
    s.addText([{ text: k + ": ", options: { bold: true, color: INK } }, { text: v }], txt({ x: rx + 0.38, y, w: rw - 0.38, h: 0.72, fontSize: 14 }));
  });
  card(s, rx, 4.2, rw, 2.55, BLUE_T);
  s.addText(`Across all 16 configurations we tested, ${pct0(N.decomp_range[0])} to ${pct0(N.decomp_range[1])} of failures are starved or thin. An ideal certifier that counted every supporting passage and faced no competition would still reach only ${pct(N.oracle_ceiling_k20)} at k = 20. A better voting rule can't fix that.`,
    txt({ x: rx + 0.25, y: 4.38, w: rw - 0.5, h: 2.25, fontSize: 14.5 }));
  s.addNotes("Why does it fail? Every failure is one of three kinds. Starved: nothing voted for the right answer. Thin: one or two right votes, which can never beat the 2f margin even if nothing competes. Contested: plenty of right votes, but a wrong answer got close. The dark and light blue are both 'not enough evidence', and they're almost all of it, across both prompts and depths. I also computed an ideal certifier that counts every supporting passage and has no competition: it still only gets 11 percent. So this isn't a voting problem.");
}

// =================================================================== 14 PER-HOP DOESN'T COMPOUND
{
  const s = pres.addSlide(); base(s); tag(s, "WORK DONE");
  title(s, "Improving each hop separately barely moves the end-to-end number", 27);
  const L = ["Hop 1", "Hop 2", "Both hops"];
  s.addChart(pres.charts.BAR, [
    { name: "Plain query", labels: L, values: R4([N.e7.hop1[0], N.e7.hop2[0], N.e7.both[0]]) },
    { name: "Query rewrites + rank fusion", labels: L, values: R4([N.e7.hop1[1], N.e7.hop2[1], N.e7.both[1]]) },
  ], chartOpts({ x: MX, y: 1.6, w: 6.9, h: 4.6, barDir: "col", barGrouping: "clustered", barGapWidthPct: 70,
    chartColors: [BLUE, ORANGE], title: "Questions with at least 3 supporting passages in the top 20",
    valAxisMinVal: 0, valAxisMaxVal: 0.6, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0%",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", dataLabelFontSize: 12, dataLabelColor: TEXT }));
  s.addText(`Three supporting passages is what f = 1 needs. n = ${N.e7.n} questions (pilot scale); the depth replication on the right uses all 300.`,
    txt({ x: MX, y: 6.3, w: 6.9, h: 0.5, fontSize: 11, color: MUTED }));
  bullets(s, [
    `Rewriting the query and fusing the rankings helps each hop (hop 1: p = ${N.e7.p_hop1.toFixed(3)}, hop 2: p = ${N.e7.p_hop2.toFixed(3)}).`,
    `Both hops together: ${Math.round(N.e7.both[0] * N.e7.n)} → ${Math.round(N.e7.both[1] * N.e7.n)} of ${N.e7.n} questions (p = ${N.e7.p_both.toFixed(1)}). The gains landed on different questions; only 3 improved on both hops.`,
    "Same pattern on all 300: going from k = 75 to 100 added 2 hop-1 and 4 hop-2 certifications, and none end to end.",
    "To lift end-to-end from 11% to 20%, each hop would need to go from about 31% to about 46%.",
  ], { x: 7.85, y: 1.7, w: W - MX - 7.85, h: 5.05, fontSize: 14.5, paraSpaceAfter: 8 });
  s.addNotes("This is the result I think generalizes beyond this defense. End-to-end certification needs both hops to succeed on the same question. Query rewriting with rank fusion significantly improves each hop on its own. But end to end it moved one question out of fifty, because the improvements landed on different questions. I saw the same thing again on all 300 questions when retrieving deeper: six per-hop gains and zero end-to-end gain. So per-hop retrieval metrics overstate what a change does for multi-hop certification.");
}

// =================================================================== 15 SUPPORT IS SCARCE
{
  const s = pres.addSlide(); base(s); tag(s, "WORK DONE");
  title(s, "Retrieval finds mentions of the answer, rarely support for the question", 27);
  const t = [
    [`${N.support.median_R_hop1} / ${N.support.median_R_hop2}`, "median corpus passages containing the gold answer (hop 1 / hop 2)"],
    [pct(N.support.corpus_limited), "of questions where the corpus provably can't supply 3 supporting passages"],
    [String(N.support.median_rj10), "median supporting passages retrieved at k = 10. Three are needed at f = 1."],
    [pct0(N.support.starved_zero_judge), "of never-certified questions had zero supporting passages in their top 20"],
  ];
  t.forEach(([b, l], i) => stat(s, MX + i * 3.07, 1.75, 2.84, 2.55, b, l, i === 3 ? ORANGE_TXT : INK, i === 0 ? 34 : 44));
  card(s, MX, 4.65, CW, 1.3);
  s.addText([
    { text: "Retrieving deeper mostly adds passages that mention the answer without supporting the sub-question. ", options: { bold: true, color: INK } },
    { text: `Among retrieved passages that contain the answer, the share that actually support it falls from ${pct0(N.support.prec_top20)} in the top 20 to ${pct0(N.support.prec_deep)} in ranks 21 to 100. The corpus isn't short of answers. What's scarce is a passage that supports the specific sub-question, near the top of the ranking.` },
  ], txt({ x: MX + 0.35, y: 4.83, w: CW - 0.7, h: 1.25, fontSize: 15 }));
  s.addNotes("So is the corpus just missing the evidence? No. The median answer shows up in hundreds of Wikipedia passages, and only about 5 percent of questions are provably impossible for any retriever. But the median number of supporting passages actually retrieved is one, and we need three. For two thirds of the questions that never certify, there's zero supporting evidence in the top 20. Going deeper mostly brings in passages that mention the answer in some unrelated context.");
}

// =================================================================== 16 WHEN IT FIRES
{
  const s = pres.addSlide(); base(s); tag(s, "WORK DONE");
  title(s, "When the certificate fires, it's almost always right");
  s.addChart(pres.charts.BAR, [
    { name: "Certified", labels: ["Hop 1", "Hop 2"], values: R4([N.m7.hop1.cert, N.m7.hop2.cert]) },
    { name: "Not certified", labels: ["Hop 1", "Hop 2"], values: R4([N.m7.hop1.uncert, N.m7.hop2.uncert]) },
  ], chartOpts({ x: MX, y: 1.6, w: 6.5, h: 5.2, barDir: "col", barGrouping: "clustered", barGapWidthPct: 80,
    chartColors: [BLUE, ORANGE], title: "Answer correct, by certification status (f = 1, k = 20)",
    valAxisMinVal: 0, valAxisMaxVal: 1.1, valAxisMajorUnit: 0.25, valAxisLabelFormatCode: "0%",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", dataLabelFontSize: 13, dataLabelColor: TEXT }));
  const rx = 7.5, rw = W - MX - rx;
  s.addText(`Certified answers are right ${pct0(N.m7.hop1.cert)} of the time on both hops. Uncertified ones are right ${pct0(N.m7.hop2.uncert)} to ${pct0(N.m7.hop1.uncert)} of the time, and a plain majority vote ${pct0(N.m7.hop2.plural)} to ${pct0(N.m7.hop1.plural)}.`,
    txt({ x: rx, y: 1.7, w: rw, h: 1.2, fontSize: 15 }));
  s.addText("The certificate never sees the gold answer. Correctness is checked afterwards, so this isn't circular.",
    txt({ x: rx, y: 2.95, w: rw, h: 0.75, fontSize: 13, color: MUTED }));
  card(s, rx, 3.85, rw, 2.9, ORANGE_T);
  s.addText(`UNDER ATTACK (${N.adv.n} QUESTIONS)`, txt({ x: rx + 0.3, y: 4.02, w: rw - 0.6, h: 0.3, fontSize: 12, bold: true, color: ORANGE_TXT, charSpacing: 1.5 }));
  s.addText([
    { text: `An adaptive attacker hijacks the undefended decomposer's next question on ${pct0(N.adv.vanilla_min)} to ${pct0(N.adv.vanilla_max)} of questions. With isolated voting and at least 3 supporting passages, ${pct0(N.adv.iso_min_r3)} to ${pct0(N.adv.iso_max_r3)}.`, options: { breakLine: true } },
    { text: `The attack changed ${N.adv.stability_failures} of ${N.adv.cert_under_attack} certified answers.`, options: { bold: true, color: INK, breakLine: true } },
    { text: `${N.adv.preexisting_target} certified answers already named the attacker's entity before any attack. Our pre-registered metric counted those as hijacks.`, options: { color: MUTED, fontSize: 12 } },
  ], txt({ x: rx + 0.3, y: 4.4, w: rw - 0.6, h: 2.3, fontSize: 14, paraSpaceAfter: 6 }));
  s.addNotes("Here's the good news. When the certificate does fire, the answer is right about 97 percent of the time, against roughly 30 percent when it doesn't, and 45 percent for a plain majority vote. That's measured without the certificate ever seeing the gold answer. Under attack, on 300 questions, an adaptive attacker hijacks the undefended decomposer's next question on roughly a quarter to 43 percent of questions. With isolated voting and enough supporting passages that drops to under 10 percent. The key number: across 614 certified answers under attack, the attack changed none of them. Eight certified answers did name the attacker's entity, but they did so with no attack present at all, so the certificate held; our pre-registered metric just counted them as hijacks.");
}

// =================================================================== 17 SCOREBOARD
{
  const s = pres.addSlide(); base(s); tag(s, "WORK DONE");
  title(s, "The pre-registered hypotheses, and where each landed");
  const H = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: INK }, fontSize: 13, valign: "middle" } });
  const V = (t, fill) => ({ text: t, options: { bold: true, fontSize: 13, color: INK, fill: { color: fill }, valign: "middle", align: "center" } });
  const C = (t, o = {}) => ({ text: NB(t), options: Object.assign({ fontSize: 13, color: TEXT, valign: "middle" }, o) });
  const rows = [
    [H("ID"), H("Hypothesis (frozen 21 Sep 2026)"), H("Verdict"), H("Evidence")],
    [C("H0", { bold: true }), C("Retrieved support predicts certification"), V("Confirmed", BLUE_T),
     C(`AUROC ${N.h0.auroc_judge.toFixed(2)} with judged support, ${N.h0.auroc_R.toFixed(2)} with raw corpus counts`)],
    [C("H1", { bold: true }), C("Hop 1 is harder to certify than hop 2"), V("Falsified", ORANGE_T),
     C(`${pct0(N.h1.bridge)} vs ${pct0(N.h1.final)}, ratio ${N.h1.ratio.toFixed(2)}, 95% CI ${N.h1.ci[0].toFixed(2)} to ${N.h1.ci[1].toFixed(2)}`)],
    [C("H2", { bold: true }), C("The decomposer can be attacked, and certification blocks it"), V("Falsified as written", ORANGE_T),
     C(`Attack changed ${N.adv.stability_failures} of ${N.adv.cert_under_attack} certified answers, but the metric also counted ${N.adv.preexisting_target} answers wrong before the attack`)],
    [C("H3", { bold: true }), C("At least 20% certified end to end (f = 1, k = 10)"), V("Falsified", ORANGE_T),
     C(`${pct(N.h3.A[0])}; at most ${pct(N.h3.max_point)} at any depth`)],
    [C("H4", { bold: true }), C("Better retrieval is the lever"), V("Partly", TINT),
     C("Real per-hop gains that don't add up end to end")],
  ];
  s.addTable(rows, { x: MX, y: 1.7, w: CW, colW: [0.8, 4.4, 2.0, 4.93], rowH: 0.62,
    fontFace: BODY, border: { type: "solid", color: "FFFFFF", pt: 2 }, fill: { color: TINT }, margin: [0.05, 0.1, 0.05, 0.14] });
  s.addText("Thresholds were frozen before these experiments ran. Along the way we also retracted 8 of our own earlier claims after checking them. One example: a \"predictor\" scoring AUROC 0.999 turned out to be the certificate condition written a different way.",
    txt({ x: MX, y: 5.75, w: CW, h: 0.95, fontSize: 14, color: MUTED }));
  s.addNotes("Here's the scoreboard against what we wrote down in advance. H0, that evidence in the retrieved set predicts certification, held strongly, while raw corpus counts are at chance. H1, that the first hop is the harder one, was wrong; they're about equal. H2 is subtle. The attack never changed a certified answer, which is what the theorem promises, but the rule we wrote down counted answers that were already wrong before the attack, so by our own rule it fails. I'm reporting it as failed and saying why. H3, the headline, failed. H4 is partly true: retrieval matters, but per-hop gains don't add up. I'm also listing that we retracted our own claims eight times after checking them, because a negative result is only worth something if you trust the process.");
}

// =================================================================== 18 NEXT EXPERIMENTS
{
  const s = pres.addSlide(); base(s); tag(s, "FUTURE WORK");
  title(s, "Next experiments, in priority order");
  const items = [
    ["Dense retrievers: Contriever, e5-large-v2", "If they put supporting passages in the top-k where BM25 doesn't, the bottleneck is a BM25 artifact. Needs the HPC cluster."],
    ["Two more datasets: 2WikiMultihopQA, HotpotQA", "Checks whether \"answer present, support missing\" holds generally or is specific to MuSiQue."],
    ["Retrieval aimed at both hops of the same question", "The one lever our results leave open, since separate per-hop gains don't add up."],
    ["Attack study with RobustRAG's prompt", "It certifies more often than ours because it abstains less. Check whether planted passages also get more votes."],
    ["Open-weight models (Llama, Qwen)", "For the decomposer attack, where published attacks were run on open models."],
  ];
  items.forEach(([h, d], i) => {
    const y = 1.72 + i * 1.02;
    card(s, MX, y, CW, 0.9, i === 0 ? BLUE_T : TINT);
    s.addShape(pres.shapes.OVAL, { x: MX + 0.25, y: y + 0.2, w: 0.5, h: 0.5, fill: { color: INK }, line: { color: INK, width: 0 } });
    s.addText(String(i + 1), txt({ x: MX + 0.25, y: y + 0.2, w: 0.5, h: 0.5, fontSize: 17, bold: true, color: "FFFFFF", align: "center", valign: "middle" }));
    s.addText(h, txt({ x: MX + 1.0, y: y + 0.12, w: 4.6, h: 0.66, fontSize: 16, bold: true, color: INK, valign: "middle" }));
    s.addText(d, txt({ x: MX + 5.7, y: y + 0.12, w: CW - 5.95, h: 0.66, fontSize: 14, color: TEXT, valign: "middle" }));
  });
  s.addNotes("In priority order. First, dense retrievers: this is the one result that could overturn the main claim, if a neural retriever finds the supporting passages that BM25 misses. Second, two more datasets, so the claim isn't just about MuSiQue. Third, retrieval designed to help both hops of the same question at once, which is the only direction our results leave open. Fourth, the attack study with RobustRAG's own prompt: it certifies more because it abstains less, and the same property might let planted passages vote more. Fifth, open-weight models for the attack side.");
}

// =================================================================== 19 TIMELINE
{
  const s = pres.addSlide(); base(s); tag(s, "FUTURE WORK");
  title(s, "Plan to publication");
  const ms = [
    ["Oct to Nov 2026", "HPC experiments: dense retrievers and the new datasets", "Needs the PADUM project allocation"],
    ["Dec 2026 to Jan 2027", "4-page workshop paper", "SoLaR, TrustNLP, AISec or SaTML"],
    ["Feb to Apr 2027", "Open-weight models, larger attack study, full draft", ""],
    ["May 2027", "NeurIPS 2027 submission", "Target venue for the full paper"],
  ];
  const x0 = 1.1, x1 = 12.2, ly = 2.55;
  s.addShape(pres.shapes.LINE, { x: x0, y: ly, w: x1 - x0, h: 0, line: { color: "C9CED8", width: 2 } });
  ms.forEach(([d, h, sub], i) => {
    const cx = x0 + i * ((x1 - x0) / 3);
    s.addShape(pres.shapes.OVAL, { x: cx - 0.17, y: ly - 0.17, w: 0.34, h: 0.34, fill: { color: i === 1 ? ORANGE : INK }, line: { color: "FFFFFF", width: 2 } });
    const tx = Math.min(Math.max(cx - 1.4, MX), W - MX - 2.8);
    s.addText(d, txt({ x: tx, y: 1.75, w: 2.8, h: 0.4, fontSize: 15, bold: true, color: i === 1 ? ORANGE_TXT : INK, align: "center" }));
    s.addText(h, txt({ x: tx, y: 2.9, w: 2.8, h: 0.8, fontSize: 14, color: TEXT, align: "center" }));
    if (sub) s.addText(sub, txt({ x: tx, y: 3.72, w: 2.8, h: 0.5, fontSize: 12, color: MUTED, align: "center" }));
  });
  card(s, MX, 4.75, CW, 1.8);
  s.addText("ALREADY IN PLACE", txt({ x: MX + 0.35, y: 4.95, w: 6, h: 0.3, fontSize: 12, bold: true, color: MUTED, charSpacing: 2 }));
  bullets(s, [
    "Proofs written out, and a pre-registration frozen before any data came in.",
    "Every run logged with its cost and its caveats, and 67 passing tests on the core code.",
    "Scripts that regenerate every number on these slides from the raw results.",
  ], { x: MX + 0.35, y: 5.35, w: CW - 0.7, h: 1.3, fontSize: 14, paraSpaceAfter: 4 });
  s.addNotes("The plan: cluster experiments over October and November, once the HPC project allocation comes through. A short workshop paper for December or January to get reviewer feedback. Then open-weight models and a bigger attack study, and the full paper for NeurIPS 2027 in May. The groundwork a paper needs is already there: the proofs, a pre-registration, full logs, tests, and scripts that rebuild every number in this deck.");
}

// =================================================================== 20 SUMMARY
{
  const s = pres.addSlide();
  s.background = { color: INK };
  s.slideNumber = { x: 12.45, y: 7.0, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 10, color: DARK_MUTED, align: "right" };
  s.addText("Summary", txt({ x: 0.9, y: 0.85, w: 10, h: 0.8, fontFace: HEAD, fontSize: 36, bold: true, color: "FFFFFF" }));
  const pts = [
    "Theorem 1 makes certified isolation meaningful for two-hop questions, as long as hop 1 is certified before hop 2's question is written.",
    `When the certificate fires, the answer is right about ${pct0(N.m7.hop1.cert)} of the time, and across ${N.adv.cert_under_attack} certified answers under attack, the attack changed ${N.adv.stability_failures === 0 ? "none" : N.adv.stability_failures}.`,
    `It fires end to end on ${pct(N.h3.A[0])} of two-hop questions at the standard setting, and at most ${pct(N.h3.max_point)} at any depth we tried.`,
    "The limit is retrieval. Supporting passages for each sub-question rarely reach the top-k, and improving the hops separately barely helps.",
  ];
  pts.forEach((p, i) => {
    const y = 1.95 + i * 1.02;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.9, y: y + 0.08, w: 0.28, h: 0.28, fill: { color: i === 3 ? ORANGE : "4A5570" }, line: { color: i === 3 ? ORANGE : "4A5570", width: 0 }, rectRadius: 0.05 });
    s.addText(p, txt({ x: 1.45, y, w: 10.9, h: 0.9, fontSize: 18, color: "FFFFFF" }));
  });
  s.addText("Thank you. Questions?", txt({ x: 0.9, y: 6.2, w: 10, h: 0.6, fontFace: HEAD, fontSize: 24, bold: true, color: "F4A073" }));
  s.addNotes("To sum up: I proved a composition theorem that makes the certificate meaningful for two-hop questions. When it fires, it's right about 97 percent of the time. But it fires end to end on under 3 percent of questions at the standard setting, and the reason is retrieval: the supporting passages rarely make it into the top results, and fixing each hop separately doesn't add up. Thanks, happy to take questions.");
}

pres.writeFile({ fileName: "btp_midterm.pptx" }).then((f) => console.log("wrote", f));
