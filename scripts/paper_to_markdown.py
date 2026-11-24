"""Convert the ACL draft to Markdown for the external review doc, with every generated value, table and reference filled in.

Compiles a temporary copy of docs/paper/acl with tectonic to read the label numbers, then writes
docs/review/paper_for_doc.md. Figures become lines `[[figure:<file stem>|<caption>]]` for the doc writer to replace.

    python3 scripts/paper_to_markdown.py
"""
import collections, json, os, re, shutil, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACL = os.path.join(ROOT, "docs", "paper", "acl")
OUT = os.path.join(ROOT, "docs", "review", "paper_for_doc.md")
UNRESOLVED = r"(?:Tables?|Figures?|Sections?|Appendix|Appendices|Proposition|Theorem|Corollary|Observation|Definition) \?|\(\?\)|\?\?"

MATH = [(r"\\leq", "≤"), (r"\\geq", "≥"), (r"\\neq", "≠"), (r"\\times", "×"), (r"\\cdot", "·"), (r"\\lceil", "⌈"), (r"\\rceil", "⌉"), (r"\\lfloor", "⌊"),
        (r"\\rfloor", "⌋"), (r"\\alpha", "α"), (r"\\beta", "β"), (r"\\eta", "η"), (r"\\gamma", "γ"), (r"\\mu", "μ"), (r"\\sigma", "σ"), (r"\\infty", "∞"), (r"\\lambda", "λ"), (r"\\dagger", "†"), (r"\\pm", "±"),
        (r"\\ldots", "..."), (r"\\dots", "..."), (r"\\in\b", "∈"), (r"\\subseteq", "⊆"), (r"\\cup", "∪"), (r"\\setminus", "∖"), (r"\\to\b", "→"),
        (r"\\max", "max"), (r"\\min", "min"), (r"\\sum", "Σ"), (r"\\mathrm\{([^}]*)\}", r"\1"), (r"\\text\{([^}]*)\}", r"\1"), (r"\\mathcal\{([^}]*)\}", r"\1"),
        (r"\\operatorname\{([^}]*)\}", r"\1"), (r"\\left|\\right", ""), (r"\\,|\\;|\\!|\\quad", " "), (r"\\{", "{"), (r"\\}", "}")]


def labels():
    tmp = tempfile.mkdtemp()
    shutil.copytree(ACL, os.path.join(tmp, "acl"))
    subprocess.run(["tectonic", "-X", "compile", "main.tex", "--keep-intermediates"], cwd=os.path.join(tmp, "acl"), capture_output=True, text=True)
    aux = open(os.path.join(tmp, "acl", "main.aux")).read()
    shutil.rmtree(tmp, ignore_errors=True)
    return {m.group(1): m.group(2) for m in re.finditer(r"\\newlabel\{([^}]*)\}\{\{([^}]*)\}", aux)}


