"""Put a one-page erratum in front of the frozen technical report, from docs/ERRATA.md.

    slides/.venv-qa/bin/python docs/paper/build_paper.py
    python3 docs/paper/add_erratum.py
"""
import os, re, subprocess, tempfile, time
import pypdf

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
REPORT = os.path.join(HERE, "technical_report.pdf")
md = open(os.path.join(REPO, "docs", "ERRATA.md")).read()
rows = [[c.strip() for c in l.strip("|").split("|")] for l in md.splitlines() if l.startswith("| ") and not l.startswith("| Figure")]
keep = [r for r in rows if re.search(r"k = (10|50)\b", r[0]) and not r[0].startswith(("One vote", "Census"))]
bold = lambda s: re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
html = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page { size: A4; margin: 18mm 18mm; }
body { font-family: Charter, Georgia, serif; font-size: 10pt; line-height: 1.38; color: #1a1a1a; }
h1 { font-size: 15pt; margin: 0 0 8pt; } p { margin: 0 0 6pt; }
table { border-collapse: collapse; font-size: 8.2pt; width: 100%; margin-top: 6pt; }
th, td { border-top: .5pt solid #b9bec7; border-bottom: .5pt solid #b9bec7; padding: 2pt 4pt; text-align: left; } th { background: #eef1f5; }
</style></head><body>
<h1>Erratum: read this first</h1>
<p>This report is kept at the numbers it was written with. An independent code audit on 22 November 2026 found two bugs that affect them. The abstention check discarded every answer containing the letters "na" (China, Canada, Anna), which was 8% of the real answers, so certified rates and accuracy below are understated. Our reimplementation of RobustRAG's keyword certificate checked some hops against another hop's word lists, so every keyword figure below is invalid.</p>
<p>The direction of the main comparisons held: decomposing certifies more than the whole question at every depth on both datasets. Use <b>docs/paper/paper.pdf</b> for corrected results. <b>docs/ERRATA.md</b> lists every changed headline figure, and the table here shows the main ones.</p>
<table><thead><tr><th>Figure</th><th>In this report</th><th>Corrected</th></tr></thead><tbody>""" + "".join(
    f"<tr><td>{r[0]}</td><td>{r[1]}</td><td>{bold(r[2])}</td></tr>" for r in keep) + "</tbody></table></body></html>"
tmp = tempfile.mkdtemp(prefix="erratum-")
hp, pp = os.path.join(tmp, "e.html"), os.path.join(tmp, "e.pdf")
open(hp, "w").write(html)
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
proc = subprocess.Popen([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp}/prof", "--use-mock-keychain",
                         "--password-store=basic", "--virtual-time-budget=3000", f"--print-to-pdf={pp}", "file://" + hp], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
last, t0 = -1, time.time()
while time.time() - t0 < 90:
    time.sleep(1)
    if os.path.exists(pp) and os.path.getsize(pp) > 0 and os.path.getsize(pp) == last:
        break
    last = os.path.getsize(pp) if os.path.exists(pp) else -1
proc.terminate()
report = pypdf.PdfReader(REPORT)
pages = list(report.pages)
if "Erratum: read this first" in (pages[0].extract_text() or ""):
    pages = pages[1:]
out = pypdf.PdfWriter()
er = pypdf.PdfReader(pp)
if len(er.pages) != 1:
    raise SystemExit(f"erratum is {len(er.pages)} pages, expected 1")
out.add_page(er.pages[0])
for pg in pages:
    out.add_page(pg)
with open(REPORT, "wb") as fh:
    out.write(fh)
print(f"technical_report.pdf: erratum + {len(pages)} pages; {len(keep)} rows")
