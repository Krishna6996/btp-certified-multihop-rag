"""List every sentence of the paper body that carries a generated number, with its value keys and current values.

Writes docs/review/WRITING_KIT_values.md, which docs/review/WRITING_KIT.md points to. Run after docs/paper/build_main.py.
    python3 scripts/checks/writing_kit_values.py
"""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
tex = open(os.path.join(ROOT, "docs/paper/acl/main.tex")).read()
vals = dict(re.findall(r"\\csname val@([A-Za-z0-9_]+)\\endcsname\{([^}]*)\}", open(os.path.join(ROOT, "docs/paper/acl/generated/values.tex")).read()))
body = tex[tex.index("\\begin{abstract}"):tex.index("\\section*{Limitations}")]
out, section = ["# Generated numbers in the paper body", "",
                "Each row is one sentence of `docs/paper/acl/main.tex` (abstract to conclusion) that prints a generated value, with the value keys and what they print now. "
                "Keys are defined in `docs/paper/paper_values.py`, which reads `results/h2/`. Regenerate with `python3 scripts/checks/writing_kit_values.py` after a build.", ""], "Abstract"
for part in re.split(r"(\\section\{[^}]*\}|\\paragraph\{[^}]*\})", body):
    m = re.match(r"\\section\{([^}]*)\}", part)
    if m:
        section = m.group(1); out += ["", f"## {section}", "", "| Sentence (shortened) | Values |", "|---|---|"]; continue
    if part.startswith("\\paragraph"):
        continue
    for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z\\])", part):
        keys = re.findall(r"\\val\{([A-Za-z0-9_]+)\}", sent)
        if not keys:
            continue
        plain = re.sub(r"\\val\{([A-Za-z0-9_]+)\}", lambda k: "⟨" + vals.get(k.group(1), "?").replace("\\%", "%") + "⟩", sent)
        plain = re.sub(r"\\(cite[pt]?|ref|eqref)\{[^}]*\}", "[ref]", plain)
        plain = re.sub(r"[\\$~{}]", "", re.sub(r"\s+", " ", plain)).strip()
        if len(plain) > 260:
            plain = plain[:257] + "..."
        if section == "Abstract" and "## Abstract" not in out:
            out += ["## Abstract", "", "| Sentence (shortened) | Values |", "|---|---|"]
        out.append(f"| {plain.replace('|', '/')} | " + ", ".join(f"`{k}` = {vals.get(k, '?').replace(chr(92) + '%', '%')}" for k in dict.fromkeys(keys)) + " |")
open(os.path.join(ROOT, "docs/review/WRITING_KIT_values.md"), "w").write("\n".join(out) + "\n")
print(sum(1 for l in out if l.startswith("| ") and not l.startswith("| Sentence")), "sentences with generated values")
