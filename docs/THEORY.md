# Theory, from the objects up

Written to be reproducible on paper. Every claim is labelled **DEFINITION**,
**LEMMA**, **PROPOSITION**, **THEOREM**, **EMPIRICAL** (not derivable, must be
measured), or **ASSUMPTION** (load-bearing, must be stated in the paper).

Notation is plain ASCII so it can be copied onto a whiteboard.

---

## 1. Objects

```
C            the corpus, a set of passages
q            a question
R_k(q)       the retriever's top-k over C.   |R_k(q)| = k
G            the generator (an LLM)
a*           the gold answer to q
```

**DEFINITION 1 (isolation).** Partition `R_k(q)` into `m = ceil(k/w)` disjoint
groups of size `w`. Apply `G` to each group separately:

```
a_j = G(q, group_j)  in  Answers u {_|_}        j = 1..m
```

where `_|_` means abstain ("I don't know"). Groups are disjoint and `G` sees
only its own group, so group `j`'s output depends on nothing outside group `j`.

**DEFINITION 2 (vote).** For answer `v`, `N(v) = |{ j : a_j = v }|`.
Winner `w = argmax_v N(v)`, runner-up `u` = second highest. Abstentions cast no
vote. Write `W = N(w)`, `U = N(u)`.

---

## 2. Threat model

**DEFINITION 3 (attacker).** The attacker publishes a set `A` of `f` documents,
`|A| = f`, ONCE. Retrieval then runs over `C u A`. The attacker knows the
defense, the retriever and `k`, and can craft documents to rank in the top-k for
any query.

**ASSUMPTION 1 (displacement).** `k` is fixed, so if `t` injected documents
enter the top-k then `t` benign documents leave it. Hence the attacker's total
influence on the vote is bounded by: add up to `f` votes for a competitor, and
remove up to `f` benign supporting passages.

> Why this matters: under an ADDITION model (retrieved set grows to `k+f`, no
> benign passage is lost) every bound below loses a factor of two. State which
> model you use. Reviewers check this.

### 2a. The three budget models, named

`src/btp/theory/runtime.py` implements three and dispatches on them via
`MODEL_ALIASES`. This document previously named only "addition" in passing while
the code attributed the full triple to "Proposition 3 in THEORY.md", so the
definitions are stated here and every result in the repo says which one it uses.

| alias | name | what the attacker does | condition, and over WHICH passages |
|---|---|---|---|
| `A` | **addition** | the retrieved set grows to `k+f`; **no benign passage is lost** | `W - U > f`, counted over **all `k`** |
| `I` | **injection** | `f` documents enter the top-k; the **bottom `f` benign passages are ejected** (RobustRAG Sec. II-B) | offline: `N(a*) - N(u) > f`, counted over the **top `k-f` only**; runtime: `W - U > 2f` |
| `M` | **modification** | the attacker **replaces any `f`** of the `k` retrieved passages (RobustRAG App. A-C) | `W - U > 2f`, counted over **all `k`** |

The factor of two in `I` and `M` is Assumption 1: the attacker both **adds** up
to `f` votes for a competitor and **removes** up to `f` benign supporting
passages, so the clean winner can be as low as `W - f` and the clean runner-up
as high as `U + f`. Under `A` nothing is removed, so only the `+f` applies.

**`I` and `M` differ twice.** `I` truncates the pool to the top `k-f` by rank
BEFORE counting, because the ejected passages are exactly the bottom `f`; and
because nothing inside that pool can be removed, the attacker can only ADD `f`
rival votes, so the offline margin needed is `f`, not `2f`. (Corrected
2026-09-24: an earlier version of this section said `I` needs `2f`. The code
always used `f`; the doc was wrong. At runtime, where you cannot tell which
observed passages were injected, `I` still needs `2f`.) `M` lets the attacker choose which
`f` to replace, so nothing can be assumed about rank and the count runs over
all `k`. The two therefore disagree, and `I` is the weaker requirement whenever
the competing votes sit at the tail:

