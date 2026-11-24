"""Pre-submission check for the ACL paper. Writes docs/review/PRESUBMISSION_CHECK.md.

Build the paper first (slides/.venv-qa/bin/python docs/paper/build_main.py), then run, from the repository root:

    slides/.venv-qa/bin/python scripts/checks/presubmission_check.py

Mechanical checks only: body length, tests, LaTeX warnings, anonymity strings, fonts and file size. The requirements of the
ARR call are listed for a person to check against the call as it reads in the week of submission; this script does not
fetch the call and does not assume what it says.
"""
import datetime, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ACL = os.path.join(ROOT, "docs", "paper", "acl")
PDF, TEX, LOG = (os.path.join(ACL, f) for f in ("main.pdf", "main.tex", "main.log"))
OUT = os.path.join(ROOT, "docs", "review", "PRESUBMISSION_CHECK.md")
BODY_PAGES = 8
# Strings that would identify the authors or their institution. A cited third-party URL is reported for a person to judge.
NAMES = ("Krishna", "Goel", "Naman", "Naman Sharma", "Mukherjea", "IIT Delhi", "IITD", "Indian Institute of Technology", "2023EE", "ee3230213",
         "krishnagoel", "Ben-0728", "PARAM", "Pragya", "PADUM", "vizanalytics")


def run(cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def main():
    try:
        import fitz
    except ImportError:
        sys.exit("needs PyMuPDF (slides/.venv-qa has it)")
    rows = []

    def check(name, ok, detail):
        rows.append((name, "pass" if ok is True else ("FAIL" if ok is False else ok), detail))

    if not os.path.exists(PDF):
        sys.exit("build the paper first: docs/paper/acl/main.pdf is missing")
    fresh = os.path.getmtime(PDF) >= os.path.getmtime(TEX)
    check("PDF built after the last edit of main.tex", fresh, "rebuild before trusting the rest" if not fresh else "")

    d = fitz.open(PDF)
    lim = next((i for i, p in enumerate(d) if re.search(r"(?m)^Limitations$", p.get_text())), None)
    if lim is None:
        check("Limitations section present", False, "no page has a Limitations heading")
    else:
        first = d[lim].get_text("blocks")[0][4].strip().split("\n")[0]
        body_end = lim if first.startswith("Limitations") else lim + 1          # pages are 1-based in the report
        check("Limitations section present", True, f"starts on page {lim + 1}")
        check(f"Body ends by page {BODY_PAGES}", body_end <= BODY_PAGES, f"body ends on page {body_end} of {len(d)}")

    code, out = run([os.path.join(ROOT, ".venv-api", "bin", "python"), "-m", "pytest", "-q", "tests/"])
    check("Test suite", code == 0, out.splitlines()[-1] if out else "no output")

    log = open(LOG, errors="replace").read() if os.path.exists(LOG) else ""
    undef = re.findall(r"(?:Reference|Citation) `([^']+)' .*?undefined", log)
    check("No undefined references or citations", not undef, ", ".join(sorted(set(undef))[:10]))
    big = re.findall(r"Float too large for page by ([\d.]+)pt", log)
    check("No float taller than a page", not big, ", ".join(f"{b}pt" for b in big))
    multi = re.findall(r"Label `([^']+)' multiply defined", log)
    check("No label defined twice", not multi, ", ".join(sorted(set(multi))))
    over = re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)", log)
    worst = max((float(x) for x in over), default=0.0)
    check("Overfull lines (report only)", "note" if over else True, f"{len(over)} overfull lines, widest by {worst:.1f}pt" if over else "none")

    src = open(TEX).read()
    check("Review mode (anonymous ACL style)", r"\usepackage[review]{acl}" in src, "")
    text = "\n".join(p.get_text() for p in d)
    hits = sorted({n for n in NAMES if n.lower() in (src + "\n" + text).lower()})
    check("No author, institution or cluster names in the source or the PDF", not hits, ", ".join(hits))
    meta = {k: v for k, v in (d.metadata or {}).items() if v}
    leak = [f"{k}: {v}" for k, v in meta.items() if any(n.lower() in str(v).lower() for n in NAMES)]
    check("No names in the PDF metadata", not leak, "; ".join(leak) or ", ".join(f"{k}={v}" for k, v in meta.items() if k in ("author", "creator", "producer")))
    urls = sorted(set(re.findall(r"https?://[^\s\}\)\]]+", src + "\n" + text)))
    own = [u for u in urls if re.search(r"github\.com/(?!inspire-group|facebookresearch)", u)]
    check("No links to the authors' own repositories", not own, ", ".join(own[:5]))
    emails = sorted(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text)))
    check("No email addresses in the PDF", not emails, ", ".join(emails[:5]))

    fonts, bad = set(), set()
    for p in d:
        for f in p.get_fonts():
            fonts.add(f[3])
            if f[1] == "n/a" or f[2] == "Type3":
                bad.add(f"{f[3]} ({f[2]}, {f[1]})")
    check("All fonts embedded, none Type 3", not bad, f"{len(fonts)} fonts" + (": " + ", ".join(sorted(bad)) if bad else ""))
    size = os.path.getsize(PDF) / 2 ** 20
    check("PDF size (report only)", True, f"{size:.2f} MB, {len(d)} pages")

    today = datetime.date.today().isoformat()
    lines = [f"# Pre-submission check", "", f"Generated by `scripts/checks/presubmission_check.py` on {today}, from `docs/paper/acl/main.pdf` as built.", "",
             "| Check | Result | Detail |", "|---|---|---|"]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    lines += ["", "## Check by hand against the ARR call in the week of submission", "",
              "The script does not read the call. Open the current call for papers and the ARR author guidelines and confirm each item:", "",
              "- [ ] Page limit for a long paper, and which sections are outside it (limitations, ethics, references, appendices).",
              "- [ ] Whether a Limitations section is required, and where it must go.",
              "- [ ] Rules for appendices and supplementary material, and their size limits.",
              "- [ ] Anonymity rules, including self-citation, links and preprints.",
              "- [ ] The Responsible NLP checklist and the AI-writing policy, answered in the submission form.",
              "- [ ] The submission deadline and its time zone, and any rule on papers under review elsewhere.",
              "- [ ] The template version: compare `docs/paper/acl/ACL_STYLE_COMMIT.txt` with the current official style files."]
    failed = [a for a, b, _ in rows if b == "FAIL"]
    lines += ["", f"**{len(failed)} mechanical check(s) failed.**" + (" " + "; ".join(failed) if failed else "")]
    open(OUT, "w").write("\n".join(lines) + "\n")
    print("\n".join(f"{b:5s} {a}  {c}" for a, b, c in rows))
    print("wrote", OUT)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
