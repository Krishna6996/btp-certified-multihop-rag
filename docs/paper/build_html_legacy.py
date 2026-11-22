"""The earlier long-form HTML draft of the paper. The submission is built by build_main.py.

    slides/.venv-qa/bin/python docs/paper/build_html_legacy.py
"""
import json, os, re, subprocess, sys, tempfile, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
matplotlib.rcParams["mathtext.fontset"] = "cm"
matplotlib.rcParams["svg.fonttype"] = "path"

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import main_figures
from paper_values import V, REFS

# ------------------------------------------------------------------ equations and figures
EQ = {"inj": r"$N^{\,k-f}_{a^*} \;-\; \max_{u \neq a^*} N^{\,k-f}_{u} \;>\; f$",
      "runtime": r"$W - U \;>\; 2f$",
      "forced": r"$m \;\geq\; \lfloor k/2 \rfloor + f + 1$",
      "source": r"$n_t(P) \;-\; \max_{u \neq t}\, n_u(P) \;>\; f, \qquad j = \max(0,\ |L| + f - k)$"}
os.makedirs(os.path.join(HERE, "eq"), exist_ok=True)
for name, tex in EQ.items():
    fig = plt.figure(figsize=(0.01, 0.01)); fig.text(0, 0, tex, fontsize=11.5, color="#1a1a1a")
    fig.savefig(os.path.join(HERE, "eq", f"main_{name}.svg"), format="svg", bbox_inches="tight", pad_inches=0.02, transparent=True)
    plt.close(fig)
main_figures.fig_attack(); main_figures.fig_ceiling()

# ------------------------------------------------------------------ assemble
tpl = open(os.path.join(HERE, "main_template.html")).read()
used = []
for m in re.finditer(r"\{\{cite:([\w,]+)\}\}", tpl):
    for k in m.group(1).split(","):
        if k not in used:
            used.append(k)
by = {r["key"]: r for r in REFS}
missing = [k for k in used if k not in by]
if missing:
    raise SystemExit(f"unknown citation keys: {missing}")
order = {k: i + 1 for i, k in enumerate(used)}
V["references"] = "<ol class='refs'>" + "".join(
    f"<li>{by[k]['authors']} ({by[k]['year']}). {by[k]['title']}. <i>{by[k]['venue']}</i>. <a href='{by[k]['url']}'>{by[k]['url'].replace('https://', '')}</a></li>"
    for k in used) + "</ol>"
out = re.sub(r"\{\{cite:([\w,]+)\}\}", lambda m: "[" + ", ".join(str(n) for n in sorted(order[k] for k in m.group(1).split(","))) + "]", tpl)


def fill(m):
    if m.group(1) not in V:
        raise SystemExit(f"unfilled placeholder: {m.group(1)}")
    return str(V[m.group(1)])


out = re.sub(r"\{\{(\w+)\}\}", fill, out)
order_t = []
for mt in re.finditer(r"<b>Table \[\[T:(\w+)\]\]\.</b>", out):
    if mt.group(1) not in order_t:
        order_t.append(mt.group(1))
for i_, name_ in enumerate(order_t, 1):
    out = out.replace(f"[[T:{name_}]]", str(i_))
if "[[T:" in out:
    raise SystemExit("unnumbered table reference: " + re.search(r"\[\[T:\w+\]\]", out).group(0))
if "—" in out or "–" in out:
    raise SystemExit("em or en dash found in the output")
html_path = os.path.join(HERE, "paper.html")
open(html_path, "w").write(out)

chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
pdf_path = os.path.join(HERE, "paper.pdf")
if os.path.exists(pdf_path):
    os.remove(pdf_path)
prof = tempfile.mkdtemp(prefix="paper-chrome-")
proc = subprocess.Popen([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={prof}",
                         "--use-mock-keychain", "--password-store=basic", "--virtual-time-budget=8000",
                         f"--print-to-pdf={pdf_path}", "file://" + html_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
last, t0 = -1, time.time()
while time.time() - t0 < 240:
    time.sleep(2)
    if proc.poll() is not None:
        break
    if os.path.exists(pdf_path):
        size = os.path.getsize(pdf_path)
        if size > 0 and size == last:
            break
        last = size
if proc.poll() is None:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
if not (os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0):
    raise SystemExit("Chrome did not produce the PDF")
print(f"wrote {html_path} and {pdf_path}; {len(V)} values, {len(used)} references")
