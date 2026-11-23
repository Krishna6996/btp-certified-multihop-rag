// Layout helpers for the end-term deck: plain white slides, one type family, IIT Delhi logo on every slide.
const fs = require("fs"), path = require("path");
const pptxgen = require("pptxgenjs");

const EQ = JSON.parse(fs.readFileSync(path.join(__dirname, "eq", "manifest.json"), "utf8"));
const LOGO = path.join(__dirname, "..", "assets", "iitd_logo.png");
const F = "Calibri";
const C = { ink: "1A1A1A", muted: "595959", rule: "BFBFBF", grid: "E3E6EB", tint: "F2F3F5", red: "C8102E", blue: "2A78D6", orange: "EB6834", teal: "1B998B", violet: "6D4AC7", grey: "7A828E",
  redTint: "FBE9EA", blueTint: "E8F1FB" };
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.author = "Krishna Goel, Naman Sharma";
pres.company = "Indian Institute of Technology Delhi";
pres.title = "One Document, Many Votes";
pres.defineSlideMaster({
  title: "BODY", background: { color: "FFFFFF" },
  objects: [
    { image: { path: LOGO, x: 12.47, y: 0.22, w: 0.6, h: 0.6 } },
    { text: { text: "One Document, Many Votes  |  B.Tech Project  |  IIT Delhi", options: { x: 0.5, y: 7.12, w: 8, h: 0.24, fontFace: F, fontSize: 10, color: C.muted, margin: 0 } } },
  ],
  slideNumber: { x: 12.37, y: 7.12, w: 0.5, h: 0.24, fontFace: F, fontSize: 10, color: C.muted, align: "right" },
});

