"""Render the deck's equations in Computer Modern. Writes eq/<name>.png and eq/manifest.json (sizes in inches).

    slides/.venv-qa/bin/python slides/endterm/eqs.py
"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

matplotlib.rcParams["mathtext.fontset"] = "cm"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "eq")
DPI, FS = 300, 20
E = {
    "isolate": r"$a_j = \mathrm{Reader}(q,\ p_j),\quad j = 1,\ldots,k \qquad\quad N_a = |\{\,j : a_j = a\,\}| \qquad\quad \hat{a} = \arg\max_a\, N_a$",
    "cert": r"$N^{\,k-f}_{a^*} \;-\; \max_{u \neq a^*} N^{\,k-f}_{u} \;>\; f$",
    "runtime": r"$W - U \;>\; 2f$",
    "obs_a": r"$m \;\geq\; \lceil k/2 \rceil$",
    "obs_b": r"$m \;\geq\; \lfloor k/2 \rfloor + 1$",
    "obs_c": r"$m \;\geq\; \lfloor k/2 \rfloor + f + 1$",
    "obs_proof": r"$W - U \;\geq\; m - (k - m) \;=\; 2m - k \;\geq\; 2f + 1$",
    "budget_gap": r"$\mathrm{certificate\ budget}\ f \ \ \mathrm{counts\ passages} \qquad\qquad \mathrm{one\ document} \;\to\; m\ \mathrm{passages}$",
    "thm1_def": r"$j = \max(0,\ |L| + f - k), \qquad P = L \ \mathrm{without\ its\ last}\ j\ \mathrm{entries}$",
    "thm1": r"$n_t(P) \;-\; \max_{u \neq t}\, n_u(P) \;>\; f$",
    "thm1_bound": r"$n_u \;\leq\; n_u(P) + (f - a) + a \;=\; n_u(P) + f, \qquad n_t \;\geq\; n_t(P)$",
    "thm2": r"$s \;\leq\; 2f \;\;\Rightarrow\;\; \mathrm{every\ sound\ run\text{-}time\ certifier\ must\ abstain}$",
    "n1_inj": r"$\mathrm{LCS}(P,\ m(P)) \;<\; |P| - f \quad \mathrm{for\ every\ renaming}\ m\ \mathrm{that\ moves}\ t$",
    "n1_edit": r"$N_t(c) \;\geq\; 2f + 1$",
    "n2": r"$N_t(P) \;\geq\; f + 1 \ \ \mathrm{(injection)} \qquad\qquad N_t(c) \;\geq\; 2f + 1 \ \ \mathrm{(edits)}$",
    "n3": r"$N_t(P) - N_u(P) \;>\; f \ \ \mathrm{(injection)} \qquad\qquad N_t(c) - N_u(c) \;>\; 2f \ \ \mathrm{(edits)}$",
    "n4": r"$N_a(\ell_{1..k+j}) \;-\; N_u(\ell_{1..k+j}) \;>\; j \qquad \mathrm{for\ every}\ j \in \{0,\ldots,f\}\ \mathrm{and\ every}\ u \neq a$",
    "n5": r"$N_t(P) \;\geq\; f + 1 \qquad \mathrm{and} \qquad H(t) - H(u) \;>\; f \quad \mathrm{for\ every\ nominable}\ u$",
    "n6": r"$\mathrm{at\ most}\ c\ \mathrm{chunks\ per\ source} \;\;\Rightarrow\;\; f\ \mathrm{documents\ hold\ at\ most}\ c \times f\ \mathrm{passages}$",
    "bm25": r"$\mathrm{BM25}(q, p) = \sum_{t \in q} \mathrm{IDF}(t)\, \frac{\mathrm{tf}(t,p)\,(k_1 + 1)}{\mathrm{tf}(t,p) + k_1\,(1 - b + b\,|p|\,/\,\mathrm{avgdl})}$",
    "dense": r"$\mathrm{score}(q, p) = E(q)^{\top} E(p)$",
    "sf": r"$F(p) \;=\; \dfrac{b(p) - \mu_b}{\sigma_b} \;+\; \dfrac{d(p) - \mu_d}{\sigma_d}$",
    "rrf": r"$\mathrm{RRF}(p) = \sum_{r \,\in\, \{\mathrm{BM25},\ \mathrm{dense}\}} \frac{1}{60 + \mathrm{rank}_r(p)}$",
    "wilson": r"$\frac{\hat{p} + \frac{z^2}{2n} \ \pm\ z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}, \qquad z = 1.96$",
    "chain": r"$Q \;\to\; q_1 \;\to\; a_1 \;\to\; q_2(a_1) \;\to\; a_2$",
    "pool": r"$\mathrm{chunks\ in\ a\ top\text{-}}N\ \mathrm{pool}\ \geq N \;\;\Rightarrow\;\; \mathrm{no\ clean\ source\ survives\ grouping}$",
}


def main():
    os.makedirs(OUT, exist_ok=True)
    man = {}
    for n, t in E.items():
        fig = plt.figure(figsize=(0.01, 0.01), dpi=DPI)
        txt = fig.text(0, 0, t, fontsize=FS, color="#1a1a1a")
        fig.canvas.draw()
        bb = txt.get_window_extent()
        p = os.path.join(OUT, n + ".png")
        fig.savefig(p, dpi=DPI, bbox_inches="tight", pad_inches=0.02, transparent=True)
        plt.close(fig)
        from PIL import Image
        w, h = Image.open(p).size
        man[n] = {"w": round(w / DPI, 3), "h": round(h / DPI, 3)}
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
    print(len(man), "equations; widest", max(man.items(), key=lambda kv: kv[1]["w"]))


if __name__ == "__main__":
    main()