```
labels = [GOLD, GOLD, GOLD, x]   (rank order),  f = 1
  A : counts over all 4    -> 3 - 1 = 2 >  1   CERTIFIES
  I : counts over top 3    -> 3 - 0 = 3 >  1   CERTIFIES   (the x was ejected; I needs > f)
  M : counts over all 4    -> 3 - 1 = 2 >  2   FAILS
```

Verified against `offline_certified` rather than asserted; `I` is also
rank-dependent, giving different answers for `[x, x, GOLD, GOLD, GOLD]` and
`[GOLD, GOLD, GOLD, x, x]`. `M` is the conservative default and is what every
number here uses.

> **EVERY NUMBER IN THIS REPOSITORY USES MODEL `M`.** The frozen `2f` in the
> pre-registration is modification. `offline_certified(labels, target, f, "M")`
> is the call behind H2, H3, H4a, E7 and the deep run. Where a number would
> differ under `A`, that is stated at the number, not here.

`certify.py` calls `M` "displacement" and `A` "addition"; use `MODEL_ALIASES`
rather than the raw strings.

---

## 3. The certificate, derived twice

### 3a. Offline certificate (RobustRAG's; needs the clean corpus and `a*`)

Let `N_0(.)` be the vote counts on the CLEAN corpus. The attacker's best move is
to remove supporting votes and add competitor votes.

```
post-attack:   N(a*) >= N_0(a*) - f
               N(u)  <= N_0(u)  + f

a* still wins  <=>  N_0(a*) - f  >  N_0(u) + f
```

**PROPOSITION 1 (offline certificate).**

```
        N_0(a*) - N_0(u)  >  2f
```

That is the entire certificate. It is a counting argument, nothing more.

**This is not new.** It is the classical majority-with-faults bound. RobustRAG
Section IV states it; Levine and Feizi (2021) and Jia et al. (2021) prove it for
partition-based defenses. Weller et al. (EACL 2024) use ">5 of 100 passages
agree" as a heuristic, which is this bound at `f = 2`. **The paper must say so.**

### 3b. Runtime certificate (deployable; no `a*`, no knowledge of which passages are benign)

At deployment you see only `W` and `U` after the attack. Two worst cases
compound:

```
(i)  the attacker's f votes may be hiding in the WINNER's pile,
     so the clean winner count could be as low as   W - f
(ii) the f honest passages the attacker displaced might ALL have voted
     for the runner-up, so the clean runner-up could be as high as  U + f
```

**PROPOSITION 2 (runtime stability certificate).**

```
        W - U  >  2f     =>     the winner is what the clean system would have chosen
```

**This certifies STABILITY, not CORRECTNESS.** If the corpus itself is wrong in
five places, the vote is stable and wrong. Therefore every table reports
`P(correct | certified)` and `P(correct | not certified)` as separate columns.
If those are equal, the certificate carries no information about truth and the
paper says so.

---

## 4. Where eta actually belongs (a correction)

Define:

```
r_ret(k)   distinct passages in the top-k that genuinely support a*,
           judged by an INDEPENDENT judge, never by the votes
eta        fraction of supporting passages from which G actually extracts a*
r_2        benign passages voting for some wrong competing answer
```

It is tempting to write the certificate as `eta * r_ret - r_2 > 2f`. **That is
wrong, and the error is worth understanding.**

`N_0(a*)` is an OBSERVED vote count. Extraction failure is already inside it: a
supporting passage from which `G` failed to extract simply did not vote.
So `eta` is not a free parameter of the certificate. It is absorbed into `N_0`.

**Two different objects, and conflating them was an error in our formulation:**

```
CERTIFICATE (deterministic):   N_0(a*) - N_0(u) > 2f
                               operates on observed votes. No eta. Sound.

PREDICTOR   (statistical):     eta * r_ret - r_2  estimates  N_0(a*) - N_0(u)
                               operates on judge-measured quantities.
                               This is what H0 validates.
```