function slide(title, notes) {
  const s = pres.addSlide({ masterName: "BODY" });
  s.addText(title, { x: 0.5, y: 0.24, w: 11.75, h: 0.82, fontFace: F, fontSize: title.length > 74 ? 23 : 26, bold: true, color: C.ink, margin: 0, valign: "middle", isTextBox: true });
  if (notes) s.addNotes(notes);
  return s;
}
const NB = (t) => String(t).replace(/ ([=≥≤>]) /g, "\u00A0$1\u00A0").replace(/\b(\d*f) \+ (\d)/g, "$1\u00A0+\u00A0$2").replace(/\bk - f\b/g, "k\u00A0-\u00A0f").replace(/(\d) of (\d)/g, "$1 of\u00A0$2");
function rich(t, base) {
  return NB(t).split("**").map((x, i) => ({ text: x, options: Object.assign({}, base || {}, i % 2 ? { bold: true } : {}) })).filter((r) => r.text.length);
}
function T(s, t, o) {
  s.addText(rich(t), Object.assign({ fontFace: F, fontSize: 16, color: C.ink, margin: 0, valign: "top", isTextBox: true }, o));
}
function BL(s, items, o) {
  const out = [];
  items.forEach((it, n) => {
    const sub = typeof it === "object";
    const r = rich(sub ? it.t : it);
    r[0].options.bullet = sub ? { indent: 13, characterCode: "25E6" } : { indent: 15 };
    if (sub) r[0].options.indentLevel = 1;
    r[r.length - 1].options.breakLine = n < items.length - 1;
    out.push(...r);
  });
  s.addText(out, Object.assign({ fontFace: F, fontSize: 16, color: C.ink, margin: 0, valign: "top", paraSpaceAfter: 7, isTextBox: true }, o));
}
function E(s, name, x, y, scale, maxW) {
  const m = EQ[name];
  let w = m.w * (scale || 0.85), h = m.h * (scale || 0.85);
  if (maxW && w > maxW) { h *= maxW / w; w = maxW; }
  s.addImage({ path: path.join(__dirname, "eq", name + ".png"), x, y, w, h, altText: "Equation " + name });
  return { w, h };
}
function TBL(s, rows, colW, o) {
  o = o || {};
  const head = o.headRows === undefined ? 1 : o.headRows, size = o.fontSize || 13;
  const none = { type: "none" }, line = { type: "solid", pt: 0.5, color: C.rule };
  const body = rows.map((r, i) => r.map((c) => {
    const cell = c !== null && typeof c === "object" ? Object.assign({}, c) : { text: String(c) };
    cell.text = NB(cell.text);
    cell.options = Object.assign({ fontFace: F, fontSize: size, color: C.ink, valign: "middle", border: [none, none, line, none] },
      i < head ? { bold: true, fill: { color: C.tint } } : {}, (c && c.options) || {});
    return cell;
  }));
  s.addTable(body, { x: o.x === undefined ? 0.5 : o.x, y: o.y === undefined ? 1.2 : o.y, w: colW.reduce((a, b) => a + b, 0), colW, margin: o.margin || [0.025, 0.07, 0.025, 0.07], rowH: o.rowH || 0.32, autoPage: false });
}
function texTable(s, tab, colW, o) {
  o = o || {};
  const right = (j) => (o.left || [0]).indexOf(j) < 0;
  const rows = [];
  tab.head.forEach((h) => {
    let col = 0;
    rows.push(h.map((c) => { const x = { text: c.t, options: { align: c.span > 1 ? "center" : (right(col) ? "right" : "left") } }; if (c.span > 1) x.options.colspan = c.span; col += c.span; return x; }));
  });
  tab.rows.filter(Boolean).forEach((r) => {
    let col = 0;
    rows.push(r.map((c) => { const x = { text: c.t.replace(/\\texttt\{([^}]*)\}/, "$1").replace(/\\textbf\{([^}]*)\}/, "$1").replace(/\^\\dagger/, " †"), options: { align: right(col) ? "right" : "left" } }; if (c.span > 1) x.options.colspan = c.span; col += c.span; return x; }));
  });
  TBL(s, rows, colW, Object.assign({ headRows: tab.head.length }, o));
}
function box(s, x, y, w, h, t, o) {
  o = o || {};
  s.addText(rich(t), { shape: pres.shapes.RECTANGLE, x, y, w, h, fill: { color: o.fill || "FFFFFF" }, line: { color: o.line || C.ink, width: o.lw || 1 }, fontFace: F, fontSize: o.fontSize || 14, color: o.color || C.ink, align: o.align || "center", valign: "middle", margin: o.margin === undefined ? 3 : o.margin, bold: !!o.bold });
}
function arrow(s, x1, y1, x2, y2, o) {
  o = o || {};
  const a = { color: o.color || C.ink, width: o.width || 1.25, endArrowType: "triangle" };
  if (o.dash) a.dashType = "dash";
  s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), line: a, flipH: x2 < x1, flipV: y2 < y1 });
}
function chartOpts(o) {
  return Object.assign({
    showTitle: true, titleFontFace: F, titleFontSize: 14, titleColor: C.ink, showLegend: true, legendPos: "b", legendFontFace: F, legendFontSize: 12, legendColor: C.ink,
    catAxisLabelFontFace: F, catAxisLabelFontSize: 12, catAxisLabelColor: C.muted, valAxisLabelFontFace: F, valAxisLabelFontSize: 12, valAxisLabelColor: C.muted,
    valGridLine: { color: C.grid, size: 0.75 }, catGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 20, valAxisLabelFormatCode: '0"%"', valAxisLineShow: false,
    showCatAxisTitle: true, catAxisTitleFontFace: F, catAxisTitleFontSize: 12, catAxisTitleColor: C.muted, showValAxisTitle: true, valAxisTitleFontFace: F, valAxisTitleFontSize: 12, valAxisTitleColor: C.muted,
  }, o);
}
const pct = (x) => Math.round(1000 * x) / 10;
const p1 = (x) => (100 * x).toFixed(1) + "%";
module.exports = { pres, slide, T, BL, E, TBL, texTable, box, arrow, chartOpts, pct, p1, C, F, LOGO };
