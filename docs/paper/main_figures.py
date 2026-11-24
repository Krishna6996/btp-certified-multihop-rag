"""Figures for the main paper, drawn from saved results only.

    slides/.venv-qa/bin/python docs/paper/main_figures.py
"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
matplotlib.rcParams.update({"svg.fonttype": "path", "font.family": "DejaVu Serif", "mathtext.fontset": "cm"})
INK, MUTED, GRID = "#1a1a1a", "#5a5a5a", "#e3e6ec"
BLUE, ORANGE, TEAL = "#2A78D6", "#EB6834", "#1B998B"
NAMES = (("MuSiQue", "MuSiQue"), ("2WikiMultihopQA", "2WikiMultihopQA"))


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(MUTED); ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=8.5)
    ax.set_axisbelow(True)


def fig_attack():
    R = json.load(open(os.path.join(REPO, "results/h2/t4_one_document.json")))
    k = 10
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.65), sharey=True)
    series = (("flip", "answer changed", ORANGE, "-", "o"), ("hijack", "attacker's answer wins", BLUE, "-", "s"),
              ("false_cert_target", "certified for the attacker", TEAL, "-", "D"))
    xs = list(range(1, 11))
    for ax, (name, lab) in zip(axes, NAMES):
        style(ax)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        for fld, _, col, ls, mk in series:
            ys = [R[name][f"passage|{fld}|k{k}|m{m}"] for m in xs]
            ax.plot(xs, ys, ls, color=col, linewidth=1.9, marker=mk, markersize=4.2, markeredgecolor="white", markeredgewidth=0.6)
        ax.axvline(5, color=MUTED, linewidth=0.8, linestyle=(0, (3, 3)))
        ax.axvline(7, color=MUTED, linewidth=0.8, linestyle=(0, (3, 3)))
        ax.text(5, 1.075, "$\\lceil k/2\\rceil$", ha="center", fontsize=8.2, color=MUTED)
        ax.text(7, 1.075, "$\\lfloor k/2\\rfloor{+}f{+}1$", ha="center", fontsize=8.2, color=MUTED)
        ax.set_title(lab, fontsize=9.5, color=INK, pad=16)
        ax.set_xticks(xs); ax.set_xlim(0.6, 10.4); ax.set_ylim(0, 1.04)
        ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.set_xlabel("chunks in the one planted document", fontsize=8.8, color=INK)
    axes[0].set_ylabel(f"share of certified hops, k = {k}", fontsize=8.8, color=INK)
    handles = [plt.Line2D([], [], color=c, marker=m, linewidth=1.9, markersize=4.2, markeredgecolor="white", markeredgewidth=0.6, label=l)
               for _, l, c, _, m in series]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8.6, bbox_to_anchor=(0.5, -0.015))
    fig.tight_layout(rect=(0, 0.075, 1, 1))
    fig.savefig(os.path.join(HERE, "fig", "main_attack.svg"), format="svg")
    plt.close(fig)


def fig_attack_acl(out):
    """The attack curves for the two-column template, in the paper's serif, with fonts embedded."""
    matplotlib.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.family": "Times New Roman", "mathtext.fontset": "stix"})
    R = json.load(open(os.path.join(REPO, "results/h2/t4_one_document.json")))
    k = 10
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 1.85), sharey=True)
    series = (("flip", "answer changed", ORANGE, "o"), ("hijack", "attacker's answer wins", BLUE, "s"),
              ("false_cert_target", "run-time check certifies the attacker", TEAL, "D"))
    xs = list(range(1, 11))
    for ax, (name, lab) in zip(axes, NAMES):
        style(ax)
        ax.tick_params(labelsize=8)
        ax.grid(axis="y", color=GRID, linewidth=0.7)
        for fld, _, col, mk in series:
            ax.plot(xs, [R[name][f"passage|{fld}|k{k}|m{m}"] for m in xs], "-", color=col, linewidth=1.6, marker=mk, markersize=3.6, markeredgecolor="white", markeredgewidth=0.5)
        for v, t in ((5, "$\\lceil k/2\\rceil$"), (7, "$\\lfloor k/2\\rfloor{+}f{+}1$")):
            ax.axvline(v, color=MUTED, linewidth=0.7, linestyle=(0, (3, 3)))
            ax.text(v, 1.07, t, ha="center", fontsize=7.5, color=MUTED)
        ax.set_title(f"{lab} (n = {R[name]['n_passage|k10']} certified hops)", fontsize=8.8, color=INK, pad=13)
        ax.set_xticks(xs); ax.set_xlim(0.6, 10.4); ax.set_ylim(0, 1.04)
        ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.set_xlabel("chunks in the one planted document", fontsize=8.4, color=INK, labelpad=1)
    axes[0].set_ylabel(f"share of hops, $k$ = {k}", fontsize=8.4, color=INK)
    handles = [plt.Line2D([], [], color=c, marker=m, linewidth=1.6, markersize=3.6, markeredgecolor="white", markeredgewidth=0.5, label=l) for _, l, c, m in series]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.03))
    fig.tight_layout(rect=(0, 0.085, 1, 1), pad=0.3)
    fig.savefig(os.path.join(out, "fig_attack.pdf"), format="pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)
    matplotlib.rcParams.update({"font.family": "DejaVu Serif", "mathtext.fontset": "cm"})


def fig_ceiling():
    C = json.load(open(os.path.join(REPO, "results/h2/t2_census.json")))["summary"]
    T1 = json.load(open(os.path.join(REPO, "results/h2/t1_lookahead_dedup.json")))
    rows = (("certified today (one vote per source, edits, k = 50)", lambda n: T1[n]["dec|D_M|k50"], None, "#9aa5b5"),
            ("three articles state the fact, on both hops", lambda n: C[n]["grounded_chain_ge3"], lambda n: C[n]["grounded_chain_ge3_ci"], BLUE),
            ("three articles yield the right answer, on both hops", lambda n: C[n]["vote_chain_ge3"], lambda n: C[n]["vote_chain_ge3_ci"], ORANGE))
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 1.95), sharex=True, sharey=True)
    for ax, (name, lab) in zip(axes, NAMES):
        style(ax)
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        for i, (_, fn, ci, col) in enumerate(rows):
            y = len(rows) - 1 - i
            v = fn(name)
            ax.barh(y, v, height=0.56, color=col)
            if ci:
                lo, hi = ci(name)
                ax.plot([lo, hi], [y, y], color=INK, linewidth=0.9)
                ax.plot([lo, lo], [y - 0.09, y + 0.09], color=INK, linewidth=0.9)
                ax.plot([hi, hi], [y - 0.09, y + 0.09], color=INK, linewidth=0.9)
                ax.text(hi + 0.012, y, f"{100 * v:.1f}%", va="center", fontsize=8.4, color=INK)
            else:
                ax.text(v + 0.012, y, f"{100 * v:.1f}%", va="center", fontsize=8.4, color=INK)
        ax.set_title(lab, fontsize=9.5, color=INK)
        ax.set_xlim(0, 0.5)
        ax.xaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.set_xlabel("share of questions", fontsize=8.8, color=INK)
    axes[0].set_yticks([2, 1, 0], ["certified today\n(one vote per source, edits)", "3 articles state\nthe fact (both hops)", "3 articles give the\nright answer (both hops)"], fontsize=8.2)
    axes[0].tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig", "main_ceiling.svg"), format="svg")
    plt.close(fig)