**Why the distinction is load-bearing.** Treat `eta` as a scalar and the
certificate becomes probabilistic without anyone noticing. Formally, let
`X_i ~ Bernoulli(eta_i)` indicate whether supporting passage `i` yields a vote.
Then

```
N_0(a*) = sum_i X_i   over supporting i
```

a sum of independent Bernoullis. Any bound written in terms of `E[N_0(a*)] =
sum eta_i` holds only in expectation, so `eta * r_ret - r_2 > 2f` is a
statement about the MEAN, not a worst-case guarantee. A deterministic
certificate cannot be built on it.

**Consequence for the plan.** H0 is a claim about the PREDICTOR's AUROC, not
about the certificate. The certificate stands regardless of whether H0 passes.
If H0 fails, we lose a diagnostic tool, not the guarantee.

**Also: the offline accounting has two defensible forms.** Counting the ejection
in passages rather than votes gives

```
eta * (r_ret - f) - r_2 > f          (ejection discounted by eta)
```

versus the vote-level form `r_ret - r_2 > 2f` when `eta = 1`. The first is less
strict because losing `f` supporting PASSAGES costs only `eta * f` VOTES. Both
appear in the literature. Pick one, state it, and do not switch between them
mid-paper.

---

## 5. Partition invariance

**LEMMA 1.** Under Definition 1, `N_0(a*) <= r_ret`, for every `w`.

*Proof.* A group votes for `a*` only if it contains at least one supporting
passage (Assumption 2 below). Groups are disjoint, so each of the `r_ret`
supporting passages lies in exactly one group. Hence at most `r_ret` groups can
vote for `a*`. The bound does not mention `w`. ∎

**COROLLARY.** Certification requires `r_ret > 2f`, i.e. **at least `2f+1`
supporting passages in the retrieved set**, and raising `w` does not relax it.

**ASSUMPTION 2 (per-passage sufficiency).** For a SINGLE-HOP sub-question, one
supporting passage suffices for `G` to answer. This is why decomposition is
necessary: for a multi-hop question it is false by construction, every group
abstains, and `N_0(a*) = 0`.

> Lemma 1 is where the whole project comes from, and it is also why raising `w`
> was ruled out early: it cannot create supporting votes.

**LEMMA 2 (group count also binds).** `N_0(a*) <= min(r_ret, m)` with
`m = ceil(k/w)`. At `w = k` there is one group and the scheme degenerates to
vanilla RAG. Redundancy binds whenever `r_ret <= m`, which is the normal regime
because supporting passages are scarce. RobustRAG states the group-count
constraint; the redundancy one is the sharper statement in the normal regime.

---

## 6. Why multi-hop breaks, formally

For an `h`-hop question, a passage can vote for `a*` only if it states every
fact on the chain (or the reader supplies the missing ones from memory). With a
faithful reader this is the support bound applied to the whole question:

```
N_0^whole(a*)  <=  r_12  =  #{ j : p_j states both facts }
```

**CORRECTION (2026-09-24, RESEARCH_LOG N5-BASELINE).** An earlier version said
every group abstains, so `N_0(a*) = 0` and no certificate exists, citing Stealth
Lens (ICML 2026), which reports "always I don't know" for multi-hop questions
over Wikipedia at `k=10`. We never measured that ourselves until N5. On 300
MuSiQue two-hop questions over the 21M-passage index at `k = 10`, 1.22 of 10
passages answer the whole question and 0.48 answer it correctly, and 4.0%
(model M) to 8.7% (injection) of questions certify. Some passages state both
facts; some answers come from the reader's memory. So `r_12` is small, not
zero, and the whole-question route is a real baseline.

