"""Render every equation on the slides as a LaTeX-style image (Computer Modern).
Writes eq/<name>.png and eq/manifest.json with each image's size in inches at
20 pt, so the deck places all equations at one consistent type size."""
import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
matplotlib.rcParams["mathtext.fontset"] = "cm"
DPI, FS = 250, 20
E = {
 "isolate":  r"$a_j = G(q,\ p_j),\quad j = 1,\ldots,k \qquad N(v) = |\{\,j : a_j = v\,\}| \qquad w = \mathrm{argmax}_v N(v)$",
 "m_bounds": r"$N(a^*) \geq N_0(a^*) - f \qquad N(u) \leq N_0(u) + f$",
 "m_cert":   r"$N_0(a^*) - N_0(u) > 2f$",
 "i_cert":   r"$N_0^{\,\mathrm{top}\,k-f}(a^*) - N_0^{\,\mathrm{top}\,k-f}(u) > f$",
 "runtime":  r"$W - U > 2f \;\Rightarrow\; \mathrm{clean\ winner} = \mathrm{observed\ winner}$",
 "kw_tau":   r"$\tau = \min(\beta,\ \alpha L), \qquad \beta = 3,\ \ \alpha = 0.3$",
 "kw_sets":  r"$\mathcal{B} = \{t : c(t) \geq \tau'\}, \qquad \mathcal{A} = \{t : \tau' - f \leq c(t) < \tau'\}, \qquad \tau' = \min(\beta,\ \alpha(L'+f)) > f$",
 "kw_cert":  r"$\mathrm{certified} \Leftrightarrow \forall\, S \subseteq \mathcal{A}:\ \ \mathrm{answer}(\mathcal{B} \cup S)\ \mathrm{is\ correct}$",
 "lemma":    r"$N_0(a^*) \leq r$",
 "corollary": r"$\mathrm{model\ M}:\ r \geq 2f+1 \qquad\qquad \mathrm{injection}:\ r \geq f+1$",
 "multihop": r"$\forall j:\ a_j = \bot \;\;\Rightarrow\;\; N_0(a^*) = 0$",
 "decomp":   r"$Q \;\to\; q_1 \;\to\; a_1 \;\to\; q_2 = T(a_1) \;\to\; a_2$",
 "theorem":  r"$\mathrm{Cert}_f(\mathrm{hop}\ 1\ \mathrm{stable}) \,\wedge\, \mathrm{Cert}_f(\mathrm{hop}\ 2) \;\Rightarrow\; a_2^{\mathrm{attacked}} = a_2^{\mathrm{clean}}$",
 "proof":    r"$a_1 = a_1^{\mathrm{clean}} \;\Rightarrow\; q_2 = T(a_1) = q_2^{\mathrm{clean}} \;\Rightarrow\; R_k(q_2;\, C \cup A) = \mathrm{clean\ retrieval} + (\leq f\ \mathrm{planted})$",
 "binom_p":  r"$p_{\mathrm{hop}} \;\approx\; \sum_{r} \pi(r)\ \Pr\left[\mathrm{Bin}(r,\eta) \geq 2f+1\right]$",
 "binom_def": r"$\Pr[\mathrm{Bin}(r,\eta) \geq m] = \sum_{j=m}^{r} \binom{r}{j}\,\eta^{j}(1-\eta)^{r-j}$",
 "e2e":      r"$E = \Pr[C_1 \wedge C_2] \;\approx\; p_1\,p_2 + \mathrm{Cov}(C_1, C_2)$",
 "need":     r"$E \geq 0.20 \;\Rightarrow\; p \geq \sqrt{0.20} \approx 0.447$",
 "ceiling":  r"$\eta = 1:\quad E \;\leq\; \Pr[\,r_1 \geq 2f+1 \,\wedge\, r_2 \geq 2f+1\,]$",
 "dE":       r"$\Delta E \;\approx\; p_2\,\Delta p_1 + p_1\,\Delta p_2$",
 "h2":       r"$\Pr[\mathrm{out}=t \mid \mathrm{cert}] = \Pr[\mathrm{attack\ changed\ out} \mid \mathrm{cert}] + \Pr[\mathrm{clean\ out}=t \mid \mathrm{cert}]$",
 "h1":       r"$\rho = p_{\mathrm{bridge}} \,/\, p_{\mathrm{final}}$",
 "joint":    r"$N_0^{\,\mathrm{whole}}(a^*) \;\leq\; r_{12} = |\{\, j : p_j\ \mathrm{states\ both\ facts} \,\}|$",
 "whole_vs_dec": r"$E_{\mathrm{whole}} \approx \Pr[\,r_{12} \geq f+1\,] \qquad\mathrm{vs.}\qquad E_{\mathrm{dec}} \approx \Pr[\,r_1 \geq f+1\,]\cdot\Pr[\,r_2 \geq f+1\,]$",
 "article":  r"$N_0(a^*) - N_0(u) \;>\; 2\,\max_{|S| \leq f}\ \sum_{j \in S} c_j, \qquad c_j = \mathrm{retrieved\ passages\ of\ article}\ j$",
 "depth":    r"$E_h \;\approx\; \prod_{i=1}^{h} p_i$",
}
man = {}
for name, tex in E.items():
    fig = plt.figure(figsize=(0.01, 0.01)); fig.text(0, 0, tex, fontsize=FS, color="#1f1f1f")
    path = f"eq/{name}.png"
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.03, transparent=True); plt.close(fig)
    from PIL import Image
    w, h = Image.open(path).size
    man[name] = {"path": path, "w": w / DPI, "h": h / DPI}
json.dump(man, open("eq/manifest.json", "w"), indent=1)
print(f"{len(man)} equations; widest {max(v['w'] for v in man.values()):.2f} in")