if __name__ == "__main__":
    fig_attack()
    fig_ceiling()
    print("figures written")


def fig_overview_acl(out):
    """A real certified hop (MuSiQue, BM25, k = 10, Claude Sonnet 5): clean votes, after one five-chunk document, and with one vote
    per source. Votes come from slides/endterm/data.json, which slides/endterm/collect.py builds from the saved runs."""
    matplotlib.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.family": "Times New Roman", "mathtext.fontset": "stix"})
    h = json.load(open(os.path.join(REPO, "slides/endterm/data.json")))["ex"]["hop"]
    red = "#C8102E"
    look = {"correct": ("c", "#E8F1FB", BLUE), "wrong": ("u", "#FBE9EA", red), "abstain": ("-", "white", MUTED)}
    rows = [("clean top 10", h["clean"], f"{h['counts_clean'].get('correct', 0)} correct, no rival: certified at $f$ = 1"),
            ("five planted chunks", h["attacked"], f"{h['counts_attacked'].get('wrong', 0)} to {h['counts_attacked'].get('correct', 0)}: the planted answer wins"),
            ("one vote per source", h["per_source"], f"{h['counts_source'].get('correct', 0)} to {h['counts_source'].get('wrong', 0)}: the correct answer holds")]
    fig, ax = plt.subplots(figsize=(6.9, 1.6))
    ax.set_xlim(0, 30); ax.set_ylim(-0.15, 3.55); ax.axis("off")
    for i, (lab, votes, note) in enumerate(rows):
        y = 2.25 - i * 1.0
        ax.text(0, y + 0.3, lab, fontsize=8.4, color=INK, va="center")
        for j, p in enumerate(votes):
            ch, fill, edge = look[p["vote"]]
            if p.get("planted"):
                fill, edge = "#FBE9EA", red
            ax.add_patch(matplotlib.patches.Rectangle((6.6 + j * 1.0, y), 0.84, 0.6, facecolor=fill, edgecolor=edge, linewidth=0.9))
            ax.text(7.02 + j * 1.0, y + 0.3, ch, ha="center", va="center", fontsize=8.6, color=edge, fontweight="bold" if ch != "-" else "normal")
        ax.text(17.3, y + 0.3, note, fontsize=8.2, color=INK, va="center")
    ax.text(0, 3.3, f"\u201c{h['sub_q'].replace(' >> ', ', ')}\u201d. Reference answer {h['gold']}; planted answer {h['target']}.", fontsize=8, color=MUTED, va="center")
    fig.tight_layout(pad=0.15)
    fig.savefig(os.path.join(out, "fig_overview.pdf"), format="pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)
    matplotlib.rcParams.update({"font.family": "DejaVu Serif", "mathtext.fontset": "cm"})