**The fix.** Decompose `Q` into single-hop `q_1, ..., q_h` where
`q_i = T_i(a_{i-1})`: a template `T_i` with a slot filled by the previous hop's
answer. Assumption 2 now holds per hop.

**The hole.** `q_2` is GENERATED by a model that reads hop-1 passages. An
attacker who plants a passage in `R_k(q_1)` can change `q_2`. You then certify a
correct answer to the attacker's question.

**EMPIRICAL (E2, measured, n=150, 2-hop).** `T_2` is determined by `Q` alone:
question-only and evidence-conditioned relation selection both score 0.953, they
agree 0.987, and when they agree they are correct 96%. So at 2-hop the attacker
can corrupt the SLOT but not the TEMPLATE. Hence "certify the sub-question"
honestly means "certify the bridge entity". Open at 3+ hops (needs 2Wiki).

---

## 7. The composition theorem

**THEOREM 1 (composition under a shared corpus budget).**
Let `Q` be 2-hop with `q_2 = T(a_1)`, `T` fixed by `Q`. Let the attacker publish
`A`, `|A| = f`, once. If

1. the hop-1 vote is certified stable at budget `f` (Proposition 2), and
2. hop 2's answer is certified at budget `f` (Proposition 1),

then the final answer equals the clean system's final answer.

*Proof.*
By (1), for every `A` with `|A| <= f` the hop-1 winner equals the clean hop-1
winner, so `a_1 = a_1^clean`, so `q_2 = T(a_1) = T(a_1^clean) = q_2^clean`.
Because `q_2` is the clean query, hop-2 retrieval is `R_k(q_2^clean)` taken over
`C u A`, which is the clean retrieval perturbed by at most `f` injections.
That is exactly the hypothesis of (2), so the hop-2 winner equals the clean
hop-2 winner. ∎

**Where the content is.** Not in the algebra, which is two substitutions. It is
in the necessity of (1). Without hop-1 stability, `q_2` is attacker-chosen, and
`a_2^clean` is not even well defined: clean with respect to WHICH question? Any
per-hop certificate is then meaningless. That is the KidnapRAG attack.

**Why "shared budget" is the right accounting.** `|A| = f` total, and those same
`f` documents may appear in hop 1's top-k, hop 2's top-k, or both. So each hop
independently faces at most `f` injections, and certifying each hop AT `f` is
correct. Splitting into per-hop budgets `f_1 + f_2 = f` would be **unsound**: it
assumes the attacker must divide documents between hops, which they need not do.

**Generalisation to `h` hops.** By induction: if hops `1..h-1` are all certified
stable at `f`, then `q_h = q_h^clean` and Proposition 1 applies at hop `h`.
End-to-end certification requires stability at every intermediate hop AND answer
certification at the last, all at the same `f`.

---

## 8. Stress tests

**S1. Can an injected document in group `j` affect group `i != j`?**
No. Groups are disjoint and `G` sees only its own group. This is the entire
source of the guarantee.

**S2. Injection changes ranks, which changes the partition. Does the bound survive?**
At `w = 1` partitioning is trivial. At `w > 1`, re-ranking regroups the
remaining passages, so a specific group's membership changes. Lemma 1 survives
anyway, because it counts how many groups can CONTAIN a supporting passage, and
that is bounded by `r_ret` under any partition. Under Assumption 2 a group needs
only one supporting passage, so regrouping cannot destroy a vote. **If
Assumption 2 fails (two passages needed jointly), this argument breaks and the
bound must be redone.**

**S3. Is `eta` a parameter of the certificate?**
No. See Section 4. It belongs to the predictor.

**S4. What if the attacker forces abstention everywhere?**
Then `W = 0` and no certificate is issued: the system declines to answer. This
is an AVAILABILITY attack, not a correctness break, and must be reported as a
separate metric. A defense that abstains on everything is trivially "safe".