def group(s, i):
    """s[i] is '{'; return the text inside the balanced group and the index after it."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "{" and s[j - 1:j] != "\\":
            depth += 1
        elif s[j] == "}" and s[j - 1:j] != "\\":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
    raise ValueError("unbalanced braces near " + s[i:i + 60])


def sub_cmd(t, name, fn, nargs=1):
    """Replace \\name{a}...{z} (balanced arguments) with fn(a, ..., z)."""
    out, pos = [], 0
    pat = re.compile(r"\\" + name + r"(?![a-zA-Z])\s*")
    while True:
        m = pat.search(t, pos)
        if not m:
            break
        j, args = m.end(), []
        while len(args) < nargs and j < len(t) and t[j] == "{":
            a, j = group(t, j)
            args.append(a)
        if len(args) < nargs:
            out.append(t[pos:m.end()]); pos = m.end(); continue
        out.append(t[pos:m.start()]); out.append(fn(*args)); pos = j
    out.append(t[pos:])
    return "".join(out)


def math(t):
    t = re.sub(r"\\label\{[^}]*\}", "", t)
    t = re.sub(r"\\(big|Big|bigg|Bigg)[lr]?(?![a-zA-Z])", "", t)
    t = t.replace("\'\'", "″")
    for a, b in MATH:
        t = re.sub(a, b, t)
    t = re.sub(r"\^\{([^}]*)\}", r"^\1", t)
    t = re.sub(r"_\{([^}]*)\}", r"_\1", t)
    return t.replace("{", "").replace("}", "")


def main():
    L = labels()
    vals = {k: v.replace("\\%", "%") for k, v in re.findall(r"\\csname val@([A-Za-z0-9_]+)\\endcsname\{([^}]*)\}", open(os.path.join(ACL, "generated", "values.tex")).read())}
    refs = {r["key"]: r for r in json.load(open(os.path.join(ROOT, "docs", "paper", "references_main.json")))}

    def short(k):
        r = refs[k]
        if r.get("short"):
            return r["short"]
        a = r["authors"].split(",")
        sur = a[0].split()[-1]
        return f"{sur} et al., {r['year']}" if len(a) > 2 else (f"{sur} and {a[1].split()[-1]}, {r['year']}" if len(a) == 2 else f"{sur}, {r['year']}")

    def citet(k):
        s = short(k)
        name, year = s.rsplit(",", 1)
        return f"{name} ({year.strip()})"

    cited = []

    def cites(m):
        keys = [k.strip() for k in m.group(2).split(",")]
        cited.extend(keys)
        return ("; ".join(citet(k) for k in keys)) if m.group(1) == "t" else "(" + "; ".join(short(k) for k in keys) + ")"

    def inline(t):
        t = re.sub(r"(?<!\\)%.*", "", t)
        t = re.sub(r"\\val\{([A-Za-z0-9_]+)\}", lambda m: vals.get(m.group(1), "?"), t)
        t = re.sub(r"\\cite(t|p)?\{([^}]*)\}", cites, t)
        t = re.sub(r"\\eqref\{([^}]*)\}", lambda m: f"({L.get(m.group(1), '?')})", t)
        t = re.sub(r"\\ref\{([^}]*)\}", lambda m: L.get(m.group(1), "?"), t)
        t = re.sub(r"\$([^$]*)\$", lambda m: math(m.group(1)), t)
        t = sub_cmd(t, "setlength", lambda a, b: "", 2)
        for name in ("label", "vspace", "hspace"):
            t = sub_cmd(t, name, lambda a: "")
        t = sub_cmd(t, "emph", lambda a: f"*{a.strip()}*")
        t = sub_cmd(t, "textbf", lambda a: f"**{a.strip()}**")
        t = sub_cmd(t, "texttt", lambda a: f"`{a}`")
        t = sub_cmd(t, "textsc", lambda a: a)
        t = t.replace("``", "“").replace("''", "”").replace("~", " ").replace("\\%", "%").replace("\\&", "&").replace("\\_", "_").replace("\\#", "#")
        t = t.replace("\\.Z", "Ż").replace("\\l{}", "ł").replace("\\'e", "é").replace("--", "-").replace("\\dagger", "†").replace("\\\\", " ")
        t = re.sub(r"\\(centering|small|footnotesize|scriptsize|noindent)(?![a-zA-Z])", "", t)
        t = t.replace("\\ ", " ").replace("$\\pm$", "±").replace("\\pm", "±")
        t = re.sub(r"\\quad(?![a-zA-Z])", "↳ ", t)
        t = re.sub(r"\{\s*\[", "[", t)
        t = re.sub(r"\]\s*\}", "]", t)
        return re.sub(r"[ \t]+", " ", t).strip()

    def table(path):
        tex = open(os.path.join(ACL, path + ".tex")).read()
        i = tex.index("\\begin{tabular}") + len("\\begin{tabular}")
        while tex[i] in " \n":
            i += 1
        if tex[i] == "[":
            i = tex.index("]", i) + 1
        _, start = group(tex, i)
        body = tex[start:tex.index("\\end{tabular}")]
        rows = []
        for r in re.split(r"\\\\", body):
            r = re.sub(r"\\(toprule|midrule|bottomrule|cmidrule(\([^)]*\))?\{[^}]*\})", "", r).strip()
            if not r:
                continue
            cells = []
            for c in re.split(r"(?<!\\)&", r):
                c = c.strip()
                if c.startswith("\\multicolumn"):
                    j = len("\\multicolumn")
                    n, j = group(c, j)
                    _, j = group(c, j)
                    inner, _ = group(c, j)
                    cells += [inline(inner)] + [""] * (int(n) - 1)
                else:
                    cells.append(inline(c))
            rows.append(cells)
        if not rows:
            return ""
        w = max(len(r) for r in rows)
        rows = [r + [""] * (w - len(r)) for r in rows]
        head = rows[0]
        out = ["| " + " | ".join(c.replace("|", "/") for c in head) + " |", "|" + "---|" * w]
        out += ["| " + " | ".join(c.replace("|", "/") for c in r) + " |" for r in rows[1:]]
        return "\n".join(out)

    raw = open(os.path.join(ACL, "main.tex")).read()
    tex = raw[raw.index("\\begin{document}") + 16:raw.index("\\end{document}")]
    tex = re.sub(r"(?m)^\s*%.*\n", "", tex)
    tex = sub_cmd(tex, r"section\*", lambda a: f"\n\n@@SECSTAR@@{a}@@\n\n")
    tex = sub_cmd(tex, "section", lambda a: f"\n\n@@SEC@@{a}@@\n\n")
    tex = sub_cmd(tex, "paragraph", lambda a: f"\n\n@@PAR@@{a}@@ ")
    out, appendix, sec, app = [], False, 0, 0
    ti = raw.index("\\title")
    out.append("# " + inline(group(raw, raw.index("{", ti))[0]).replace(": ", ": ").replace(":  ", ": "))

    def caption(body):
        i = body.find("\\caption")
        return inline(group(body, body.index("{", i))[0]) if i >= 0 else ""

    def statement(kind, body, opt):
        lab = re.search(r"\\label\{([^}]*)\}", body)
        n = L.get(lab.group(1), "") if lab else ""
        name = kind.capitalize() + (f" {n}" if n else "") + (f" ({inline(opt[1:-1])})" if opt else "")
        parts, pos, first = [], 0, True
        for m in re.finditer(r"\\begin\{equation\}(.*?)\\end\{equation\}", body, re.S):
            t = inline(body[pos:m.start()])
            if t:
                parts.append((f"**{name}.** " if first else "") + t); first = False
            parts.append(equation(m.group(1)))
            pos = m.end()
        t = inline(body[pos:])
        if t or first:
            parts.append((f"**{name}.** " if first else "") + t)
        return parts

    def equation(body):
        lab = re.search(r"\\label\{([^}]*)\}", body)
        eq = re.sub(r"\\label\{[^}]*\}", "", body).strip()
        return "```latex\n" + eq + (f"   \\qquad ({L.get(lab.group(1), '?')})" if lab else "") + "\n```"

    def env_blocks(src):
        """Split into top-level environments and text."""
        pat = re.compile(r"\\begin\{(abstract|equation|table\*?|figure\*?|proposition|theorem|corollary|definition|observation|itemize|enumerate|proof)\}(\[[^\]]*\])?(.*?)\\end\{\1\}", re.S)
        pos = 0
        for m in pat.finditer(src):
            yield ("text", src[pos:m.start()], None)
            yield (m.group(1), m.group(3), m.group(2))
            pos = m.end()
        yield ("text", src[pos:], None)

    count = collections.Counter()
    for kind, body, opt in env_blocks(tex):
        if kind == "text":
            for part in re.split(r"\n\s*\n", body):
                part = part.strip()
                if not part:
                    continue
                if part == "\\appendix":
                    appendix = True; continue
                m = re.match(r"@@(SECSTAR|SEC)@@(.*?)@@$", part, re.S)
                if m:
                    if m.group(1) == "SECSTAR":
                        out.append(f"## {inline(m.group(2))}")
                    elif appendix:
                        out.append(f"## Appendix {chr(65 + app)}. {inline(m.group(2))}"); app += 1
                    else:
                        sec += 1; out.append(f"## {sec}. {inline(m.group(2))}")
                    continue
                if part.startswith("\\appendix"):
                    appendix = True; part = part[len("\\appendix"):].strip()
                # layout settings (float fractions, counters) are not text
                part = re.sub(r"\\(renewcommand\{\\\w+\}\{[^}]*\}|setcounter\{\w+\}\{[^}]*\})", "", part).strip()
                if not part:
                    continue
                if re.match(r"\\(maketitle|bibliography|bibliographystyle)", part):
                    continue
                m = re.match(r"@@PAR@@(.*?)@@(.*)$", part, re.S)
                if m:
                    head = inline(m.group(1)).rstrip(".")
                    out.append(f"**{head}.** {inline(m.group(2))}".rstrip()); continue
                t = inline(part)
                if t:
                    out.append(t)
        elif kind == "abstract":
            out += ["## Abstract", inline(body)]
        elif kind == "equation":
            out.append(equation(body))
        elif kind == "proof":
            out.append(f"*{inline(opt[1:-1]) if opt else 'Proof'}.* " + inline(re.sub(r"\\begin\{equation\}(.*?)\\end\{equation\}", lambda m: " " + math(m.group(1)) + " ", body, flags=re.S)) + " ∎")
        elif kind.startswith("table"):
            lab = re.search(r"\\label\{([^}]*)\}", body)
            count["table"] += 1
            n = str(count["table"])          # LaTeX numbers floats in source order; check against the label where there is one
            if lab and L.get(lab.group(1)) != n:
                raise SystemExit(f"table numbering differs at {lab.group(1)}: {L.get(lab.group(1))} vs {n}")
            out.append(f"**Table {n}.** " + caption(body))
            for inp in re.findall(r"\\input\{([^}]*)\}", body):
                out.append(table(inp))
        elif kind.startswith("figure"):
            lab = re.search(r"\\label\{([^}]*)\}", body)
            img = re.search(r"\\includegraphics(\[[^\]]*\])?\{([^}]*)\}", body)
            count["figure"] += 1
            n = str(count["figure"])
            if lab and L.get(lab.group(1)) != n:
                raise SystemExit(f"figure numbering differs at {lab.group(1)}: {L.get(lab.group(1))} vs {n}")
            out.append(f"[[figure:{os.path.splitext(os.path.basename(img.group(2)))[0]}|Figure {n}. {caption(body)}]]")
        elif kind in ("itemize", "enumerate"):
            items = [inline(x) for x in re.split(r"\\item(?![a-zA-Z])\s*", body)[1:]]
            out.append("\n".join((f"{i + 1}. " if kind == "enumerate" else "- ") + x for i, x in enumerate(items) if x))
        else:
            out += statement(kind, body, opt)
    seen = []
    for k in cited:
        if k not in seen:
            seen.append(k)
    out.append("## References")
    for k in sorted(seen, key=lambda k: refs[k]["authors"]):
        r = refs[k]
        out.append(f"{r['authors'].rstrip('.')}. {r['year']}. [{r['title']}]({r['url']}). *{r.get('venue', '')}*" + (f", {r['pages']}" if r.get("pages") else "") + ".")
    md = "\n\n".join(out) + "\n"
    open(OUT, "w").write(md)
    print(f"{len(md):,} characters, {md.count(chr(10) + '## ')} sections, {len(seen)} references, unresolved: {len(re.findall(UNRESOLVED, md))}")


if __name__ == "__main__":
    main()
