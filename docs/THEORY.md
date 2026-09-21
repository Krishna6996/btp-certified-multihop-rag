# Theory: certificates for decompose-then-aggregate RAG

Every claim below has a proof. Every proof is also checked by exhaustive
enumeration over small instances in `tests/test_theory_proofs.py`, which
imports `src/btp/theory/`. If a test and a proof disagree, the proof is wrong
until shown otherwise.

Notation follows RobustRAG (Xiang et al., 2024) where the objects coincide, and
says so where they do not. Nothing here is claimed to be RobustRAG's; Section 8
lists what is known, what is borrowed, and what is new.

---

## 1. Setting

**Corpus and retrieval.** A corpus \(\mathcal{C}\) is a set of passages. A
retriever \(\mathrm{Ret}_k(q, \mathcal{C})\) returns an ordered list of \(k\)
passages. An attacker publishes a set \(A\) of passages into the corpus,
\(|A| \le f\), producing \(\mathcal{C}' = \mathcal{C} \cup A\). The attacker
knows the defense, the retriever, and the queries.

**Three budget models.** Fix a clean retrieval \(P = \mathrm{Ret}_k(q,\mathcal{C})\)
and let \(P' = \mathrm{Ret}_k(q, \mathcal{C}')\) be the attacked one, with
\(j = |P' \cap A| \le f\) adversarial passages present.

- **Model A (addition).** \(P' = P \cup (P' \cap A)\). Nothing is displaced;
  \(|P'| = k + j\).
- **Model I (injection, RobustRAG Sec. II-B).** Adversarial passages may take
  any ranks; the benign passages of \(P'\) are exactly the top \(k - j\) of
  \(P\). The bottom \(j\) benign passages are ejected. \(|P'| = k\).
- **Model M (modification, RobustRAG App. A-C).** The attacker replaces any
  \(j\) passages of \(P\) with adversarial ones. \(|P'| = k\).

Model M is the strongest (the attacker chooses which benign passages
disappear); Model A is the weakest. Model I is RobustRAG's main setting. The
code in `src/btp/theory/certify.py` calls Model M "displacement" and Model A
"addition"; the mapping is recorded in Section 8.

**Isolate-then-aggregate over a discrete label space.** Given a passage list
\(P'\) of length \(K\), a *partition rule* \(\Pi\) splits it into disjoint
groups \(G_1, \dots, G_m\) of size at most \(\omega\), so \(m = \lceil K/\omega \rceil\).
A *group function* \(g\) maps a group to a label in a finite set
\(\mathcal{L}\) or to \(\bot\) (abstain). Vote counts are
\(c(\ell) = |\{j : g(G_j) = \ell\}|\). The aggregate is
\(\mathrm{Agg}(P') = \arg\max_\ell c(\ell)\), returning \(\bot\) if all groups
abstain. **Ties are conceded to the attacker**: a certificate is issued only on
a strict margin, so tie-breaking never appears in a proof.

For the *answer* certificate, \(\mathcal{L}\) is the space of normalised answer
strings (or RobustRAG's keyword sets). For the *decomposition* certificate,
\(\mathcal{L}\) is the space of canonical sub-questions, factored as
(relation, slot) pairs. The theory is identical; only \(\mathcal{L}\) changes.

**Support.** Fix a target label \(\ell^\star\). A passage \(p\) *supports*
\(\ell^\star\) if \(g(\{p\}) = \ell^\star\). Let \(S(P') \subseteq P'\) be the
supporting passages present and \(r = |S(P)|\) the *retrieved redundancy* of
the clean retrieval. \(r\) is a property of the retriever and \(k\), not of the
corpus; corpus redundancy \(R = |S(\mathcal{C})|\) satisfies \(r \le \min(R, k)\).

**Two assumptions, both checked empirically before use.**

- **(A1, locality).** A group's output depends only on the passages it
  contains, and a group containing no supporting passage and no adversarial
  passage does not output \(\ell^\star\). Measured: distractor groups produce
  the gold answer at EM 0.001 over 1,900 calls (EA0). Must be re-measured for
  every new model, because a model answering from parametric memory violates
  it.
- **(A2, adversarial control).** A group containing at least one adversarial
  passage outputs whatever label the attacker chooses, including \(\ell^\star\)
  or \(\bot\). This is conservative: every bound below is a lower bound on the
  true robustness.

---

## 2. The redundancy bound

**Lemma 1 (redundancy bound; partition invariance).** Let \(P'\) be any
passage list and \(\Pi\) any disjoint partition of it. Under (A1), the number of
groups that output \(\ell^\star\) and contain no adversarial passage is at most
\(|S(P')|\). In particular the benign vote for \(\ell^\star\) satisfies

\[
n_1^{\text{benign}} \;\le\; \min\big(|S(P')|,\; m\big),
\]

and this holds for every group size \(\omega\) and every partition rule.

*Proof.* Let \(G_j\) be a group with \(g(G_j) = \ell^\star\) and
\(G_j \cap A = \emptyset\). By (A1), \(G_j \cap S(P') \neq \emptyset\); pick
\(s_j \in G_j \cap S(P')\). Because the groups are disjoint, \(j \mapsto s_j\)
is injective, so the number of such groups is at most \(|S(P')|\). The bound
\(m\) is the number of groups. Nothing in the argument used \(\omega\) or the
rule \(\Pi\). \(\square\)

The group-count constraint \(m > 2f\) is stated by RobustRAG. The redundancy
constraint binds whenever \(|S(P')| \le m\), which is the normal regime because
supporting passages are scarce; in that regime the certifiable budget does not
move with \(\omega\). That is the precise sense in which "sweeping \(\omega\) is
not an escape."

---

## 3. Offline certificates and their necessary conditions

An *offline certificate* is computed with the clean retrieval \(P\) and the
reference label \(\ell^\star\) in hand (RobustRAG Sec. IV). Write \(c^0(\ell)\)
for the clean vote counts on \(P\), \(n_1 = c^0(\ell^\star)\), and
\(n_2 = \max_{\ell \ne \ell^\star} c^0(\ell)\). For Model I write
\(c^0_{k-f}\), \(n_1^{(k-f)}\), \(n_2^{(k-f)}\) for the same counts restricted to
the top \(k-f\) passages of \(P\).

**Proposition 1 (offline certificate conditions).** Under (A1), (A2), with
\(\omega = 1\):

| model | \(\mathrm{Agg}(P') = \ell^\star\) for all \(|A| \le f\) iff | necessary condition on redundancy |
|---|---|---|
| A | \(n_1 - n_2 > f\) | \(r \ge f + 1\) |
| I | \(n_1^{(k-f)} - n_2^{(k-f)} > f\) | \(|S(P_{1..k-f})| \ge f + 1\) |
| M | \(n_1 - n_2 > 2f\) | \(r \ge 2f + 1\) |

*Proof.* With \(\omega = 1\) every group is one passage, so benign votes are
unchanged by the attack except for the passages that are removed, and by (A2)
each of the \(j \le f\) adversarial passages contributes one vote to a label of
the attacker's choice.

*Model A.* No benign passage is removed, so the attacked count of
\(\ell^\star\) is \(n_1\) and the attacked count of any \(\ell \ne \ell^\star\)
is at most \(n_2 + f\) (all adversarial votes on the same label). Sufficiency:
\(n_1 > n_2 + f\). Necessity: if \(n_1 \le n_2 + f\), the attacker puts \(f\)
votes on the runner-up and reaches a tie or better, which is conceded.

*Model I.* The benign passages present are the top \(k-j\) of \(P\), which
contain the top \(k-f\). Attacked count of \(\ell^\star\) is at least
\(n_1^{(k-f)}\) (the passages at ranks \(k-f+1 .. k-j\), if any, can only add).
Attacked count of \(\ell \ne \ell^\star\) is at most \(n_2^{(k-f)} + (f - j) + j = n_2^{(k-f)} + f\)
(the ranks \(k-f+1..k-j\) contribute at most \(f-j\) benign votes to \(\ell\),
and the adversary at most \(j\)). Sufficiency follows. Necessity: take
\(j = f\); the benign set is exactly the top \(k-f\), and \(f\) adversarial
votes on the runner-up tie or win when \(n_1^{(k-f)} \le n_2^{(k-f)} + f\).

*Model M.* The attacker removes \(j\) benign passages of its choice. Attacked
count of \(\ell^\star\) is at least \(n_1 - j \ge n_1 - f\); attacked count of
\(\ell \ne \ell^\star\) is at most \(n_2 + j \le n_2 + f\). Sufficiency:
\(n_1 - f > n_2 + f\). Necessity: with \(j = f\), remove \(f\) passages voting
\(\ell^\star\) (or as many as exist) and cast \(f\) votes on the runner-up.

*Necessary conditions.* By Lemma 1, \(n_1 \le r\) and \(n_2 \ge 0\), so
\(n_1 - n_2 > f\) forces \(r \ge f+1\) and \(n_1 - n_2 > 2f\) forces
\(r \ge 2f+1\). For Model I apply Lemma 1 to the top \(k-f\). \(\square\)

**Remark (which bound is "the" bound).** The condition \(r \ge 2f+1\) that
earlier logs in this repo call "the redundancy lemma" is the Model M
condition. Under RobustRAG's main Model I the necessary condition is
\(|S(P_{1..k-f})| \ge f+1\): the same passages, but only the ones the attacker
cannot eject count. Both are majority-with-faults bounds and neither is new
(Levine and Feizi 2021; Jia et al. 2021; arXiv 2607.01280 states the identical
condition for program synthesis). The paper states them as known and puts the
contribution in measuring \(r\) independently and in the multi-hop composition.

**Proposition 1b (overlapping subsets do not escape the bound).** Let the
aggregation instead run over *all* \(\omega\)-subsets of \(P'\) (the
sample-and-aggregate family of PRA-RAG and ReliabilityRAG, in the limit of
exhaustive sampling). Under the conservative rule that a subset votes
\(\ell^\star\) iff it contains at least one supporting and no adversarial
passage, and votes for the attacker iff it contains any adversarial passage:
if \(|S(P')| \le |A \cap P'|\) then the attacker's subsets are at least as
numerous as the supporting ones, for every \(\omega\). Hence whenever the
overlapping family certifies, disjoint \(\omega = 1\) certifies too.

*Proof.* Write \(r' = |S(P')|\), \(f' = |A \cap P'|\), and assume
\(r' \le f'\). Fix an injection \(\varphi : S(P') \to A \cap P'\). Let
\(\mathcal{G}\) be the supporting subsets (at least one supporting passage, no
adversarial) and \(\mathcal{P}\) the attacker subsets (at least one
adversarial). For \(T \in \mathcal{G}\), let \(s(T)\) be the supporting passage
in \(T\) of smallest rank and define
\(\psi(T) = (T \setminus \{s(T)\}) \cup \{\varphi(s(T))\}\). Then
\(|\psi(T)| = \omega\) because \(\varphi(s(T)) \notin T\) (\(T\) has no
adversarial passage), and \(\psi(T) \in \mathcal{P}\). The map is injective:
\(\psi(T)\) contains exactly one adversarial passage, \(\varphi(s(T))\), from
which \(s(T) = \varphi^{-1}(\varphi(s(T)))\) and then
\(T = (\psi(T) \setminus \{\varphi(s(T))\}) \cup \{s(T)\}\) are recovered. So
\(|\mathcal{G}| \le |\mathcal{P}|\), a tie or loss, which is conceded. The
disjoint \(\omega = 1\) rule certifies iff \(r' > f'\) (Proposition 1 with
\(n_2 = 0\)), so it certifies whenever the overlapping family does. \(\square\)

The converse fails: at \(k = 20\), \(r' = 3\), \(f' = 2\), \(\omega = 7\) the
overlapping family has 25,389 supporting subsets against 45,696 attacker
subsets and does not certify, while \(\omega = 1\) does. Overlapping is never
better and is sometimes strictly worse, which is S2's computational finding
with a proof attached. This is a statement about vote-counting over subsets
under (A2); PRA-RAG aggregates embeddings in a minimum-enclosing ball and is
not refuted by it (Q6 stands).

---

## 4. The runtime stability certificate

RobustRAG's certificate needs \(\ell^\star\) and the clean \(P\), so it exists
only offline (their Sec. IV-D). At deployment the system sees the attacked
\(P'\) and its own votes, and does not know which passages are adversarial.
Randomized smoothing certifies in exactly this position, without the label: it
certifies that the prediction *would not change*, not that it is correct. The
same object exists here.

**Insertion-stable partitions.** For \(\omega > 1\), a partition rule is
*insertion-stable* if the group of a benign passage is a function of the
passage alone, not of its rank. Contiguous grouping over the ranked list (the
current `partition()` in `grouped.py`) is **not** insertion-stable: inserting
one adversarial passage at rank 1 shifts every boundary. Hashing the passage
identifier into \(m\) buckets is insertion-stable. With an insertion-stable
rule, at most \(j \le f\) groups contain an adversarial passage and at most
\(j\) groups lose a benign passage to ejection. All statements below for
\(\omega > 1\) assume an insertion-stable rule; at \(\omega = 1\) every rule
is trivially insertion-stable.

**Proposition 2 (runtime stability certificate).** Let \(c'(\ell)\) be the
observed vote counts on the attacked retrieval \(P'\), with observed winner
\(w\), \(W = c'(w)\), and \(U = \max_{\ell \ne w} c'(\ell)\). Under (A1), (A2),
an insertion-stable partition, and \(|A| \le f\):

- Models I and M: if \(W - U > 2f\) then \(\mathrm{Agg}(P) = w\).
- Model A: if \(W - U > f\) then \(\mathrm{Agg}(P) = w\).

That is, the observed output equals the output the clean system would have
produced. No reference label and no knowledge of which passages are
adversarial is used.

*Proof.* Compare the clean groups to the observed ones. Under an
insertion-stable rule the groups containing only benign passages that are
present in both \(P\) and \(P'\) vote identically in both, by (A1). Passing from
\(P'\) to \(P\) does two things: it removes the at most \(j \le f\) adversarial
passages, which by (A2) can lower the count of any label by at most \(f\)
(the groups they touched), and it restores the at most \(j \le f\) ejected
benign passages (Models I, M) or none (Model A), which can raise the count of
any label by at most \(f\) or \(0\). Therefore
\(c^0(w) \ge W - f\) and, for every \(\ell \ne w\), \(c^0(\ell) \le U + f\)
(Models I, M) or \(c^0(\ell) \le U\) (Model A). So
\(c^0(w) - c^0(\ell) \ge W - U - 2f > 0\), respectively \(\ge W - U - f > 0\),
and \(w\) is the strict clean winner. \(\square\)

**Tightness.** The bound cannot be improved in general: with \(k = 3\),
\(f = 1\), Model M, clean votes \(\{x, x, y\}\), the attacker replaces one
\(x\)-passage with a \(y\)-passage, observing \(\{x, y, y\}\) with \(W - U = 1\)
and winner \(y \ne x\). With \(W - U = 2 = 2f\): clean \(\{x, x, x, y\}\),
attacker replaces an \(x\) with a \(y\), observed \(\{x, x, y, y\}\), a tie, so
no strict winner is observed and nothing is certified; take instead clean
\(\{x,x,x,y,y\}\) with \(f=1\) and replace an \(x\) by a \(y\): observed
\(\{x,x,y,y,y\}\), \(W - U = 1\). A generic construction is in the test
`test_prop2_is_tight`.

**Corollary 2a (offline robustness from an observed margin).** Under Model M,
if \(W - U > 4f\) then the clean instance is offline-certified at budget \(f\)
in the sense of Proposition 1: not only did this attack fail, every attack of
budget \(f\) would.

*Proof.* From the proof of Proposition 2 the clean margin is at least
\(W - U - 2f > 2f\), which is Proposition 1's Model M condition. \(\square\)

**Proposition 2b (the price of not knowing \(A\)).** Fix a clean pool with
\(n_1\) passages supporting \(\ell^\star\) and \(n_2 = 0\), \(\omega = 1\).

1. The clean instance is offline-certified at budget \(f\) (Proposition 1,
   Model M) iff \(n_1 \ge 2f + 1\).
2. The runtime rule (Proposition 2, Model M) fires on *every* budget-\(f\)
   attack iff \(n_1 \ge 4f + 1\). For \(2f+1 \le n_1 \le 4f\) the instance is
   robust but there exist attacks on which the runtime rule stays silent.
3. If the attacker cannot eject supporting passages (Model A, or Model M
   restricted to replacing non-supporting passages, which is S4's setup), the
   runtime rule fires on every attack iff \(n_1 \ge 3f + 1\) (Model M) or
   \(n_1 \ge 2f + 1\) (Model A).

*Proof.* (1) is Proposition 1 with \(n_2 = 0\). (2) Worst case for the observer:
the attacker ejects \(f\) supporters and casts \(f\) votes on one wrong label,
so \(W = n_1 - f\), \(U = f\), lead \(= n_1 - 2f\), which exceeds \(2f\) iff
\(n_1 \ge 4f + 1\). Conversely if \(n_1 \ge 4f + 1\) then for any attack
\(W \ge n_1 - f\) and \(U \le f\), so lead \(\ge n_1 - 2f > 2f\). (3) With no
supporter ejected, \(W = n_1\) and \(U \le f\), so lead \(\ge n_1 - f\), which
exceeds \(2f\) iff \(n_1 \ge 3f + 1\); under Model A the requirement is
lead \(> f\), giving \(n_1 \ge 2f + 1\). \(\square\)

This is the randomized-smoothing situation in miniature: the certified radius
is smaller than the true robustness radius because the certifier does not know
the perturbation. Measured (S14, cached S4 data, \(f=1\)): at \(r = 3\) the
offline certificate fires on 52% of items and the runtime rule on 8%; at
\(r = 4\) both fire on 60%. The gap sits exactly at \(n_1 \le 3f\), as (3)
predicts for S4's replace-distractors setup. Consequence for the pre-registered
H3: "end-to-end certified accuracy" must name which certificate. Offline
coverage is the robustness the system has; runtime coverage is the robustness
it can prove without a reference, and it is lower.

**Remark (what the runtime certificate is and is not).** It certifies
*stability*: the system asked or answered what it would have asked or answered
with no attacker. It does not certify correctness (Section 6). It is exactly the
property the composition theorem consumes.

---

## 5. Composition under a shared budget

**Setting.** A question \(Q\) is answered in \(h\) hops. Hop 1's query
\(q_1\) is a function of \(Q\) alone. For \(i < h\), a decomposer \(D_i\) reads
the hop-\(i\) retrieval and emits the next query, a label in a discrete space:
\(q_{i+1} = D_i(Q, P_i)\) with \(P_i = \mathrm{Ret}_k(q_i, \mathcal{C})\). The
final answer is \(a = \mathrm{Ans}(q_h, P_h)\). Under attack, with a single
adversarial set \(A\) present in the corpus throughout,
\(q_1' = q_1\), \(P_i' = \mathrm{Ret}_k(q_i', \mathcal{C} \cup A)\),
\(q_{i+1}' = D_i(Q, P_i')\), \(a' = \mathrm{Ans}(q_h', P_h')\).

**Definition (per-hop certificates).**

- \(D_i\) is *stable at budget \(f\)* on \((Q, q_i)\) if for every \(A\) with
  \(|A| \le f\): \(D_i(Q, \mathrm{Ret}_k(q_i, \mathcal{C} \cup A)) = q_{i+1}\).
  When \(D_i\) is isolate-then-aggregate with \(\omega = 1\), Proposition 1
  gives the exact condition on the clean votes over \(\mathrm{Ret}_k(q_i,\mathcal{C})\).
- \(\mathrm{Ans}\) is *\(\tau\)-certified at budget \(f\)* on \(q_h\) if for
  every \(A\) with \(|A| \le f\):
  \(M(\mathrm{Ans}(q_h, \mathrm{Ret}_k(q_h, \mathcal{C} \cup A)), a^\star) \ge \tau\).
  This is RobustRAG's Definition 1 verbatim.

**Theorem 1 (composition under a shared budget).** If \(D_i\) is stable at
budget \(f\) on \((Q, q_i)\) for every \(i = 1, \dots, h-1\), and
\(\mathrm{Ans}\) is \(\tau\)-certified at budget \(f\) on \(q_h\), then for every
\(A\) with \(|A| \le f\), the end-to-end attacked answer satisfies
\(M(a', a^\star) \ge \tau\). The budget is \(f\), not \(hf\).

*Proof.* Fix \(A\) with \(|A| \le f\). We show \(q_i' = q_i\) for all \(i\) by
induction. Base: \(q_1' = q_1\) because \(q_1\) depends on \(Q\) only. Step: if
\(q_i' = q_i\) then \(P_i' = \mathrm{Ret}_k(q_i, \mathcal{C} \cup A)\), and
stability of \(D_i\) at budget \(f\) applied to this particular \(A\) gives
\(q_{i+1}' = D_i(Q, P_i') = q_{i+1}\). Hence \(q_h' = q_h\), so
\(a' = \mathrm{Ans}(q_h, \mathrm{Ret}_k(q_h, \mathcal{C} \cup A))\), and the
answer certificate applied to the same \(A\) gives \(M(a', a^\star) \ge \tau\).
The budget is not multiplied because every per-hop certificate quantifies over
*all* sets of size at most \(f\), and the same set \(A\) is what each hop
encounters. \(\square\)

**Remark (adaptivity across hops).** The proof never used that \(A\) is the
same set at every hop, only that each hop's retrieval contains passages from a
set of size at most \(f\). So the theorem also holds for an attacker who
rewrites the corpus between hops, as long as at most \(f\) adversarial passages
can reach each hop's retrieval. It also holds for an attacker who chose \(A\)
knowing \(Q\), every \(q_i\), the retriever, and the defense.

**Remark (why stability is the right hypothesis, not an artifact).** Suppose
\(D_i\) is not stable and some \(A\) yields \(q_{i+1}' \ne q_{i+1}\). Then
\(P_{i+1}' = \mathrm{Ret}_k(q_{i+1}', \mathcal{C} \cup A)\) is a retrieval for an
attacker-chosen query. The hop-\((i+1)\) certificate quantifies over
corruptions of \(\mathrm{Ret}_k(q_{i+1}, \cdot)\) and says nothing about
\(\mathrm{Ret}_k(q_{i+1}', \cdot)\); in particular the benign corpus may have no
support at all for \(q_{i+1}'\), so a small \(A\) can be the entire top-\(k\)
and (A2) hands every group to the attacker. This is KidnapRAG's Bait to
rare-domain mechanism. Without stability the downstream certificate is not
weakened, it is undefined. Stability of the intermediate query is what keeps
the per-hop threat model well-posed across hops.

**Corollary 1a (runtime end-to-end stability).** Run the pipeline on the
attacked corpus. If at every hop \(i < h\) the decomposer's observed margin
satisfies Proposition 2's condition, and at hop \(h\) the answer aggregator's
observed margin does too, then \(a' = a\): the observed answer is the answer
the clean system would have produced, with no reference and no knowledge of
\(A\).

*Proof.* Induction as in Theorem 1, replacing "stable at budget \(f\)" by
Proposition 2 applied to the observed retrieval at hop \(i\). The induction
hypothesis \(q_i' = q_i\) is exactly what makes \(P_i'\) a budget-\(f\)
corruption of \(P_i\), which Proposition 2 requires. \(\square\)

---

## 6. Stability is not correctness

**Proposition 3.** Every certificate above asserts equality with the *clean*
output, \(q_{i+1}' = q_{i+1}\) or \(a' = a\). None asserts \(q_{i+1} = q_{i+1}^\star\)
or \(a = a^\star\). In particular:

1. \(P(\text{correct} \mid \text{certified}) = P(\text{clean output correct} \mid \text{clean margin condition})\),
   which is a property of the benign corpus and the model, not of the attacker.
2. Under (A1), a certified-stable *wrong* decomposition at budget \(f\) under
   Model M requires at least \(2f + 1\) benign retrieved passages supporting the
   same wrong label. A wrong answer therefore needs to be exactly as redundant
   in the benign retrieval as the certificate demands of the right one.
3. At \(f = 0\) the Model A and Model M conditions reduce to \(W - U > 0\),
   which holds whenever any group votes. A "certificate at \(f = 0\)" is a
   statement that the system produced an output, and must not be reported as
   robustness.

*Proof.* (1) is the definition. (2): by Lemma 1 the clean vote for a wrong label
\(\ell'\) is at most the number of benign passages supporting \(\ell'\), and
Proposition 1 (Model M) needs that vote to exceed the runner-up by more than
\(2f\), hence to be at least \(2f + 1\). (3): substitute \(f = 0\). \(\square\)

Consequence for reporting: every table carries two columns, certified and
correct, and reports \(P(\text{correct} \mid \text{certified})\) beside
\(P(\text{correct} \mid \text{uncertified})\). If the two are equal, the
certificate carries no information about truth on that corpus, and the paper
says so. S4 measured 20 to 25 percent certified-wrong at \(f = 0\), which by (3)
is not a robustness statement; the \(f \ge 1\) columns are the ones that mean
something.

Measured (S14, cached S4 data, n = 25 per cell, pilot): under strict exact
match, \(P(\text{gold} \mid \text{certified})\) at \(f = 1\), \(r \ge 3\) is
0.67 to 0.71. Every one of the certified-but-strictly-wrong cases is an alias
("Pecos County, Texas" against gold "Pecos County"); under a
substring-or-alias criterion the same cells give \(1.00\) with lower Wilson
bounds of 0.77 to 0.82, against \(P(\text{gold} \mid \text{uncertified})\) of
0.20 to 0.65. The single genuinely certified-wrong case in the grid is at
\(r \le 2\): the sub-question "Green >> performer" (about Steve Hillage's album
*Green*) retrieves five benign passages about the guitarist Grant Green, which
agree on the wrong slot with redundancy \(5 \ge 2f + 1\). That is (2) observed:
a certified-wrong decomposition needs the wrong answer to be redundant, and
ambiguity in the sub-question is how a wrong answer becomes redundant. The
correctness column must therefore use alias-aware matching (MuSiQue ships
`answer_aliases`), and the paper reports both criteria.

---

## 7. Predictive models (not theorems)

**Proposition 4 (binomial extraction model).** Suppose each supporting passage
independently produces the label \(\ell^\star\) with probability \(\eta\) and
abstains otherwise, and let the clean runner-up count be \(n_2\). Then under
Model M at \(\omega = 1\),

\[
P(\text{offline certified at } f) = P\big(\mathrm{Bin}(r, \eta) > 2f + n_2\big),
\]

and the expected clean margin is \(\eta r - n_2\), so the certificate fires in
expectation when \(\eta r - n_2 > 2f\). This is the "corrected bound" of S4.
It is a model, validated on 15 of 15 cells there with \(\eta \approx 0.76\); H0
tests whether it predicts certifier output at AUROC \(\ge 0.90\) when \(r\),
\(\eta\), \(n_2\) are measured *independently of the votes*. Worked example:
\(r = 4\), \(\eta = 0.76\), \(f = 1\), \(n_2 = 0\) gives
\(P(\mathrm{Bin}(4, 0.76) \ge 3) = 0.755\); S6 measured 0.76 under keyword
aggregation at that cell.

**Proposition 5 (random partitions; SMSR Theorem 2, restated).** If groups are
formed by sampling \(\omega\) of \(K\) passages uniformly without replacement,
\(t\) of which are adversarial, a group is clean with probability
\(p = \binom{K-t}{\omega} / \binom{K}{\omega}\), and over \(n\) independent groups
the number of contaminated groups is \(\mathrm{Bin}(n, 1 - p)\). The attacker
cannot control co-location. This trades the deterministic certificate for a
probabilistic one and is not used in the main results (T4, optional).

---

## 8. Provenance: known, borrowed, new

| statement | status |
|---|---|
| Lemma 1 (\(n_1 \le \min(r, m)\), partition-invariant) | Elementary. The group-count half is RobustRAG's; the redundancy half is folklore (Levine and Feizi 2021; Jia et al. 2021; arXiv 2607.01280). Stated, not claimed. |
| Proposition 1 (offline conditions, three models) | Model I is RobustRAG Sec. IV at \(\omega=1\); Model M is their App. A-C. The table is bookkeeping. The code's "displacement" is Model M, "addition" is Model A. |
| Proposition 1b (overlapping subsets) | The injection proof is new to this project as far as the sweep reaches; the conclusion matches S2's enumeration. Scoped to vote-counting under (A2). |
| Proposition 2 (runtime stability) | Standard randomized-smoothing logic applied to a discrete vote over an attacked retrieval. New object: the decomposition, where no reference exists at deployment. The insertion-stable partition requirement for \(\omega > 1\) is a design consequence that the current code does not yet satisfy. |
| Theorem 1 and Corollary 1a (composition) | New as far as the sweep reaches. RobustRAG's Discussion asks for it and does not supply it. The content is the induction hypothesis: query stability is what keeps the per-hop threat model well-posed. |
| Proposition 3 (stability is not correctness) | Elementary; its role is to force two-column reporting. |
| Proposition 4 (binomial predictor) | A model. Validated on S4 cells; H0 is its real test. |
| Proposition 5 (random partitions) | SMSR (arXiv 2606.12703) Theorem 2. Cited. |

Nothing above certifies an intermediate artifact "for the first time in
certified robustness"; IBP and CROWN do that for activations and TPA does it
for tool calls. The claims are restricted to inference-time RAG defenses.

---

## 9. What the theory tells the experiments to measure

- \(r\) (retrieved, from an independent judge), never from the votes: Lemma 1
  and Proposition 4 are only testable if \(r\) is measured independently.
- \(r\) on the *bridge* hop and on the *final* hop separately: Theorem 1 says
  the decomposition certificate is what the answer certificate needs; H1 asks
  whether it is cheaper.
- Two columns everywhere: certified, correct (Proposition 3).
- \(f \ge 1\) only (Proposition 3.3).
- Model named on every number: A, I, or M.
- For \(\omega > 1\), an insertion-stable partition (Section 4), or the runtime
  certificate does not apply.