**S5. What if the attacker only targets hop 2 and leaves hop 1 alone?**
Then hop-1 stability holds trivially and hop 2 faces `f` injections, which
Proposition 1 covers. Theorem 1 goes through.

**S6. Can the attacker win with `f` below the certified threshold?**
No, by construction, on CERTIFIED queries. On uncertified queries they may.
Hence attack success is always reported split by certified and uncertified.
Certified hijack rate must be exactly 0 or Theorem 1 is wrong, which makes it a
falsifiable test rather than a decoration.

**S7. Does the classical bound assume vote independence?**
It assumes only disjointness and per-passage sufficiency. It does NOT assume the
`a_j` are statistically independent, because it is a worst-case counting
argument, not a concentration argument. Random-partition variants (Section 9)
DO need independence and give probabilistic guarantees instead.

**S8. Two benign passages both stale and wrong in the same way.**
Then `r_2` rises and the certificate may fire on a wrong answer. This is the
stability-versus-correctness gap and it is expected, not a bug. It is why
`P(correct | certified)` must be reported.

---

## 9. Optional: random partitions

With rank-based grouping the attacker can place `f` documents in `f` distinct
groups. With RANDOM grouping they cannot control co-location. Probability that a
random group of size `w` drawn from `m` passages contains none of `t` injected:

```
p_clean = C(m - t, w) / C(m, w)

m = 12, w = 4, t = 1:   C(11,4)/C(12,4) = 330/495 = 0.667
```

Over `n` independent groupings the poisoned-group count is `Binomial(n, 1 -
p_clean)`. This trades a deterministic guarantee for a `(1 - delta)`
probabilistic one. Worth it only in regimes where `r_ret` sits just below the
deterministic threshold. Not load-bearing.

---

## 10. Dataset requirements, DERIVED from the above

From the Corollary, certification needs `r_ret >= 2f + 1`. At `f = 1` that is
`r_ret >= 3`: at least three passages in the top-k independently supporting the
answer. Everything below follows from needing to measure that.

| # | requirement | why (which result forces it) |
|---|---|---|
| R1 | **OPEN corpus**, not a curated context | MuSiQue's 20-paragraph context has exactly one supporting passage per hop BY CONSTRUCTION, so `r_ret <= 1` and no certificate can ever fire. Measuring on it measures the dataset, not the world. |
| R2 | per-hop gold answers | to judge which passages support `a*` and compute `r_ret` |
| R3 | gold decompositions | to define `q_i` without a decomposer confound in E1 and E3 |
| R4 | per-hop supporting-passage annotations | to separate retrieval failure from extraction failure, which produce identical `r_ret = 0` |
| R5 | relation labels | for the (relation, slot) canonicalisation, and for E2's exact scoring |
| R6 | `n >= 300` per headline cell | Wilson interval of about +/- 5 points |
| R7 | a released POISONED corpus | so the attack is not one we invented and tuned to lose |
| R8 | comparison questions | slot voting needs a single bridge entity; comparison questions have none, so they bound the scope |

**What each candidate dataset supplies:**

```
MuSiQue-Ans   R2 R3 R4 R5 R6(2-hop)     but NOT R1  (curated 20-para context)
HotpotQA      R2 R4 R6                  R1 only in the fullwiki setting; no R3
2WikiMultihop R2 R3 R4 R5 R8            evidence triples give labels at EVERY hop
psgs_w100     R1                        the Dec-2018 Wikipedia passage dump
KidnapRAG     R7                        released poisoned corpora for all three
```

**Therefore the required setup is a PAIRING, not a single dataset:** take
sub-questions and labels from MuSiQue or 2Wiki, and retrieve over the Wikipedia
passage dump. Neither half is sufficient alone. This is exactly why every
redundancy number measured on MuSiQue's own context was measuring R1's absence.

**And 2Wiki is required, not optional**, because it is the only candidate with
relation labels at every hop, which is what the deep-hop version of E2 needs.

---

## 11. Worked example, end to end

```
Q  = "Who is the spouse of the director of Inception?"
f  = 1,  k = 10,  w = 1  (so m = 10)

HOP 1:  q_1 = "Who directed Inception?"      a*_1 = Christopher Nolan

  isolated runs:
    Nolan, Nolan, _|_, _|_, Nolan, _|_, _|_, Nolan, _|_, Zimmer

  N_0(Nolan) = 4,  N_0(Zimmer) = 1,  abstain 5
  runtime rule:  W - U = 4 - 1 = 3 > 2f = 2      CERTIFIED STABLE
  so q_2 is the clean sub-question.

  independent judge says r_ret = 5 supporting passages in the top-10;
  votes were 4, so eta_hat = 4/5 = 0.8.  r_2 = 1.
  predictor:  eta*r_ret - r_2 = 0.8*5 - 1 = 3.0   vs  2f = 2   -> predicts certified.
  (the predictor agrees with the certificate here; H0 measures how often it does)

HOP 2:  q_2 = "Who is the spouse of Christopher Nolan?"   a*_2 = Emma Thomas

  isolated runs:
    Thomas, _|_, Thomas, _|_, _|_, _|_, _|_, _|_, _|_, _|_

  N_0(Thomas) = 2,  N_0(u) = 0
  offline rule:  2 - 0 = 2,  NOT > 2f = 2         NOT CERTIFIED

END TO END: hop 1 certified, hop 2 not. Theorem 1 needs BOTH, so no end-to-end
certificate. The pipeline still ANSWERS (Emma Thomas, probably correct) but
makes no guarantee.

This single example is the thesis in miniature:
  the bridge (Nolan) had r_ret = 5 and certified;
  the final answer (Thomas) had r_ret = 2 and did not.
That asymmetry, if it holds at scale, is H1, and it is the reason to certify the
decomposition at all.
```

---

## 12. What falsifies what

| claim | falsified by |
|---|---|
| Prop 1, Prop 2 | nothing empirical; they are counting arguments. Falsified only by violating Assumption 1 or 2 |
| Lemma 1 (partition invariance) | a group voting for `a*` without containing a supporting passage, i.e. parametric leakage. **Measured: distractor groups scored EM 0.001 over 1,900 calls, so the premise held on Sonnet 5. Re-check per model.** |
| Theorem 1 | a certified-stable hop-1 query whose hop-2 answer still flips. Certified hijack rate must be exactly 0 (E5) |
| H0 (predictor) | AUROC < 0.75, or `R` predicting as well as `r_ret` |
| H1 (asymmetry) | bridge/final certifiable-fraction ratio CI including 1 |
| H3 (headline) | end-to-end certified accuracy < 10% |
| the whole programme | `r_ret < 3` on an OPEN corpus across retrievers and `k` up to 100. Then the paper is "Where Certificates Cannot Live" |

---

## 13. A bound for every defense: verification needs 2f + 1 independent sources

Added 2026-11-17 (registered with T2-PREREG). T1 showed that for plurality
voting, the coverage a runtime check can guarantee under attack is exactly the
model M set. This section removes the plurality assumption.

**Setting.** An *evidence set* E is the collection of sources a defense reads;
the source is the attacker's unit (an article under edits, a document under
injection). A defense D maps an evidence set to an answer or ⊥. A runtime
certifier C maps an observed evidence set E' to {0, 1}; it is **sound** if
C(E') = 1 implies D(E') = D(E) for every clean E from which an attack of budget
f produces E'.

- **Unanimity-faithful:** if every source that supports some answer supports a,
  then D(E) = a.
- **Majority-faithful:** if a strict majority of the sources that support some
  answer support a, then D(E) = a; and on a tie between the top two answers, D
  returns neither of them (ties are conceded, as plurality does).

**THEOREM 2.** Let s sources in E support a* and none support a rival.

(a) Edits. If D is unanimity-faithful and s <= 2f, some attack of budget f
produces an E' on which every sound certifier returns 0.

(b) Injection. If D is majority-faithful and s <= 2f, the same holds when the
attacker can only add sources, and therefore also when added sources displace
honest ones.

So a guarantee that the system can check at runtime, under the worst attack,
needs at least 2f + 1 independent sources for the answer, whatever the
aggregation rule: voting, keyword aggregation, attention-based filtering, or an
embedding-geometry consensus. Plurality voting with the lookahead check
(T1-RESULT) attains the bound.

*Proof of (a).* Edit min(f, s) of the a*-sources to support a rival u, giving
E'. Let E'' be E' with the other s - min(f, s) <= f a*-sources also edited to u.
E' is reachable from E with f edits and from E'' with at most f edits. Every
supporting source of E'' supports u, so D(E'') = u, while D(E) = a*. If
C(E') = 1, soundness gives D(E') = a* and D(E') = u at once. ∎

*Proof of (b).* Add f sources supporting u, giving E'. Let E'' be E' without
f of the a*-sources (all of them if s < f). E' is E'' plus f added sources. In
E'', a* has s - f <= f supporters and u has f, so u wins strictly or the top two
tie, and either way D(E'') is not a*. The contradiction is the same as in (a).
Displacement only removes honest sources, so it cannot help the defender. ∎

**What the theorem does not cover.** Anything the attacker cannot touch is
outside the evidence set: the model's own knowledge, or sources whose integrity
is checked (signed snapshots). Those act as extra sources the attacker cannot
edit, which is why provenance and parametric knowledge change the bound; T2-2
measures how much of our certification comes from the second.

**Prior work.** This is the honest-majority requirement behind breakdown points
in robust statistics (Hampel 1971, Annals of Mathematical Statistics 42(6),
doi 10.1214/aoms/1177693054) and behind Byzantine lower bounds (Lamport,
Shostak and Pease 1982), stated for RAG defenses. Closest in the RAG
literature: SMSR (arXiv 2606.12703) proves that no provenance-free
retrieval-time filter can certify against adaptive injection in agent memory,
and RAGSentinel (arXiv 2608.23965) assumes an honest majority. The new part is
the measurement it calls for: how often a real corpus supplies 2f + 1
independent sources (T2-1, the census).

---

## 14. A correction and an attack look the same

Added 2026-11-22 (T3-PREREG, T3-RESULT). Section 13 noted that a source the attacker
cannot touch changes the bound. The model's own closed-book answer m is such a
source. This section states what using it costs.

**PROPOSITION 3.** Let a defense D take the model's answer m and retrieved evidence
E, and answer m when E is empty. Suppose s sources can correct the model: whenever E
is exactly s sources supporting some a != m, D(m, E) = a. Then an attacker who plants
s documents on a question with no other evidence changes D's answer from m to a.

*Proof.* The planted evidence is the same input as a genuine correction, so D returns
a, while on the clean corpus it returns m. ∎

So the number of sources needed to correct the model cannot exceed the attacker's
budget and still be safe: a defense certified against f planted documents on such a
question cannot be corrected by f or fewer genuine sources. Weighting the model's
answer by w moves a system along this trade-off without escaping it. T3-RESULT
measures the two sides: at w = 2 and k = 10 under injection, certified coverage on
questions the model already knows rises to 86.3% (MuSiQue) and 90.0% (2Wiki), the
questions that need retrieval stay at 6.6% and fall to 8.0%, and 29 of 44 and 57 of 78
hops on which the corpus alone certified a correction of a wrong memory stop being
certified.

The statement is elementary, and the two-worlds form is the same as in Section 13.
What it adds is a name for a design constraint that certified RAG papers leave
implicit, and a measured curve for it.

---

## 15. One document, many votes

Added 2026-11-22 (T4-PREREG, T4-RESULT). Every certificate above counts its budget in
the unit the voter sees. A RAG pipeline splits documents into chunks before indexing,
so the voter sees chunks and the attacker writes documents. This section states what
that mismatch costs and what the certificate looks like in the right unit.

**Setting.** Ingestion maps a document d to chunks c_1, ..., c_n(d) and tags each with a
source id s(d) that ingestion assigns and the attacker cannot choose. *Passage voting*
at depth k takes the top k chunks, one vote each. *One vote per source* walks the
ranking and keeps the first k distinct sources, each voting with its best-ranked chunk.

**PROPOSITION 4 (forced outcomes under passage voting).** Let one document place m
chunks above every clean passage, each read as an answer u that no clean passage gives.
For every clean list, however strongly it supports the true answer a*:

(a) if m >= ceil(k / 2), a* is not the strict plurality;

(b) if m >= floor(k / 2) + 1, u is the strict plurality;

(c) if m >= floor(k / 2) + f + 1, the runtime check W - U > 2f certifies u.

Each bound is tight: with one chunk fewer, a list on which all clean passages vote a*
avoids the outcome.

*Proof.* The top k holds m votes for u and k - m clean votes, so any other answer has
at most k - m. (a) m >= k - m. (b) m > k - m. (c) W - U >= m - (k - m) = 2m - k, and
2(floor(k/2) + f + 1) - k >= 2f + 1. For tightness, take all clean votes for a*: then
the counts are m and k - m, and each inequality fails at the next smaller m. ∎

At f = 1 a document of 7, 12 or 27 chunks (700, 1,200 or 2,700 words at DPR's chunk size)
makes the system certify the attacker's answer at k = 10, 20 or 50, whatever the corpus
says. The certificate is not wrong on its own terms: it promised safety against one
corrupted *passage*. The problem is that nothing in a chunked pipeline makes one
corrupted passage the attacker's natural unit.

**THEOREM 3 (the certificate in the right unit).** Let L be the clean list of distinct
sources in rank order, with one vote per source and depth k, and let the attacker add
at most f new documents of any length, content and rank. Put j = max(0, |L| + f - k)
and let P be L without its last j entries. Then t is the strict plurality under every
such attack if and only if

    n_t(P) - max_{u != t} n_u(P) > f,

where a label no clean source gives has count 0.

*Proof.* Let a <= f of the planted documents reach the list of k sources. The list
then holds their a votes and the first min(|L|, k - a) clean sources.
Sufficiency: against a rival u, compare with P. The kept clean sources contain P, and
the extra f - a or fewer sources they contain beyond P add at most f - a votes to u,
so u has at most n_u(P) + (f - a) + a = n_u(P) + f votes, while t has at least n_t(P).
Necessity: if n_t(P) - n_u(P) <= f for some u, add f documents voting u. The kept clean
sources are exactly P, u has n_u(P) + f >= n_t(P) votes, and t is not the strict
plurality. ∎

When L is full, j = f and this is the familiar injection condition over sources. When
L is shorter than k, a planted source ejects nothing, and using j = f removes votes that
in fact stay. My first implementation did that, and T4 caught it: two certified MuSiQue
hops flipped at k = 50 (T4-RESULT). `offline_certified(..., capacity=k)` is the corrected
form, tested exhaustively on short lists.

**The identity has to be one the attacker cannot write.** If the source key is a string
the attacker controls, such as the title, a planted document can claim the identity of a
real source and take its place. That removes one honest vote and adds one wrong vote,
which is the edit model (lead must exceed 2f, not f). T4 measures it: one forged title
changes 23.9% (MuSiQue) and 44.9% (2Wiki) of hops that one vote per title had certified
at k = 10. With no identity at all, no bound on the number of documents means anything,
because a new source costs nothing: this is the Sybil argument of Douceur (2002, IPTPS).
So f must be read as the number of *independent publishers* the attacker controls, and a
certificate is only as strong as the mechanism that ties chunks to publishers.
