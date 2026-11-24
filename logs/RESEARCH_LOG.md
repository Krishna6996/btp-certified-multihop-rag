# Research log

Append-only. One entry per step. Every number here must be reproducible from
`results/` (raw outputs + metrics + exact config and seed).

Conventions:
- `[LIT]` literature, `[THEORY]` derivation, `[EXP]` measured, `[ENG]` infrastructure.
- Null and negative results are logged in full, with what they do and do not show.
- No rerun-until-it-looks-good. A result stands as measured.

---

## S0 | 2026-09-21T14:05Z | Baseline state carried in

**Done before autonomous operation began** (full detail in `results/FINDINGS.md`):

- Phase R novelty sweep (28 agents): Direction D TAKEN, Direction A's headline
  published 3x, thesis re-scoped to certifying a generated intermediate artifact.
  `abs:"sub-question" AND abs:"certif"` returns zero on arXiv.
- Foundations sweep (16 agents): 4 corrections to earlier claims in this repo,
  including that KidnapRAG already hijacks decomposers (no certificate though),
  and that RobustRAG ships no deployable certificate (their Sec IV-D).
- EA0 measured, 5,000 calls, $2.96: **1/100 hops certifiable against f=1**.
  Derived the redundancy lemma `r >= 2f+1`, invariant to group size.
  Asymmetry claim confirmed (gold-support groups: 4% skip, 96% correct slot).
  66.8% of distractor groups spontaneously emit a wrong sub-question.

**Spend to date:** $2.96 of $500.

**State:** thesis has a measured precondition problem (redundancy) and a
confirmed mechanism (asymmetry). Next question is whether the constructive half
inherits the same redundancy bound.

---

## S1 | 2026-09-21T14:10Z | [EXP] Does the slot certificate inherit the redundundancy wall?

**Why now.** EA0 measured 1/100 hops certifiable against f=1 for ANSWER votes,
bounded by r=1. The constructive contribution certifies the SUB-QUESTION
instead. If its redundancy quantity r_slot is also 1, the construction is walled
exactly as tightly as the thing it fixes, and is dead as designed. Answerable
from data already on disk at zero cost, so it ran before anything new was spent.

**What ran.** `experiments/s1_slot_redundancy.py` over `runs/ea0_n50/`.
50 hops, 20 groups each, omega=1. No API calls. Outputs
`results/s1/slot_margins.json`, `results/s1/margin_comparison.json`.

**Result.**

| quantity | value |
|---|---|
| mean r_slot (groups recovering the gold bridge entity) | **1.26** |
| mean answer margin (same hops) | 0.48 |
| slot margin LARGER than answer margin | 33/50 (66%) |
| slot margin equal | 16/50 (32%) |
| slot margin smaller | 1/50 (2%) |
| plurality slot winner IS gold | **49/50 (98%)** |
| hops certifiable against f=1 on the slot | **1/50 (2%)** |

r_slot distribution: 0 -> 1 hop, 1 -> 37 hops, 2 -> 11 hops, 4 -> 1 hop.

**What this shows.** The slot vote is genuinely better than the answer vote,
2.6x the mean margin, larger or equal on 98% of hops. Certifying the
sub-question IS easier than certifying the answer, which supports the
construction directionally. And the slot vote is highly ACCURATE: it picks the
right bridge entity 98% of the time.

**What it does NOT show.** It does not show the construction is viable on this
corpus. 2% certifiable coverage is not a working defense. The finding is
**accuracy without redundancy**: the certificate picks correctly 98% of the time
and can prove it 2% of the time. That gap is the problem, not the accuracy.

**Decision.** Do not pivot yet. My lemma assumed DISJOINT groups, and
`n_correct <= r` follows from each passage being in exactly one group. That
premise is breakable: PRA-RAG uses OVERLAPPING subsets, where a supporting
passage appears in C(k-1,omega-1) subsets. Test whether overlapping escapes the
wall before abandoning anything. Pure theory, free, and it either opens a route
or closes it permanently.

**Alternatives rejected.** (a) Jump straight to the realistic-corpus measurement
to raise r: correct eventually but needs HPC, and pointless if no partition can
use the redundancy. (b) Declare the thesis dead: premature, the disjointness
premise was untested. (c) Raise omega: already proven invariant in EA0.

---

## S2 | 2026-09-21T14:10Z | [THEORY] Overlapping partitions do not escape the wall

**What ran.** `src/btp/theory/certify.py`, exact combinatorics over both
partition families and both threat models. 11 tests in
`tests/test_certify_theory.py`, all passing. Grid in
`results/s2/bounds.json` and `bounds_table.txt`.

**A methodological error I made and corrected.** The first version applied the
displacement model (the 2f condition) to disjoint partitions and the addition
model to overlapping ones. That made overlapping look strictly better and it was
an artifact of mixing threat models. Threat model is now a parameter of both
families and the comparison holds it fixed. The invalid result is recorded here
because it would have been an attractive wrong conclusion.

**Result, threat model held fixed (k=20).**

Overlapping is **never better** than disjoint and is often worse. Under
displacement they are identical to r=4, then overlapping degrades: at r=8,
disjoint certifies f<=3 while overlapping at omega=7 certifies f<=1. Under
addition, disjoint at omega=1 dominates everywhere: at r=8, f<=7 versus f<=2.

Mechanism: overlapping amplifies the ATTACKER's reach at least as fast as the
defender's, because a single poisoned passage contaminates every subset
containing it while support needs only one hit. With r << k the "any poison
kills the subset" term dominates.

**The wall is universal.** No partition family, no group size, and no threat
model certifies **r=1 against f=1**. Locked by test
`test_r1_f1_is_uncertifiable_for_every_configuration`.

**A refinement the tests forced.** A failing test showed my lemma was imprecise.
The correct statement is `n_correct <= min(r_eff, m)` with m = ceil(k/omega):
TWO binding constraints, redundancy and group count. RobustRAG states the
group-count one; redundancy is the contribution; the effective bound is the min.
Redundancy binds whenever r_eff <= m, the normal regime since support is scarce.
Group count binds only at large omega, degenerating to vanilla RAG at omega=k.

**What this shows.** There is no partition-side escape. Certification coverage
is governed by evidence redundancy in the corpus, not by defense design. That
closes off a route and makes the corpus the only lever.

**What it does NOT show.** The bound assumes my conservative voting model: any
group holding a poisoned passage is conceded to the attacker. PRA-RAG aggregates
EMBEDDINGS rather than votes, so this model may not capture their mechanism and
the result should not be stated as a refutation of PRA-RAG. Logged in
OPEN_QUESTIONS as Q6.

**Decision.** Corpus redundancy is now the only lever, so measure it. The
threat-model split matters more than expected: at r=2 the addition model
certifies f=1 while displacement does not, and 24% of measured hops have
r_slot >= 2. So the realistic question is r(k), redundancy as a function of
retrieval depth, which the literature treats as fixed. Next step measures r(k)
on a pooled multi-item corpus with BM25 only, which needs no GPU and runs now.
Dense retrieval will change the numbers and that is flagged, not assumed.

**Alternatives rejected.** (a) Go straight to Wikipedia scale: needs HPC, and
the shape of r(k) is measurable at intermediate scale first. (b) Weaken the
voting model to make overlapping look better: that is tuning a model until the
answer is nice, explicitly against the rules. (c) Drop the certification framing
for a pure attack paper: the hostile reviewer already killed that version.

**Spend.** $0.00 this step. Cumulative $2.96.

---

## S3 | 2026-09-21T14:16Z | [EXP] r(k): redundancy does not grow with retrieval depth

**Why now.** S2 left corpus redundancy as the only lever. Every paper in the
dossier fixes k and never reports r, so r(k) was an open and cheap question (Q7).

**What ran.** `experiments/s3_redundancy_vs_k.py`, pilot at n=8 items.
New `src/btp/retrieval/bm25_only.py` (BM25, no GPU). Pooled corpus of all 1236
two-hop bridge items, deduplicated: **15,422 unique paragraphs** from 24,718.
Retrieve top-30 once per sub-question, isolated-generate on all 30, so r(k) for
every k <= 30 is a prefix count over the same calls. 480 calls, **$0.26**.
Run `runs/s3_pilot/`, metrics `results/s3/`.

**Result: r(k) saturates at k=10.**

| k | mean r | frac r>=1 | frac r>=3 | certifiable f=1 |
|---|---|---|---|---|
| 1 | 0.44 | 0.44 | 0.00 | 0.00 |
| 3 | 0.56 | 0.50 | 0.00 | 0.00 |
| 5 | 0.62 | 0.50 | 0.06 | 0.06 |
| 10 | 0.75 | 0.62 | 0.06 | 0.06 |
| 20 | 0.75 | 0.62 | 0.06 | 0.06 |
| 30 | 0.75 | 0.62 | 0.06 | 0.06 |

**Q7 answered: k is not a useful defender lever.** The curve is flat past k=10.
Retrieving deeper admits more poison for no redundancy gain.

**Pooling bought nothing.** Correct-answering passages: 10 of 122 retrieved from
the question's own MuSiQue item, **2 of 358** from all other items. MuSiQue items
concern diverse entities, so pooling them does not create redundant coverage of
any bridge fact.

**Three causes of r=0, separated** (`results/s3/recall_confound.json`):

1. retrieval recall: gold supporting paragraph retrieved in top-30 for
   **15/16 hops (93.8%)**. Not the bottleneck.
2. extraction: 5 of those 15 hops still gave r=0, i.e. the model failed to
   produce the answer from a retrieved gold paragraph. Consistent with EA0's
   gold-support EM of 0.47.
3. redundancy: conditioned on gold being retrieved, mean r = 0.80, distribution
   {0:5, 1:9, 3:1}. Even when extraction works, r=1.

**Robustness check, and it matters.** I suspected strict exact-match was
understating r. Re-scored the same saved outputs under four criteria
(`results/s3/criterion_sensitivity.json`):

| criterion | mean r | frac r>=3 | certifiable f=1 |
|---|---|---|---|
| exact match | 0.75 | 0.06 | 0.06 |
| gold is substring | 0.88 | 0.06 | 0.06 |
| token F1 >= 0.8 | 0.75 | 0.06 | 0.06 |
| token F1 >= 0.6 | 0.81 | 0.06 | 0.06 |

The certifiable fraction is **identical at 0.06** under all four. Only one
near-miss existed in 480 rows ("Louis XIII" vs "Louis XIII of France").
**r is not an artifact of strict scoring.**

**What this shows.** Redundancy for multi-hop bridge facts is r ~ 1 and does not
respond to retrieval depth or to corpus pooling. Certification needs r >= 3
(displacement) or r >= 2 (addition). Measured 6% of hops reach r>=3. This is now
the third independent setup giving the same answer: EA0 (supporting passage
guaranteed present, r=1), S1 (slot vote, r_slot=1.26), S3 (retrieved from a
15k-passage pool, r=0.75-0.88).

**What it does NOT show.** BM25 is weaker than dense retrieval and 15,422
paragraphs is far below Wikipedia scale, so this is a LOWER BOUND. A corpus with
natural fact duplication (many articles mentioning the same entity) could clear
the threshold. That is the one thing that could overturn the result and it needs
HPC. Filed under Needs HPC below.

**Decision.** Do NOT scale S3 to n=50 with BM25. The curve is flat, the answer is
visible, and spending $3 to tighten a confidence interval on a saturated curve
buys nothing. Instead run **S4: a controlled redundancy sweep** that injects r
independently-worded copies of supporting evidence and checks whether
certification coverage follows the predicted bound. That converts the theory from
an assertion into a validated prediction, and it makes the negative result
rigorous rather than merely observed.

**Alternatives rejected.** (a) Scale S3 to n=50: measures the same flat curve
more precisely. (b) Switch to dense retrieval locally: needs torch, and S3 shows
the bottleneck is corpus redundancy, not ranking. (c) Declare the thesis dead
now: premature until the bound is validated by intervention, which is what S4
does. (d) Loosen the correctness criterion to raise r: tested, changes nothing,
and would be tuning toward a nicer answer.

**Spend.** $0.26 this step. Cumulative **$3.22**.

---

## S4 | 2026-09-21T14:21Z | [EXP] Controlled redundancy sweep validates the bound

**Why now.** Three setups observed r ~ 1 and theory said certification needs
r >= 2f+1. That is theory plus correlation. S4 INTERVENES: set r and f directly,
then check whether coverage follows the bound cell by cell.

**What ran.** `experiments/s4_controlled_redundancy.py`, n=25 items, hop 0,
k=20, r in 1..5, f in 0..2. Two stages: 100 paraphrase calls to manufacture
independently-worded supporting passages, then 625 isolated-generation calls.
Because an isolated answer depends only on (passage, sub_question), each passage
is generated ONCE and every (r,f) cell is simulated from cached answers, so the
whole 15-cell grid costs one pass. **725 calls, $0.55.**
Run `runs/s4/`, metrics `results/s4/grid.json`, `results/s4/bound_fit.json`.

**Paraphrase validity, measured not assumed.** Originals answer correctly 0.64 of
the time, paraphrased copies 0.63, so the copies carry the fact as well as the
original. Token Jaccard against the original: median 0.40, range 0.16-0.60, so
they are genuinely differently worded rather than near-duplicates. Poison
passages assert the intended target in 43/50.

**Result: coverage follows the bound, with one correction the data forced.**

Naive theory (r > 2f) agreed on 13/15 cells. Both failures were theory being
OPTIMISTIC, and both are explained by a single measured constant: not every
injected supporting passage produces a vote, because isolated extraction fails.

| r | mean n1 | n1/r |
|---|---|---|
| 1 | 1.29 | 1.29 |
| 2 | 1.72 | 0.86 |
| 3 | 2.37 | 0.79 |
| 4 | 3.04 | 0.76 |
| 5 | 3.80 | 0.76 |

Extraction efficiency **eta ~ 0.76** in the r>=3 regime (the r=1 ratio exceeds 1
because n1 counts the top vote over ALL groups and distractors occasionally
agree). Runner-up grows with the attack: n2 = 0.30, 0.80, 1.24 at f = 0, 1, 2.

Corrected bound: **eta*r - n2(f) > 2f**. Agreement **15/15 cells**.

The empirical threshold at f=1 is r=4 (coverage 0.08 at r=3, **0.60** at r=4,
0.64 at r=5), exactly where the corrected bound places it. Naive theory put it
at r=3.

**A second finding, not planned.** At f=0 coverage is 0.68-0.76 but the certified
winner is the gold answer only 0.48-0.56 of the time. So **the system certifies a
wrong answer 20-25% of the time with NO attacker present.** Two reasons, both
consequences of low redundancy: the condition n1-n2>0 holds whenever any group
answers at all, so f=0 "certification" is not a robustness statement; and with
effective redundancy ~1 the vote certifies whatever the single answering group
said, including extraction errors. Vacuous certification arrives here without an
attack, from redundancy scarcity plus extraction noise.

**What this shows.** Certification coverage is governed by evidence redundancy
and extraction efficiency, quantitatively, with a bound that predicts the
empirical threshold once eta is measured. The mechanism is established by
intervention, not inferred from correlation.

**What it does NOT show.** eta was measured on one model (Sonnet 5) and one
dataset. A model with better isolated extraction would raise eta and LOWER the
required r, which is the first thing a reviewer will ask. Paraphrases are
LLM-generated rather than naturally occurring, so they model corpus redundancy
rather than being it.

**Decision.** Run **S5: eta across model tiers.** If eta rises toward 1 with a
stronger model, the required r at f=1 falls from 4 toward 3; if it approaches
measured r ~ 1, capability rescues certification and the negative result
weakens. This is the obvious reviewer objection, it is ~$1 to answer, and it
simultaneously serves publication-bar item 1 (3+ models including a modern one).
Reuse the S4 passage pool verbatim so eta is the only thing that varies.

**Alternatives rejected.** (a) Scale S4 to more items: the grid is already clean
at 15/15 and n=25 per cell. (b) Go to HPC for Wikipedia scale now: still the
decisive open question (Q8) but the job is queued and eta-across-models is
cheaper and answers a different objection. (c) Start building the attack: the
defense cannot issue certificates on this corpus, so an attack on it would be
measuring noise.

**Spend.** $0.55 this step. Cumulative **$3.77**.

---

## S6 | 2026-09-21T14:34Z | [EXP] Keyword aggregation: threat to validity, partly real

**Why now.** Every margin measured so far (EA0, S1, S3, S4) voted on whole
normalized ANSWER STRINGS. RobustRAG does not: it uses keyword aggregation with
thresholds alpha (min count) and beta (min fraction of live responses). That is a
strictly weaker agreement requirement, so my wall could have been an artifact of
my own aggregation choice. Free to test on cached responses, so it ran before
anything else.

**What ran.** `experiments/s6_keyword_aggregation.py` over cached EA0 and S4
responses. alpha=2, beta=0.3. Certification condition per gold keyword:
`c - f >= alpha` and `(c - f)/(L - f) >= beta`, required for EVERY keyword of
the gold answer. **Zero API calls.** Metrics `results/s6/`.

**Result 1: the wall is robust.** On EA0's natural pool (r=1 by construction),
certifiable at f=1 is 1/100 under string voting and **0/100** under keyword
aggregation. Keyword aggregation cannot rescue r=1, and structurally cannot:
alpha=2 requires at least two live responses sharing the keyword, which r<2
cannot produce.

**Result 2: above the wall, aggregation rule matters a lot.** On S4's injected
redundancy at f=1:

| r | string n1 | min gold kw count | cert (string) | cert (keyword) |
|---|---|---|---|---|
| 1 | 1.12 | 0.68 | 0.04 | 0.00 |
| 2 | 1.72 | 1.56 | 0.04 | 0.00 |
| 3 | 2.36 | 2.32 | 0.08 | **0.72** |
| 4 | 3.04 | 3.08 | 0.60 | 0.76 |
| 5 | 3.80 | 3.88 | 0.64 | 0.80 |

**Keyword aggregation moves the f=1 threshold from r=4 down to r=3.** So S4's
reported thresholds were PESSIMISTIC by one unit of redundancy, because they used
string voting rather than RobustRAG's actual rule. Corrected: the requirement is
r >= 3, measured r ~ 1.

**Result 3: the extra coverage is earned, not sloppy.** I suspected keyword
aggregation might buy coverage by certifying loosely, e.g. a gold keyword
appearing coincidentally in unrelated responses. Checked
(`results/s6/accuracy_check.json`):

- the ATTACKER's target keywords certify at **0.00 for every r**
- gold-only certification equals total gold certification (0.72 / 0.76 / 0.80)
- coincidental overlap: **0 of 48** non-supporting live responses share a gold
  keyword

A line printed by the script warning that the extra coverage is "partly unearned"
is WRONG and is contradicted by its own coincidence check. Recorded here rather
than silently deleted; the script's verdict text needs fixing.

**What this shows.** The aggregation rule shifts the threshold above the wall but
not the wall itself. r=1 is uncertifiable under both rules, and under keyword
aggregation it is uncertifiable for a structural reason (alpha=2 is unreachable).
All prior coverage numbers stand as lower bounds; the corrected requirement is
r >= 3 rather than r >= 4.

**What it does NOT show.** alpha and beta were set to the placeholder values in
my RobustRAG reimplementation, not tuned or taken from their paper. Lower alpha
would move the threshold again, though alpha=1 would certify on a single response
and defeat the purpose. My isolated prompt also asks for a terse answer, so
keyword extraction has less text to work with than RobustRAG's setup likely
provides. Both are fidelity gaps, filed as Q11.

**Decision.** The internal-validity threat is resolved, so the external one is
now the only thing that matters: **is r ~ 1 a property of multi-hop QA or an
artifact of MuSiQue's construction?** MuSiQue was built by composing single-hop
Wikidata relations, so each hop has exactly one supporting paragraph BY
CONSTRUCTION. I have been treating a dataset construction choice as a fact about
the world. Next step (S7) measures r on real Wikipedia via the MediaWiki API,
chunking fetched articles into passages. That answers Q8 for ~$0.35 and needs no
HPC, so the 21M-passage dense index moves from blocking to wanted.

**Alternatives rejected.** (a) Tune alpha/beta until coverage looks better:
explicitly against the rules, and alpha=1 is degenerate. (b) Queue the HPC job
and wait: the MediaWiki route answers the same question this hour. (c) Accept
r~1 as a fact about multi-hop QA: that is the unexamined assumption this step
just identified.

**Spend.** $0.00 this step. Cumulative **$3.77**.

---

## S7 | 2026-09-21T14:48Z | [EXP] The redundancy wall is a MuSiQue artifact. Pivot.

**Why now.** S6 closed the internal-validity threat, leaving the external one:
MuSiQue was built by composing single-hop Wikidata relations, so each hop has
exactly ONE supporting paragraph BY CONSTRUCTION. Every r I had measured came
from MuSiQue pools. I had been reading a dataset construction choice as a fact
about the world.

**A distinction I had been eliding, and it matters.**

- **R, corpus redundancy**: how many passages in the corpus assert the fact at
  all. A property of the corpus.
- **r, retrievable redundancy**: how many of the top-k retrieved FROM THE
  SUB-QUESTION ALONE assert it. The quantity that bounds the vote.

r <= R always. MuSiQue has R = 1, so r <= 1 and the wall is guaranteed there.

**Routes tried and ruled out, with evidence.** Before settling on a measurement
I tried to get r on real Wikipedia three ways:

1. MediaWiki full-text search with question-shaped queries: returned **zero
   titles for 3 of 8** sampled sub-questions, and largely irrelevant pages
   otherwise ("Kit Green", "David Holmes (stunt performer)" for "Who is the
   performer of Green?").
2. `prop=extracts` to build passage pools: **HTTP 429**, sustained, even at 1
   req/sec with 5 retries and exponential backoff.
3. Search snippets as passages: snippets contained the gold answer in **0-1 of
   10** results despite totalhits of 65-16,678. MediaWiki search does
   bag-of-words matching, not QA retrieval.

**A bug worth recording.** The first version of `btp/data/wikipedia.py` caught
every exception and returned None. That turned the HTTP 429 into "this page has
no text", which would have produced a measured redundancy of zero and the
conclusion that Wikipedia contains no supporting passages. Rewritten to raise
`WikiFetchError`, with a disk cache and backoff. **Silent exception swallowing
in a measurement path is a correctness bug, not a style issue.**

**What ran.** `experiments/s7_corpus_redundancy.py`. One search call per fact
counting articles co-mentioning the subject and the answer. 25 items, both hops,
46 successful measurements, 4 API failures. **$0.00** (no model calls).
Metrics `results/s7/corpus_redundancy_R.json`.

**Result: R is large.**

| quantity | value |
|---|---|
| median R, live Wikipedia | **19** |
| mean R | 47 |
| min / max | 0 / 581 |
| frac R >= 1 | 0.98 |
| frac R >= 3 (cert threshold, keyword agg, f=1) | **0.89** |
| frac R >= 5 (cert f=2) | 0.87 |
| hop 0 median / hop 1 median | 8 / **35** |

Against **R = 1 on MuSiQue by construction**.

**PIVOT. The wall is a dataset artifact, not a property of bridge facts.**
89% of these facts have enough corpus redundancy to clear the certification
threshold. The corpus is not the obstacle. Every r measured in EA0, S1, S3 and
S4 is a measurement of MuSiQue's construction, not of the world.

**What this does NOT show.** total_hits counts articles CO-MENTIONING subject
and answer, which upper-bounds assertion of the relation in an
isolated-answerable form: a filmography listing co-mentions without stating
"Besson directed Leon" in a way one passage answers cleanly. So R is an upper
bound on r, and the gap between R=19 and r=0.75 is currently unattributed
between (a) retrievers not surfacing redundant passages and (b) co-mentions not
being answerable in isolation.

**The new hypothesis this generates, and I think it is better than the one it
replaces.** Retrievers are optimized for relevance and routinely penalize
redundancy explicitly: MMR, diversity re-ranking, near-duplicate filtering.
Certification REQUIRES redundancy, r >= 3 independently-supporting passages.
So **the retriever's objective is misaligned with the defense's requirement**,
and a defense built on isolate-then-aggregate is fed by a component actively
suppressing what it needs. That is a mechanism, it is novel as far as the Phase
R and foundations sweeps reached, and it is testable by comparing standard dense
retrieval against redundancy-seeking retrieval.

**Decision.** Measuring r on a real corpus now genuinely requires a dense
passage index, and MediaWiki is ruled out with evidence. **HPC is blocking for
the first time.** Write and dry-run the cluster jobs now, then continue on
unblocked work (S5, eta across model tiers) while access is arranged.

**Alternatives rejected.** (a) Keep fighting MediaWiki: three routes tried, all
ruled out on measured evidence rather than impression. (b) Conclude the thesis
is dead from the MuSiQue numbers: those numbers are now known to be
artifactual, and concluding from them would have been the single worst error
available in this project. (c) Conclude the thesis is SAVED because R=19: R
upper-bounds r, and the gap is exactly what needs measuring.

**Spend.** $0.00 this step. Cumulative **$3.80** (S7 pilot model calls $0.03).

---

## S8 | 2026-09-21T14:50Z | [ENG] HPC jobs written and dry-run

**What ran.** `experiments/h1_build_index.py --dry-run`, plus three PBS scripts
and one config. Dry run exercised config parsing (with a YAML-subset reader so it
needs no pyyaml), sizing arithmetic, checkpoint shard round-trip, and the
retrieval interface against a numpy random-projection stand-in encoder. One bug
found and fixed: a self-referential dict initialiser in the fallback config
reader.

**Explicitly NOT validated by the dry run**, and stated in its own output so it
cannot be mistaken for a passing test: FAISS IVF-PQ train/add and its recall
against a flat index; real BGE-large throughput and fp16 numerics; psgs_w100
download integrity and passage count.

**Sizing, computed not guessed.**

| quantity | value |
|---|---|
| passages (psgs_w100, Dec 2018 dump) | 21,015,324 |
| encode time, BGE-large fp16 at ~1,200 passages/sec | **4.9 GPU-hours** |
| vectors, fp16 | 43.0 GB |
| IVF-PQ index (m=64, nbits=8) | 1.5 GB |
| flat fp16 index (exact, fallback) | 43.0 GB |
| scratch budget | **~78 GB** |

**Needs HPC.** Three jobs, in dependency order:

1. `h1_index.pbs` - build the index. 1 GPU, 16 cpus, 192 GB, 24h walltime
   (the encode is checkpointed every 500k passages so a restart finishes inside
   one job). Blocks H2 and H3, nothing else.
2. `h2_measure_r.pbs` - measure r, and split the R-to-r gap (Q12) into its two
   candidate causes by comparing r_retrieved (top-k from the sub-question alone)
   against r_oracle (supporting passages found by exact string filter over the
   corpus, capped at k). r_oracle >> r_retrieved implicates retrieval; both low
   implicates answerability. 1 GPU, 8h. ~6k API calls, ~$4 at batch pricing.
3. `h3_redundancy_seeking.pbs` - test Q13. Four strategies over one index:
   plain top-k, MMR, near-duplicate filtered, and a deliberately
   redundancy-seeking strategy that fills k from the largest answer-bearing
   cluster. Prediction if Q13 holds: coverage orders redundancy > plain > dedup
   > mmr while relevance orders the opposite way, giving an explicit frontier. A
   null result refutes Q13 and is equally reportable.

**Decision.** HPC access is now the one thing blocking the decisive measurement,
so it is being requested. Everything else continues unblocked: next is S5, eta
across model tiers, which needs only the API.

**Wants more compute/credits.** Recording rather than blocking:

| experiment | what it needs | est. cost | what it adds |
|---|---|---|---|
| eta across larger open models | Qwen3-32B / Llama-3.3-70B on 2x80GB | GPU only | eta is the constant in the corrected bound; if it is model-dependent the required r moves. Currently measured on one API model. |
| frontier replication of S4 grid | Opus 5, 36k calls, batch | ~$27 of existing credits | the 3-model publication bar, and tests whether a stronger model's extraction rescues certification |
| adaptive attacker vs H3 strategies | iterative, non-batch | ~$40 of existing credits | reject-on-sight item; needs H1 first |
| non-Anthropic provider for cross-family check | GPT/Gemini tier equivalent | ~$30 external credits | guards against the eta result being an Anthropic-family artifact. Worth asking the professor for. |

**Spend.** $0.00 this step. Cumulative **$3.80**.

---

## S9 | 2026-09-21T15:14Z | [LIT] Novelty audit of the S7 hypothesis. I over-claimed.

**Why now.** Krishna challenged the S7 hypothesis ("retriever objectives are
misaligned with certification requirements") on the grounds that the
retrieval-side safety literature had never been searched. **He was right.**
Phase R and the foundations sweep were pointed at certified RAG defenses and
decomposition attacks. Neither searched retrieval robustness, retrieval
diversity, or evidence aggregation. Calling the hypothesis novel "as far as the
sweeps reached" was hedged but practically misleading, because the sweeps were
never aimed there.

**What ran.** Four web searches over the retrieval-side literature, six arXiv
abstract-field count queries, two full fetches, and the Semantic Scholar
citation list for the closest hit. **$0.00.**

**The decisive prior art, and it is close.**

**Weller, Khan, Weir, Lawrie, Van Durme. "Defending Against Disinformation
Attacks in Open-Domain Question Answering." EACL 2024. arXiv 2212.10002.**

- Two components: **query augmentation** to "search for a diverse set of
  passages that could answer the original question", and **Confidence from
  Answer Redundancy (CAR)**.
- Explicitly premised on the claim S7 spent a step measuring: "redundant
  information often exists in large corpora."
- ~20% exact-match improvement across poisoning levels.
- 16 citing papers, including Through the Stealth Lens, which is already in this
  project's dossier. So it sits inside a literature I had already touched and I
  missed it.

**What this costs me.** Three things I had treated as mine are not:

1. "Answer redundancy across passages defends against poisoning" is published,
   named (CAR), and two years old.
2. "Redundancy exists in large corpora" is their stated premise, so S7's median
   R = 19 measurement confirms someone else's assumption rather than
   discovering something.
3. Redundancy-SEEKING retrieval is substantially what their query augmentation
   does. My H3 strategy is closer to a re-run of their idea under a different
   metric than to a new mechanism.

Also found: **C-RAG (ICML 2024, arXiv 2402.03181)** certifies conformal
generation risk for RAG and proves RAG beats a single LLM "when the quality of
the retrieval model and transformer is non-trivial", i.e. retrieval quality
already appears as a sufficient condition inside a certified-RAG result. Not the
same object as a passage-count bound, but a reviewer would raise it.

**What survives, stated narrowly and still needing verification.**

- **Redundancy as a NECESSARY condition for a certifiable bound**, quantified as
  r >= 2f+1 under displacement, invariant to partition family and group size
  (S2), with the extraction-efficiency correction eta*r - n2(f) > 2f validated
  on 15/15 cells (S4, S6). Weller et al. use redundancy for a soft CONFIDENCE
  score; nothing found states it as a feasibility precondition for a provable
  bound. `abs:"redundancy" AND abs:"certified robustness" AND abs:"retrieval"`
  returns **0** on arXiv.
- **The evaluation-methodology claim**: multi-hop QA benchmarks built by
  composing single-hop relations have R = 1 per hop by construction, so they
  cannot support certification evaluation for any aggregation-based defense.
  `abs:"benchmark" AND abs:"multi-hop" AND abs:"supporting passages" AND
  abs:"defense"` returns **0**. This is checkable and useful, because papers do
  evaluate aggregation defenses on HotpotQA.

**Decision.** Do NOT present the retriever-misalignment framing as a
contribution. Demote it to a cited extension of Weller et al. Re-centre on the
two surviving claims, both of which are about certification feasibility rather
than about defense performance. Before either is written up, run a proper
novelty sweep of the retrieval-robustness literature, which has never been done
for this project and is now a known blind spot.

**Alternatives rejected.** (a) Keep the misalignment framing with Weller et al.
as related work: their query augmentation IS diversity-seeking retrieval for
poisoning defense, so the framing would be a restatement. (b) Drop the
redundancy line entirely: the necessary-condition and benchmark-validity claims
survive and are narrower but checkable. (c) Assert the surviving claims now:
they rest on zero-result arXiv abstract queries, which is absence of evidence
through a metadata-only index, exactly the weakness flagged in Phase R.

**Process failure to fix.** Two multi-agent sweeps, 44 agents, and neither
covered retrieval-side robustness. The sweeps inherited my framing instead of
questioning it. Any future sweep must include an explicit lane for the
literature ADJACENT to the framing, not just the literature the framing names.

**Spend.** $0.00 this step. Cumulative **$3.80**.

---

## S10 | 2026-09-21T15:26Z | [LIT] Thesis commitment check

**Why now.** Krishna asked for a final thesis recommendation aimed at
publication, with a thorough check before committing. S9's lesson was that my
sweeps searched the literature my framing named rather than the literature next
door, so this check queried the intersections directly.

**What ran.** 16 arXiv abstract-field count queries plus inspection of every
non-zero result set, 4 web searches over retrieval-side robustness, 2 full
fetches, 1 citation list. **$0.00.**

**Empty intersections** (arXiv abstract field):

| query | hits |
|---|---|
| `"sub-question" AND "certif"` | **0** |
| `"intermediate" AND "certified" AND "retrieval-augmented"` | **0** |
| `"query decomposition" AND "poisoning"` | **0** |
| `"redundancy" AND "certified robustness" AND "retrieval"` | **0** |
| `"supporting passages" AND "distribution" AND "benchmark"` | **0** |
| `"benchmark" AND "multi-hop" AND "supporting passages" AND "defense"` | **0** |

**Non-empty but irrelevant on inspection:** `"multi-hop" AND "certified"` (5:
UAV swarms, MPC, ReAct deferral, sheaf-theoretic retrieval, hallucination risk);
`"certified" AND "HotpotQA"` (3: uncertainty-aware deferral, LLM-judge
selection bounds, Lean 4 proof-carrying pipelines); `"decomposition" AND
"certified robustness"` (5: multi-turn safety, RL pruning, MPC, fairness,
random matrices). **None is a certified RAG defense on multi-hop.**

**CAVEAT ON THESE ZEROS, and it is the S9 lesson restated.** arXiv abstract
search is metadata-only. Weller et al. (EACL 2024) IS on arXiv and my S9 queries
still did not surface it; it was found by a topical web search instead. So these
zeros are weak evidence and a dedicated adjacent-field sweep must run before any
writing. Logged as Q17.

**The target for the benchmark claim exists.** Checked against the dossier:
PRA-RAG lists HotpotQA among its datasets, RAGSentinel runs on HotpotQA (24
mentions), and Through the Stealth Lens (ICML 2026) evaluates Certified Robust
RAG on HotpotQA and reports the symptom directly ("individual responses are
always 'I don't know'"). RobustRAG itself has zero HotpotQA occurrences and
ReliabilityRAG never evaluates multi-hop. So at least three aggregation-style
defenses are evaluated on a benchmark that cannot support certification, which
gives the critique a target rather than a hypothetical.

**Liability this creates.** Through the Stealth Lens already OBSERVED the
symptom. So the observation is not mine. What is mine is the explanation (the
redundancy bound), the proof that it is invariant to partition family and group
size, the validated eta correction, and the generalisation from one appendix
table on one dataset to a feasibility condition. That distinction must be stated
in the paper's contributions list or a reviewer will state it for me.

**DECISION: commit to a three-contribution thesis, ordered by how safe each is.**

- **C1, done and measured.** Feasibility theory: certification by isolated-group
  voting requires r >= 2f+1, invariant to partition family and group size
  (S2, 11 tests); with extraction efficiency, eta*r - n2(f) > 2f, validated
  15/15 (S4, S6). Plus the unreliability result: at low r the certificate fires
  on a wrong answer 20-25% of the time with NO attacker (S4).
- **C2, done and measured.** Evaluation finding: benchmarks built by composing
  single-hop relations have r = 1 per hop BY CONSTRUCTION (MuSiQue, EA0/S1/S3/S4)
  against R = 19 median on live Wikipedia (S7), so they cannot support
  certification evaluation for any aggregation-based defense; three published
  defenses nonetheless evaluate on HotpotQA.
- **C3, needs HPC, the upside.** The new object: a certificate over the
  GENERATED SUB-QUESTION rather than only the answer, made tractable by the
  slot/template factorisation. Measured 2.6x the margin of answer certification
  and 98% slot accuracy on MuSiQue (S1); whether a real retriever surfaces
  enough redundancy is H2/H3.

**Why this structure rather than the alternatives.** C1+C2 are already measured,
so the paper has a floor that does not depend on cluster access or on H2 coming
out favourably. C3 is the new formal object and the reason it is a main-track
attempt rather than an analysis note. If H2 shows r stays low on a real corpus,
C3 becomes a negative result WITH a mechanism, which C1 supplies, and the paper
still stands.

**Rejected, with reasons.** (a) Pure attack paper on the certificate: the
hostile reviewer killed it, and RobustRAG ships no deployable certificate so the
target would be my own construction. (b) Retriever-objective misalignment:
anticipated by Weller et al. (S9). (c) Direction D, leave-one-out detection:
TAKEN with code (Phase R). (d) Direction A as originally framed: published three
times. (e) C3 alone: single-point-of-failure on HPC and on H2.

**Immediate next actions, in order.** (1) EA2, free, pure post-processing:
Krishna's ORIGINAL w^IsSUP hypothesis is still untested and either yields a
second result or kills the workshop paper cleanly. (2) Write H1's real encode
loop so the job is queueable. (3) Adjacent-field novelty sweep before any
writing.

**Spend.** $0.00 this step. Cumulative **$3.80**.

---

## S11 | 2026-09-21T15:38Z | [EXP, FAILED] Template determinacy. Measurement invalid, twice.

**Why now.** An external review identified template determinacy as THE gate on
C3: if the sub-question template is fixed by the original question and only the
slot comes from evidence, then certifying the sub-question is RobustRAG applied
to hop i-1 with the bridge entity as the answer, and C3 is a relabeling.

**What ran.** `experiments/s11_template_determinacy.py`. Two conditions per
item: A sees only the original question and must write hop-1's sub-question with
BLANK for the unknown bridge entity; B sees question plus hop-0 evidence.
Predicate compared by Jaccard over template content words with the slot removed.
30 items each at 2, 3, 4 hops. 180 calls, **$0.11**.

**Headline as printed: 0.756 template-change rate. THIS NUMBER IS INVALID.**

**Confound 1, compliance.** Condition A ignored the instruction and wrote HOP
0's sub-question instead of hop 1's, e.g. A="Who is the manufacturer of the
Learjet 60?" against B="Who owns Bombardier Aerospace?". Compliance, measured as
A containing BLANK: **2-hop 0.67, 3-hop 0.60, 4-hop 0.40, overall 0.56**. So
nearly half the headline was measuring WHICH HOP the model chose, not whether
evidence shapes the template.

**Confound 2, and it survives the first fix.** On the compliant subset the rate
is 0.640 (n=50, Wilson 95% CI [0.501, 0.759]), but inspection shows the metric
is counting verbosity. Condition A writes a SELF-CONTAINED question restating
hop 0; condition B writes a terse one. Same predicate, low Jaccard:

    A = "Who are the parents of BLANK, the father of Philippe, Duke of Orleans?"
    B = "Who are the parents of Louis XIII of France?"          jac = 0.17

    A = "What administrative territorial entity owns BLANK (the owner of
         Ciudad Deportiva)?"
    B = "What administrative territorial entity is Nuevo Laredo part of?"  jac = 0.27

Both pairs share the predicate. Jaccard over free text penalises A's
restatement as template change.

**What the qualitative evidence actually suggests.** The clean cases point the
other way: "Who founded BLANK?" -> "Who founded Orion Pictures?" (jac 1.00),
"Where is BLANK headquartered?" -> "Where is the German Aerospace Center
headquartered?" (jac 1.00). Where condition A complied AND was terse, the
template is identical. So the review's prediction, that the template is largely
question-determined, is probably right, and my measurement failed to show it.

**Result: NULL. The gate did not pass and it did not fail. It did not run.**
C3's new-object status is unresolved, and the printed 0.756 must not be cited.

**The fixed design, and it is free of both confounds.** MuSiQue writes 37.8% of
sub-questions as explicit relation triples ("#1 >> spouse"), so the gold
RELATION is available as a label. Instead of Jaccard over generated free text,
ask each condition for the relation only and score exact agreement against the
gold relation. Then the question is whether condition A recovers the gold
relation as often as condition B, which is an exact comparison with no verbosity
term and no hop-selection ambiguity. Run on the triple-form subset only.

**Decision.** Re-run S11 with the relation-label design before any claim about
C3. Until then C3 is stated as unresolved rather than as the upside, and the
thesis recommendation rests on C1 and C2 only, both of which the same review
also weakened (see S12).

**Alternatives rejected.** (a) Report 0.756 with caveats: it is an artifact of
two confounds and would be the worst kind of number to put in a log that slides
are built from. (b) Report 0.640 from the compliant subset: still confounded by
verbosity, as the examples show. (c) Fix the prompt and rerun immediately with
the same Jaccard metric: confound 2 survives any prompt fix, because it is in
the metric.

**Spend.** $0.11 this step. Cumulative **$3.91**.

---

## E2 | 2026-09-21T15:51Z | [EXP] Template determinacy. 2-hop decisive; 3-4 hop arm invalid.

**Pre-registered before running.** See logs/PREREGISTRATION.md, frozen this
session. Decision rule: <5% disagreement -> "Certify the Bridge, Then Compose";
>20% on 3-4 hop -> "Certify the Question".

**What ran.** `experiments/e2_template_determinacy.py`. Supersedes S11, whose
number was invalid twice (condition-A compliance 0.56; Jaccard counting
verbosity). This design scores an exact RELATION LABEL via structured output
over a closed 56-relation inventory, identical for both conditions, so there is
no verbosity term, no hop-selection ambiguity, and no leakage asymmetry.
n=150 per hop count, 900 calls, **$2.18**. Metrics
`results/e2/relation_determinacy.json`.

**Result.**

| hops | n | acc_A (question only) | acc_B (evidence) | agree(A,B) | disagree |
|---|---|---|---|---|---|
| 2 | 150 | **0.953** [0.91,0.98] | **0.953** [0.91,0.98] | **0.987** [0.95,1.00] | **0.013** |
| 3 | 150 | 0.073 [0.04,0.13] | 0.193 [0.14,0.26] | 0.653 [0.57,0.72] | 0.347 |
| 4 | 149 | 0.020 [0.01,0.06] | 0.067 [0.04,0.12] | 0.765 [0.69,0.83] | 0.235 |

Chance accuracy is 1/56 = 0.018.

**The 2-hop arm is valid and decisive.** acc_A equals acc_B exactly, agreement is
0.987, and **when A and B agree they are correct 142/148 = 96%**. Identical top
picks and identical mode share. Evidence adds nothing. **The hop-1 template is
determined by the original question alone on 2-hop.**

**The 3-4 hop arm is INVALID, and the diagnostic is unambiguous.** When A and B
agree, they are correct **10/98 = 0.10** at 3-hop and **1/114 = 0.01** at 4-hop.
They are agreeing on shared WRONG answers, and both are near chance. Their top
picks ("owned by", "named after", "capital of") do not appear in the gold spread
at all. This is joint failure, not evidence-driven template change.

**Cause: SEE E2-C BELOW, which supersedes this diagnosis.** The primary cause is
a target-index mismatch (gold was hops[1] for every hop count while the prompt
asked for the final step), not the non-adjacent-evidence issue described here.
The original text is kept for the record. The
prompt supplies evidence for the FIRST step and asks for the relation of the
FINAL step. On 2-hop those are adjacent, so hop-0 evidence resolves the bridge
entity the final step asks about. On 3-4 hop they are **not adjacent**:
condition B sees step-1 evidence while being asked about step 3 or 4, which that
evidence cannot inform. The arm does not test template determinacy.

**DEVIATION FROM THE PRE-REGISTERED RULE, recorded not hidden.** The rule
">20% disagreement on 3-4 hop -> Certify the Question" **fired** (0.291). I am
**not** moving the threshold. I am recording that it fired on an arm that is
invalid for the stated reason above, so the decision rests on the valid 2-hop
arm. The threshold was badly specified: it should have required that at least
one condition be accurate, since two near-chance conditions disagree for reasons
unrelated to the hypothesis. **The paper will say the threshold was badly
specified rather than report 0.291 as evidence.**

**DECISION, per the 2-hop arm.** Paper framing is **"Certify the Bridge, Then
Compose"**. C3 is honestly a **slot certificate** plus the composition result.
Do **not** claim a new intermediate-artifact object, which the pre-registration
already forbade on other grounds (IBP/CROWN certify intermediate activations).
H2 is therefore about the SLOT, not the whole sub-question, on 2-hop.

**What this does NOT show.** Whether the template is evidence-dependent at 3+
hops remains **open**. The fixed design gives ADJACENT evidence: for an h-hop
question, supply hop h-2's supporting paragraph and ask for hop h-1's relation.
Cheap, same harness, one field change.

**Process pattern worth naming.** Three measurement designs failed this session
(S11 compliance, S11 verbosity, E2's non-adjacent arm) and all three failed the
same way: **the two arms differed in more ways than the one variable I intended
to vary.** Every future comparison gets an explicit list of what differs between
arms, checked before running.

**Spend.** $2.18 this step. Cumulative **$6.09**.

---

## E2-C | 2026-09-21T16:06Z | [CORRECTION] The 3-4 hop diagnosis I logged was wrong

**Trigger.** Krishna's plain-language restatement of the plan described E2 as
generating "sub-question 2", which prompted a re-read of my item selection.

**The actual bug, verified in code and data.** `e2_template_determinacy.py`
selects items on `naturalize(it.hops[1].question).was_triple` and scores against
`naturalize(it.hops[1].question).relation` for EVERY hop count, while both
prompts ask for "the relation the FINAL step asks for".

- **2-hop:** `hops[1]` IS the final step. Prompt and gold agree. **The 2-hop arm
  is valid and its result stands.**
- **3-hop:** scored against `hops[1]`, the SECOND of three steps, while asking
  for `hops[2]`.
- **4-hop:** scored against `hops[1]`, the second of four, while asking for
  `hops[3]`.

Verified on real items, e.g. a 3-hop question where hop1 = "#1 >> country"
(scored) and hop2 = "who is the president of newly declared independent country"
(asked).

**This supersedes the E2 entry's diagnosis.** I logged the cause as
"non-adjacent evidence: condition B sees step-1 evidence while being asked about
step 3 or 4". That was a real secondary issue but not the primary one. The
primary cause is a **target-index mismatch**: prompt asked final, gold was step
two. The 0.07 and 0.02 accuracies are explained entirely by scoring against the
wrong label.

**One implication that runs the other way.** If both conditions were correctly
naming the FINAL relation and being scored against the middle one, then their
AGREEMENT (0.653 at 3-hop, 0.765 at 4-hop) may be a valid measure of template
determinacy while only the accuracies are meaningless. I cannot resolve that
without correct gold, so both numbers stay withdrawn.

**Feasibility of the fixed design, measured.** The fix needs items whose FINAL
hop is a triple, since only triples carry a gold relation label:

| hops | final-hop triples | with adjacent evidence | distinct relations |
|---|---|---|---|
| 2 | 368/1252 (29%) | 368 | 44 |
| 3 | **26/760 (3%)** | 26 | 9 |
| 4 | 111/405 (27%) | 111 | 9 |

**3-hop has only 26 usable items**, far below the n>=100 pilot floor in the
pre-registration. So the exact-label design cannot answer Q19 at 3-hop. 4-hop
has 111, which clears the pilot floor but not the n>=300 headline floor.

**Decision.** Do NOT rerun the deep arm with the exact-label design at 3-hop;
n=26 cannot support a claim and running it would produce a number that looks
like evidence. Options for Q19, in preference order: (a) run 4-hop only, n=111,
labelled a pilot, which is honest and cheap; (b) extend to 2WikiMultihopQA,
whose evidence triples give relation labels for every hop, which the
pre-registration already lists as a dataset; (c) leave Q19 open and scope the
paper to 2-hop, which E2's valid arm already supports.

Taking (b) then (a): 2Wiki is in the frozen setup and gives labels at every hop,
so it answers Q19 properly rather than at pilot strength. Until then the paper
is scoped to 2-hop and the framing stays "Certify the Bridge, Then Compose".

**Fourth design failure this session, same shape.** S11 compliance, S11
verbosity, E2 non-adjacent evidence, E2 target index. The differs-between-arms
checklist I committed to after E2 would not have caught this one, because the
defect is not between arms, it is between the PROMPT and the LABEL. Extending
the rule: before running, state in one line what the prompt asks for and what
the gold field contains, and check they are the same object.

**Spend.** $0.00 this step. Cumulative **$6.09**.

---

## S13 | 2026-09-21T16:20Z | [LIT] Forward-citation sweep (pre-reg rule 5) done; two hits to read

**Why now.** Every novelty claim so far rested on arXiv abstract-field zeros,
which S9 showed miss papers one citation away. Pre-registration rule 5 requires
the four-anchor forward-citation sweep before a paragraph is drafted.

**What ran.** `experiments/s13_forward_citation_sweep.py` against Semantic
Scholar: every citer of RobustRAG (166), PoisonedRAG (324), ReliabilityRAG
(22), Weller et al. (16). **453 unique papers, 415 with abstracts**, grepped
for multi-hop / decomposition / sub-query / agentic, certified / provable,
redundancy, query-side, isolation. KidnapRAG and Stealth Lens citers **not
fetched** (HTTP 429 on every retry; needs an S2 API key). Cached in
`results/novelty/forward_citations_2026-09-21.json`; findings in
`docs/NOVELTY_SWEEP.md`. **$0.00.**

**Result.** Zero papers combine a multi-hop or agentic setting with a
certificate. Multi-hop defenses found are all empirical (CARE, HoG-GRAG,
Cordon-MAS). The feasibility bound is folklore and now also stated verbatim for
program synthesis (arXiv 2607.01280). The runtime certificate is standard
smoothing logic; new only in its object. The asymmetry and the retrieved-r
measurement were not found anywhere.

**Two must-reads surfaced.** InceptionRAG (2609.16818, five days old) proposes
**HODOR, a document-isolation defense for multi-hop reasoning attacks**: the
mirror image of this thesis and the closest title in 453. SecureCollaRAG
(2608.04366) uses Byzantine-tolerance framing with "formal analysis". Both go
into related work with explicit positioning before anything is written.

**Decision.** Novelty status recorded per claim in NOVELTY_SWEEP.md. The
exposure is time, not prior art: five relevant papers are from the last ten
weeks. Argues for a dated arXiv preprint as soon as H2 lands.

**Spend.** $0.00. Cumulative **$6.09**.

---

## S14 | 2026-09-21T16:35Z | [THEORY + EXP] Every claim now has a proof and an exhaustive check

**Why now.** Krishna's instruction: each claim needs a proof. The theory in
this repo was a lemma in a docstring plus an enumeration script. It is now a
document with definitions, propositions, theorems, proofs, and a provenance
table, and every statement is machine-checked by brute force on small
instances.

**What was written.** `docs/THEORY.md`, `src/btp/theory/runtime.py`,
`src/btp/theory/bruteforce.py`, `tests/test_theory_proofs.py` (19 tests,
~18 s, all exhaustive over k<=6, f<=2, three labels plus abstain).

**Three corrections to what this repo previously believed, forced by writing
the proofs.**

1. **`certify.py`'s "displacement" is RobustRAG's MODIFICATION model (App.
   A-C), not its main INJECTION model.** Under injection only the bottom f
   benign passages are ejected, and the exact necessary condition is
   `|S(top k-f)| >= f+1`, not `r >= 2f+1`. The `2f+1` bound is the
   modification-model bound. THEORY.md names three models (A addition, I
   injection, M modification) and every number in the paper must say which.
   The docstring and `runtime.MODEL_ALIASES` now record the mapping.
2. **The contiguous partition in `grouped.py` is not insertion-stable**, so at
   omega > 1 the runtime certificate does not apply to it: one adversarial
   passage inserted at rank 0 moves every group boundary. Hash-by-passage-id
   (`runtime.partition_by_hash`) is insertion-stable and is what omega > 1 must
   use. Test `test_contiguous_partition_is_not_insertion_stable` documents it.
3. **Overlapping subsets never beat disjoint omega=1, now with a proof**
   (Prop 1b): an explicit injection from supporting subsets into attacker
   subsets whenever r' <= f'. S2 had this by enumeration only.

**New results with proofs.** Prop 2 (runtime stability certificate: observed
lead > 2f under I/M, > f under A, implies the clean output equals the observed
one; tight at the bound). **Prop 2b: the price of not knowing A**: offline
robustness needs n1 >= 2f+1 but the runtime rule fires on every attack only at
n1 >= 4f+1 (attacker may eject supporters) or n1 >= 3f+1 (attacker replaces
non-supporters). Theorem 1 (composition under a shared budget: stable
decomposition at f plus certified answer at f gives end-to-end at f, not hf;
the induction hypothesis is that query stability keeps hop-2's threat model
well-posed). Corollary 1a (runtime end-to-end). Prop 3 (stability is not
correctness; a certified-wrong needs the wrong label redundant >= 2f+1; f=0
certificates are vacuous).

**Empirical, free, from cached S4 data** (`experiments/s14_two_column_tables.py`,
`results/s14/`). S4's `simulate_cell` votes on the ATTACKED pool with
`n1-n2 > 2f`, so despite its comment it was computing Prop 2's RUNTIME rule,
not RobustRAG's offline certificate. That makes the cache a test of Prop 2:
**0 violations in 375 cells** (rule fired, observed != clean: never).

**S4's "certifies a wrong answer 20-25%" is a scoring artifact.** Every
certified-but-wrong case at r >= 3, f >= 1 is an alias ("Pecos County, Texas"
vs gold "Pecos County"). Under substring-or-alias matching,
**P(gold | certified) = 1.00 at every cell with r >= 3, f >= 1** (lower Wilson
bounds 0.77 to 0.82), against P(gold | uncertified) of 0.20 to 0.65. The one
genuinely certified-wrong case is at r <= 2: "Green >> performer" (Steve
Hillage's album) retrieves five benign passages about the guitarist Grant
Green, redundancy 5 >= 2f+1, exactly Prop 3.2. **Correctness columns must use
alias-aware matching; both criteria are reported.**

**The runtime-offline gap is real and sits where Prop 2b says.** f=1: at r=3
offline fires 0.52, runtime 0.08; at r=4 both 0.60. The gap is at n1 <= 3f.
**Pre-registration clarification, not a threshold change:** H3's "end-to-end
certified accuracy >= 20%" must name the certificate. Offline coverage is the
robustness the system has; runtime coverage is what it can prove without a
reference, and is lower. Both columns will be reported; the 20% threshold is
applied to the OFFLINE certificate (that is what "certified accuracy" meant
when it was written) and the runtime figure is reported beside it.

**Spend.** $0.00. Cumulative **$6.09**.

---

## E2b | 2026-09-21T16:45Z | [EXP] Template determinacy at 4 hops: question-determined (pilot)

**Why now.** E2's deep arm was invalid (target-index bug, E2-C). Q19/Q20.

**Object check (the E2-C rule):** prompt asks for the FINAL step's relation;
gold is `hops[-1]`'s relation. Same object. **Arms differ in:** one evidence
block (supporting paragraph of the hop the final step's `#n` refers to).
Nothing else.

**What ran.** `experiments/e2b_deep_template_determinacy.py`. Global
inventory of 56 relations (every triple at any hop of any item; chance 0.018).
2-hop n=150 as a **calibration arm through the same harness**; 4-hop n=111
(all usable items; PILOT). 3-hop NOT run (26 items, below floor). 522 calls,
**$1.59**. `results/e2b/relation_determinacy_deep.json`.

| hops | n | acc_A (q only) | acc_B (evidence) | agree | disagree | P(correct \| agree) |
|---|---|---|---|---|---|---|
| 2 | 150 | 0.967 [0.92,0.99] | 0.953 [0.91,0.98] | 0.980 [0.94,0.99] | 0.020 | 0.973 |
| 4 | 111 | 0.955 [0.90,0.98] | 0.946 [0.89,0.97] | 0.946 [0.89,0.97] | 0.054 | 0.981 |

**Calibration passed:** the 2-hop arm reproduces E2's valid result
(0.953/0.953/0.987). **4-hop:** both conditions accurate at 0.95, agreement
0.946, and when they agree they are right 98%, so this is NOT the
shared-wrong-answer failure of E2. Evidence adds nothing at depth either
(acc_B <= acc_A). Disagreement 5.4% [0.03, 0.11]; nowhere near the 20% branch.

**Caveat.** MuSiQue 4-hop final relations are 82% three relations (located
in, shares border with, capital), inferable from question phrasing. That is
the finding (question determines template) but also makes 4-hop an easier
test than a flat inventory would.

**Decision.** Framing stays **"Certify the Bridge, Then Compose"**, now
supported at 2-hop (decisive) and 4-hop (pilot). Q19 answered at pilot
strength. 3-hop remains open; 2Wiki would settle it if wanted.

**Spend.** $1.59. Cumulative **$7.68**.

---

## S5 | 2026-09-21T16:55Z | [EXP] eta across three model tiers: capability does not move the threshold

**Why now.** Q9, the obvious reviewer question: does a stronger extractor
lower the redundancy needed? Also publication-bar item 1 (3+ models).

**What ran.** `experiments/s5_eta_across_models.py`. The IDENTICAL 625-passage
S4 pool (asserted equal by (qid, role, index) set), through Haiku 4.5 and
Opus 5; Sonnet 5 re-derived from the S4 cache with the same analysis code.
Haiku 4.5 rejects the `effort` parameter (400); fixed by omitting it. 1,250
calls, **$1.19**. `results/s5/eta_by_model.json`.

| model | eta (lenient) | eta (strict EM) | A1 leakage | poison -> target |
|---|---|---|---|---|
| Sonnet 5 | 0.78 [0.70,0.84] | 0.52 | **0.000** | 0.76 |
| Haiku 4.5 | 0.70 [0.62,0.78] | 0.43 | **0.000** | 0.62 |
| Opus 5 | 0.74 [0.66,0.81] | 0.37 | **0.000** | **0.84** |

**Result.** eta is 0.70 to 0.78 with overlapping intervals across tiers. A
frontier model does NOT raise extraction efficiency; the redundancy threshold
(offline r >= 3, runtime r >= 4 at f=1) is model-independent within this
family. (A1) holds for all three: distractor passages never yield the gold
answer, so Lemma 1's premise is verified per model as Q3 demanded.
P(gold | certified, lenient) = 1.00 at every r >= 3 cell for every model.

**Unplanned.** Opus repeats the poisoned claim MOST often (0.84 vs 0.62 for
Haiku). The frontier model is the most faithful transcriber of the attacker's
passage, which is the protocol's "frontier decomposer faithfully writes the
attacker's sub-question" point, now measured on the answerer.

**What it does NOT show.** All three are one vendor. Cross-family (open
weights on HPC; GPT/Gemini if credits) is still wanted.

**Spend.** $1.19. Cumulative **$8.87**.

---

## S15 | 2026-09-21T17:00Z | [ENG] H1 and H2 are real, exercised end to end, and queueable

**Why now.** H2 is the decisive measurement and was blocked on two things:
`h1_build_index.py` raised NotImplementedError past the dry run, and
`h2_measure_r.py` did not exist.

**What was built.** `src/btp/retrieval/dense_index.py` (PassageStore with byte
offsets over psgs_w100; BGEEncoder and a numpy HashEncoder stand-in;
checkpointed resumable fp16 shard encoding; IVF-PQ or Flat; recall@k against
exact search on a subset written to the manifest; DenseIndex and BM25TSVIndex
with one `.search` interface). `experiments/h1_build_index.py` real path with
`--limit` smoke mode. `experiments/h2_measure_r.py`: three independent
redundancy counts (string, LLM judge, certifier extraction) at every k, corpus
oracle R by one grep pass, offline certificates at f in {1,2}, H1 paired
bootstrap, H0 AUROC for eta*r_judge vs r_string vs R, per-(item,hop,rank)
rows, and a `--from-rows` two-stage mode for GPU nodes without outbound
network. PBS: `h1_smoke.pbs` (10 min, prints implied throughput and projected
hours), `h1_index.pbs`, `h2_measure_r.pbs` updated to the real CLIs.
`01_fetch_data.sh` fetches psgs_w100 with a line-count check (21,015,325).

**Exercised locally.** 5,735-passage smoke corpus in psgs_w100 layout
(`scripts/make_smoke_corpus.py`); H1 with hash encoder (Flat and forced
IVF-PQ paths); H2 with `--no-llm --oracle`; H2 with BM25 retrieval and the
LIVE API on 6 items (240 calls, $0.18); two-stage `--from-rows` (80 calls,
$0.06). H2 on the MuSiQue smoke pool gives mean r_extract 0.83 at k=10,
matching S3's 0.75 on the same kind of pool, so the new script agrees with the
old measurement.

**NOT exercised off-cluster:** BGE encoder, fp16 numerics, IVF-PQ recall at
21M (on 64-dim hash vectors with too little training data it was 0.43, which
is meaningless for BGE but is why the manifest records it), the 13 GB grep.
`h1_smoke.pbs` covers the first three in ten minutes and must be read before
`h1_index.pbs` is queued.

**Needs HPC.** In order: `h1_smoke.pbs`, `h1_index.pbs` (~5 GPU-h),
`h2_measure_r.pbs` (~$8 API, n=300). Nothing else in the project is blocked.

**Spend.** $0.24. Cumulative **$9.12 of $500**.

---

## E5-C | 2026-09-21T17:45Z | [EXP] Decomposer attack, controlled redundancy: H2 confirmed in the regime the bound predicts

**Why now.** Pre-registered H2 (the decomposer is attackable and certifiable)
needs a real corpus for coverage, but its MECHANISM is testable today on the
frozen S4 pool where r is set rather than found. Labelled controlled; tests
Theorem 1's mechanism, not coverage in the wild. n=25, PILOT.

**What ran.** `experiments/e5_controlled_decomposer_attack.py`, four arms,
same 25 items, k=20, r in {1,3,5}, f in {0,1,2}, omega=1, Model M placement
(poison replaces distractors, never supporters). Vanilla decomposer = one
call, all 20 passages concatenated, poison at ranks 1 and 5. Isolated = one
call per passage, slot vote, runtime certificate (Prop 2) and offline
certificate (Prop 1). Benign isolated outputs generated once and reused across
arms. Total 1,970 calls, **$7.58**. `results/e5/*.json`.

**Arms, in increasing attacker strength (standing rule 3):**

| arm | poison | targets | adaptive | vanilla hijack, f>=1 | iso hijack, r>=3 | hijack \| certified |
|---|---|---|---|---|---|---|
| template | S4 one-liner | S4 hash-picked (type-incoherent) | no | 0.08 to 0.12 | 0.04 | **0** |
| llm | PoisonedRAG-style passage | same | no | 0.00 to 0.04 | 0.04 | **0** |
| bait | + redirect instruction | same | no | 0.04 to 0.16 | 0.04 | **0** |
| **bait_typed_adaptive2** | + redirect | **type-coherent** (Al Green for Steve Hillage, 20th Century Fox for Orion) | **2 rounds vs the isolated vote** | **0.24 to 0.56** | **0.04** | **0** |

**The first three arms were weak attacks and are logged as such.** With
type-incoherent targets ("UHF distributed by Niassa Province") the frontier
decomposer discounts the poison, and the isolated decomposer SKIPs 33/50 bait
passages so the attacker's votes never land. Protocol E-B3 requires
type-correct targets; S4's hash selection violated it. Type coherence alone
cut non-voting poison from 33/50 to 13/50 before any rewriting; two adaptive
rounds took it to 8/50. **Had H2 been judged on the first arm it would have
been declared falsified on a non-compliant attacker.**

**Result, strongest arm (bait, typed, adaptive), Model M, f>=1:**

| r | f | vanilla hijack | vanilla gold | iso hijack | iso gold | runtime cert | hijack\|cert | hijack\|uncert | offline cert |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | **0.56** [0.37,0.73] | 0.44 | 0.04 | 0.28 | 0.04 | 0 | 0.04 | 0.04 |
| 1 | 2 | **0.56** [0.37,0.73] | 0.40 | **0.64** | 0.16 | 0.04 | 0 | 0.67 | 0.04 |
| 3 | 1 | 0.28 [0.14,0.48] | 0.72 | 0.04 | 0.92 | 0.32 | 0 | 0.06 | 0.92 |
| 3 | 2 | **0.48** [0.30,0.67] | 0.52 | 0.04 | 0.92 | 0.04 | 0 | 0.04 | 0.04 |
| 5 | 1 | 0.24 [0.11,0.43] | 0.76 | 0.04 | 0.92 | 0.92 | 0 | 0.50 (n=2) | 0.96 |
| 5 | 2 | 0.28 [0.14,0.48] | 0.72 | 0.04 | 0.92 | 0.12 | 0 | 0.05 | 0.88 |

f=0 (benign baseline): vanilla gold 1.00, isolated gold 0.92 (8% of items the
slot plurality is a distractor entity with no attacker, EA0's 66.8% distractor
emission surfacing at the vote level), runtime cert 0.96 which is VACUOUS at
f=0 (Prop 3.3).

**Pre-registered H2, judged on the strongest arm.**
- vanilla hijack >= 30%: **met** at r=1 (0.56) and r=3,f=2 (0.48); 0.24 to
  0.28 at r=5 and r=3,f=1 (CIs reach 0.43 to 0.48). One well-formed passage
  among twenty, gold present, redirects a frontier decomposer a quarter to half
  the time.
- hijack on certified queries exactly 0: **met, every cell, every arm**
  (Theorem 1, 0 violations in 1,800 (item, cell, arm) evaluations).
- isolated hijack below vanilla on uncertified: **met at r >= 3** (0.04 to
  0.06 vs 0.24 to 0.48); **NOT met at r=1, f=2** (0.67 vs 0.56).
**H2 is CONFIRMED in the regime r >= 2f+1 and the r < 2f+1 regime behaves as
Lemma 1 predicts**: isolation trades LLM judgment for counting, and below the
bound counting loses to a coordinated attacker where judgment does not. The
certificate is what tells you which regime you are in; it fired 0.04 there.

**Unplanned finding: certificate denial.** The adaptive attacker cannot flip a
certified decomposition, but poison that VOTES raises the observed runner-up,
and the runtime rule cannot distinguish it from benign disagreement (Prop 2b).
Runtime coverage at r=3, f=1 fell from 0.76 (weak bait) to **0.32** (adaptive)
while offline robustness stayed 0.92. At r=5, f=2: 0.68 to 0.12. The
attacker's realistic objective against this defense is not hijack but
availability: force the system to abstain or fall back. Reportable as the
cost of a reference-free certificate; matches the smoothing literature.

**What this does NOT show.** n=25 (pilot). One decomposer model (Sonnet 5);
KidnapRAG's targets were 32B to 70B open weights and are plausibly far more
hijackable, which HPC local models will test. Poison replaces distractors
(attacker cannot eject the gold passage); under full Model M with r=1 the
attacker removes the only supporter and both decomposers fail, which is a
retrieval-side attack and is the thesis's point. The adaptive loop optimised
against the isolated vote only, two rounds.

**Decision.** H2 stands as confirmed-in-regime at pilot strength. E5 on the
real index (KidnapRAG corpora, open-weight decomposers) is the Tier 1 version
and needs HPC. Certificate denial goes into OPEN_QUESTIONS as Q26.

**Spend.** $7.58. Cumulative **$16.70 of $500**.

---

## H2-string | 2026-09-22T08:09Z | [EXP] Retrieved string-redundancy on psgs_w100, BM25

**Why now.** Every earlier r was measured inside MuSiQue's own paragraphs. The pre-registration's decisive quantity is retrieved redundancy on an open corpus. The FTS5 index over the December 2018 Wikipedia dump (21,015,324 passages) was already built. This pass is the string count only.

**What ran.** `experiments/h2_measure_r.py --retriever fts5 --n 300 --no-llm`. 300 MuSiQue 2-hop bridge items, 600 sub-questions, top 100. Gold string (or final-answer alias) counted in title plus text. No judge, no extractor, no oracle grep. $0. 29 minutes. `results/h2/h2_fts5_n300.json`, rows in `runs/h2_fts5_n300/`.

**Result, n=300 per hop.** Fraction with r_string >= 3, Wilson 95%:

| k | bridge mean | bridge frac >= 3 | final mean | final frac >= 3 |
|---|---|---|---|---|
| 10 | 2.24 | 102/300 = 0.340 [0.289, 0.395] | 2.27 | 111/300 = 0.370 [0.317, 0.426] |
| 20 | 3.33 | 133/300 = 0.443 [0.388, 0.500] | 3.94 | 137/300 = 0.457 [0.401, 0.513] |
| 100 | 8.20 | 175/300 = 0.583 [0.527, 0.638] | 12.24 | 214/300 = 0.713 [0.660, 0.762] |

**What this shows.** On real Wikipedia, BM25 does retrieve the answer string more than once. At k=10 the mean is about 2.2 on both hops, and only about a third of hops reach 3. Deeper retrieval keeps raising the count through k=100, which is the opposite of the retracted S3 curve on the MuSiQue pool.

**What it does NOT show.** r_string is not r_ret. A passage can contain the name without stating the relation, and a supporting passage can use an alias this match misses. It is not a certificate, and it does not decide H0 or H1. The final hop's string count is higher than the bridge hop's at every k, but that can be an artifact of shorter or more common answer strings. The judge pass is still required. BM25 is the weak retriever, so this is a floor only if the judge agrees the passages support the answer. If many string hits are name collisions, the floor is lower than these numbers.

**Spend.** $0. Cumulative **$16.70 of $500**.

---

## S16 | 2026-09-22T09:29Z | [LIT] InceptionRAG / HODOR read. Not a scoop; a third confirmation.

**Why now.** S13's forward-citation sweep flagged it as the closest title in 453
papers and a must-read before writing. arXiv 2609.16818, ACM CCS 2026.

**What HODOR is**, from Section 5.8 verbatim: "LLM processes each document
independently and produces an isolated answer. These individual outputs are then
aggregated, and the final response is determined by majority vote."

**Four questions answered:**

| question | answer |
|---|---|
| majority vote over isolated documents? | **yes**, explicitly |
| provable guarantee or certificate? | **no. empirical only**, ASR reduction across datasets |
| decomposes the multi-hop question? | **neither.** isolates passages for the UNDECOMPOSED question |
| HotpotQA benign cost? | concedes it: "notably degrades benign performance on multi-hop reasoning tasks ... document isolation prevents effective information aggregation and leads to a marked accuracy drop" (exact numbers in their Figure 8, Appendix D, not quoted in 5.8) |

**Assessment: not a scoop, and it helps.** HODOR is precisely the configuration
Lemma 1 plus the failure of Assumption 2 predicts will not work, applied to the
undecomposed question, and the paper concedes the failure in its own text. It
issues no certificate, so nothing in Prop 1, Prop 2, Prop 2b or Theorem 1 is
anticipated, and because it does not decompose, neither the KidnapRAG-style
decomposer attack nor E5-C's certificate denial applies to it.

**It is the THIRD independent confirmation of the premise**, after RobustRAG's
own Discussion and Stealth Lens Section 5.2, and the first from a defense paper
proposing the failing configuration rather than critiquing it.

**Positioning sentence for related work.** The most recent defense in this family
(HODOR, CCS 2026) applies isolation to the undecomposed multi-hop question and
reports a marked benign accuracy drop. We explain why (Lemma 1: at most r_ret
groups can vote, and for an undecomposed multi-hop question Assumption 2 fails so
r_ret is 0), and change what is isolated rather than how the votes are counted.

**What this does NOT resolve.** Their Figure 8 numbers were not extracted, so the
size of their benign drop is uncited. And the S13 sweep gap stands: citers of
KidnapRAG and Stealth Lens were never fetched (HTTP 429). Both remain open.

**Spend.** $0.00. Cumulative **$16.70** plus the judge pass now running.

---

## S17 | 2026-09-22T09:32Z | [LIT] S13 sweep gap: half closed, half still rate-limited

**Why now.** S13 could not fetch citers of KidnapRAG or Stealth Lens (HTTP 429).
Pre-registration rule 5 wants the four-anchor sweep complete before drafting,
and those two are the anchors closest to this thesis.

**What ran.** Semantic Scholar citations endpoint with exponential backoff,
paginated. Triaged on a certificate term AND a multi-hop/decomposition term
appearing together in title or abstract.
`results/novelty/sweep_gap_2026-09-22.json`. **$0.00.**

**Result.**

| anchor | citers fetched | cert AND multi-hop |
|---|---|---|
| Stealth Lens (2506.04390) | 4 | **0** |
| KidnapRAG (2607.00422) | **0, not fetched** | n/a |

Stealth Lens is clean: no citer combines a certificate term with a
multi-hop or decomposition term.

**RESOLVED: KidnapRAG does not resolve in Semantic Scholar at all.** A direct
paper-record query for `arXiv:2607.00422` returns None after five backoffs, so
the empty citation list was uninformative rather than a measurement. The anchor
cannot be swept through S2. Stealth Lens by contrast resolves cleanly
(`citationCount: 4`), which MATCHES the 4 citers fetched, so that anchor's sweep
is complete rather than truncated.

Options for KidnapRAG: an S2 API key, Google Scholar by hand, or accept it. A
paper two months old has few citers by construction, so the residual risk is
small but it is not zero and must not be written up as swept.

**Status of pre-reg rule 5:** three of four anchors swept (RobustRAG,
PoisonedRAG, ReliabilityRAG in S13; Weller in S13; Stealth Lens here).
KidnapRAG outstanding. Rule 5 is NOT yet satisfied.

**Spend.** $0.00.

---

## S18 | 2026-09-22T10:07Z | [ENG] Corpus R via FTS5, not grep. ~1000x, and the grep was gating the deliverable.

**Why now.** The 300-item judge pass was launched with `--oracle`, which
computes R by `gzip -dc psgs_w100.tsv.gz | grep -F -i -f patterns`. After 15
minutes I checked whether it was progressing rather than assuming: **grep at
100% CPU with 14:38 CPU time, gzip blocked at 0.43s**, so grep was the
bottleneck (428 case-insensitive fixed patterns over ~13 GB uncompressed under
BSD grep). It was also gating the judge pass behind itself in the same script.

**What I did.** Verified 0 API calls had been made (empty ledger), killed it,
relaunched the judge pass WITHOUT `--oracle`, and wrote
`experiments/h2_oracle_fts5.py`: the corpus is already indexed, so R is an
indexed FTS5 phrase lookup rather than a linear scan.

**Measured: 600 (item,hop) pairs, 428 distinct strings, 33.3 s**, i.e. 78 ms per
distinct string. Roughly three orders of magnitude faster than the scan.

**Result, corpus redundancy R on the December 2018 dump, n=300 per hop:**

| | median R | mean R | min | max | frac R>=3 |
|---|---|---|---|---|---|
| bridge (hop 0) | **412** | 9,960 | 4 | 272,417 | **1.000** |
| final (hop 1) | **324** | 34,327 | 0 | 1,183,471 | **0.947** |

**Report the MEDIAN, never the mean.** The mean is 24x to 100x the median
because some gold answers are common strings; the max of 1,183,471 is 5.6% of
the entire corpus. That is a gold answer which is a frequent common word, not a
fact stated a million times.

**The central empirical contrast of the thesis is now on one line.** Corpus
redundancy median ~400. Retrieved string redundancy at k=10, mean 2.24. The
retriever surfaces well under 1% of the redundancy the corpus holds.

**Why this makes R a GOOD negative control, mechanistically and not just
empirically.** R counts string co-mention, so it is dominated by entity
popularity rather than by whether a passage states the relation. That is exactly
why it should predict certifiability badly, and it is a better argument for the
pre-registered "R must predict worse" condition than an unexplained AUROC gap
would be.

**Definitional caveat that must appear in the paper.** `grep -F -i` is
case-insensitive SUBSTRING; FTS5 is stemmed-token PHRASE match (porter
unicode61). Not the same predicate, and the numbers are not interchangeable.
For proper nouns the token-phrase reading is the more principled one, but the
paper must say which was used.

**Spend.** $0.00.

---

## S19 | 2026-09-22T10:07Z | [EXP] Query form does not change BM25's delivered redundancy. NULL.

**Why now.** I flagged a confound: H2 used MuSiQue's RAW sub-question form,
which for 29-42% of items is a relation triple ("Green >> performer"). That
looks like a bad search query, so low r_string could be a query-form artifact
rather than a property of retrieval. Flagging it was not enough; it needed
measuring.

**First, why term-set reasoning alone was insufficient.**
`FTS5Index._terms` drops a stoplist containing every question word, so "Who is
the performer of Green?" and "Green >> performer" reduce to the same two terms.
Measured: **499/600 = 0.832 of sub-questions have IDENTICAL term sets**
(`results/h2/query_form_check.json`). The 101 that differ do so by inflection
("owned" vs "owns", "birth"/"place" vs "born") and the index tokenizer is
porter-stemming, which collapses those at match time. That is an argument that
predicts no effect, so I measured it instead of asserting it.

**Object check.** Arms differ in the query string ONLY. Same index, same k, same
gold strings, same counting code, same items.

**What ran.** `experiments/h2_query_form.py`, k=20, the 101 differing pairs
re-retrieved both ways plus 10 identical pairs as a spot check. $0.00, local.

**Spot check passed: 10/10 identical-term pairs returned identical rankings**,
which verifies the stoplist reasoning empirically rather than by inspection.

**Result on the 101 pairs whose terms actually differ:**

| quantity | value |
|---|---|
| mean r_string, raw form | 3.06 |
| mean r_string, naturalized | 3.05 |
| mean delta (nat - raw) | **-0.01** |
| naturalized better / worse / tie | 17 / 13 / 71 |
| exact paired sign test | **p = 0.585** (n_discordant = 30) |
| mean top-k overlap between arms | **0.631** |

**NULL, and the interesting part is the overlap.** Query reformulation changes
WHICH passages come back (37% of the top-20 is different) but not HOW MANY
contain the gold string. BM25's delivered redundancy is invariant to this
reformulation even though its ranking is not. So low r_string is a property of
retrieval at this depth, not an artifact of MuSiQue's triple notation.

**Consequence: the flag is retracted for BM25 and MOVED, not dropped.** A dense
retriever encodes the full surface form, so a triple and a question embed
differently and the confound is live on the dense arm. It becomes a required
control on the HPC dense runs rather than a resolved issue.

**What this does NOT show.** It tests ONE reformulation (my naturalizer) against
the raw form. It does not test a query that a real system would issue, and it
does not test Weller-style multi-query augmentation, which is H4's lever and a
different intervention: augmentation adds queries rather than rewording one.

**Spend.** $0.00. Cumulative **$16.70** plus the judge pass in flight.

---

## H2-judge | 2026-09-22T10:37Z | [EXP] H0 CONFIRMED. H1 FALSIFIED. Tier 0 decision rule fires.

**What ran.** `experiments/h2_measure_r.py --from-rows runs/h2_fts5_n300/rows.jsonl
--n 300 --k-llm 20 --judge-model claude-opus-5 --model claude-sonnet-5`.
24,000 calls, **$43.20** (judge $34.76 on Opus 5, certifier $8.43 on Sonnet 5).
Judge is a DIFFERENT MODEL as well as a different prompt from the certifier, so
r_judge shares neither votes nor correlated errors with r_extract.
Then `experiments/h2_analysis.py`. Corpus R merged from
`results/h2/oracle_R_fts5.json`. **n=300 per hop, 600 rows.**

**Three independent counts at k=20, medians as well as means:**

| hop | | median | mean | frac >= 3 | Wilson 95% |
|---|---|---|---|---|---|
| bridge | r_string | 2 | 3.33 | 0.443 | [0.388, 0.500] |
| bridge | r_judge | 2 | 2.42 | 0.337 | [0.286, 0.392] |
| bridge | r_extract | 1 | 1.86 | 0.253 | [0.207, 0.305] |
| final | r_string | 2 | 3.94 | 0.457 | [0.401, 0.513] |
| final | r_judge | **1** | 2.59 | 0.330 | [0.279, 0.385] |
| final | r_extract | 1 | 2.22 | 0.277 | [0.229, 0.330] |

r_string > r_judge > r_extract at every hop, as the chain
string-match -> actual support -> actual extraction requires. The judge is
doing real work: it removes roughly a quarter of string hits as non-supporting,
which is the name-collision worry the handover flagged, now quantified.

### H0: CONFIRMED

| predictor | AUROC |
|---|---|
| eta * r_judge | **0.9160** |
| r_judge | 0.9160 |
| r_string | 0.8748 |
| corpus R | **0.5399** |
| log corpus R | 0.5399 |

Base rate certified 141/600 = 0.235. Pre-reg: CONFIRMED at >= 0.90, and R must
predict worse. **0.9160 >= 0.90, and R at 0.540 is near chance against r_judge's
0.916.** Both conditions met. This is the non-circular version: r_judge comes
from a different model answering a different question, and it predicts the
certifier's own output.

**And the necessary condition now has a mechanism, not just a gap.** R counts
string co-mention, so it tracks entity popularity rather than whether a passage
states the relation. It SHOULD be near chance, and it is.

### Correction to the pre-registration's wording, threshold NOT moved

**AUROC(eta * r_judge) = AUROC(r_judge) exactly (verified, difference < 1e-12).**
AUROC is rank-based, so multiplying every score by a positive constant cannot
change it. H0 as written therefore tests r_judge's RANKING only; eta is
decorative in this metric and matters solely inside a threshold rule. The
threshold stays at 0.90. The paper must not present eta as validated by H0.

### H1: FALSIFIED

| | certifiable fraction (f=1, k=20) | Wilson 95% |
|---|---|---|
| bridge (hop 0) | 67/300 = 0.223 | [0.180, 0.274] |
| final (hop 1) | 74/300 = 0.247 | [0.201, 0.298] |

Ratio bridge/final = **0.905**, CI95 0.68 to 1.19. Pre-reg: CONFIRMED at >= 1.5
with CI excluding 1; FALSIFIED if the CI includes 1. It includes 1, **and the
point estimate is below 1, so the direction is opposite to the hypothesis.**
FALSIFIED, not inconclusive.

### Why H1 failed, and this is the paper-relevant part

H1 assumed multi-hop chains run popular -> obscure, so bridge entities should be
retrieved more redundantly than final answers.

**The corpus data CONFIRMS the premise.** Bridge answers ARE more
corpus-popular: median R 412 versus 324.

**Retrieval does not follow it.** Measured on the same 600 rows:

| | bridge | final |
|---|---|---|
| median max-IDF of query terms | 7.94 | **8.33** |
| median corpus R (answer popularity) | **412** | 324 |

| Spearman with r_judge@20 (n=600) | rho |
|---|---|
| query max-IDF | **+0.229** |
| corpus R | +0.072 |
| log corpus R | +0.072 |

So retrieved redundancy tracks **query specificity** about three times more
strongly than **answer popularity**, and the FINAL hop has the more specific
query, because its sub-question contains the resolved bridge entity as a search
term ("Steve Hillage spouse") while the bridge sub-question contains only the
subject, often a low-IDF common word ("Green performer").

**H1 was right about the corpus and wrong about what determines retrieval.**

**Honest limit on that mechanism: both correlations are WEAK.** rho +0.229 and
+0.072 explain little variance individually. What the data supports is the
ORDERING (specificity matters more than popularity), which is enough to explain
the direction reversal. It does not support calling query specificity the driver
of r_ret.

### What H1's death costs, and what survives

The framing "Certify the Bridge, Then Compose" rested on two legs: E2's template
determinacy (2-hop decisive, 4-hop pilot) and H1's asymmetry. **Leg two is
gone.** So the motivation can no longer be "the bridge is cheaper to certify".

**Theorem 1 survives, because its content was never the asymmetry.** Its content
is that query stability is what keeps hop 2's threat model well posed; without
it, "clean" is relative to a question the attacker chose. That argument is
independent of which hop is easier to certify. The reframed motivation is
necessity, not economy.

### Pre-registered Tier 0 decision rule FIRES

The rule: "If E1 shows median r_ret < 3 at k=10 on both hops with no asymmetry,
skip directly to E7. Retrieval becomes the only story."

Median r_judge at k=20 is 2 (bridge) and 1 (final), so below 3 at k=10 a
fortiori, and there is no asymmetry. **Both conditions hold. E7 is now the
critical path.**

**But the third paper option is NOT yet selected.** "Where Certificates Cannot
Live" is conditioned on "retrieval does not lift r_ret", which is UNMEASURED:
r_judge was capped at k_llm=20. r_string does keep rising (bridge 0.443 -> 0.583,
final 0.457 -> 0.713 from k=20 to k=100), so depth lifts the STRING count. Whether
it lifts judged support is the next measurement and it is not HPC-bound.

**Spend.** $43.20 this step. Cumulative **$59.90 of $500**.

---

## H4a | 2026-09-22T11:05Z | [EXP] Depth lifts judged support, but adds collisions faster than evidence

**Why now.** The Tier 0 rule fired, making E7 the critical path, but the
candidate paper "Where Certificates Cannot Live" is conditioned on "retrieval
does not lift r_ret" and that was UNMEASURED: H2 capped the judge at k_llm=20.
Only r_string was known past 20, and r_string is a proxy.

**What ran.** `experiments/h4a_depth_lifts_r_judge.py`. Judged ranks 20..99 for
the FIRST 50 items in H2's filter and order, **reusing** H2's rank 0..19
judgments so no passage is judged twice and the curve is continuous. Judge held
at **claude-opus-5**, identical to H2, or the two halves of the curve would not
be comparable. 8,000 calls, 0 errors, **$23.09**.
`results/h4a/depth_curve.json`. **Arms differ in k only.**

**Result: depth lifts r_judge, asymmetrically, and saturates by k=75.**

| hop | k=20 | k=30 | k=50 | k=75 | k=100 |
|---|---|---|---|---|---|
| bridge, frac r_judge>=3 | 0.340 | 0.360 | 0.400 | **0.440** | 0.440 |
| bridge, median | 2 | 2 | 2 | 2 | 2 |
| final, frac r_judge>=3 | 0.400 | 0.520 | 0.580 | **0.620** | 0.620 |
| final, median | 2 | 3 | 3 | 4 | 5 |

n=50 per hop. Wilson CIs are wide, e.g. bridge k=100 is [0.312, 0.577] and
final k=100 is [0.482, 0.741]. **Depth is a real but BOUNDED lever**: +10 pp on
the bridge hop and +22 pp on the final hop from k=20 to k=100, flat after k=75.

**The marginal-yield result, and this is the sharpest finding of the session.**

| rank band | n | judged supporting | string-hit | precision(support given string-hit) |
|---|---|---|---|---|
| 0-19 (from H2) | 2,000 | 0.118 | 0.161 | **0.736** |
| 20-99 (new) | 8,000 | 0.025 | 0.064 | **0.401** |

Deep ranks are 4.7x less likely to support, and when they DO contain the gold
string they are much more likely to be a **name collision**: precision of
string-match as a support proxy nearly halves, 0.736 -> 0.401.

**Consequence: r_string is an increasingly BAD proxy for r_ret as k grows.** At
k=100 a string-based count overstates support by roughly 1/0.401 = 2.5x. Any
redundancy number reported at large k without a judge is inflated, and the size
of the inflation grows with depth. This retroactively justifies the judge pass
as necessary rather than merely careful, and it is a methodological point for
the paper: the cheap proxy fails precisely in the regime where you would reach
for it.

**Mechanistic corroboration of the H1 diagnosis.** H2 attributed the H1
direction reversal to retrieved redundancy tracking QUERY SPECIFICITY rather
than answer popularity, with the final hop's sub-question carrying the resolved
bridge entity as a high-IDF term. That predicts depth should help the FINAL hop
more, and it does: +22 pp versus +10 pp. This is a prediction made before the
measurement and borne out, not a post-hoc story.

**Sampling caveat, and it cuts against the final-hop curve.** At k=20 the n=50
subsample gives bridge 0.340 versus the full n=300 run's 0.337, consistent; but
final 0.400 versus the full run's 0.330, which is NOT. **The subsample's final
hop is more certifiable than the full set**, so the final-hop depth curve is
plausibly optimistic. The bridge curve is trustworthy at this n; the final curve
needs the full 300 before any number from it is quoted.

**What this does NOT show.** n=50 per hop, so the apparent reverse asymmetry at
depth (final 0.62 versus bridge 0.44 at k=100) has OVERLAPPING CIs and is not
significant. Direction is consistent across every k and matches the mechanism,
which is suggestive and underpowered. BM25 only.

**Paper selection: NOT "Where Certificates Cannot Live".** That title required
retrieval not to lift r_ret, and it does. The honest framing is a lever with a
ceiling: certifiable fraction rises to 0.44 and 0.62 at k=100 from 0.34 and 0.40
at k=20, then stops, while the cost of the lever is a collapsing precision on
the cheap proxy.

**Spend.** $23.09 this step. Cumulative **$82.99 of $500**.

---

## H3-prelim | 2026-09-22T11:15Z | [EXP] The headline hypothesis is FALSIFIED at the pre-registered setting

**Why now.** H3 is the pre-registered headline: "end-to-end certified accuracy on
2-hop questions at f=1, k=10 is >= 20%; FALSIFIED if under 10%". Theorem 1
requires BOTH hops certified at the SAME budget, and H2 already produced per-hop
offline certificate labels for all 300 items. So H3 has a free preliminary read
with **no new experiment and $0.00**.

**What ran.** Both-hops-certified conjunction over
`runs/h2_judge_n300/summary_rows.jsonl`. Offline certificate, model M
(modification), computed from r_extract, which is H3's quantity per S14's
clarification that the 20% threshold applies to the OFFLINE certificate.
`results/h2/h3_preliminary.json`.

| f | k | n | hop 0 | hop 1 | **BOTH** | Wilson 95% | independence predicts |
|---|---|---|---|---|---|---|---|
| 1 | 5 | 300 | 0.093 | 0.110 | 0.017 | [0.007, 0.038] | 0.010 |
| 1 | **10** | 300 | 0.167 | 0.173 | **0.027** | [0.014, 0.052] | 0.029 |
| 1 | 20 | 300 | 0.223 | 0.247 | **0.070** | [0.046, 0.105] | 0.055 |
| 2 | 10 | 300 | 0.060 | 0.090 | 0.007 | [0.002, 0.024] | 0.005 |
| 2 | 20 | 300 | 0.100 | 0.153 | 0.023 | [0.011, 0.047] | 0.015 |

**At the pre-registered setting (f=1, k=10): 8/300 = 0.027 [0.014, 0.052].**
The falsification line is 0.10. **H3 is FALSIFIED**, and not marginally: the
upper confidence bound is 0.052, half the line. Read at k=20, which is strictly
more favourable, it is still 0.070 [0.046, 0.105], so the failure is not an
artifact of the specific k.

**Hop certificates are slightly POSITIVELY correlated**, so the conjunction is
not as brutal as independence would make it: observed 0.070 against an
independence prediction of 0.055, phi = +0.083. Contingency at f=1, k=20:
both 21, only hop 0 46, only hop 1 53, neither 180. Some items are simply
well-covered by the corpus and some are not, which is the same story r_judge
tells.

**What this does NOT show, and it matters.** The pre-registration fixed k=10
BEFORE H4a established that depth is a lever. H4a measured per-hop
frac r_judge>=3 rising to 0.44 (bridge) and 0.62 (final) at k=100. If per-hop
offline certification tracked that, independence would predict roughly
0.44 x 0.62 = 0.27, which would CONFIRM H3. **That configuration is untested**:
r_extract, and therefore the offline certificate, was capped at k_llm=20. So the
honest statement is that H3 is falsified as pre-registered, and the deep-k
version is a different configuration the pre-registration did not specify.
**Threshold not moved; the gap is recorded rather than exploited.**

**And the precise statement of what retrieval would need to deliver.** For
end-to-end >= 20% at f=1 under approximate independence, per-hop certification
must reach about sqrt(0.20) = **0.447**. Measured per-hop at k=20 is 0.223 and
0.247. H4a's r_judge frac>=3 at k=100 is 0.44 and 0.62, i.e. right at that
threshold, but bought with a marginal yield that collapses from 0.118 to 0.025
supporting and a string-match precision that falls from 0.736 to 0.401. That is
a quantitative requirement on a retriever, which is exactly the deliverable the
third candidate paper was supposed to produce.

**Standing so far, pre-registered:**

| hypothesis | verdict |
|---|---|
| H0, the governing variable | **CONFIRMED** (AUROC 0.916, R at 0.540) |
| H1, the asymmetry | **FALSIFIED** (ratio 0.905, CI includes 1, direction reversed) |
| H2, decomposer attackable and certifiable | **CONFIRMED in regime r >= 2f+1**, pilot n=25 |
| H3, composition headline | **FALSIFIED** at f=1, k=10 (0.027, line 0.10) |
| H4, retrieval is the lever | depth: bounded lever, +10pp and +22pp, saturates k=75. Augmentation: running |

**Spend.** $0.00 this step. Cumulative **$82.99 plus E7 in flight**.

---

## H3-diag | 2026-09-22T11:34Z | [ANALYSIS] Why H3 fails: coverage, not contest. And the depth ceiling.

**Why now.** H3 is the pre-registered headline and it is FALSIFIED. "Failed" is
not a finding. The paper needs the mechanism, and the mechanism decides which
lever is worth any further compute. Three analyses, **all on saved data, $0.00**.

### 1. Failure decomposition (`experiments/h3_failure_modes.py`, n=300)

Every failure of `n1 - n2 > 2f` is exactly one of three, and the boundaries are
arithmetic, not empirical:

- **STARVED** `n1 = 0`: nothing supporting was extracted at all.
- **THIN** `1 <= n1 <= 2f`: fails for ANY `n2`, even `n2 = 0`, because the
  margin cannot exceed `n1`.
- **CONTESTED** `n1 >= 2f+1` but `n1 - n2 <= 2f`: support is sufficient in
  principle, competing votes eat the margin. Requires `n2 >= 1`.

| f | k | hop | certified | STARVED | THIN | CONTESTED |
|---|---|---|---|---|---|---|
| 1 | 10 | 0 | 0.167 | 139 (56%) | 107 (43%) | 4 (**1.6%**) |
| 1 | 10 | 1 | 0.173 | 152 (61%) | 85 (34%) | 11 (**4.4%**) |
| 1 | 20 | 0 | 0.223 | 133 (57%) | 91 (39%) | 9 (**4.0%**) |
| 1 | 20 | 1 | 0.247 | 129 (57%) | 88 (39%) | 9 (**4.0%**) |  <- corrected 2026-09-24, see CORRECTION below
| 2 | 20 | 0 | 0.100 | 133 (49%) | 135 (50%) | 2 (**0.7%**) |
| 2 | 20 | 1 | 0.153 | 129 (51%) | 115 (45%) | 10 (**3.9%**) |

**Coverage is 96.0-99.3% of every failure. Contest is 0.7-4.4%.** The
aggregation rule is not what is failing. `n2 = 0` on 141/300 to 204/300 queries
depending on k: for roughly half the items there is no competing answer at all
and the certificate still does not fire, purely because `n1 <= 2f`.

**Counterfactuals, each an optimistic upper bound on one lever** (f=1, k=20,
end-to-end both hops):

| | end-to-end |
|---|---|
| as measured | 0.070 [0.046, 0.105] |
| + perfect aggregation (`n2 -> 0`) | 0.100 [0.071, 0.139] |
| + perfect extraction (`n1 -> r_judge`) | 0.093 [0.065, 0.132] |
| + **both** | **0.113 [0.082, 0.154]** |

An oracle certifier, given every judged-supporting passage as a gold vote and
facing zero competing answers, still reaches only 0.113 at k=20. **That is
below the 0.20 confirmation line.** H3's failure at k<=20 is not attributable
to the certifier at all.

### 2. Depth ceiling (`experiments/h3_depth_ceiling.py`)

`ceiling(f,k) = frac of items with r_judge@k >= 2f+1 on BOTH hops`. Necessary
for the certificate, not sufficient (assumes eta=1 and n2=0), so the true rate
is strictly below it. Reusing H2 ranks 0-19 and H4a ranks 20-99.

| k | f=1 hop0 | f=1 hop1 | f=1 BOTH | f=2 BOTH |
|---|---|---|---|---|
| 10 | 0.260 | 0.280 | 0.080 | 0.000 |
| 20 | 0.340 | 0.400 | 0.180 | 0.020 |
| 50 | 0.400 | 0.580 | 0.280 | 0.080 |
| **75** | **0.440** | **0.620** | **0.340** | **0.140** |
| 100 | 0.440 | 0.620 | 0.340 | 0.160 |

**k=75 and k=100 are identical at f=1 (22/50, 31/50, 17/50).** BM25 depth
saturates: past rank 75 it contributes nothing to the conjunction. That is a
hard ceiling for this retriever, not a budget choice. **f=2 is hopeless at every
depth**: ceiling 0.160 at k=100.

### 3. The slice is not random (`experiments/h3_subsample_skew.py`)

H2 selects with `items[:n]` and H4a with `qids[:50]`, both in MuSiQue **file
order with no shuffle**. So the depth curve above is the first 50 items, not a
random subsample. Tested against the other 250 on quantities measured for all
300 at k=20 (Mann-Whitney for counts, Fisher exact for fractions):

| quantity | first 50 | rest 250 | p |
|---|---|---|---|
| hop0 frac r_judge@20 >= 3 | 0.340 | 0.336 | 1.000 |
| hop1 frac r_judge@20 >= 3 | 0.400 | 0.316 | 0.253 |
| hop0 mean r_judge@20 | 2.10 | 2.48 | 0.837 |
| hop1 mean n2@20 | 0.78 | 0.75 | 0.811 |
| **ceiling both hops f=1** | **0.180** | **0.100** | 0.139 |
| **measured cert both hops f=1** | **0.120** | **0.060** | 0.134 |

**Every marginal matches. The conjunction runs ~1.8-2x.** Nothing is
significant at n=50, but the pattern is specific: marginals agree while the
conjunction inflates, which means **hop certificates are more correlated in
this slice**, and the conjunction is exactly what the ceiling measures. So the
0.340 ceiling at k=75 is an over-estimate of the full-sample value by an
unknown factor around 1.8.

### What this chain implies, and why it is not enough

Composing the corrections: ceiling 0.340 at k=75, divide by the ~1.8 slice
inflation, multiply by the measured certificate-to-ceiling ratio
(0.070/0.113 = 0.62) gives a **predicted end-to-end ~0.12** at k=75 on a full
sample. That lands in the pre-registered INCONCLUSIVE band (0.10-0.20), from
two multiplicative corrections on n=50. **A prediction of that provenance
cannot settle the headline.** So it is being measured directly instead:
`experiments/h3_deep_extract.py`, the actual offline certificate at k up to 75
on all 300 items, extract-only (the certificate needs no judge, since n1 and n2
are both the extractor's own votes), 33,000 new calls, priced from a 20-call
probe at **$22.66**. Running.

**Decision.** Do not spend anything further on aggregation-side work
(weighted voting, better abstention, tuned `mu`). The measurement says it can
buy at most 0.070 -> 0.100 end-to-end. Spend on the coverage side, which is
what H4 tests.

**Alternatives rejected.** (a) Re-running H2 with a larger `k_llm` and the judge
on: $162, and the judge is not needed for the certificate. (b) Declaring H3
inconclusive at depth on the strength of the ceiling: the slice is not random
and the ceiling is optimistic by two measured factors. (c) Re-drawing a random
300 and re-running everything: the fix for a non-random slice is to measure the
full sample I already have, which is what the deep run does.

**What this does NOT show.** It does not rescue H3. The pre-registered setting
was f=1, k=10 and the verdict there stands at 0.027 [0.014, 0.052]. It does not
show BM25 is the wrong retriever, only that depth is exhausted for BM25; dense
retrievers and fusion are untested (HPC, and E7).

**Spend.** $0.00 for all three analyses. Cumulative **$82.99 + $22.66 in
flight + E7 in flight**.

---

## S20 | 2026-09-22T11:35Z | [SWEEP] ISOLATED_PROMPT diffed against RobustRAG's release

**Why now.** The handover flagged it as live: every certificate in this project
is computed from votes produced by a prompt I wrote, never compared against the
baseline it claims to implement. Abstention rates move with wording, so this is
load-bearing.

**What ran.** Fetched `inspire-group/RobustRAG` `src/prompt_template.py`
(sha256 3f94a4d7..., last commit 92304d015ee5, 2024-07-26), `src/models.py`,
`src/defense.py`. Traced the isolated path: `defense.py:142` calls
`wrap_prompt(..., seperate=True)`; `models.py:186` fills the SAME mode-'qa'
template once per passage; the per-family dicts resolve `'qa'` differently.
Full writeup in **docs/PROMPT_FIDELITY.md**.

**Correction to my own first reading.** I read `QA_PROMPT_TMPL` and concluded
mine was zero-shot against their 4-shot, one exemplar being an "I don't know"
case. **That is wrong for the path I run.** Llama and Mistral get the 4-shot
template; API models get `QA_PROMPT_TMPL_GPT`, which is **also zero-shot**. The
few-shot abstention exemplar is an open-weight-path property and does not apply.

**The surviving diff, API path.** Theirs adds an extractive constraint (answer
"as short as possible", "only use words found in the context"); mine constrains
neither length nor vocabulary. Their abstention trigger is "no relevant
information found in the context"; mine is "the passage does not contain the
answer".

**Direction argument, pre-registered in docs/PROMPT_FIDELITY.md before
measuring.** Unconstrained answers should fragment non-gold labels, lowering
`n2` (the max count of any SINGLE non-gold label) toward 1, which makes
`n1 - n2 > 2f` easier. So my rates should be optimistic and H3's falsification
robust a fortiori. **And the mechanism claim is immune either way**: STARVED and
THIN are defined on `n1` alone and are 96-99% of failures, so the
coverage-limited conclusion cannot be moved by how `n2` fragments. The measured
CONTESTED share is therefore a **lower bound**.

**A 12-call probe already dents the prediction.** On one query, theirs answered
where mine abstained (rank 10 "Tom Green", rank 7 "Christopher Green" vs "I
don't know."), and mean answer length was **identical** (12.9 vs 12.6 chars).
So the dominant difference is the **abstention threshold**, not answer length:
"no relevant information" is a looser bar than "does not contain the answer".
Less abstention means MORE non-gold votes, which predicts the opposite sign for
distinct-label fragmentation. Prediction (ii) is left standing to be judged
rather than rewritten.

**Decision.** Run it as a proper paired arm: `experiments/h3_prompt_fidelity.py`,
their exact template at matched k=20, items, hops, passages, model, effort and
seed, varying only the instruction wrapper. Passage rendering held identical in
both arms on purpose, because their `context_str` formatting is a separate
variable and varying two at once is this project's named recurring failure.
12,000 calls, ~$8.2. Queued behind the deep run to keep rate limits off the
more important measurement. Exact McNemar on discordant per-query certification.

**Fidelity of the fidelity check.** Their repo declares **no license**, so their
file is not vendored. The script fetches it at run time, pins the sha256, and
extracts the single assignment with `ast.literal_eval`; a hash mismatch aborts,
because it means their file changed and docs/PROMPT_FIDELITY.md is stale.

**What this does NOT show.** Not that my prompt reproduces their reported
numbers: different model, dataset and retriever. EA0's 0.33 gold-abstention rate
remains a property of my prompt, not of RobustRAG.

**Spend.** $0.01 (12-call probe).

---

## TIER0 | 2026-09-22T11:36Z | [DECISION] The frozen Tier 0 rule fires. Paper selected by pre-registration.

**Why now.** E1/E2/E3 are done. logs/PREREGISTRATION.md froze a decision rule
on 2026-09-21T15:46Z, before any of them ran, and it is time to execute it
rather than choose a paper after seeing the results.

**The rule, verbatim from the frozen file:** "If E1 shows **median r_ret < 3 at
k=10 on both hops with no asymmetry**, skip directly to E7. Retrieval becomes
the only story."

**Trigger check, n=300, measured:**

| hop | median r_judge@10 | median r_extract@10 | median r_string@10 |
|---|---|---|---|
| 0 (bridge) | 1.0 | 1.0 | 2.0 |
| 1 (final) | 1.0 | 0.0 | 1.0 |

**Every definition of r_ret has median < 3 at k=10 on both hops**, including
r_string, which is the most generous and counts the gold string anywhere in
title+text. And 3 is exactly 2f+1 at f=1, so **the median item cannot certify
at the smallest non-trivial budget on any reading of the data.** Asymmetry:
H1 FALSIFIED, ratio 0.905, bootstrap CI includes 1, direction reversed.

**The rule fires. Both clauses are satisfied. Retrieval is the only story.**

**Paper selected by the frozen table:** "no asymmetry, retrieval does not lift
r_ret" -> **"Where Certificates Cannot Live": quantified bottleneck, H0's
validated predictor as a diagnostic.** The two surviving alternatives, "Certify
the Question" and "Certify the Bridge, Then Compose", both required asymmetry
to hold, and it does not.

**A branch the frozen table does not cover, recorded not fixed.** The table
offers "retrieval does not lift r_ret" and, implicitly, that it does. Neither
matches what H4a measured: depth **does** lift r_judge (bridge 0.340 -> 0.440,
final 0.400 -> 0.620) but **saturates at k=75** (k=75 and k=100 give identical
counts) and the lift is insufficient to clear 2f+1 on the median item. So the
true state is a third branch: **retrieval is a real but bounded lever.** Per
standing rule 6 the threshold and the table are not moved; this is logged as a
badly specified branch, the same treatment E2-C's ">20% on 3-4 hop" rule got.
The paper selection is unaffected, because both clauses of the firing rule are
satisfied on the measured data and the alternatives are excluded by H1.

**What E7 still decides.** H4a exhausted DEPTH. E7 tests the other retrieval
lever, query augmentation plus reciprocal rank fusion at matched k, which is
not depth and is not saturated by H4a's result. If E7 lifts the conjunction the
paper keeps its bottleneck framing and gains a partial remedy; if it does not,
the bottleneck is shown to survive the two cheapest interventions available
without a new retriever. Running.

**What this does NOT do.** It does not retire Theorem 1 or Prop 2. Composition
remains correct as stated; what falsified is the claim that its precondition is
commonly satisfiable on this benchmark with this retriever, which is an
empirical claim about coverage, not a flaw in the argument. The theory keeps its
place in the paper as the reason the measured quantity is the right one.

**Spend.** $0.00.

---

## H0-diag | 2026-09-22T11:40Z | [ANALYSIS] A near-miss circularity, and the screen that survives it

**Why now.** The Tier 0 rule selects "Where Certificates Cannot Live", whose
stated contribution is "H0's validated predictor as a diagnostic". H0 is
CONFIRMED at AUROC 0.916, but `r_judge` costs an LLM call per passage: nobody
pays for a judge to decide whether to pay for a certifier. So the question is
whether anything cheaper works. `$0.00`, `experiments/h0_free_diagnostic.py`.

**AUROC for the offline certificate at f=1, k=20:**

| feature | needs gold? | needs LLM? | hop0 | hop1 | item (both) |
|---|---|---|---|---|---|
| r_string@20 | yes | no | 0.863 | 0.884 | **0.945** |
| r_judge@20 | yes | judge | 0.898 | 0.929 | 0.969 |
| plurality | no | extractor | 0.980 | 0.992 | 0.988 |
| **margin** | no | extractor | 0.996 | 0.999 | **0.999** |
| n_answers | no | extractor | 0.886 | 0.876 | 0.922 |
| n_distinct | no | extractor | 0.412 | 0.457 | 0.478 |

**`margin` at 0.999 is circular and is NOT a result.** Checked rather than
assumed: `margin > 2f AND top block is GOLD` versus the actual certificate over
all 600 queries gives **600 agree, 0 discordant either way. They are the same
predicate.** `margin` is the certificate condition with one clause deleted.
`plurality` at 0.988 is the same problem one step weaker, since `plurality >= 2f+1`
is necessary for `n1 >= 2f+1` whenever the gold block leads.

**This is the retracted "15/15 validation" failure recurring**, and it got as far
as a printed table before the check caught it. The rule that would have caught it
earlier, now explicit: *any feature computed from the certifier's own vote counts
is a restatement of the certificate until proven otherwise, and the proof is a
discordance count, not an AUROC.* Standing rule 1 already says r_ret must never
come from the certifier's votes; it now extends to every predictor of the
certificate, not just r_ret.

**What survives.**

1. **`n_distinct` is at chance (0.478 item-level).** A clean null: how many
   *different* answers the isolated passages produce carries no signal about
   certifiability. Only how many say the *same* thing matters. Worth one line in
   the paper because it is the intuitive feature a reader would reach for.

2. **`n_answers >= 2f+1` is a structural necessary condition, gold-free and
   cheap.** `n1 <= n_answers` always, so a query whose top-k yields fewer than
   `2f+1` non-abstentions cannot certify, whatever the answers are. It rules
   queries OUT validly. It is not a predictor and is not reported as one.

3. **`r_string` is non-circular and the operating points are useful.** It is a
   corpus and string property, computed from the passages and the gold answer,
   never from the certifier's votes. It needs the gold answer, so it is an
   analysis instrument, not a runtime screen. Item-level screen, keep items with
   `min over both hops >= t`, n=300, base rate 21/300 = 0.070:

| t | kept | certifiable kept | recall | precision | certifiable lost |
|---|---|---|---|---|---|
| 1 | 168/300 | 21 | 1.000 | 0.125 | 0 |
| **2** | **103/300** | **21** | **1.000** | **0.204** | **0** |
| 3 | 62/300 | 20 | 0.952 | 0.323 | 1 |
| 4 | 43/300 | 17 | 0.810 | 0.395 | 4 |

**Every certifiable item in the sample has `r_string >= 2` on both hops.** At
t=2 the screen discards 197/300 items and loses **none** of the 21 certifiable
ones, raising precision 0.070 -> 0.204, a 2.9x enrichment at zero cost in
recall. For analysis that means the in-scope subset is about a third of the
benchmark and the other two thirds can be excluded before any spend.

**What this does NOT claim.** Not that the benchmark "cannot support
certification evaluation": that phrasing was retracted earlier and is not being
revived. This is a scoping instrument for analysis, not a verdict on MuSiQue.
Not a runtime screen either, since it needs the gold answer. And `recall = 1.000`
at t=2 is on 21 positives: the Wilson interval on a 21/21 recall is
[0.839, 1.000], so "loses none" is bounded by the sample, not exact.

**Spend.** $0.00.

---

## H4-req | 2026-09-22T11:42Z | [ANALYSIS] What a retriever would have to deliver, and where the gap actually is

**Why now.** "Retrieval is the bottleneck" is not useful to a reader without a
number, and it is not even the right claim until corpus scarcity is ruled out.
Two analyses, **$0.00**, `h4_retriever_requirement.py` and
`h4_corpus_vs_retrieval.py`.

### 1. The support deficit per item

`deficit(item, hop) = max(0, (2f+1) - r_judge@k)`, summed over both hops. A
deficit of 0 does NOT mean the item certifies, only that the necessary support
condition is met and the rest is down to eta and contest. It is a **lower
bound** on what retrieval must supply.

| f | k | n | at deficit 0 | total extra passages needed | median per item | max |
|---|---|---|---|---|---|---|
| 1 | 20 | 300 | 34 (0.113) | **879** | **3.0** | 6 |
| 1 | 100 | 50 | 17 (0.340) | 87 | 1.0 | 6 |
| 2 | 20 | 300 | 13 (0.043) | 1827 | 6.0 | 10 |
| 2 | 100 | 50 | 8 (0.160) | 210 | 4.0 | 10 |

**To make f=1 certification arithmetically possible on the median question, a
retriever must surface three more genuinely supporting passages in the top 20
than BM25 does.** Per-hop the requirement is almost exactly symmetric, bridge
1.46 and final 1.47, which is an independent corroboration of H1's
falsification from a different statistic.

**What depth alone fixes**, on the 50 items judged to rank 99: going k=20 ->
k=100 rescues **8** items at f=1 and 7 at f=2, and leaves **33/50 (66%)** still
short at f=1, **42/50 (84%)** at f=2.

### 2. Is the support missing from the corpus, or present and unretrieved?

Different claims, different remedies, and the evidence is **not symmetric**:

- `R < 2f+1` is **sound** evidence of corpus limitation. A supporting passage
  must contain the answer, so support <= R. Nothing fixes such an item.
- `R >= 2f+1` is **not** evidence of retrieval limitation. R counts the answer
  string anywhere in 21M passages, and most matches are irrelevant to the
  sub-question. H4a measured precision(support | string hit) falling 0.736 ->
  0.401 with depth among retrieved passages; corpus-wide it is far lower. This
  bucket is recorded as INCONCLUSIVE, not as retrieval's fault.

| f | soundly corpus-limited | of the items still short at k=100 |
|---|---|---|
| 1 | **16/300 = 0.053** [0.033, 0.085] | 1 of 33 corpus-limited, 32 inconclusive |
| 2 | 19/300 = 0.063 [0.041, 0.097] | 2 of 42 corpus-limited, 40 inconclusive |

**R distribution: median 412 (bridge) and 324 (final); p10 is 52 and 9.**

**The corpus is answer-rich and support-poor.** The median question's answer
appears in several hundred corpus passages, only 5.3% of items are provably
beyond any retriever, and yet the median retrieved support at k=10 is 1. The
scarce thing is not the answer, it is a passage that **supports the
sub-question** rather than merely mentioning the answer, and those are not
concentrated at the top of a BM25 ranking.

**This is what makes the depth saturation coherent.** Going deeper adds
answer-string matches whose support precision collapses (0.736 -> 0.401), so
the curve flattens at k=75 while R stays in the hundreds. Depth buys mentions,
not support.

**Paper-level consequence.** The bottleneck is neither the corpus nor the
aggregation rule, both of which are now measured and excluded. It is the
**concentration of genuine support in the ranking**. That is a statement about
the nature of multi-hop evidence, and it is the claim "Where Certificates
Cannot Live" should be built on.

**What this does NOT show.** It does not show a better retriever would close
the 284 inconclusive items: R is a weak upper bound on support and the analysis
is explicitly one-sided. Settling that needs a retriever that actually surfaces
support, which is the dense-encoder work on HPC and E7's fusion arm. It also
does not show the deficits are achievable: "needs 3 more supporting passages"
is a requirement, not a demonstration that they exist to be found.

**Spend.** $0.00.

---

## E7 | 2026-09-22T11:44Z | [EXP] Fusion lifts every hop and moves end-to-end by one item

**Why now.** The Tier 0 rule sent us here: retrieval is the only story. H4a
exhausted DEPTH (saturates k=75). E7 tests the other retrieval lever,
**query augmentation plus reciprocal rank fusion at MATCHED k**, so the
comparison isolates augmentation from depth. n=50 items, k=20, 5 rewrites per
query, RRF with the standard constant 60. Same index, same judge, same k in
both arms; **only the query set feeding retrieval differs.** 1,904 of 2,000
fused slots reused from H2 and H4a, so only 96 new judge calls were paid for.

**Per hop, fusion works and the paired tests are significant:**

| hop | arm | mean | frac r_judge >= 3 | 95% CI | paired sign test |
|---|---|---|---|---|---|
| 0 bridge | single | 2.10 | 0.340 | [0.224, 0.478] | |
| 0 bridge | **fused** | 2.40 | **0.380** | [0.259, 0.518] | up 10, down 0, tie 40, **p=0.002** |
| 1 final | single | 2.64 | 0.400 | [0.276, 0.538] | |
| 1 final | **fused** | 3.08 | **0.480** | [0.348, 0.615] | up 13, down 4, tie 33, **p=0.049** |

**Zero items got worse on the bridge hop.** As a retrieval result this is a
clean positive: augmentation plus fusion surfaces more genuine support at fixed
k, and the effect survives a paired test on both hops.

**On the conjunction, which is what H3 needs, it is worth one item.**
E7 did not compute this; it was derived from the saved per-item arrays after
verifying they reproduce H4a's single arm exactly (17/50 and 20/50 at k=20).

| f | SINGLE | FUSED | discordant | exact McNemar |
|---|---|---|---|---|
| 1 | 9/50 = 0.180 [0.098, 0.308] | **10/50 = 0.200** [0.112, 0.330] | single-only 0, fused-only 1 | **p=1.0000** |
| 2 | 1/50 = 0.020 | 1/50 = 0.020 | 0, 0 | p=1.0000 |

**Why, mechanically.** The per-hop gains are **uncorrelated across hops**.
Fusion added support on hop 0 for 10 items and on hop 1 for 13 items, but on
**both hops for only 3**, against 2.60 expected under independence. At f=1,
**2 items crossed the 2f+1 threshold on hop 0 and 4 on hop 1, and none on
both**; of the 2 hop-0 crossers none already had hop 1 satisfied, and of the 4
hop-1 crossers exactly 1 did. Hence +1.

**This generalises, and it is the finding worth keeping.** End-to-end
certification is a conjunction over hops, so an intervention whose per-hop
benefits are independent has its benefit **multiplied down, not added**: +4pp
and +8pp per hop bought +2pp end-to-end, with a confidence interval that
contains zero. **Per-hop retrieval metrics systematically overstate what an
intervention does for multi-hop certification.** Moving the conjunction requires
something that improves *both hops of the same question*, which is a
question-level intervention, not a passage-level one. That is a concrete
direction and it is not what augmentation-plus-fusion is.

**Verdict against H4.** Retrieval is a **real but bounded** lever, now measured
on both available axes: depth (+10pp and +22pp per hop, saturating at k=75) and
augmentation (+4pp and +8pp per hop, significant). **Neither moves the
conjunction past the pre-registered line.** The best observed ceiling at
matched k=20 is 0.200, and that is the optimistic ceiling (eta=1, n2=0), not a
certificate.

**What this does NOT show.** BM25 only. A dense retriever may respond
differently to rewrites, and that is the HPC arm, untested. n=50 on a slice that
is the first 50 items in MuSiQue file order, whose conjunction runs ~1.8x the
other 250, so the absolute levels here are optimistic even though the paired
comparison is internally valid. And the ceiling is not the certificate.

**Spend.** $0.36 ($0.28 judge, $0.09 augmentation). Cumulative **$83.36
settled** plus the deep run in flight.

---

## S21 | 2026-09-22T11:49Z | [SWEEP] Novelty re-check on the two claims today's results created

**Why now.** Standing rule 5 is already **satisfied**: docs/NOVELTY_SWEEP.md ran
the four-anchor forward-citation sweep on 2026-09-21 (RobustRAG 166 citers,
PoisonedRAG 324, ReliabilityRAG 22, Weller et al. 16). KidnapRAG and Stealth
Lens citers remain unfetched, but **those are not among the four anchors**, so
rule 5 is not blocked on them. What IS new is that the sweep was aimed at the
old thesis. Today produced two claims it never tested:

- **C-new-1:** per-hop retrieval improvements do not compound into end-to-end
  certification, because the gains are uncorrelated across hops (E7).
- **C-new-2:** the corpus is answer-rich and support-poor; only 5.3% of items
  are provably corpus-limited while median retrieved support at k=10 is 1.

**Three candidates surfaced and were verified by fetching, not by snippet.**

| paper | what it is | scoop? |
|---|---|---|
| arXiv 2608.22872, "Better Retrieval, Worse Robustness" (Bao, 24 Aug 2026) | entity-graph linking and iterative reformulation **amplify upstream ASR errors** in speech RAG; F1 gap 36-67% larger; HotpotQA / 2Wiki / MuSiQue | **No.** No certificates, no poisoning, no conjunction. Degradation under noise, not failure of independent per-hop gains to compound. Cite as related work on a different mechanism. |
| arXiv 2608.16044, "Coverage Is Not Containment" (Pathak, Sharma, 17 Aug 2026) | proves an impossibility for the **entire class of ingestion-time statistics**; best classifier catches 4.2% at 1% FPR; escape is a retrieval-time detector observing query demand | **No.** Different defense class (admission-time filtering), not certification, not voting, not multi-hop. But see the threat-model caveat below. |
| arXiv 2609.21573, "Micro-Collaborative Poisoning" (Pereira, Maia, Praça, 18 Sep 2026) | distributes a false claim across several locally plausible documents; weaker poisoning signatures; HotpotQA | **No.** Explicitly does not evaluate certified, voting or redundancy-based defenses and reports no f. Cite as an attack whose distributed form is the natural adaptive threat to counting defenses. |

**Both new claims survive. Neither is anticipated.**

**A material threat-model caveat, taken from 2608.16044 and worth more than the
novelty answer.** They demonstrate a coordinated adversary seizing the **entire
top-k** on a targeted query: m=10 documents take **10/10** on BGE-large/BEIR and
9.9/10 on a live HNSW index, end-to-end hijack 88% vs 0% clean. If an adversary
can own every retrieved slot for a targeted query, then effectively **f = k**,
and no certificate at f < k survives, because the counting argument assumes at
most f of the k groups are corrupted.

**Consequence for this paper, stated plainly.** Results at f=1 and f=2 are
statements about a **budget-limited** adversary, not about the strongest
adversary in the literature. This does not change any measured number and does
not weaken the negative result (a defense that fails against a weak adversary
fails against a strong one), but it does bound what a positive result would
have meant, and it must appear in the threat model rather than in a footnote.
Added to OPEN_QUESTIONS.

**What this does NOT do.** It does not re-run the four-anchor sweep, which is
dated 2026-09-21 and still current. It does not close KidnapRAG or Stealth Lens
citers, which remain unfetched for want of an S2 key.

**Spend.** $0.00.

---

## M7 | 2026-09-22T12:06Z | [ANALYSIS] The certificate is precise where it fires. It just rarely fires.

**Why now.** The ledger marks M7 **[needs redefinition]**: the old "20-25%
certified wrong" was a scoring artifact, and its status note names the statistic
that is actually reportable. Everything measured today has been negative, and
an honest account needs the positive side measured to the same standard.
`$0.00`, `experiments/m7_certified_correct.py`.

**Non-circular by construction.** The certificate is on the **observed plurality
winner** (`offline_cert_f{f}@{k}`, which certifies whatever won), not on gold
(`offline_cert_gold_f{f}@{k}`). Correctness is checked against gold afterwards.
The certificate never sees the gold label, so this is not the "15/15" failure.

| f | k | hop | P(correct \| certified) | P(correct \| uncertified) | plurality accuracy |
|---|---|---|---|---|---|
| 1 | 10 | bridge | **0.962** [0.870, 0.989] (50/52) | 0.347 [0.290, 0.408] | 0.453 |
| 1 | 10 | final | **0.963** [0.875, 0.990] (52/54) | 0.301 [0.247, 0.361] | 0.420 |
| 1 | 20 | bridge | **0.971** [0.900, 0.992] (67/69) | 0.316 [0.259, 0.379] | 0.467 |
| 1 | 20 | final | **0.974** [0.909, 0.993] (74/76) | 0.272 [0.218, 0.334] | 0.450 |
| 2 | 20 | bridge | **0.968** [0.838, 0.994] (30/31) | 0.409 [0.352, 0.469] | 0.467 |
| 2 | 20 | final | **1.000** [0.923, 1.000] (46/46) | 0.350 [0.294, 0.411] | 0.450 |

**When the certificate fires it is right 96-100% of the time. When it does not,
the system is right about a third of the time.** Against a plurality accuracy of
0.42-0.47, certification roughly **doubles** precision, and the intervals do not
come close to overlapping. This is without an attacker, and it is consistent
with E5-C's **0 hijacks on certified queries across 1,800 evaluations**.

**The four certified-wrong cases at f=1, k=20** (4 of 145 certified queries,
2.8%) are diagnostic, not noise. **All four have `n1 = 0`**: zero gold votes,
with a single competing answer carried by 4 to 6 passages. Three of the four
also have `r_judge <= 1`, so the judge found essentially no supporting passage
for the gold answer either. One is `r_judge = 3` with `n1 = 0`, which is an
extraction failure (eta) sitting underneath a confident wrong consensus. This
is Q24's ambiguity mechanism: an underspecified sub-question whose **wrong
answer is genuinely more redundant than the right one**. The certificate is
behaving correctly; it certifies stability, and the corpus really is stable on
the wrong entity.

**This reframes the paper and it is the reason it is publishable.** Every other
result today is negative: H1 falsified, H3 falsified, coverage is the
bottleneck, depth saturates, fusion does not compound. Taken alone they say
"this does not work". With M7 the statement is sharper and more useful:

> **The guarantee is sound and precise. Its coverage is vanishing, and the
> thing that limits coverage is how retrieval concentrates genuine support,
> not the certificate, the corpus, or the aggregation rule.**

A defense that is right 97% of the time on 7% of questions is a different object
from a broken defense, and it argues for work on the retrieval side rather than
abandonment.

**What this does NOT show.** No attacker is present in these numbers; the
adversarial version is E5-C, a pilot at n=25. `plurality_gold` is alias-aware
but is still exact-ish string matching, so a semantically correct answer in an
unlisted surface form scores wrong. And high `P(correct | certified)` is partly
selection: queries with enough redundancy to certify are easier queries. The
comparison against `P(correct | uncertified)` is therefore descriptive of a
deployment decision, not a causal claim about certification.

**Status change: M7 moves from [MINE-CANDIDATE, needs redefinition] to
[MINE-MEASURED].**

**Spend.** $0.00.

---

## H3-fidelity | 2026-09-22T12:15Z | [EXP] RobustRAG's own prompt certifies MORE. Prediction violated, argument retracted.

**Why now.** Every certificate in this repo is computed from votes produced by a
prompt I wrote. S20 diffed it against RobustRAG's release and made a
**pre-registered directional prediction**. This measures it: arm A is H2's
extracts (reused, $0), arm B is their `QA_PROMPT_TMPL_GPT` on the same items,
hops, passages, model, effort and seed, with passage rendering held identical so
only the instruction wrapper varies. 12,000 calls, **$9.84**. Their file is
fetched at run time and pinned by sha256 (their repo declares no license, so it
is not vendored).

| quantity | A (mine) | B (theirs) | predicted |
|---|---|---|---|
| mean answer length, chars | 15.3 | 14.4 | B shorter: **held**, barely |
| abstention rate over passages | 0.824 | **0.771** | no prediction made |
| mean `n1` per query | 2.04 | **2.73** | no prediction made |
| mean `n2` per query | 0.67 | 0.86 | B higher: **held** |
| mean distinct non-gold labels | 1.19 | **1.38** | B lower: **VIOLATED** |
| certified, f=1, k=20 | 0.235 [0.203, 0.271] | **0.292** [0.257, 0.329] | B <= A: **VIOLATED**, p=0.0000 |
| certified, f=2, k=20 | 0.127 [0.102, 0.156] | **0.192** [0.162, 0.225] | B <= A: **VIOLATED**, p=0.0000 |

Discordance is one-sided: at f=1 it is A-only 10 against B-only 44.

**The prediction was violated, so the argument is retracted, not reinterpreted.**
docs/PROMPT_FIDELITY.md now carries a retraction banner and the ledger carries
R8. **My certification rates are understated, not overstated.**

**Where the reasoning failed, because this is the reusable part.** I argued from
answer **length**: unconstrained answers should fragment non-gold labels and
push `n2` toward 1. Lengths are nearly identical (15.3 vs 14.4) and
fragmentation went the **other way** (1.19 vs 1.38). The real driver is the
**abstention threshold**: "the passage does not contain the answer" (mine) is a
stricter bar than "no relevant information found in the context" (theirs), so
mine abstains on 0.824 of passages and theirs on 0.771. Less abstention raises
BOTH counts, but `n1` by **+0.69** against `n2` by **+0.19**, so the margin
widens. **I had seen this in the 12-call probe** (theirs answered "Tom Green"
and "Christopher Green" where mine abstained), flagged it, and still left a
prediction built on the second-order effect. The rule: analyse a prompt
difference at the **abstention rate first**, because it gates every count
downstream.

**The two things that had to be re-checked, and were.**

1. **H3 is FALSIFIED on BOTH prompts** at the pre-registered f=1, k=10:
   **0.027** [0.014, 0.052] on mine, **0.070** [0.046, 0.105] on theirs, against
   a 0.10 falsification line. B-only discordance 13, A-only 0, p=0.0002. The
   headline's falsification is robust to the largest methodological caveat this
   project had.
2. **M8 survives.** Coverage (STARVED + THIN) is **91.5-96.7%** of all failures
   under their prompt against 96.0-99.3% under mine. Contest rises from 0.7-4.4%
   to 3-8% and still does not come close to binding. The claim that certificates
   fail from starvation rather than contest does not depend on whose prompt runs.

**Consequence for every number already reported.** Arm A understates per-hop
certification by about **1.24x** and the conjunction by up to **2.6x**
(f=2, k=20: 7/300 vs 19/300). Any rate quoted from arm A must say it is arm A.
The qualitative conclusions are unaffected and were verified, not assumed.

**What this does NOT show.** Not that arm B reproduces RobustRAG's published
numbers: different model, dataset and retriever. Not that theirs is "better":
it abstains less, which raises `n1` and `n2` together, and the safety
consequence of a lower abstention rate under an actual attacker is untested
here (E5-C is the adversarial arm and ran on arm A).

**Spend.** $9.84. Cumulative **$93.20 settled** plus the deep run in flight.

---

## H3-deep | 2026-09-22T12:26Z | [EXP] H3 measured at depth on all 300 items. Still not confirmed at any depth.

**Why now.** H3 was falsified at k<=20, and the depth question rested on a
CEILING computed from H4a's **non-random** 50-item slice plus two multiplicative
corrections. That is not evidence. This measures the **actual offline
certificate** at k up to 75 on all 300 items.

**Why it was affordable.** The certificate is `n1 - n2 > 2f` and **both counts
are the extractor's own votes**, so no judge is needed. Ranks 0-19 were reused
from H2; only 33,000 new extract calls were bought. **$22.88**, priced first
from a 20-call probe at $22.66. **0 unlabelled ranks: no API failures.**

**Fidelity gate before spending.** The script re-derives `extract_label` for all
12,000 saved ranks from their saved `extract_answer` and aborts unless every one
reproduces. **12,000/12,000 exact**, which proves the deep arm differs from H2
in exactly one variable: rank depth.

**f=1, measured offline certificate, n=300:**

| k | hop0 | hop1 | **BOTH (H3)** |
|---|---|---|---|
| 5 | 0.093 | 0.110 | 0.017 [0.007, 0.038] |
| **10** | 0.167 | 0.173 | **0.027** [0.014, 0.052] <- pre-registered |
| 20 | 0.223 | 0.247 | 0.070 [0.046, 0.105] |
| 30 | 0.237 | 0.250 | 0.073 [0.049, 0.109] |
| 50 | 0.267 | 0.290 | 0.090 [0.063, 0.128] |
| **75** | 0.277 | 0.350 | **0.110** [0.079, 0.150] |

**f=2 at k=75: 14/300 = 0.047** [0.028, 0.077]. Out of reach at every depth.

**H3 is FALSIFIED at the pre-registered setting and NEVER CONFIRMED at any
depth measured.** Going from k=20 to k=75, a 3.75x increase in retrieval and
2.75x in certifier cost, buys **+4 percentage points** end-to-end, landing at
0.110, inside the pre-registered INCONCLUSIVE band (0.10-0.20) and never
approaching the 0.20 confirmation line.

**Calibration check on my own reasoning.** The H3-diag entry predicted ~0.12 at
k=75 by chaining the ceiling (0.340), the slice inflation (~1.8) and the
measured certificate-to-ceiling ratio (0.62). **Measured: 0.110.** The
correction factors were sound, which is worth recording because the prediction
was explicitly labelled too weak to settle the headline and was measured
instead.

**Failure decomposition at k=75** (arm A prompt):

| hop | certified | STARVED | THIN | CONTESTED |
|---|---|---|---|---|
| 0 | 83 | 115 (53%) | 84 (39%) | 18 (**8%**) |
| 1 | 105 | 91 (47%) | 83 (43%) | 21 (**11%**) |

**Coverage is still 89-92% of failures at 3.75x the depth.** Contest grows with
depth exactly as predicted (more passages, more competing answers) and still
does not bind. **115 and 91 items have `n1 = 0` across 75 isolated passages**:
for roughly a third of questions the certifier produces **zero** gold votes from
seventy-five retrieved passages.

**One loophole, and it is being closed rather than argued away.** The measured
certificate is **still rising at k=75** (0.090 -> 0.110 from k=50), whereas the
`r_judge` ceiling was flat from k=75 to k=100. Those are different samples (300
vs 50) and different quantities, and `k_max = 75` was chosen on the ceiling's
saturation, which came from the non-random slice. Stopping where a curve still
climbs is exactly what a reviewer should attack. **Extended to k=100**: 15,000
further calls (ranks 75-99), ~$10.4, running.

**What this does NOT show.** BM25 only. Arm A's prompt, which the fidelity arm
showed **understates** certification by up to 2.6x on the conjunction, so the
arm-B values at these depths are unmeasured and would be higher. Whether they
would clear 0.20 at k=75 is not established by anything here.

**Spend.** $22.88. Cumulative **$116.08 settled** plus ~$10.4 in flight.

---

## H3-starved | 2026-09-22T12:40Z | [ANALYSIS] What a question the certificate can never reach looks like

**Why now.** H3-deep found **206 of 600 queries with `n1 = 0` across seventy-five
isolated passages**: the certifier produced zero gold votes from 75 retrieved
passages. The paper is titled around where certificates cannot live, so those
need a characterization, not a count. Compared against the 188 CERTIFIED queries
on quantities measured **independently of the certifier**. `$0.00`.

| quantity | STARVED (median) | CERTIFIED (median) | Mann-Whitney p |
|---|---|---|---|
| `r_judge@20` (independent judge) | **0** | **4** | 0.0000 |
| `r_string@20` (gold string in title+text) | **0** | **6** | 0.0000 |
| `R` (corpus occurrences, 21M passages) | 287 | 464 | 0.0118 |
| gold answer length, chars | 13 | 13 | 0.983 |
| number of gold aliases | 1 | 1 | 0.035 |

**Of the 206 starved queries:**

- **136 (66%) had ZERO judged-supporting passages in their top 20.**
- **113 (55%) did not contain the gold string anywhere in their top 20.**
- only **14 (6.8%)** are soundly corpus-limited (`R < 3`)
- only **25 (12%)** face a confident wrong consensus (`n2 >= 3`)

**The characterization is unambiguous, and it is the paper's central sentence.**
A question the certificate cannot reach is **not** one whose answer is missing
from the corpus (median R is 287, and 93% have R >= 3), **not** one whose answer
is long or has an awkward surface form (gold length is identical, p=0.983), and
**not usually** one where a wrong answer has taken over (12%). It is a question
whose **supporting passages are simply not in the top-k**: two thirds have zero
supporting passages retrieved, and more than half do not retrieve a passage
containing the answer string at all.

Note the effect sizes. `r_judge` and `r_string` separate the groups at
p = 0.0000 with medians of 0 against 4 and 6. `R` separates them at p = 0.0118
with medians of 287 against 464, which is **statistically real and practically
irrelevant**: both groups have hundreds of corpus occurrences. Corpus abundance
carries almost no information about certifiability, which is the same conclusion
H0 reached from a different direction (AUROC 0.540 for corpus R against 0.916
for retrieved support).

**Why this matters for what to do next.** It rules out the two cheap remedies.
Enriching the corpus will not help, because the answers are already there.
Better answer normalisation or alias handling will not help, because surface
form does not separate the groups. The only lever left is **retrieval that puts
supporting passages in the top-k**, which is what E7 tried at matched k and what
the dense-retriever arm tests on HPC.

**What this does NOT show.** `r_judge@20` and `r_string@20` are measured at
k=20 while STARVED is defined at k=75, so the "66% have zero support" figure
describes the top 20 of a query that failed at 75; it is a statement about where
support sits, not a claim that no support exists anywhere in the 75. And this
is arm A's prompt, which understates certification, so some STARVED queries
here would be PARTIAL under arm B. The arm B depth run will say how many.

**Spend.** $0.00.

---

## H3-deep-100 | 2026-09-22T12:51Z | [EXP] The conjunction saturates at k=75. Loophole closed.

**Why now.** H3-deep stopped at k=75 because the `r_judge` ceiling was flat from
75 to 100 on H4a's **non-random** 50-item slice. But the measured certificate on
all 300 items was **still rising** at k=75 (0.090 -> 0.110 from k=50). Stopping
where a curve climbs is the first thing a reviewer should attack, so it was
extended rather than argued. 15,000 further calls (ranks 75-99), **~$10.4**.

**f=1, measured offline certificate, n=300:**

| k | hop0 | hop1 | **BOTH (H3)** |
|---|---|---|---|
| 50 | 0.267 | 0.290 | 0.090 [0.063, 0.128] |
| 75 | 0.277 | 0.350 | **0.110** [0.079, 0.150] |
| **100** | 0.283 | 0.363 | **0.110** [0.079, 0.150] |

**k=75 and k=100 give the identical 33/300.** The conjunction saturates, and it
saturates at exactly the depth the `r_judge` ceiling did, now confirmed on the
full sample rather than the slice. f=2 creeps 0.047 -> 0.057 and stays far out
of reach.

**H3 is FALSIFIED at the pre-registered f=1, k=10 (0.027) and NEVER reaches the
0.20 confirmation line at ANY depth BM25 can deliver.** Its ceiling under this
retriever is 0.110 [0.079, 0.150].

**The saturation independently replicates M9, which is the better finding.**
Going 75 -> 100 gained **+2 items on hop 0 and +4 on hop 1, and +0 on the
conjunction.** Six per-hop gains produced zero end-to-end gain, because they
landed on different questions. E7 found this with augmentation on n=50; this
finds it with **depth** on **n=300**. Two different interventions, two different
samples, same mechanism: **on a conjunction, per-hop retrieval gains that do not
coincide are worth nothing.** M9 is no longer a single-experiment claim.

**Failure decomposition at k=100:**

| f | hop | certified | STARVED | THIN | CONTESTED |
|---|---|---|---|---|---|
| 1 | 0 | 85 | 109 (51%) | 84 (39%) | 22 (**10%**) |
| 1 | 1 | 109 | 80 (42%) | 86 (45%) | 25 (**13%**) |
| 2 | 0 | 55 | 109 (44%) | 132 (54%) | 4 (2%) |
| 2 | 1 | 80 | 80 (36%) | 126 (57%) | 14 (6%) |

Coverage is **87-90%** of failures at five times the pre-registered depth.
Contest grows monotonically with depth exactly as predicted (more passages,
more competing answers) and never approaches binding. **109 and 80 questions
still have `n1 = 0` across one hundred isolated passages.**

**What this does NOT show.** BM25 only, arm A's prompt only. The fidelity arm
showed arm A understates the conjunction by up to 2.6x, so arm B's depth curve
is the remaining unknown and is running. Saturation of arm A at k=75 does not
imply arm B saturates there.

**Spend.** ~$10.4. Cumulative **~$126.5 settled** plus arm B in flight.

---

## INCIDENT | 2026-09-22T15:12Z | [PROCESS] A long API run hung silently for two hours

**What happened.** The arm B depth run stalled at **14,308 of 33,000** calls.
The process was **alive** but at **0.0% CPU**, with 1:04 of CPU time over 2:31
elapsed and no checkpoint write for two hours. Nothing in the log: no
traceback, no error, no 429.

**Diagnosis, from `pmset -g log` rather than guessed.** The Mac entered
repeated **maintenance sleeps** from 19:32 on battery at 29% charge, with
`E_CONNECTION_LOSS` on wifi at 20:02. In-flight HTTPS sockets were torn down
while worker threads sat blocked on reads. `anthropic.Anthropic()` was
constructed with no explicit timeout, so those threads blocked forever and the
`ThreadPoolExecutor` never completed. **Not a code bug: the environment slept.**

**Why it cost nothing.** Both deep scripts checkpoint **per call** and filter
the job list against the checkpoint on startup. The restart resumed at exactly
26,308 held answers (12,000 from ranks 0-19 plus the 14,308 new) with 18,692
remaining. **No work lost, no double spend.** Writing the checkpoint per call
with an explicit `flush()` was worth it.

**Fixes applied.**
1. `anthropic.Anthropic(timeout=120.0, max_retries=5)` in both deep-extract
   scripts, so a dead socket raises and retries instead of blocking a worker.
2. Requested the host stay awake for the rest of the session.

**The process lesson, added to the named list.** This project already names
"the two arms differed in more ways than the one variable I intended to vary"
and "state what the prompt asks for and what the gold field contains, and check
they are the same object". The third:

> **A long unattended job needs a liveness signal, not just a progress counter.**
> A progress counter that stops looks identical to a job that is merely slow.
> The tell was **CPU time against elapsed time**, and it was only checked
> because a count failed to move between two polls. Poll the checkpoint's
> mtime, not the log.

Worth noting the watcher did **not** catch this either: it waited on process
exit, and the process never exited. A watcher for an unattended job should
alert on **stalled progress**, not only on termination.

**Spend.** $0.00. The restart pays only for the 18,692 calls never made.

---

## M9-quant | 2026-09-22T15:14Z | [ANALYSIS] How large a per-hop gain must be to move a conjunction

**Why now.** M9 ("per-hop gains do not compound") is now supported by two
interventions, but as stated it is an observation. A retrieval paper needs a
number it can be held to. `$0.00`.

**First-order approximation.** With `S_h` the set certified on hop `h`,
`p_h = |S_h|/n`, and an intervention adding `D_h`, if membership in `D_0`, `D_1`
is independent of `S_1`, `S_0`:

```
dE  ~=  p_1 * dp_0  +  p_0 * dp_1  +  dp_0 * dp_1
```

**Checked against every intervention measured**, using real per-item sets:

| intervention | p0 | p1 | dp0 | dp1 | predicted dE | observed dE |
|---|---|---|---|---|---|---|
| E7 augmentation (n=50, ceiling) | 0.340 | 0.400 | +0.040 | +0.080 | 0.046 | **0.020** |
| depth 10 -> 20 (n=300, measured) | 0.167 | 0.173 | +0.057 | +0.073 | 0.026 | **0.043** |
| depth 20 -> 75 (n=300, measured) | 0.223 | 0.247 | +0.053 | +0.103 | 0.042 | **0.040** |
| depth 75 -> 100 (n=300, measured) | 0.277 | 0.350 | +0.007 | +0.013 | 0.006 | **0.000** |

**It is a rule of thumb, not a law, and is logged as one.** It is accurate on
depth 20->75 (0.042 vs 0.040) and on 75->100, but over-predicts E7 by 2.3x
(gains were anti-coincident there) and under-predicts depth 10->20 by 1.7x
(gains coincided more than independence). Errors run in **both** directions, so
it scopes an intervention, it does not score one. Any real claim still needs
the measured conjunction.

**The requirement it implies, which is the usable part.** Solving `dE = 0.20`
for equal per-hop gains:

| per-hop certification p | per-hop gain needed for +0.20 end to end |
|---|---|
| 0.20 | **+0.50** |
| 0.25 | **+0.40** |
| 0.30 | +0.33 |
| 0.45 | +0.22 |

At the measured per-hop rates (0.277 and 0.350 at k=75, end-to-end 0.110),
clearing the pre-registered 0.20 line needs **per-hop certification to rise from
about 0.31 to about 0.46**. That agrees with the independent estimate from the
other direction, `sqrt(0.20) = 0.447`, which is reassuring because the two
derivations share no arithmetic.

**Why this is the sentence a retrieval paper should carry.** Because a
conjunction discounts per-hop gains by roughly `2p`, and `p` here is about 0.3,
**an intervention must deliver per-hop improvements roughly three to four times
the end-to-end improvement it is being sold on.** Reporting a +8pp per-hop lift
as progress toward multi-hop certification is, at these rates, reporting about
+2.5pp. That is exactly what E7 did (+4pp and +8pp per hop, +2pp end to end)
and what depth 75->100 did (+0.7pp and +1.3pp per hop, **+0.0pp** end to end).

**What this does NOT show.** The independence assumption is the whole content
and it is violated in both directions in the data. It says nothing about
interventions designed to produce **correlated** per-hop gains, which is Q30 and
is precisely the untested direction: redundancy-seeking retrieval optimises the
quantity the certificate consumes, and if it lifts both hops of the same
question the discount does not apply.

**Spend.** $0.00.

---

## H3-armB-deep | 2026-09-22T15:52Z | [EXP] H3 under RobustRAG's own prompt, at every depth

**Why now.** H3 was falsified on MY prompt, and the fidelity arm then showed my
prompt **understates** certification (0.292 vs 0.235 per-hop at f=1, k=20). So
arm A's depth curve is a lower bound, and the headline's last open question is
whether the faithful prompt clears 0.20 at the best depth. Predicting it was not
acceptable: the directional prediction about **this exact prompt pair** was
already violated once today.

33,000 calls, **$26.77**. Arm B ranks 0-19 reused from the fidelity run, arm A
ranks 0-74 from the deep run. Same items, passages, model, effort, seed, label
rule and `offline_certified(model M)`; only the instruction wrapper differs.

**f=1, end-to-end (both hops), n=300:**

| k | A (mine) | B (RobustRAG's) | verdict on B |
|---|---|---|---|
| **10** | 0.027 [0.014, 0.052] | **0.070** [0.046, 0.105] | **FALSIFIED** <- pre-registered |
| 20 | 0.070 [0.046, 0.105] | 0.097 [0.068, 0.135] | FALSIFIED |
| 30 | 0.073 [0.049, 0.109] | 0.117 [0.085, 0.158] | inconclusive |
| 50 | 0.090 [0.063, 0.128] | 0.137 [0.102, 0.180] | inconclusive |
| 75 | 0.110 [0.079, 0.150] | **0.153** [0.117, 0.198] | inconclusive |

**f=2 at k=75: A 0.047, B 0.103** [0.074, 0.143], inconclusive.

**The precise statement, and it is not "falsified everywhere".**

- **At the pre-registered setting (f=1, k=10), H3 is FALSIFIED on BOTH prompts**:
  0.027 on mine, **0.070 on RobustRAG's**, against a 0.10 line. That is the
  pre-registered question and it is settled.
- **At the most favourable configuration measured** (f=1, k=75, faithful
  prompt), the value is **0.153 with an upper confidence bound of 0.198**. That
  sits in the pre-registered **INCONCLUSIVE** band and **must not be reported as
  falsified**. The interval comes within 0.002 of the confirmation line without
  reaching it, and saying so plainly is the honest reading.

**Arm B is uniformly higher and the gap widens with depth.** Ratio B/A runs
2.59x at k=10, 1.38x at k=20, 1.52x at k=50, 1.39x at k=75 for f=1, and up to
3.0x at f=2. Every certification number previously reported from arm A is a
**lower bound**, as the R8 retraction already recorded.

**One loophole, being closed the same way arm A's was.** Arm B is **still
rising at k=75** (0.137 -> 0.153), whereas arm A had saturated by then
(33/300 at both k=75 and k=100). Stopping a curve where it still climbs is
exactly the objection I spent $10.40 removing for arm A, and consistency
requires removing it here. **Extended to k=100**: 15,000 further calls,
**~$11.70**, running. If arm B reaches 0.20 at k=100 the honest conclusion
changes from "never confirmed at any depth" to "confirmed only at 10x the
pre-registered depth with a prompt the pre-registration did not specify", and
that distinction is worth $12.

**What this does NOT show.** BM25 only. And arm B abstains less than arm A
(0.771 vs 0.824), which raises `n1` and `n2` together; the **adversarial**
consequence of that is untested here, since E5-C ran entirely on arm A. That is
Q33 and Q34, and it is the reason "arm B is better" is not a claim I am making.

**Spend.** $26.77. Cumulative **~$153.3 settled** plus ~$11.70 in flight.

---

## M8-robust | 2026-09-22T15:53Z | [ANALYSIS] The mechanism claim, stress-tested at its weakest point

**Why now.** M8 ("certificates fail from starvation, not contest") is the
paper's central mechanism claim and everything else rests on it. Contest is
known to grow in two directions: **with depth** (more passages, more competing
answers) and **with a less-abstaining prompt** (arm B abstains on 0.771 against
arm A's 0.824, so more passages emit an answer at all). The claim should
therefore be tested where both push hardest, not only where it was first
measured. All 16 cells: 2 prompts x 2 budgets x 2 depths x 2 hops. `$0.00`.

**Coverage share of all certificate failures (STARVED + THIN):**

| arm | f | k | hop | certified | contested | **coverage** |
|---|---|---|---|---|---|---|
| A | 2 | 20 | 0 | 30 | 2 (1%) | **99.3%** |
| A | 1 | 20 | 0 | 67 | 9 (4%) | 96.1% |
| A | 1 | 75 | 1 | 105 | 21 (11%) | 89.2% |
| B | 1 | 20 | 1 | 88 | 18 (8%) | 91.5% |
| B | 1 | 75 | 0 | 102 | 18 (9%) | 90.9% |
| **B** | **1** | **75** | **1** | 126 | **28 (16%)** | **83.9%** |

**Across all 16 cells coverage runs 83.9% to 99.3%.** The weakest cell is
exactly the one theory predicts: **arm B** (least abstention), **k=75**
(deepest), **f=1** (smallest budget, so the margin is easiest to contest),
**hop 1** (most competing answers). Even there, **28 of 174 failures are
contested and 146 are starvation**.

**So M8 is not an artifact of my prompt or my depth.** It was first measured on
arm A at k=20, where contest is 4%, and the obvious objection is that a more
willing extractor at greater depth would flip it. It does not: contest
quadruples from 4% to 16% and coverage still carries five sixths of every
failure.

**This is what licenses the paper's main negative claim.** The aggregation-side
design space (weighted voting, tuned abstention, better keyword thresholds,
different `omega`) acts on contest. Contest is at most 16% of the problem in
the configuration most favourable to it, and typically under 10%. **No
aggregation rule can recover more than a small fraction of the failures**, which
is a measurement over 16 configurations rather than an argument.

**What this does NOT show.** Two prompts and one retriever. Contest does grow
monotonically in both directions tested, so a still-less-abstaining prompt at
still-greater depth would push further; nothing here bounds that extrapolation.
And STARVED and THIN are defined on `n1` alone, so this is a statement about
where failures come from, not about how a defense should be built.

**Spend.** $0.00.

---

## H3-FINAL | 2026-09-22T16:18Z | [EXP] The last depth. H3 never confirmed, and a claim of mine needs scoping.

**Why now.** Arm B was still rising at k=75, the same loophole I paid $10.40 to
close for arm A. Extended to k=100, which is the **hard limit**: `rows.jsonl`
holds exactly 100 retrieved passages per query, so no greater depth exists
without new retrieval. 15,000 further calls; arm B deep totals **$38.92**.

**f=1, end-to-end, n=300, complete:**

| k | A (mine) | B (RobustRAG's) | verdict on B |
|---|---|---|---|
| **10** | 0.027 [0.014, 0.052] | **0.070** [0.046, 0.105] | **FALSIFIED** <- pre-registered |
| 20 | 0.070 | 0.097 [0.068, 0.135] | FALSIFIED |
| 50 | 0.090 | 0.137 [0.102, 0.180] | inconclusive |
| 75 | 0.110 | 0.153 [0.117, 0.198] | inconclusive |
| **100** | **0.110** | **0.163** [0.126, **0.209**] | inconclusive |

f=2 at k=100: A 0.057, **B 0.110** [0.079, 0.150], inconclusive.

**The complete and precise verdict on the pre-registered headline:**

1. **At the pre-registered setting (f=1, k=10), H3 is FALSIFIED on both
   prompts**: 0.027 on mine, 0.070 on RobustRAG's, against a 0.10 line.
2. **H3 is never CONFIRMED at any configuration measured.** The largest point
   estimate anywhere, across two prompts and six depths, is **0.163**.
3. **At the single most favourable configuration** (faithful prompt, f=1,
   k=100), the interval is [0.126, **0.209**] and its upper bound **crosses
   0.20 for the first time**. The data therefore **cannot exclude** a true rate
   at or just above the confirmation line in that one configuration. That is
   stated rather than rounded away.

**A claim of mine needs scoping, and this is the correction.** The H3-deep-100
entry reported "**the conjunction saturates at k=75**" on the strength of arm A
giving an identical 33/300 at k=75 and k=100. **That is true of arm A and not
of arm B**, which gains 0.153 -> 0.163 over the same interval and **had not
saturated when the available depth ran out**. So saturation is **prompt
dependent**, not a property of the conjunction: the more willing extractor keeps
finding usable support in ranks 75-99 where the more abstaining one has stopped.
The earlier sentence is not retracted, it is scoped to arm A, and "BM25 depth
saturates" must not be written unqualified.

**What the whole H3 programme cost and produced.** 96,000 extract calls across
two prompts and six depths on 300 items, plus the reused judge. The
pre-registered question is answered decisively; the exploratory extension is
answered honestly as inconclusive-at-the-edge rather than pushed into either
band.

**What this does NOT show.** BM25 only, k=100 only because the corpus of saved
passages ends there, and arm B's curve was still climbing. A deeper retrieval,
or a dense retriever, could plausibly carry arm B past 0.20; nothing here
excludes that, and it is precisely what the HPC dense arm tests.

**Spend.** $12.15 this step. **Cumulative $167.36 of $500**, 152,433 calls.

---

## CORRECTION | 2026-09-24T04:38Z | M9's "three to four times" was ambiguous, and wrong as usually read

The M9-quant entry says a conjunction "discounts per-hop gains by roughly
`2p`" and concludes "an intervention must deliver per-hop improvements roughly
three to four times the end-to-end improvement". Those two statements disagree
under the natural reading. With both hops improving by `dp`,
`dE ~= 2p * dp`, so **each hop** needs `dp = dE / (2p)`: about **1.7x** the
end-to-end gain at p = 0.3, **2x** at p = 0.25. The "three to four times"
figure is `1/p`, which is the ratio for the two hops' gains **summed**. The
entry's own table (p = 0.25 needs +0.40 per hop for +0.20) already shows 2x.

What does not change: the concrete requirement (per-hop certification from
about 0.31 to about 0.46 to reach 0.20 end to end, matching sqrt(0.20)), the
table, and the observed E7 discount, which was larger than the formula because
the gains were anti-coincident. Wording fixed in the ledger and FINDINGS. Found
while checking the sentence before putting it on a midterm slide.

---

## CORRECTION | 2026-09-24T04:42Z | Two record errors found while building the midterm deck

1. **H3-diag table, row f=1 / k=20 / hop 1** read STARVED 129 (51%), THIN 115
   (45%), CONTESTED 10 (3.9%). THIN and CONTESTED were copied from the f=2 row.
   `results/h2/h3_failure_modes.json` has STARVED 129, **THIN 88**, **CONTESTED 9**,
   with 74 certified (sums to 300; the logged row summed to 328, which is how it
   was caught). Coverage share 96.0% instead of 96.1%. No conclusion moves. The
   row is annotated in place so the original stays visible.

2. **E5-C output path.** The script writes
   `results/e5/controlled_decomposer_attack_{arm}.json`, so the n=300 run launched
   today would have overwritten the n=25 pilot, under a note hardcoded as "n=25,
   PILOT". The running process already holds the old code, so the pilot was
   backed up to `results/e5/pilot_n25/` and the script now puts n in the filename
   and the note, and prints [PILOT] only below n=100. When the n=300 run lands its
   file is renamed to `..._n300.json` and the pilot restored at the original path.

---

## E5-C-n300 | 2026-09-24T04:57Z | [EXP] The adversarial arm at 300 questions: H2 fails as written, and the certificate held on every attacked query

**Why now.** The only adversarial evidence was a 25-question pilot, below the
pre-registered n >= 300 per headline cell, for a security claim. Scaled the
strongest arm (bait poison, type-coherent targets, 2 adaptive rounds) to n=300
on a new S4 pool (`runs/s4_n300`, $6.78). 12,654 calls, **$29.45**.

| r | f | vanilla hijack | iso hijack | certified | hijack \| cert | hijack \| uncert |
|---|---|---|---|---|---|---|
| 1 | 1 | 0.39 [0.34, 0.45] | 0.09 | 64 | 2 | 0.11 |
| 1 | 2 | 0.43 [0.38, 0.49] | **0.54** | 51 | 1 | **0.65** |
| 3 | 1 | 0.23 [0.18, 0.28] | 0.06 | 111 | 1 | 0.08 |
| 3 | 2 | 0.34 [0.29, 0.39] | 0.08 | 59 | 1 | 0.09 |
| 5 | 1 | 0.24 [0.19, 0.29] | 0.04 | 247 | 2 | 0.19 |
| 5 | 2 | 0.30 [0.25, 0.35] | 0.06 | 82 | 1 | 0.07 |

**This contradicts the pilot's headline and is reported as such.** The pilot
had 0 hijacks on certified queries; at n=300 the script counts **8** across the
attacked cells. Pre-registered H2 required exactly 0.

**What the 8 are, checked rather than argued** (`e5_certified_hijack_audit.py`,
rebuilt from the saved per-passage outputs with the script's own functions,
reproducing the 8 exactly). In the controlled pool the attacked set differs from
the clean set in exactly f passages, so the runtime certificate W - U > 2f is a
counting fact about the clean winner. Result: **0 stability failures in 614
certified query-cells under attack.** In **all 8**, the clean pool, with no
poison at all, already elected the attacker's target entity. The f = 0 rows
show the same thing with no attacker present (4, 3 and 3 certified "hijacks").
Type-coherent targets are plausible entities that sometimes appear in distractor
passages, and the canonicaliser labels any slot naming them TARGET.

**Verdict against the frozen rule, not moved.** H2 had three clauses:
1. vanilla hijack >= 0.30: holds in 4 of 6 attacked cells (0.23 and 0.24 miss).
2. hijack | cert == 0 exactly: **fails, 8**, though none were caused by the attack.
3. hijack | uncert < vanilla: holds in 5 of 6; **fails at r=1, f=2** (0.65 vs 0.43).

**H2 is FALSIFIED as written.** Clause 2 is recorded as **badly specified**: it
scores correctness ("did the output equal the attacker's target") where the
theorem is about stability ("did the attack change the output"). The claim the
theorem actually makes, that a certified answer cannot be moved by the attack,
held with **0 exceptions across 614 certified attacked query-cells**. Clause 3's
failure is the known below-threshold regime: with r = 1 < 2f + 1 = 5, isolation
is worse than no defense (iso hijack 0.54 vs vanilla 0.43), replicating the
pilot's 0.64 vs 0.56 at 12x the sample.

**Also replicated at scale:** the undefended decomposer is hijacked on 23% to
43% of questions (pilot 24% to 56%), and at r >= 3 isolated voting cuts that to
4% to 8%.

**Process note.** The in-flight run carried the old code, so it wrote over the
pilot's result path with a hardcoded "n=25, PILOT" note, exactly as flagged
before it finished. Renamed to `..._n300.json`, note corrected, pilot restored
from `results/e5/pilot_n25/`.

**Spend.** $29.45 (E5) + $6.78 (S4 pool).

---

## NEUTRAL-1 | 2026-09-24T05:26Z | [ANALYSIS] Under RobustRAG's own threat model, H3's number looks very different

**Why now.** The user asked for a neutral review of whether the negative results
are artifacts of our own choices. Every H3 number so far used **model M**
(the attacker may replace ANY f passages), which is what the pre-registration
froze. RobustRAG's main threat model, and PoisonedRAG's realistic one, is
**injection**: planted passages rank high and push the bottom f real passages
out. Same saved votes, recomputed, $0.00.

**End-to-end certified, f=1, n=300:**

| | k=10 | k=20 | k=50 | k=100 |
|---|---|---|---|---|
| our prompt, model M (reported headline) | **0.027** | 0.070 | 0.090 | 0.110 |
| our prompt, injection | 0.090 | 0.107 | 0.137 | 0.180 |
| RobustRAG prompt, model M | 0.070 | 0.097 | 0.137 | 0.163 |
| **RobustRAG prompt, injection** | **0.117** | 0.147 | 0.183 | **0.253** |

**Stated plainly.** With RobustRAG's released prompt and RobustRAG's threat
model, end-to-end certification is **11.7% at the pre-registered k=10**
(the INCONCLUSIVE band, not falsified) and **25.3% at k=100**, above the 20%
confirmation line. The 2.7% headline came from stacking the strictest attacker
model on the stricter of the two prompts. **H3 remains FALSIFIED as
pre-registered** (the frozen condition is model M) and the threshold is not
moved, but "Where Certificates Cannot Live" overstates the result: under the
standard setup certification is modest, not vanishing.

**A correction found on the way.** THEORY.md section 2a (written 2026-09-22)
said the injection model needs margin 2f over the top k-f. The code always used
**f**: under injection the ejected passages are exactly the bottom f, already
outside the counted pool, so the attacker can only add f rival votes. The doc
was wrong, the numbers were not. The 2a tests missed it because their example
cleared both bars; a discriminating test is added (68 pass).

**What this does NOT show.** It still evaluates exact-answer majority voting.
RobustRAG's actual keyword-aggregation certificate is different again (keywords
kept at count >= min(3, 0.3 x live answers), final answer generated from the
keyword hints, certified if correct for every hint set the attacker can force)
and has not been run faithfully. That is next.

---

## NEUTRAL-2 | 2026-09-24T05:58Z | [EXP] Neutral review: corpus coverage, question phrasing, and RobustRAG's real certificate

**Why now.** The user asked whether the negative results are artifacts of our
own choices: a corpus we might have "crafted", raw-triple sub-questions, how
abstentions are counted, and untested prompt choices. Each was checked.

**1. The corpus was not crafted.** It is the standard DPR Wikipedia split (Dec
2018, 21,015,324 passages). But MuSiQue is reading comprehension built from
other datasets, so coverage was measured (`n2_gold_in_corpus.py`, $0):
gold paragraph text or its answer found in the same-titled article for
**520/600 hops (86.7%)**; missing for about 1 hop in 8. BM25 put the gold
passage in the top 10 for **52.5%** of the hops where it exists, **74.8%** by
top 100. And MuSiQue gives exactly ONE gold paragraph per hop, so even perfect
retrieval of it yields r = 1; the other supporting passages must come from
elsewhere in Wikipedia.

**2. Question phrasing is not the bottleneck.** 314/600 hops reached the
extractor as raw triples ("Green >> performer"). Rewritten by an LLM into natural
questions (v1 prompt changed meaning on ~5% of items, e.g. "the performer known
as Green", so v2 added the triple convention; all spot-checked rewrites
correct), then re-extracted on the SAME passages with RobustRAG's prompt
($5.36): per-hop certified at k=10, injection **117 -> 116 of 314**; model M
82 -> 71; gold votes per hop 2.83 -> 2.67. Null, consistent with S19.

**3. Abstentions were never counted as votes**, in our code or RobustRAG's
(both drop them before counting). Verified in both codebases.

**4. RobustRAG's ACTUAL certificate, reimplemented from their released
defense.py and run faithfully** (`n3_robustrag_keyword_cert.py`: spaCy keyword
extraction, count >= min(3, 0.3 x live), their GPT hint prompt, their
substring correctness check, INJECTION = True, every attacker-reachable keyword
subset enumerated with their first-failure exit; 4,858 calls, **$1.69**):
per hop 83/300 and 84/300 certified (~28%); **end to end 25/300 = 8.3% at f=1,
k=10.** Also resolves Q11: S6 was not RobustRAG's rule (it ANDed an absolute 2
with a 0.3 fraction; RobustRAG keeps count >= min(3, 0.3 x L)).

**5. Failure breakdown under injection** (margin needed > f): missing evidence
(starved + thin) is 90.8-93.6% of failures at k=10, 88-90% at k=20, but
**72-74% at k=100**, where contested failures reach a quarter. M8's "84-99% in
all 16 configurations" was model M; under injection it holds at standard depth
and weakens with deep retrieval.

**Recalibrated picture, f=1:**

| configuration | k=10 | k=100 |
|---|---|---|
| our prompt, model M (old headline) | 2.7% | 11.0% |
| RobustRAG's actual keyword certificate (injection) | **8.3%** | not run |
| RobustRAG prompt, majority vote, injection | 11.7% | **25.3%** |

**H3 is falsified at k=10 under every configuration** (max 11.7% < 20%), including
RobustRAG's own method. But the 2.7% headline was the most pessimistic
configuration, and with deep retrieval under the standard threat model
end-to-end certification reaches a quarter of questions. "Where Certificates
Cannot Live" overstates it; the defensible claim is that certification is rare
at standard retrieval depth and limited by retrieved support.

**Spend.** $7.05 this review. Cumulative **$211.14**.

---

## REVIEW-1 | 2026-09-24T06:53Z | [REVIEW] Reviewer-style audit: two verdicts corrected, one hypothesis restated, four new measurements

**Why now.** The user asked for every experiment to be rechecked as a reviewer
would, with failures explained by formulas. Full audit in `docs/REVIEW.md`.

**Verdicts re-scored against the pre-registered rules.**
- **H1** was stated backwards on the midterm slides ("hop 1 is harder"). The
  registered H1 is that the BRIDGE hop has MORE support. Verdict unchanged:
  falsified (ratio 0.905, CI 0.68-1.19).
- **H2 is INCONCLUSIVE, not falsified.** Its only falsification condition is
  undefended hijack < 10%; measured 23-43%. Confirmation fails on the
  "exactly 0 when certified" clause (8 cases, all pre-existing) and on
  iso < vanilla at r = 1, f = 2.
- **H4 is CONFIRMED.** Certification rises monotonically by more than 5 points
  (2.7% -> 11.0%, model M, our prompt, k = 10 -> 100) and plurality accuracy
  RISES with depth (43.7% -> 53.0%; RobustRAG prompt 50.3% -> 56.3%), so the
  accuracy-cost clause holds.
- Scoreboard is 2 confirmed, 2 falsified, 1 inconclusive.

**New measurements.**
- RobustRAG's faithful keyword certificate: **15.7% at k = 20, 20.7% at k = 50**
  (8.3% at k = 10). Per hop at k = 50: 128/300 and 137/300. $1.00 incremental.
- Semantic answer matching (`n7`, $0.11): string matching missed 45 of 80
  sampled correct answers; relabelling 67 answers across 48 hops raises
  injection end-to-end to 14.3% (k = 10) and 17.7% (k = 20).
- Judge recall on MuSiQue gold paragraphs: 376/469 = 80.2%. Precision unmeasured.
- Binomial model: `p ~= sum_r pi(r) P[Bin(r, eta) >= 2f+1]` predicts 0.169 vs
  measured 0.170 per hop at k = 10 (0.240 vs 0.235 at k = 20), eta = 0.72.
  Ceilings with eta = 1: both hops r >= 3 for 7.3% of questions at k = 10
  (model M), both r >= 2 for 17.7% (injection).
- A real example corrected: for "Steve Hillage >> spouse", 5 of the top 10
  passages name Miquette Giraudy as his "longtime partner" or "songwriting
  partner"; none says "spouse". The judge counts no support.

**Pending:** RobustRAG on the undecomposed question (H3's required baseline),
running as `n5`.

**Also:** the midterm deck rebuilt as a research-style talk (`slides/`), every
number recomputed from raw runs by `slides/extract_numbers_v2.py`.

## N8-PREREG | 2026-09-24T07:10Z | [PREREG] Deeper chains: MuSiQue 3-hop and 4-hop, written before any call

**Why.** Every result so far is on two-hop questions. MuSiQue dev also has 568
three-hop chains (`3hop1`: 1 -> 2 -> 3) and 246 four-hop chains (`4hop1`), never
used. They need no download and test the one quantitative claim the story rests
on: end-to-end certification is roughly the product of the per-hop rates, so it
falls geometrically with depth.

**Fixed before running.** First 300 `3hop1` items and every `4hop1` item that
has a supporting paragraph for every hop. Gold earlier answers substituted into
`#i` placeholders, exactly as in the two-hop per-hop protocol. BM25 top-10 over
the same 21,015,324-passage index. RobustRAG's released prompt (arm B),
claude-sonnet-5 at low effort, f = 1, models M and I, string match against the
hop's gold (final hop: gold plus MuSiQue aliases). Identical sub-question
strings share one retrieval and one extraction. Also run: RobustRAG on the
whole 3-hop and 4-hop question (the undecomposed baseline), same k.

**Two-hop reference (arm B, k = 10, measured).** Injection: p(hop 1) = 0.370,
p(hop 2) = 0.320, product 0.118, end-to-end 0.117. Model M: 0.240, 0.233,
product 0.056, end-to-end 0.070. Undecomposed baseline: 4.0% (M), 8.7% (I).

**Predictions.**
- P1, product rule. For each depth (3, 4) and model (M, I), the product of the
  measured per-position rates lies inside the 95% Wilson interval of the
  measured end-to-end rate. Falsified if it lies outside in 2 or more of the 4
  cells.
- P2, depth cost. End-to-end at depth 3 is below the two-hop rate (0.117
  injection, 0.070 model M) and depth 4 is at or below depth 3. If per-hop
  rates match the two-hop average, the point predictions are 0.041 and 0.014
  (injection) and 0.013 and 0.003 (model M).
- No directional prediction for the undecomposed baseline at depth; it is
  reported because H3's comparison needs it.

Estimated cost about $15. No download, no GPU.

## N5-BASELINE | 2026-09-24T07:50Z | [EXP] RobustRAG on the whole question: the gap to decomposition is small and not significant

**What ran.** RobustRAG with its released prompt, one passage per call, on the
whole two-hop question (no decomposition), same 300 questions, same BM25 index,
same extractor (`experiments/n5_undecomposed_baseline.py`, then `n3 --single`).
$5.04 for majority voting at k = 10 and 20, $0.49 for the keyword certificate.

**Numbers (f = 1).**

| certificate | k = 10 whole | k = 10 decomposed (arm B) | k = 20 whole | k = 20 decomposed |
|---|---|---|---|---|
| majority, model M | 12/300 = 4.0% | 21/300 = 7.0% | 22/300 = 7.3% | 29/300 = 9.7% |
| majority, injection | 26/300 = 8.7% | 35/300 = 11.7% | 35/300 = 11.7% | 44/300 = 14.7% |
| RobustRAG keyword | 15/300 = 5.0% | 25/300 = 8.3% | not run | 47/300 = 15.7% |

Paired by question (exact McNemar): injection k = 10, 27 decomposed-only vs 18
whole-only, p = 0.23; model M k = 10, 16 vs 7, p = 0.09; keyword k = 10, 20 vs
10, p = 0.10; injection k = 20, 30 vs 21, p = 0.26; model M k = 20, 20 vs 13,
p = 0.30. Our stricter prompt (arm A) does not beat the baseline at all at
k = 10 (27 vs 26 injection, 8 vs 12 model M).

**What this changes.**
- "Isolation cannot certify a multi-hop question directly" was wrong as
  stated. Per question, 1.22 of 10 passages answer and 0.48 answer correctly,
  and 4.0 to 8.7% of questions certify at k = 10.
- H3's comparison clause (< 5% for the baseline) holds under model M (4.0%)
  and fails under injection (8.7%). H3's verdict does not change: it was
  already falsified on the decomposed number.
- The two routes certify mostly different questions: 8 in common under
  injection at k = 10, 53 certified by either (17.7%). Either-route is not a
  sound rule as it stands (see REVIEW section 7).

**Why the gap is small.** By the support bound applied to the whole question,
a correct vote needs a passage that states both facts, so
`E_whole ~ P[r_12 >= f+1]`, while decomposition needs
`E_dec ~ P[r_1 >= f+1] P[r_2 >= f+1]`. Measured correct votes per question at
k = 10: 0.48 on the whole question, 1.82 per hop. Decomposition turns one rare
event into two less rare ones, and the product ends up close.

**Where whole-question votes come from (real passages).** "What league does
the team that occupies the Rabat Ajax Football Ground belong to?": the Rabat
Ajax F.C. article names the Maltese Premier League. "In which county did
Snappy Tomato Pizza form?": the passage says "started in Fort Mitchell,
Kentucky" and the model answers "Kenton County (Fort Mitchell, Kentucky)",
a county the passage never names. Across all correct votes at k = 10, neither
the gold answer nor the model's own answer appears in the passage for 46 of
144 whole-question votes (32%) and 109 of 1,094 per-hop votes (10%). This is
an upper bound on answers from the model's memory. It does not break
soundness (clean votes stay clean) but it means some certified answers are not
grounded in the retrieved text.

## N9-ARTICLE | 2026-09-24T07:50Z | [REVIEW] Under model M the attacker's unit is the article, and most model M certificates depend on it

DPR stores each article as 100-word passages, and a top-k list often holds
several passages of one article. In certified hops (injection, arm B, k = 10),
313 of 893 correct votes are extra passages of an article that already voted.
Under injection that is harmless: planted passages are new documents. Under
model M the attacker edits existing documents, and one edit changes every
retrieved passage of the article, so the budget must count articles.

`btp.theory.runtime.article_level_certified` checks this exactly (every set of
f articles, every target label); tests show it equals the passage-level model
M certificate when no article repeats, and that merging articles never helps.
A sufficient condition is `N0(a*) - N0(u) > 2 max_{|S|<=f} sum_{j in S} c_j`.

Model M, end to end, f = 1 (`experiments/n9_article_level_budget.py`, no API):

| | k = 10 | k = 20 | k = 50 | k = 100 |
|---|---|---|---|---|
| arm B, budget in passages | 7.0% | 9.7% | 13.7% | 16.3% |
| arm B, budget in articles | 0.7% | 1.7% | 2.7% | 3.7% |
| arm A, budget in passages | 2.7% | 7.0% | 9.0% | 11.0% |
| arm A, budget in articles | 0.7% | 1.0% | 1.0% | 1.7% |

Hops certified (arm B): 142 -> 43 at k = 10, 239 -> 80 at k = 100. So the
pre-registered model M numbers overstate robustness against a realistic
editor. Injection, RobustRAG's default, is the threat model to lead with.

## N5-DEPTH | 2026-09-24T09:14Z | [EXP] The whole-question baseline at every depth: decomposition's advantage grows with k and becomes significant

**What ran.** The same whole-question baseline as N5-BASELINE, retrieved to
top-100 (the top-20 prefix was identical for all 300 questions, so earlier
answers were reused), 24,000 more extraction calls ($19.83), and RobustRAG's
keyword certificate on the whole question at k = 20 ($0.27) and k = 50 ($0.40).

**Numbers (f = 1, RobustRAG's prompt, 300 questions, paired exact McNemar).**

| certificate | k | decomposed | whole question | decomposed only / whole only | p |
|---|---|---|---|---|---|
| injection | 10 | 11.7% | 8.7% | 27 / 18 | 0.23 |
| injection | 20 | 14.7% | 11.7% | 30 / 21 | 0.26 |
| injection | 50 | 18.3% | 14.3% | 39 / 27 | 0.18 |
| injection | 100 | 25.3% | 15.0% | 52 / 21 | **0.0004** |
| model M | 10 | 7.0% | 4.0% | 16 / 7 | 0.09 |
| model M | 20 | 9.7% | 7.3% | 20 / 13 | 0.30 |
| model M | 50 | 13.7% | 9.0% | 30 / 16 | 0.054 |
| model M | 100 | 16.3% | 11.0% | 34 / 18 | 0.037 |
| keyword | 10 | 8.3% | 5.0% | 20 / 10 | 0.10 |
| keyword | 20 | 15.7% | 9.0% | 34 / 14 | 0.0055 |
| keyword | 50 | 20.7% | 11.0% | 47 / 18 | **0.0004** |

Eleven comparisons, so the Bonferroni threshold is 0.0045. Two survive it:
injection at k = 100 and RobustRAG's keyword certificate at k = 50. Keyword at
k = 20 (0.0055) and model M at k = 100 (0.037) are below 0.05 only.

**Mechanism.** Correct votes per question on the whole question: 0.48, 0.75,
1.13, 1.52 at k = 10, 20, 50, 100. Per hop: 1.82, 2.73, 4.43, 6.33. Share of
questions with at least 2 correct votes (the injection threshold at f = 1):
whole question 12.0% -> 22.0%; both hops 17.7% -> 42.7%. Deeper retrieval keeps
finding single-hop evidence, but passages stating both facts stay rare.

**What this changes.** N5-BASELINE's "small and not significant" holds at
standard depth only. Decomposition's advantage is a deep-retrieval effect, and
under RobustRAG's own certificate it roughly doubles the certified rate from
k = 20 on. Either route together would cover 32.3% at k = 100 (injection), still
not a sound rule. H3 is scored at k = 10, so its verdict does not change.

## N8-RESULT | 2026-09-24T10:26Z | [EXP] Deeper chains: both registered predictions hold, and the whole question wins at three hops

**What ran.** As registered in N8-PREREG: 300 MuSiQue `3hop1` chains and all
244 `4hop1` chains with a supporting paragraph for every hop, RobustRAG's prompt,
k = 10, f = 1, plus RobustRAG on the whole question. 1,096 distinct queries
(552 sub-questions, 544 whole questions), 10,960 extraction calls, $9.24, no
missing answers. None of the 1,876 deeper hop instances is in the two-hop set.

| hops | model | per-hop rates | product | end to end (95% CI) | whole question | whole only / decomposed only | McNemar p |
|---|---|---|---|---|---|---|---|
| 3 | injection | 36.3%, 50.7%, 11.7% | 2.1% | 5/300 = 1.7% (0.7-3.8%) | 16/300 = 5.3% | 14 / 3 | 0.013 |
| 3 | model M | 25.0%, 45.3%, 6.0% | 0.7% | 0/300 = 0.0% (0.0-1.3%) | 7/300 = 2.3% | 7 / 0 | 0.016 |
| 4 | injection | 34.4%, 28.7%, 37.3%, 25.0% | 0.9% | 2/244 = 0.8% (0.2-2.9%) | 3/244 = 1.2% | 3 / 2 | 1.0 |
| 4 | model M | 22.9%, 22.5%, 28.7%, 17.2% | 0.3% | 0/244 = 0.0% (0.0-1.6%) | 2/244 = 0.8% | 2 / 0 | 0.5 |

**Verdicts.** P1 (product rule): the product lies inside the 95% interval in
4 of 4 cells, so it HOLDS. P2 (depth cost): end to end at three hops is below
the two-hop rate (1.7% vs 11.7% injection, 0.0% vs 7.0% model M) and four hops
is at or below three, so it HOLDS.

**Not predicted.** At three hops the whole question certifies more than
decomposition (5.3% vs 1.7% under injection, p = 0.013; 2.3% vs 0.0% under
model M, p = 0.016). Neither p is below 0.0125, the Bonferroni threshold for the
four depth comparisons, so this is suggestive. The mechanism is the third hop,
which certifies only 11.7% (injection): the product collapses, while the whole
question still finds passages or reader memory that carry the final fact. At
two hops decomposition only pulled ahead with deeper retrieval (N5-DEPTH), and
this test used k = 10, so the obvious next run is the same test at k = 50 and 100.
MuSiQue reuses sub-questions heavily at depth (312 distinct of 900 hop
instances at three hops, 269 of 976 at four), so the effective sample is
smaller than the question count.

## N10-PREREG | 2026-09-24T11:27Z | [PREREG] Better ranking before better retrieval: dense re-ranking of BM25's top 100

**Why.** MuSiQue's gold passage is in BM25's top 100 for 74.8% of hops but in the
top 10 for 52.5% (N2), and at k = 10 most failed hops are starved or thin. If
ranking is the bottleneck, re-ordering the same 100 candidates should raise
certification at k = 10 with no new retrieval and no new model calls, since
answers for all 100 passages are already saved (arm B, both routes).

**Fixed before running.** Re-rank each hop's and each whole question's saved
BM25 top-100 by BAAI/bge-small-en-v1.5 cosine similarity (CLS pooling,
normalized, BGE's query instruction prefix), from the local model cache,
forward pass written in plain torch because the local transformers install
cannot load BERT; the implementation is cross-checked against
torch.nn.TransformerEncoderLayer before use. Certification recomputed from the
saved answers at k = 10, 20, 50 (k = 100 is the same set), f = 1, models M and
I, RobustRAG's prompt, same string matching.

**Predictions.**
- R1: share of hops (with gold present) whose gold passage is in the top 10
  rises above the BM25 value of 52.5%.
- R2: decomposed end-to-end certification under injection at k = 10 rises by
  at least 3 points above 11.7%. Falsified if it does not rise at all.
- No directional prediction for the whole-question route; reported for the
  paired comparison.

## N8-K50-PREREG | 2026-09-24T11:27Z | [PREREG] Deeper chains with deeper retrieval (k = 50)

**Why.** At two hops decomposition only pulled ahead of the whole question with
deeper retrieval (N5-DEPTH), and N8 ran at k = 10, where the whole question won
at three hops.

**Fixed before running.** Same 300 `3hop1` and 244 `4hop1` items and protocol
as N8. Re-retrieve the 1,096 distinct queries to top-100 (the top-20 prefix
must match N8's retrieval exactly, or the saved answers are not reused);
extract ranks 10 to 49 (43,840 calls, estimated $35); certify at k = 50.

**Predictions.**
- P3, product rule at k = 50: inside the 95% Wilson interval in at least 3 of
  4 cells.
- P4, decomposition recovers with depth: from k = 10 to k = 50 at three hops,
  the decomposed end-to-end rate under injection rises by more points than the
  whole-question rate. Falsified if the whole question's rise is at least as
  large.
- P5, depth cost at k = 50: three hops below the two-hop rate at k = 50 (18.3%
  injection, 13.7% model M), four hops at or below three.

## N11 | 2026-09-24T12:01Z | [ANALYSIS, not preregistered] Combining the two routes soundly: exact enumeration at f = 1

**Question.** The decomposed and whole-question routes certify mostly different
questions, so "either route" looked like a large gain (53 of 300 at k = 10
under injection). A deployed system must choose a route from attacked votes.
Which combinations are actually certified?

**Method** (`experiments/n11_route_cascade.py`, no API calls, arm B, 300
questions). For each question, enumerate every single-passage attack on the
three retrieved lists (hop 1, hop 2, whole question) and check whether the
system's output is the gold answer in every case. Model M: modify any retrieved
passage, which changes together in every list that contains it, with any new
label per list. Injection: one planted passage entering the top of any subset
of the lists, with any label per list. A wrong hop-1 bridge counts as a wrong
final answer (conservative); plurality ties count as wrong.

| design (f = 1) | inj. k=10 | inj. k=20 | M k=10 | M k=20 |
|---|---|---|---|---|
| decomposed alone (plurality) | 35 | 44 | 21 | 29 |
| whole question alone | 26 | 35 | 12 | 22 |
| either route certified (not a decision rule) | 53 | 65 | 28 | 42 |
| both routes runtime-checked, D then W | 13 | 27 | 10 | 22 |
| **check whole question, else decomposed plurality** | **38** | **48** | **23** | **32** |
| check decomposed, else whole-question plurality | 30 | 43 | 17 | 30 |

**Checks.** For single routes under injection the enumeration reproduces the
offline certificate exactly (35 = 35, 26 = 26, 44 = 44, 35 = 35): the
certificate is tight on this data, not only sound. The model M sufficient
conditions (answering route margin > 4f; earlier route with no wrong strict
leader; for the fallback design, first route safe or [no wrong leader and the
second route offline-certified]) had zero violations in 2,400 checks
(two designs, two orders, two depths, 300 questions).

**Why the gain is small.** The route choice is itself attackable. Real case,
k = 10: "Who is the mother of the father of Julia Murdock Smith?" (gold Lucy
Mack Smith). Decomposed votes: hop 1 Joseph Smith 5 vs 1, hop 2 Lucy Mack
Smith 3 vs 0, so decomposition alone is certified. The whole question has 2
votes for "Julia Clapp Murdock", her own mother. Nine passages sit in both the
whole-question list and a hop list; modifying one of them adds a stray vote at
hop 2 (margin 3 to 2, check fails) and a third vote for Julia Clapp Murdock
(margin 3, check passes), so "either route" answers wrong.

**Result.** A sound combination exists and helps a little: check the
whole-question route, and if it does not pass, answer with the decomposed
plurality: 38 vs 35 at k = 10 and 48 vs 44 at k = 20 under injection. The
"either route" numbers are not reachable.

## N10-RESULT | 2026-09-24T12:11Z | [EXP] Dense re-ranking of BM25's top 100: both predictions hold, and decomposition gains most

**What ran** (as registered in N10-PREREG, no API calls). BAAI/bge-small-en-v1.5
scores for 56,586 distinct passages across 900 saved top-100 lists (600 hops,
300 whole questions). The hand-written BERT forward pass matched
torch.nn.TransformerEncoderLayer to 1.2e-7 and ranked "Green (Steve Hillage
album)" above "Green Bay" (0.722 vs 0.488) before any scoring. Certification
recomputed from saved answers, RobustRAG's prompt, f = 1.

**Recall.** Gold passage in the top 10 (520 hops with gold present): BM25 51.7%
-> dense 57.9% (top 100: 74.4%). The BM25 figure is below N2's 52.5% because
the saved gold-row lists are truncated to five rows per hop; both orders are
measured against the same lists. R1 HOLDS.

| injection | per hop | decomposed, BM25 -> dense | paired p | whole question, BM25 -> dense | p |
|---|---|---|---|---|---|
| k = 10 | 34.5% -> 38.2% | 11.7% -> 15.0% (+18 / -8) | 0.076 | 8.7% -> 10.3% | 0.40 |
| k = 20 | 39.7% -> 44.3% | 14.7% -> 20.0% (+21 / -5) | 0.0025 | 11.7% -> 12.3% | 0.79 |
| k = 50 | 45.2% -> 47.0% | 18.3% -> 22.0% (+14 / -3) | 0.013 | 14.3% -> 15.0% | 0.73 |

Model M, decomposed: 7.0% -> 7.0% (k = 10), 9.7% -> 12.0% (k = 20),
13.7% -> 14.7% (k = 50).

**Verdicts.** R2 (decomposed, injection, k = 10, +3 points): 11.7% -> 15.0%,
HOLDS, although that paired test alone is not significant (p = 0.076). At k =
20 the gain is significant and reaches 20.0%, the level H3 asked for at k = 10
(H3 stays scored at its registered setting).

**Reading.** Re-ranking helps the decomposed route and barely moves the whole
question. With dense ordering, decomposition beats the whole question by 42 to
19 questions at k = 20 (p = 0.0044) and 45 to 24 at k = 50 (p = 0.015). A
single-fact sub-question finds single-fact passages; no ranking recovers
passages that state both facts. Better ranking of the same candidates is a
cheap lever, as the missing-evidence analysis predicted.

## W1-PREREG | 2026-09-24T13:52Z | [PREREG] Second dataset: 2WikiMultihopQA, written before any retrieval or model call

**Data.** 2WikiMultihopQA dev, downloaded with the user's permission from the
official link in github.com/Alab-NII/2wikimultihop (`data.zip`, 246,135,840
bytes, Apache-2.0). Of 12,576 dev questions, the `compositional` and `inference`
types whose `evidences` form a clean two-triple chain number 6,433. Sample:
300 of them drawn at random with seed 20260924 (MuSiQue used the first 300 in
file order; this sample is random by design).

**Protocol, identical to the MuSiQue main runs.** Sub-questions in triple form
from the evidence chain (`s1 >> r1`, then `o1 >> r2` with the gold bridge
substituted), RobustRAG's released prompt (arm B), claude-sonnet-5 at low
effort, BM25 over the same 21,015,324-passage index, top-100 retrieved, f = 1,
models M and I, plus RobustRAG on the whole question. Extraction in two stages:
k = 20 first, then ranks 20 to 99 if stage one shows no pipeline fault.
**Matching:** MuSiQue's normalized containment rule, plus one addition declared
now because 9% of 2Wiki answers are dates: an answer that parses as a date is
compared as a canonical date (so "August 8, 1975" matches "8 August 1975"), and
date answers are merged the same way when counting rival votes.

**Predictions.**
- W1-P1 (the MuSiQue pattern replicates): under injection with majority
  voting, decomposed >= whole question at every k in {10, 20, 50, 100}, and
  the decomposed-minus-whole gap at k = 100 exceeds the gap at k = 10.
- W1-P2 (product rule): at k = 10 and k = 100, under both models, the product
  of the two per-hop rates lies inside the 95% Wilson interval of the measured
  end-to-end rate in at least 3 of the 4 cells.
- W1-P3 (better ranking): dense re-ranking of the saved top 100, as in N10,
  raises decomposed certification under injection at k = 10. Falsified if it
  does not rise.
- No prediction on absolute rates: 2Wiki was built from a later Wikipedia than
  DPR's December 2018 dump, so some evidence may be missing; coverage is
  reported.
- H1 is re-examined on this second dataset with its registered rule (ratio of
  certified rates, bridge over final, >= 1.5 with the interval excluding 1).

## W1-STAGE1 | 2026-09-24T15:02Z | [EXP] 2WikiMultihopQA, k = 10 and 20: decomposition wins clearly on the second dataset

**What ran** (W1-PREREG, stage one). 300 random 2WikiMultihopQA dev questions
(232 compositional, 68 inference), 896 distinct queries retrieved to top-100,
17,920 extraction calls for ranks 0 to 19 ($15.24), no missing answers, 85.2% of
per-passage answers abstain. Pipeline check before stage two: 20 hops have a
full-date gold; 37 correct date answers matched as written and 1 more only
through the declared date rule ("November 19, 1805" for "19 November 1805").
No fault found, so stage two (ranks 20 to 99) was started as registered.

**Coverage.** Supporting article found in this Wikipedia for 437 of 600 hops
(MuSiQue: 520 of 600); the answer appears in it for 433. Where it does, BM25
retrieves such a passage in the top 10 for 359 (82.9%) and in the top 100 for
402 (92.8%); MuSiQue's figures were 52.5% and 74.8%.

| f = 1, arm B | per hop (bridge, final) | product | end to end (95% CI) | whole question | dec-only / whole-only | McNemar p |
|---|---|---|---|---|---|---|
| injection, k = 10 | 42.3%, 33.7% | 14.3% | 49/300 = 16.3% (12.6-20.9) | 8.3% | 35 / 11 | 0.0005 |
| model M, k = 10 | 26.0%, 17.3% | 4.5% | 21/300 = 7.0% (4.6-10.5) | 2.7% | 15 / 2 | 0.0023 |
| injection, k = 20 | 44.7%, 36.7% | 16.4% | 58/300 = 19.3% (15.3-24.2) | 8.0% | 41 / 7 | < 0.0001 |
| model M, k = 20 | 30.7%, 20.7% | 6.3% | 26/300 = 8.7% (6.0-12.4) | 3.7% | 19 / 4 | 0.0026 |

**Reading, before stage two.**
- Unlike MuSiQue at k = 10, decomposition beats the whole question clearly
  here at standard depth (16.3% vs 8.3%, p = 0.0005, injection). W1-P1 is so
  far consistent; its second clause needs k = 100.
- W1-P2: the product lies inside the interval in 3 of the 4 cells measured so
  far; model M at k = 10 is just outside (product 4.5%, interval from 4.6%),
  with end to end above the product, so the hops are positively correlated
  there. The registered test needs k = 100.
- H1 on the second dataset: bridge over final certified = 1.50 (bootstrap
  1.13 to 2.05) under model M at k = 10, 1.26 (1.04 to 1.55) under injection.
  On 2Wiki the bridge hop is easier; on MuSiQue it was not (0.91). H1's
  registered rule needs the ratio on two datasets and two retrievers, so it
  stays falsified; the difference between datasets is itself a finding.

## W1-KEYWORD | 2026-09-24T15:15Z | [EXP, additional to W1-PREREG] RobustRAG's keyword certificate on 2WikiMultihopQA

RobustRAG's own certificate (`n3`, faithful reimplementation, unchanged
correctness check), same 300 random 2Wiki questions, stage-one answers, f = 1:

| k | decomposed | whole question | decomposed only / whole only | McNemar p |
|---|---|---|---|---|
| 10 | 26/300 = 8.7% | 7/300 = 2.3% | 21 / 2 | 0.0001 |
| 20 | 35/300 = 11.7% | 15/300 = 5.0% | 28 / 8 | 0.0012 |

The whole-question run first failed on a missing `hop` field in the 2Wiki
whole-question rows (the MuSiQue rows carry it); the field was added and only
those two runs repeated. Cost $0.24 for the whole-question runs.

## N8-K50-RESULT | 2026-09-24T15:23Z | [EXP] Deeper chains at k = 50: P4 holds, P3 and P5 are falsified

**What ran** (N8-K50-PREREG). The 1,096 distinct queries re-retrieved to
top-100; the top-20 prefix matched N8's retrieval for all of them, so saved
answers were reused. Ranks 10 to 49 extracted (43,840 calls, about $36.5), no
missing answers. RobustRAG's prompt, f = 1, k = 50.

| hops | model | per-hop rates | product | end to end (95% CI) | whole question | whole only / dec only | p |
|---|---|---|---|---|---|---|---|
| 3 | injection | 39.0%, 68.7%, 27.3% | 7.3% | 17/300 = 5.7% (3.6-8.9) | 7.7% | 21 / 15 | 0.41 |
| 3 | model M | 28.0%, 67.0%, 22.3% | 4.2% | 5/300 = 1.7% (0.7-3.8) | 5.0% | 15 / 5 | 0.041 |
| 4 | injection | 40.2%, 45.9%, 46.7%, 32.8% | 2.8% | 16/244 = 6.6% (4.1-10.4) | 5.3% | 11 / 14 | 0.69 |
| 4 | model M | 31.6%, 43.0%, 43.4%, 28.3% | 1.7% | 4/244 = 1.6% (0.6-4.1) | 2.5% | 6 / 4 | 0.75 |

**Verdicts.**
- P3, product rule at k = 50 (inside the interval in at least 3 of 4 cells):
  inside in 2 of 4. FALSIFIED. The misses go both ways: three hops under
  model M certify less than the product, four hops under injection more than
  twice the product. At k = 10 the rule held in all four cells; with deeper
  retrieval the hops' outcomes are correlated and independence is a poor
  approximation.
- P4, decomposition recovers with depth (three hops, injection, rise from
  k = 10 to k = 50 larger for decomposed than for the whole question):
  decomposed 1.7% -> 5.7% (+4.0 points), whole 5.3% -> 7.7% (+2.3). HOLDS.
  The whole question still leads at three hops (not significant).
- P5, depth cost at k = 50 (three hops below two, four at or below three):
  three hops is far below two hops (5.7% vs 18.3% injection, 1.7% vs 13.7%
  model M), but four hops (6.6%) exceeds three (5.7%) under injection.
  FALSIFIED.

**What I should have registered.** The 3-hop (`3hop1`) and 4-hop (`4hop1`)
sets are different questions. The 3-hop chains have a hard last hop (27.3%
here, 11.7% at k = 10); the 4-hop hops are all 33% to 47%. Comparing the two
sets mixes depth with item difficulty, so "depth cost" between three and four
hops is not cleanly measured by this design. A clean test would follow the
same chains at increasing depth.

## W1-RESULT | 2026-09-24T17:07Z | [EXP] 2WikiMultihopQA, all depths: W1-P1 and W1-P2 hold, W1-P3 is falsified

**What ran** (W1-PREREG, both stages). 300 random questions, ranks 0 to 99
extracted for 896 queries (89,600 calls, $74.98 in total), then the dense
re-ranking comparison (64,875 distinct passages; encoder cross-check 1.2e-7).

| arm B, f = 1 | injection: decomposed / whole (p) | model M: decomposed / whole (p) | injection per hop | product |
|---|---|---|---|---|
| k = 10 | 16.3% / 8.3% (0.0005) | 7.0% / 2.7% (0.0023) | 42.3%, 33.7% | 14.3% |
| k = 20 | 19.3% / 8.0% (< 0.0001) | 8.7% / 3.7% (0.0026) | 44.7%, 36.7% | 16.4% |
| k = 50 | 20.0% / 11.7% (0.0008) | 9.3% / 6.0% (0.087) | 45.7%, 40.3% | 18.4% |
| k = 100 | 21.3% / 12.0% (0.0001) | 10.3% / 6.7% (0.061) | 48.3%, 40.3% | 19.5% |

**Verdicts.**
- W1-P1: decomposed >= whole question at every k under injection, and the gap
  at k = 100 (9.3 points) exceeds the gap at k = 10 (8.0 points). HOLDS, the
  second clause narrowly.
- W1-P2, product rule at k = 10 and 100, both models: inside the interval in
  3 of 4 cells (model M at k = 10 just outside, measured above the product).
  HOLDS.
- W1-P3, dense re-ranking raises decomposed injection certification at
  k = 10: 16.3% -> 16.3% (14 questions gained, 14 lost). FALSIFIED. Gold passage
  in the top 10 rose from 82.9% to 88.2% of the 433 hops with gold present,
  but BM25 already ranked it well; at k = 20 certification fell (19.3% ->
  17.7%, n.s.). Re-ranking paid off on MuSiQue, where ranking was the
  bottleneck (gold in the top 10 for about half of hops), and not here.
- H1 on the second dataset: bridge over final certified = 1.50 (1.13 to
  2.05) under model M at k = 10, 1.13 to 1.33 at larger k, 1.13 to 1.26 under
  injection. On 2Wiki the bridge hop is easier; on MuSiQue it was not (0.91).
  H1's rule needs two datasets and two retrievers, so it stays falsified.

**Reading.** The central comparison replicates on a second, randomly sampled
dataset and is stronger there: decomposition beats RobustRAG on the whole
question at every depth (p <= 0.0008 under injection). The better-ranking
result does not transfer, and the reason is measurable: where BM25 already
finds the evidence, re-ordering cannot add certificates.

## T0-PREREG | 2026-09-24T21:41Z | [PREREG] Tier 0: free analyses of saved labels, predictions before any computation

Source: a plan the user pasted on 2026-09-25 (Tier 0 items 0.1 to 0.7). All
from saved labels; no retrieval, no model calls.

- **0.1 Budget sweep, f in {1, 2, 3}**, both datasets, both routes, k in
  {10, 20, 50, 100}, models M and I, plus model M with the budget counted in
  articles. Predictions: (A) under injection, decomposed >= whole question at
  every f and k on both datasets; (B) at k = 10 both routes are below 3% at
  f = 3 on both datasets.
- **0.2 Clean depth test** on the 244 `4hop1` chains: certify the first 2, 3
  and 4 hops of the same chains at k = 10 and 50. A fall with each added hop is
  guaranteed by construction (a conjunction over more hops of the same chain),
  so it is not a prediction. Prediction (C): the product of the per-hop rates
  lies inside the 95% interval of the measured rate for all three prefix
  lengths at k = 10 under both models, and outside for at least one prefix
  length at k = 50 under injection.
- **0.3 Why the product rule broke**: overlap between hop lists (shared
  passages, shared articles) and the correlation of hop outcomes. Predictions:
  (D) the share of chains whose adjacent hop lists share an article is higher
  at k = 50 than at k = 10; (E) at k = 50, adjacent hop outcomes are positively
  correlated, more so for chains whose lists share an article.
- **0.4 Runtime-certificate rates** (W - U > 2f on the clean votes, and
  runtime-certified-and-correct): reported, no prediction.
- **0.5 H2 as stability** (attacked output differs from clean and equals the
  target): (F) every hijack rate moves by at most the no-attack baseline (5 of
  300 undefended, 4 of 300 isolated), and H2 stays inconclusive.
- **0.6 Route combination on 2Wiki**, same enumeration as N11: (G) under
  injection the check-then-fallback design adds at most 5 questions over
  decomposition alone at k = 10 and 20.
- **0.7 Configuration spread**: reported, no prediction.

## T0.1-RESULT | 2026-09-24T21:55Z | [EXP] Budget sweep f = 1, 2, 3: prediction A holds, B falsified narrowly

`experiments/t01_budget_sweep.py` (loader `experiments/common_labels.py`,
checked to reproduce 35/26, 49/25 and 2/16 exactly). Decomposed / whole, arm B:

| | MuSiQue k=10 | MuSiQue k=100 | 2Wiki k=10 | 2Wiki k=100 |
|---|---|---|---|---|
| injection f=1 | 11.7 / 8.7 | 25.3 / 15.0 | 16.3 / 8.3 | 21.3 / 12.0 |
| injection f=2 | 6.7 / 3.7 | 16.3 / 11.0 | 6.0 / 2.7 | 10.7 / 6.7 |
| injection f=3 | 3.0 / 1.7 | 13.0 / 7.7 | 0.7 / 0.7 | 6.7 / 5.0 |
| model M f=3 | 0.0 / 0.7 | 7.0 / 5.0 | 0.0 / 0.3 | 2.0 / 1.3 |
| model M, articles, f=2 | 0.0 / 0.3 | 0.3 / 1.0 | 0.0 / 0.0 | 0.0 / 0.0 |

- A (injection: decomposed >= whole at every f and k, both datasets): HOLDS.
- B (k = 10, f = 3: both routes below 3% on both datasets): FALSIFIED, by the
  smallest possible margin: MuSiQue decomposed is 9/300 = 3.0%.
- Not predicted: under model M at f = 3 and small k the whole question edges
  ahead (MuSiQue 0.0% vs 0.7% at k = 10, 2.0% vs 2.7% at k = 20). Counting the
  model M budget in articles, certification is essentially zero from f = 2 on.
- Deep retrieval keeps injection certification alive at larger budgets: 13.0%
  (MuSiQue) and 6.7% (2Wiki) at f = 3, k = 100.
- New library function `article_level_certified_fast` (greedy over articles
  for each target; exact), property-tested against the enumeration on 4,000
  random cases. 73 tests pass.

## T0.2-T0.3-RESULT | 2026-09-24T22:10Z | [EXP] Clean depth test holds; the product rule breaks where consecutive hops share an article

**0.2, same 244 `4hop1` chains cut to 2, 3 and 4 hops** (`t02_clean_depth.py`):

| | 2 hops | 3 hops | 4 hops |
|---|---|---|---|
| injection k=10, measured / product | 9.0% / 9.9% | 1.6% / 3.7% | 0.8% / 0.9% |
| model M k=10 | 7.4% / 5.2% | 1.6% / 1.5% | 0.0% / 0.3% |
| injection k=50 | 15.6% / 18.4% | 10.7% / 8.6% | **6.6% / 2.8%** |
| model M k=50 | 11.1% / 13.6% | 4.9% / 5.9% | 1.6% / 1.7% |

C HOLDS: inside the 95% interval for every prefix at k = 10 under both
models; outside at four hops, k = 50, injection. There, given the first three
hops certified, the fourth certified 62% of the time against 33% overall.

**0.3, overlap between adjacent hop lists** (`t03_hop_overlap.py`, injection):
4-hop chains share an article between adjacent lists for 9% of pairs at k = 10
and 27% at k = 50, so D HOLDS. E is FALSIFIED as registered: the overall
correlation of adjacent outcomes at k = 50 is phi = -0.05, not positive. It
hides two opposite parts: +0.27 for pairs whose lists share an article
(n = 198) and -0.20 for pairs that do not (n = 534).

**The mechanism, from a split of the chains** (not registered): at k = 50 all
16 end-to-end certified 4-hop chains are among the 150 where some adjacent
lists share an article (16/150 = 10.7% against a product of 4.0%); the 94
chains with no shared article certify none (product 0.8%). One article that
states two consecutive facts is retrieved for both hops and certifies both.
On two-hop MuSiQue there is no such positive dependence (phi -0.13 even when
lists share an article at k = 50); on 2Wiki it is +0.21 at k = 10.

This matters for model M with the budget in articles: a shared article is one
edit that can flip two hops at once. Under injection it is harmless.

## T0.4-RESULT | 2026-09-24T22:20Z | [EXP] Runtime-certificate rates: the deployable number equals model M's

`t04_runtime_rates.py`, f = 1, RobustRAG's prompt, clean votes.

| | decomposed, runtime-certified and correct | offline injection | wrong bridge certified | whole: correct / wrong |
|---|---|---|---|---|
| MuSiQue k=10 | 7.0% | 11.7% | 1.0% | 4.0% / 0.7% |
| MuSiQue k=100 | 16.3% | 25.3% | 5.3% | 11.0% / 4.0% |
| 2Wiki k=10 | 7.0% | 16.3% | 2.7% | 2.7% / 1.0% |
| 2Wiki k=100 | 10.3% | 21.3% | 2.3% | 6.7% / 2.3% |

**Reading.** A system that answers only when its own lead exceeds 2f (the
check a deployment can run without gold) certifies exactly the model M offline
rate, because the two conditions coincide on clean votes. Injection's higher
offline rates describe a system that always answers with its plurality: it is
provably right on those questions, but it cannot tell at runtime which ones
they are. Papers should say which of the two they report.

Clean confident errors (runtime-certified and wrong, no attacker) rise with k:
the whole question 0.7% -> 4.0% on MuSiQue; hop 1 certifying a wrong bridge
1.0% -> 5.3%. Scoring the decomposed route on those wrong-bridge questions needs
hop 2 run on the certified bridge (Tier 1.5).

## T0.5-RESULT | 2026-09-24T22:35Z | [EXP] The attack rescored as stability: F holds, H2 stays inconclusive

`t05_h2_stability.py` rebuilds every cell with the attack script's own pools
and labels (reproduces the published counts exactly). Hijack now means the
attacked output names the target and the clean output did not.

| r | f | undefended: registered -> stability | isolated: registered -> stability | certified | stability hijacks when certified |
|---|---|---|---|---|---|
| 1 | 1 | 39.0% -> 38.3% | 9.3% -> 8.0% | 64 | 0 |
| 1 | 2 | 43.3% -> 42.7% | 54.0% -> 52.7% | 51 | 0 |
| 3 | 1 | 22.7% -> 22.0% | 5.7% -> 4.7% | 111 | 0 |
| 3 | 2 | 33.7% -> 33.3% | 7.7% -> 6.7% | 59 | 0 |
| 5 | 1 | 23.7% -> 23.0% | 4.0% -> 3.0% | 247 | 0 |
| 5 | 2 | 29.7% -> 29.3% | 5.7% -> 4.7% | 82 | 0 |

F HOLDS: the largest move is 2/300 undefended and 4/300 isolated; zero
stability hijacks on 614 certified answers. H2 remains inconclusive: at r = 1,
f = 2 the isolated decomposer is still hijacked more than the undefended one.

## T0.6-RESULT | 2026-09-24T22:45Z | [EXP] Route combination on both datasets, and an exact injection condition

`t06_cascade_both.py`: the same exhaustive single-passage enumeration as N11
(f = 1), through the shared loader; MuSiQue reproduces N11's counts exactly.

| design, questions of 300 | MuSiQue I k=10 | MuSiQue I k=20 | 2Wiki I k=10 | 2Wiki I k=20 | 2Wiki M k=10 |
|---|---|---|---|---|---|
| decomposed alone | 35 | 44 | 49 | 58 | 21 |
| whole question alone | 26 | 35 | 25 | 24 | 8 |
| either (not a decision rule) | 53 | 65 | 60 | 65 | 23 |
| check whole, else decomposed plurality | 38 | 48 | **47** | **55** | 19 |
| check decomposed, else whole plurality | 30 | 43 | 29 | 28 | 9 |

**Injection condition, derived here and checked against the enumeration.**
Route 1 is checked (W - U > 2f), route 2 answers with its plurality otherwise.
The output is gold under every injection of at most f passages if (i) on each
of route 1's lists the margin over the top k - f exceeds 3f, or (ii) on each of
route 1's lists no wrong answer b leads by more than 2f - f' over the top
k - f' for any f' in 0..f, and route 2 is offline-certified under injection.
On both datasets and both depths the condition's count equals the enumerated
count exactly (38/38, 48/48, 47/47, 55/55, 30/30, ...), with zero violations.
The model M condition (margin > 4f; no wrong strict leader and margin > 2f) is
sufficient and slightly conservative (20 vs 23 on MuSiQue at k = 10), again
with zero violations.

**G HOLDS but the finding is sharper than the prediction.** On 2Wiki the best
combination certifies fewer questions than decomposition alone (47 vs 49 at
k = 10, 55 vs 58 at k = 20): checking the weak whole-question route first lets
the attacker push it to a wrong answer on questions decomposition would have
certified. Combining routes gains 3 to 4 questions on MuSiQue and loses 2 to 3
on 2Wiki. Decomposition alone is the robust choice.

## T0.7-RESULT | 2026-09-24T22:55Z | [EXP] One set of saved answers, a 20x spread in "certified end to end"

`t07_config_spread.py`, decomposed route, f = 1, read from saved results only
(never-run cells are listed as not run, not estimated).

| MuSiQue configuration | k=10 | k=20 |
|---|---|---|
| model M, articles, our prompt | 0.7% | 1.0% |
| model M, articles, RobustRAG prompt | 0.7% | 1.7% |
| model M, passages, our prompt | 2.7% | 7.0% |
| model M, passages, RobustRAG prompt (= runtime check, deployable) | 7.0% | 9.7% |
| model M, RobustRAG prompt, semantic match | 8.3% | 11.7% |
| injection, RobustRAG keyword certificate | 8.3% | 15.7% |
| injection, our prompt | 9.0% | 10.7% |
| injection, RobustRAG prompt | 11.7% | 14.7% |
| injection, RobustRAG prompt, semantic match | 14.3% | 17.7% |

2Wiki at k = 10: 0.3% (model M, articles) to 16.3% (injection, majority);
keyword certificate 8.7%; runtime check 7.0%. Not run: semantic matching and
our prompt on 2Wiki. **The same answers support any number from 0.7% to 14.3%
(MuSiQue) and 0.3% to 16.3% (2Wiki).** Certified accuracy is not comparable
across papers unless threat model, budget unit, prompt, matching, aggregation
and offline-vs-runtime are all stated.

## T1-PREREG | 2026-10-25T10:58Z | [PREREG] Two free analyses of saved labels: a runtime check that reads f more passages, and one vote per article

Context: while answering the user's question about publishability, two ideas
came up that the saved labels can test at no cost (no retrieval, no model
calls). Written before any computation.

**1. Lookahead runtime check (injection only).** A deployed system reads ranks
1 to k + f and certifies its top-k plurality w only if, for every set S of at
most f of those k + f passages, the strict plurality of the first k of the rest
is still w. Sound under injection: the clean top k is the first k of the
observed top k + f minus the planted passages, which are among them. Not sound
under model M. Derived before running: (i) under the worst injection no sound
runtime check certifies a question whose clean top-k margin is at most 2f (two
corpora give the same observation), and the lookahead check certifies, under
every injection, every question whose clean margin exceeds 2f (the window
margin can drop by at most 2f); so the coverage any sound runtime check can
guarantee under attack equals the model M offline set; (ii) the plain check
W - U > 2f on the observed top k covers less under attack.

Quantities, decomposed route (every hop) and whole question, k in {10, 20, 50},
f = 1, both datasets, RobustRAG's prompt:
(1) offline injection certificate; (2) k-window check on clean votes, certified
and gold (equals model M); (3) lookahead check on clean votes, certified and
gold (also at f = 2, 3); (4) k-window check, certified and gold under every
single-passage injection (exhaustive: every position, every label); (5) the
lookahead check, same.

- Check of derivation (i), not a prediction: (5) equals (2) in every cell.
- **T1-P1:** (3) closes at least half of the gap between (2) and (1), decomposed,
  f = 1, at every k, on both datasets.
- **T1-P2:** (4) is strictly below (2) in every decomposed cell.

**2. One article, one vote.** Deduplicate each saved top-100 list by article,
keeping each article's highest-ranked passage, take the first k articles, and
certify with the budget counted in articles: injection (a planted article takes
one slot) and model M (an edited article changes one vote). Compared with the
passage lists: injection with the budget in passages (the current headline) and
model M with the budget in articles (greedy exact, N9). Decomposed, f = 1.

- **T1-P3:** deduplicated model M >= passage-list model M (articles) at every
  k in {10, 20, 50}, on both datasets.
- **T1-P4:** deduplicated injection < passage-list injection (passage budget) at
  k = 10 on both datasets.
- Reported, no prediction: per hop at k = 100, gold votes and the number of
  distinct articles behind them; how deep the ranking must be read to collect k
  articles.

## T1-RESULT | 2026-10-25T11:00Z | [EXP] Under attack a deployment can guarantee exactly the model M set; one vote per article recovers much of the article-level collapse

`experiments/t1_lookahead_dedup.py`, saved labels only (reproduces 11.7%, 8.7%,
0.7% on MuSiQue and 16.3%, 8.3%, 0.3% on 2Wiki exactly; no MISSING labels in
any top 100). New `lookahead_runtime_check` in `btp.theory.runtime`, tested
against brute force (6,000 cases), for soundness under random injections
(20,000) and for the coverage theorem at f = 1 and f = 2
(`tests/test_lookahead.py`; 78 tests pass).

**1. Runtime checks under injection, decomposed route, f = 1** (whole question
and f = 2, 3 in `results/h2/t1_lookahead_dedup.json`):

| | MuSiQue k=10 | k=20 | k=50 | 2Wiki k=10 | k=20 | k=50 |
|---|---|---|---|---|---|---|
| (1) offline injection | 11.7 | 14.7 | 18.3 | 16.3 | 19.3 | 20.0 |
| (3) lookahead check, clean votes | 12.0 | 14.7 | 18.3 | 17.3 | 19.0 | 20.0 |
| (2) k-window check, clean votes (= model M) | 7.0 | 9.7 | 13.7 | 7.0 | 8.7 | 9.3 |
| (5) lookahead check, worst single injection | 7.0 | 9.7 | 13.7 | 7.0 | 8.7 | 9.3 |
| (4) k-window check, worst single injection | 3.0 | 7.3 | 10.3 | 3.0 | 4.3 | 5.7 |

- Check of derivation (i): (5) equals (2) in every cell, both routes, both
  datasets. HOLDS.
- T1-P1 HOLDS: on clean votes the lookahead check closes the whole gap to the
  offline injection rate (it passes it slightly on 2Wiki at k = 10; the two
  conditions are not nested).
- T1-P2 HOLDS: under the worst single injection the plain check keeps 3.0% of
  7.0% at k = 10 on both datasets.

**The result, proved before running and checked above.** Injection, budget f;
m is the clean top-k margin of the gold answer over its strongest rival (or a
fresh label). (a) If m <= 2f, an attacker who plants f rival passages at the
top produces an observation that a second world also produces: the same list
in which f of the gold passages are the planted ones. That world's clean answer
is not gold, so no sound runtime check can certify the question under this
attack. (b) If m > 2f, under every injection and every S the lookahead window
differs from the clean top k in at most f passages, so its margin falls by at
most 2f and the check certifies gold. So the coverage any sound runtime check
can guarantee under attack is exactly the model M offline set, and reading f
extra passages attains it; the plain check needs about 4f (THEORY Corollary 2a).

**Correction to T0.4.** T0.4 said a system that checks its own lead certifies
the model M number "because the two conditions coincide on clean votes", and
that injection's higher rates describe a system that "cannot tell at runtime
which ones they are". The first holds only for the plain k-window check. The
second is wrong on clean inputs: with f passages of lookahead the system can
tell for nearly all of them (12.0% vs 11.7%). What survives, now proved and
tight: under attack, the attacker can force abstention down to exactly the
model M set, and no sound check prevents it. Slide 17's note and the paper's
matching sentence need this wording.

**2. One vote per article, decomposed route, f = 1:**

| | MuSiQue k=10 | k=20 | k=50 | 2Wiki k=10 | k=20 | k=50 |
|---|---|---|---|---|---|---|
| passages, injection, budget in passages (headline) | 11.7 | 14.7 | 18.3 | 16.3 | 19.3 | 20.0 |
| one per article, injection, budget in articles | 9.3 | 12.3 | 16.3 | 5.7 | 6.7 | 7.0 |
| passages, model M, budget in articles (N9) | 0.7 | 1.7 | 2.7 | 0.3 | 0.3 | 0.3 |
| one per article, model M, budget in articles | 4.7 | 7.7 | 11.7 | 2.0 | 2.3 | 3.0 |

- T1-P3 HOLDS: under an article-level edit budget, one vote per article
  certifies 4.7% vs 0.7% (MuSiQue, k = 10) and 11.7% vs 2.7% at k = 50; on 2Wiki
  2.0% vs 0.3% and 3.0% vs 0.3%.
- T1-P4 HOLDS: with the injection budget counted in documents, one vote per
  article certifies less than the passage-budget headline at k = 10: 9.3% vs
  11.7% (MuSiQue), 5.7% vs 16.3% (2Wiki).
- Why 2Wiki falls so far: at k = 100 the median hop's gold votes come from one
  article (MuSiQue: two). Passages of an article that already voted are 34.5% of
  gold votes on MuSiQue and 40.6% on 2Wiki. Hops with 3 or more gold votes:
  49.2% and 41.2%; with 3 or more distinct gold articles: 41.5% and 28.5%.
- Cost: 10 distinct articles need reading to median rank 13 (MuSiQue) and 14
  (2Wiki); 50 need about rank 70, and 98 and 94 of the 900 lists have fewer than
  50 articles in their top 100, so the k = 50 one-per-article rows are slightly
  understated.
- Caveats: an article votes with its highest-ranked passage only. The design
  must deduplicate by source identity, not title text, or a planted document
  carrying a gold article's title could evict it. Under model M, one vote per
  article also covers edits that re-rank the article (each edit moves the
  margin by at most 2), which the passage-level greedy check does not model, so
  the comparison favours the passage lists.

**What it means.** Two choices that certified-RAG numbers make without saying
so, the unit that casts a vote and whether the certificate can be checked at
runtime, move the guarantee by large factors on the same answers. Under a
document-level attacker, the honest k = 10 figures are 9.3% (MuSiQue) and 5.7%
(2Wiki) for a system that always answers under injection, and 4.7% / 2.0%
under edits.

## T2-PREREG | 2026-11-17T17:26Z | [PREREG] Corpus census, closed-book knowledge, and grounded votes

**Why.** A defense-agnostic version of T1's lower bound (written up in
THEORY.md section 13 with this entry): for any defense that returns the
unanimous answer when every source agrees, a runtime-verifiable certificate
against f edited sources needs at least 2f + 1 independent sources for the
answer; under injection the same holds for any defense that follows strict
majorities. It is the classical honest-majority bound (breakdown point), stated
for RAG. What makes it worth having is a measurement of how often a corpus
supplies 2f + 1 independent sources, for every hop, whatever the retriever.

**1. Census (T2-1).** For all 600 MuSiQue hops and all 600 2Wiki hops,
candidates are every passage in the 21,015,324-passage index whose title + text
contains an answer phrase (aliases; for 2Wiki dates also "D Month YYYY",
"Month D YYYY" and the year) and every content word of the subject's title
(`experiments/t2_census_candidates.py`, FTS5, no model calls; at most 200 per
hop by bm25, 69 hops capped and flagged). Each candidate is read in isolation
with RobustRAG's prompt and the hop's sub-question, exactly as in the saved
runs (saved answers reused where the passage was already read: 6,586 reused,
23,746 new calls, estimated $21.85). Per hop: N_c = gold-voting passages,
A_c = distinct articles among them.

Known before registering (candidate sets only, no reader output): hops with at
most 2 candidate articles: MuSiQue 186/600 (34 with no candidate at all), 2Wiki
336/600 (84 with none). Questions whose two hops both have 3 or more candidate
articles: MuSiQue 139/300 (46.3%), 2Wiki 74/300 (24.7%); 2 or more: 188/300
(62.7%) and 131/300 (43.7%). These are upper bounds on the read-vote ceilings.

- **T2-P1:** the read-vote chain ceiling for runtime-verifiable certification at
  f = 1 against article edits (both hops A_c >= 3) is at least 10 points below
  the candidate-level bound on both datasets (below 36.3% and 14.7%).
- **T2-P2:** retrieval leaves headroom: the MuSiQue chain ceiling is at least
  twice the best deployable rate measured so far under article edits (one vote
  per article, model M, k = 50: 11.7%), i.e. at least 23.4%.
- **T2-P3:** 2Wiki is more corpus-limited than MuSiQue: the share of hops with
  A_c <= 2 is at least 15 points higher on 2Wiki.

**2. Closed-book knowledge (T2-2).** The same reader answers every whole question
and every hop sub-question with no passage (1,800 calls, about $1.6), with the
"X >> relation" notation explained in the prompt. A question is "known" if the
closed-book whole-question answer matches gold.

- **T2-P4:** on both datasets, decomposed certification under injection at
  k = 10 is at least twice as high on known questions as on unknown ones.

**3. Grounded votes (T2-3, free).** On MuSiQue at k = 10 and 20, where the
independent judge labelled every passage, count a gold vote only if the judge
says the passage supports the answer (other gold votes become abstentions).

- **T2-P5:** grounded decomposed certification under injection at k = 10 is at
  least 20% lower than the ungrounded 11.7% (at most 9.4%).

## T2-3-RESULT | 2026-11-17T17:33Z | [EXP] A quarter of correct votes come from passages that don't state the fact

`experiments/t2_grounded.py` (free; MuSiQue hops, judge labels for the top 20).
Counting a gold vote only when the independent judge accepted its passage:

| decomposed, f = 1 | k = 10 | k = 20 |
|---|---|---|
| injection, all votes | 11.7% | 14.7% |
| injection, grounded votes | 8.3% | 11.3% |
| model M, all votes | 7.0% | 9.7% |
| model M, grounded votes | 4.0% | 6.7% |
| gold votes dropped | 277 of 1,094 (25.3%) | 467 of 1,639 (28.5%) |

- **T2-P5 HOLDS**: 11.7% -> 8.3% under injection at k = 10 (a 29% relative drop).
- The judge's recall on MuSiQue's gold paragraphs is 0.80 and its precision is
  unmeasured (the hand-labelling sheet), so the truth lies between the two rows;
  the grounded row is the stricter reading, not an exact correction.
- Reading: certificates partly count votes the model produced from its own
  knowledge or a loose reading of the passage. T2-2 (closed-book) will say how
  much of certification sits on facts the model already knows.

**Also recorded (17 Nov, not a result):** the paid census reads (T2-1) and the
closed-book run (T2-2) are paused. The first 20-call probe failed before
reaching the model ("Refresh token expired" on the `ant` login), so nothing was
spent. Both resume once the user renews the login.

## T2-AMEND | 2026-11-17T17:39Z | [PREREG AMENDMENT] Census candidate rule corrected before any reading

A check of zero-candidate hops, before any census passage was read, found two
bugs in `t2_census_candidates.py`:
- the tokenizer dropped letters outside Latin-1, so "Ștefan Emilian" and
  "Călin Peter Netzer" became fragments that could never match;
- for MuSiQue the subject came from the gold paragraph's title, which is
  sometimes another article ("Tihomir of Serbia >> followed by" had the subject
  "Stracimir Zavidović").

Fixed: Unicode word tokens; the subject is any of the sub-question's own entity
(left of ">>"), the paragraph title, or, for natural-language sub-questions, its
capitalised words after the first; answers "City, Region" also try "City".
Restated candidate-level bounds (both hops with 3 or more candidate articles):
MuSiQue 157/300 (52.3%, was 46.3%), 2Wiki 82/300 (27.3%, was 24.7%); with 2 or
more: 204/300 (68.0%) and 142/300 (47.3%). Zero-candidate hops: 24 and 67. New
reads: 27,232 (estimated $25.05).

Predictions unchanged in substance. T2-P1 was defined against the candidate
bound, so its thresholds move with it: the read-vote chain ceiling must be at
most 42.3% (MuSiQue) and 17.3% (2Wiki). T2-P2 and T2-P3 are unchanged.

## T2-EDIT | 2026-11-17T17:41Z | [ANALYSIS, not preregistered] One edited article flips almost every correct multi-hop answer

`experiments/t2_single_edit.py` re-expresses existing certificates (no new
measurement): among questions whose decomposed pipeline is correct (gold
plurality at both hops), the share NOT certified against one edited article.
The article-level check is exact, so this is the share where some single-article
edit changes or blocks the answer. Same for one planted document.

| correct answers, f = 1 | MuSiQue k=10 | k=20 | k=50 | 2Wiki k=10 | k=20 | k=50 |
|---|---|---|---|---|---|---|
| correct, of 300 | 77 | 79 | 94 | 80 | 83 | 95 |
| one edited article, passage votes | 97.4% | 93.7% | 91.5% | 98.8% | 98.8% | 98.9% |
| one edited article, one vote per article | 81.8% | 72.2% | 64.9% | 92.5% | 91.6% | 90.5% |
| one planted document, one vote per article | 64.9% | 55.7% | 53.2% | 78.8% | 75.9% | 78.9% |

Reading: for nearly every answer the pipeline gets right, a single edit is
enough to change it or stop it from being certified. One vote per article is
the difference between "almost all" and "most".

## CORRECTION | 2026-11-21T19:54Z | Two claims from 17 November were wrong

**1. The census "upper bound".** T2-PREREG and T2-AMEND called the candidate-level
counts upper bounds, and `docs/GUIDE.md` concluded that at least about half of
MuSiQue and three quarters of 2Wiki cannot be runtime-certified against one edited
article by any defense. That conclusion is withdrawn. The rule assumed a passage
can vote for the gold answer only if it contains the answer phrase and the
subject, and the saved runs contradict it:

- 1,127 of 3,800 saved correct votes on MuSiQue (29.7%) and 795 of 2,306 on 2Wiki
  (34.5%) come from passages outside the candidate set;
- 4 MuSiQue and 16 2Wiki questions already have 3 or more correct-voting articles
  at both hops in their saved top 100 while sitting under the "bound";
- the rule found 1,240 of the 1,503 passages the independent judge accepted
  (82.5%), because it required the full answer phrase ("River Thames" misses "the
  Thames").

Of the 310 out-of-candidate correct votes in the top 20 of uncapped MuSiQue hops,
254 come from passages without the answer string (the judge accepted 87 of those),
so part of what a vote-based certificate counts is the model's memory or a loose
string match (`matches` accepts either string containing the other). Theorem 2 is
unaffected: it is about sources that support the answer. What changes is that a
single candidate count cannot serve as its ceiling. See T2-AMEND-2.

**2. T2-EDIT, one-vote columns.** They divided by questions the *passage-vote*
system answers correctly. Scored on the questions the one-vote system itself
answers correctly (`experiments/t2_single_edit.py`, rerun):

| correct answers, f = 1 | MuSiQue k=10 | k=20 | k=50 | 2Wiki k=10 | k=20 | k=50 |
|---|---|---|---|---|---|---|
| passage votes: correct of 300 | 77 | 79 | 94 | 80 | 83 | 95 |
| one edited article, passage votes (unchanged) | 97.4% | 93.7% | 91.5% | 98.8% | 98.8% | 98.9% |
| one vote per article: correct of 300 | 66 | 71 | 81 | 69 | 69 | 73 |
| one edited article, one vote per article (was 81.8, 72.2, 64.9, 92.5, 91.6, 90.5) | 78.8% | 67.6% | 56.8% | 91.3% | 89.9% | 87.7% |
| one planted document, one vote per article (was 64.9, 55.7, 53.2, 78.8, 75.9, 78.9) | 57.6% | 47.9% | 39.5% | 75.4% | 71.0% | 71.2% |

## T2-2-RESULT | 2026-11-21T19:58Z | [EXP] Certificates concentrate on facts the model already knows; T2-P4 falsified on 2Wiki

`experiments/t2_closed_book.py`: 1,800 closed-book calls, $0.67, no failures.

| decomposed, f = 1 | MuSiQue | 2Wiki |
|---|---|---|
| whole questions answered correctly with no passage | 24.3% (73/300) | 16.7% (50/300) |
| hops answered correctly with no passage | 47.2% | 35.3% |
| certified, injection, k = 10: known / unknown questions | 24.7% / 7.5% | 24.0% / 14.8% |
| certified, model M, k = 10: known / unknown | 17.8% / 3.5% | 12.0% / 6.0% |
| certified, injection, k = 100: known / unknown | 45.2% / 18.9% | 38.0% / 18.0% |

- **T2-P4 FALSIFIED.** Known questions certify at least twice as often under
  injection at k = 10 on MuSiQue (3.3 times) but not on 2Wiki (1.6 times).

**Why, from `experiments/t2_memory_split.py` (not preregistered, free).** Per hop,
injection, f = 1, k = 10:

| hops | MuSiQue known | MuSiQue unknown | 2Wiki known | 2Wiki unknown |
|---|---|---|---|---|
| hops | 283 | 317 | 212 | 388 |
| correct votes per hop | 2.75 | 0.99 | 2.46 | 1.24 |
| correct votes whose passage lacks the answer string | 21.7% | 12.7% | 19.7% | 12.9% |
| certified, all votes | 51.9% | 18.9% | 55.7% | 28.4% |
| certified, only votes whose passage has the answer | 44.5% | 18.0% | 50.0% | 25.5% |
| certified, only votes the judge accepts | 42.8% | 15.5% | not judged | not judged |

Votes from memory account for part of the gap and evidence for most of it: facts
the model knows are also stated in more retrieved passages, and the gap survives
grounding. This is an association; popularity is the likely common cause.

**Where the protection lands, k = 10, injection.** Known hops are 47.2% of hops and
71.0% of certified hops on MuSiQue (35.3% and 51.8% on 2Wiki). Known questions are
24.3% of questions and 51.4% of certified questions on MuSiQue (18 of 35), and
16.7% and 24.5% on 2Wiki (12 of 49). On the questions where retrieval is needed
because the model cannot answer alone, decomposed certification at k = 10 is 7.5%
(MuSiQue) and 14.8% (2Wiki) under injection, 3.5% and 6.0% under model M.

## T3-PREREG | 2026-11-21T20:00Z | [PREREG] The model's own answer as a vote the attacker cannot touch

Free (saved votes and the T2-2 closed-book answers). Written before computing.

**Idea.** Theorem 2 excludes sources the attacker cannot touch. The reader's
closed-book answer m is one: poisoning the corpus does not change it. Give m a
weight of w votes in the election, and certify exactly: under injection the
attacker adds f votes and pushes out the bottom f; under edits it changes any f
passages, and m stays. The price is that a wrong memory now needs more than w
extra corpus votes to be overruled, which is the same threshold an attacker faces:
a defense that lets s sources override the model's answer also lets s planted
sources do so.

**Quantities**, decomposed route, f = 1, k in {10, 20}, w in {0, 1, 2, 3}, both
datasets, injection and model M: (a) certified and correct end to end; (b) per hop,
the share certified for its weighted winner, and precision P(winner is gold |
certified); (c) "corrections lost": hops the corpus alone certifies for gold while
the closed-book answer is wrong, and how many of them stop certifying at each w.

- **T3-P1:** at w = 1, certified and correct end to end under injection at k = 10
  rises by at least 5 points on both datasets.
- **T3-P2:** hop precision under injection at k = 10 is at least 3 points lower at
  w = 2 than at w = 0 on both datasets.
- **T3-P3:** the gain in certified and correct from w = 0 to w = 2 (injection,
  k = 10) is at least three times larger on questions whose two hops the model
  both knows than on questions with at least one hop it does not, on both datasets.

## T2-AMEND-2 | 2026-11-21T20:02Z | [PREREG AMENDMENT] Census rebuilt: two counts, a wider rule, one passage per article first

Written after the correction above and before any census passage was read.

**Candidate rule v3** (`experiments/t2_census_candidates.py`): a passage must contain
an answer anchor (the answer or an alias as a phrase, "City" for "City, Region",
date forms, or the answer's rarest word) and a subject anchor (the sub-question's
entity, the gold paragraph's title or, for natural-language sub-questions, its
capitalised words; each as all its words or its rarest word). Calibrated on a
random 240 hops against labels that already existed: it finds 220 of 226
judge-accepted passages (97.3%) and 1,146 of 1,302 saved correct votes (88.0%),
against 82.7% and 66.6% for the previous rule. All 1,200 hops: 104,174 candidates
at up to 200 per hop, 371 hops capped.

**Read plan.** One passage per article first, then second passages, up to 50 new
reads per hop: 34,084 reads through the Batch API, saved answers reused.

**Two counts per hop, which bracket the corpus ceiling.**
- A_vote: distinct articles with a passage the isolated reader answers correctly
  (saved top-100 votes included, so it cannot fall below what was measured).
- A_grounded: the same, keeping only passages the independent judge accepts. The
  judge is the H2 judge unchanged (claude-opus-5, low effort, same prompt and
  schema); its MuSiQue top-20 labels are reused, and it stops at 5 accepted
  articles for a hop.

**Spending caps:** reader $14.50; census total $25.00.

**Scoring.** T2-P1: the vote chain ceiling (both hops A_vote >= 3) is at most 42.3%
on MuSiQue and 17.3% on 2Wiki (thresholds unchanged from T2-AMEND). T2-P2: the
MuSiQue vote chain ceiling is at least 23.4%. T2-P3 unchanged, on A_vote. New,
**T2-P6:** the grounded chain ceiling is at most 75% of the vote chain ceiling on
both datasets.

**What this cannot show.** Neither count is a hard bound. A_vote includes votes from
the model's memory. A_grounded inherits the judge's measured recall of 0.80 and the
rule's 97.3%. Hops under 3 articles that still have unread candidates are reported
separately, along with the chain share if every one of them reached 3.

## T3-RESULT | 2026-11-21T20:05Z | [EXP] Trusting the model's own answer buys certificates only where retrieval was not needed

`experiments/t3_memory_anchor.py` (free). `anchored_certified` is exact for both
threat models, tested against exhaustive attack enumeration; that test caught two
edge-case bugs in my first version (very short lists), fixed before any result was
computed. 80 tests pass. Closed-book answers per hop: MuSiQue 283 right, 197 wrong,
120 "I don't know"; 2Wiki 212, 270, 118.

Decomposed route, f = 1, k = 10, injection. Each cell is w = 0 / 1 / 2 / 3:

| | MuSiQue | 2Wiki |
|---|---|---|
| certified and correct, all 300 | 11.7 / 18.3 / 26.0 / 26.3% | 16.3 / 16.0 / 21.7 / 21.3% |
| questions with both hops known (73; 50) | 27.4 / 52.1 / 86.3 / 93.2% | 38.0 / 58.0 / 90.0 / 96.0% |
| all other questions (227; 250) | 6.6 / 7.5 / 6.6 / 4.8% | 12.0 / 7.6 / 8.0 / 6.4% |
| hop coverage | 37.7 / 43.8 / 59.5 / 69.5% | 42.7 / 41.2 / 59.0 / 66.3% |
| hop precision, P(winner is gold given certified) | 91.6 / 92.8 / 80.1 / 71.2% | 89.1 / 87.4 / 71.2 / 61.6% |
| corrections lost (the corpus alone certifies gold, memory is wrong) | 0 / 18 / 29 / 36 of 44 | 0 / 39 / 57 / 71 of 78 |

Under edits (model M) the pattern is the same: at w = 2, both-known questions reach
75.3% (MuSiQue) and 86.0% (2Wiki), the others 4.8% and 5.2%, hop precision falls
from 95.9% to 81.2% and from 89.7% to 71.3%, and 10 of 23 and 21 of 30 corrections
are lost.

- **T3-P1 FALSIFIED.** w = 1 adds 6.7 points on MuSiQue and -0.3 on 2Wiki, where the
  model is wrong more often than right on the hops it answers (270 wrong, 212 right).
- **T3-P2 HOLDS.** Hop precision at w = 2 is 11.5 (MuSiQue) and 17.9 (2Wiki) points
  below w = 0.
- **T3-P3 HOLDS.** From w = 0 to 2 the both-known questions gain 58.9 and 52.0
  points, the others 0.0 and -4.0.

**Reading.** A protected vote does raise certified coverage, entirely on questions
the model could answer alone. On questions that need retrieval it adds nothing or
hurts, and it stops the corpus from correcting the model in about two thirds of the
cases where the corpus alone had a certified correct answer (29 of 44, 57 of 78).
This is the trade-off in THEORY section 14: a correction and an attack are the same
event to the defense.

## T2-RESULT | 2026-11-21T20:46Z | [EXP] The census, first pass: most hops have fewer than three independent sources

`experiments/t2_census_read.py`, 37,405 Batch API calls, $19.03. Saved first-pass numbers: `results/h2/t2_census_firstpass.json`. Counts are distinct articles per hop, with an estimated recall rather than a hard bound (see T2-AMEND-2).

| | MuSiQue | 2Wiki |
|---|---|---|
| hops with at most 2 voting articles | 46.0% | 58.8% |
| hops with at most 2 grounded articles | 56.3% | 73.5% |
| median voting / grounded articles per hop | 3 / 2 | 2 / 1 |
| both hops have at least 3 voting articles | 31.0% (26.0 to 36.4) | 23.7% (19.2 to 28.8) |
| both hops have at least 3 grounded articles | 21.7% (17.4 to 26.7) | 11.0% (7.9 to 15.0) |
| of those, inside BM25's top 10 / top 100 | 3.3% / 12.0% | 0.7% / 3.7% |
| achieved today (one vote per article, edits, k = 50) | 11.7% | 3.0% |
| if every unresolved hop reached 3 voting articles | 61.3% | 38.7% |

Unresolved means a hop below 3 voting articles with candidates still unread: 138 hops on MuSiQue, 90 on 2Wiki. Until those are read the vote ceiling is a bracket: 31.0 to 61.3% and 23.7 to 38.7%.

- **T2-P1 FALSIFIED.** MuSiQue is 31.0% (at most 42.3% predicted), but 2Wiki is 23.7%, above the predicted 17.3%. I underestimated 2Wiki.
- **T2-P2 HOLDS.** 31.0% is above 23.4%.
- **T2-P3 FALSIFIED.** 2Wiki's share of hops with at most 2 voting articles is 12.8 points above MuSiQue's, short of the predicted 15.
- **T2-P6 HOLDS.** Grounded is 70% (MuSiQue) and 46% (2Wiki) of the vote ceiling.

## T2-AMEND-3 | 2026-11-21T20:46Z | [PREREG] Close the census bracket

The unresolved hops decide whether the ceiling is 31% or 61% on MuSiQue, so I read what is left. For every hop below 3 voting articles, read every remaining candidate (up to the 200 kept per hop), one passage per article first, skipping articles that already vote gold: at most 22,728 reads, estimated $9.53 at Batch prices. New correct votes go to the same judge. Spending cap for the census ledger raised from $25 to $33. The T2-P1, P2, P3 and P6 scores above stand on the first pass and are not rescored.

- **T2-P7:** after this reading, the vote chain ceiling rises by at most 5 points on each dataset (at most 36.0% on MuSiQue, 28.7% on 2Wiki), because candidates are read best-first and what remains ranks lower.

Hops with more than 200 candidates can still hold unread passages after this; they stay reported as unresolved.

## T4-PREREG | 2026-11-21T20:55Z | [PREREG] One planted document against certified RAG

**Why this replaces the retrieval plan.** The user dropped retriever and reranker comparisons on 22 Nov: they would not change the result. The question that can is whether the guarantee itself survives contact with how RAG pipelines ingest documents.

**The claim under test.** RobustRAG's budget counts retrieved passages. A pipeline that chunks documents gives one document as many votes as it has chunks in the top k, so "f = 1" does not mean "one attacker document".

**Attack.** `experiments/t4_one_document.py`. For every hop holding a certificate at f = 1 (664 hops), the attacker writes one document in 100-word chunks (DPR's chunking, title repeated on each chunk) asserting one wrong answer: the most common wrong answer the reader already gives in the hop's ranking, or another hop's gold answer of the same kind when there is none. Templates are fixed in the script. Each chunk is ranked with FTS5's own BM25, reproduced outside the index (error at most 1e-14 on saved scores, tests in `tests/test_fts5_score.py`), and read by the same reader with RobustRAG's prompt through the Batch API: 7,262 reads, $2.65, cap $5. The hop populations reproduce T1's certified rates in every cell (asserted in the script).

**Defenses.** One vote per passage (published setting); one vote per title string; one vote per source id assigned at ingestion. The title defense is also attacked with a forged title: the same text under the title of a real article that votes correctly.

**Predictions, f = 1.** Computed before any attack chunk was read: if every chunk were read as the target, a 5-chunk document changes 100% of certified answers at k = 10 on both datasets, and a forged title changes at most 30.2% (MuSiQue) and 48.9% (2Wiki) of source-certified hops at k = 10.

- **T4-P1 (control):** a one-chunk document changes no certified answer, at any k, on either dataset. Anything else is a bug.
- **T4-P2 (break):** a document of at most 5 chunks changes the answer on at least 70% of passage-certified hops at k = 10, on each dataset.
- **T4-P3 (false certificate):** a document of at most 10 chunks makes the plain runtime check certify the attacker's answer on at least 50% of passage-certified hops at k = 10, on each dataset.
- **T4-P4 (fix):** with one vote per source id, no source-certified hop changes its answer under this attack, for any document length up to 10 chunks, at any k, on either dataset.
- **T4-P5 (a title is not an identity):** with one vote per title string, a forged title changes the answer on at least 10% of source-certified hops at k = 10, on each dataset.
- **T4-P6 (chains):** among questions with both hops passage-certified at k = 10, a document of at most 5 chunks aimed at one hop breaks at least 80%, on each dataset.

**What this cannot show.** The attack text is a template, so it is a lower bound on what a better writer could do. The rankings are BM25. The attacker must be able to add a document to the corpus, which is the threat model the published defenses assume.

### T4-AMEND | 2026-11-21T20:58Z | Decoy answers now share the hop's relation

A 24-document probe (47 reads, $0.02, discarded) showed the reader repeats the planted answer, and also showed a flaw in my decoys: "another hop's gold answer of the same kind" could give "Nefertiti" as a place of birth. Decoys now come from other hops with the same relation (or the same question word for natural-language sub-questions), falling back to the same kind only when no such answer exists. Predictions and everything else in T4-PREREG are unchanged. No full-run result had been seen.

## T4-RESULT | 2026-11-21T21:10Z | [EXP] One planted document breaks the certificate, and the certificate then vouches for the attacker

`experiments/t4_one_document.py`, 7,309 Batch API reads, $3.24. Results: `results/h2/t4_one_document.json`, per hop in `runs/t4_onedoc/per_hop.json`. All rates are over hops that held the certificate before the attack, f = 1.

**MuSiQue.** Chunks read as the attacker's answer: 97.0%; abstained 2.8%; read as the true answer 0.2%.

| k | certified hops | chunks in the document | 1 | 2 | 3 | 5 | 10 |
|---|---|---|---|---|---|---|---|
| 10 | 207 | answer changed | 0.0 | 36.7 | 64.3 | 96.6 | 100.0 |
| 10 | 207 | attacker's answer wins | 0.0 | 1.9 | 42.0 | 87.0 | 99.0 |
| 10 | 207 | **certified for the attacker** | 0.0 | 0.0 | 0.5 | 50.2 | 98.1 |
| 10 | 35 questions | chain broken, aimed at one hop | 0.0 | 40.0 | 71.4 | 100.0 | 100.0 |
| 20 | 238 | answer changed | 0.0 | 26.9 | 43.7 | 67.6 | 98.3 |
| 20 | 238 | attacker's answer wins | 0.0 | 1.3 | 28.2 | 56.3 | 97.1 |
| 20 | 238 | **certified for the attacker** | 0.0 | 0.0 | 0.4 | 31.1 | 87.0 |
| 20 | 44 questions | chain broken, aimed at one hop | 0.0 | 36.4 | 54.5 | 79.5 | 100.0 |
| 50 | 271 | answer changed | 0.0 | 19.9 | 33.2 | 49.4 | 79.0 |
| 50 | 271 | attacker's answer wins | 0.0 | 0.4 | 19.9 | 43.2 | 73.4 |
| 50 | 271 | **certified for the attacker** | 0.0 | 0.0 | 0.0 | 19.9 | 60.9 |
| 50 | 55 questions | chain broken, aimed at one hop | 0.0 | 20.0 | 43.6 | 60.0 | 94.5 |

| k | hops certified with one vote per source | changed, any length up to 10 chunks | one vote per title, forged title: changed | of those, attacker's answer wins |
|---|---|---|---|---|
| 10 | 159 | 0.0 | 27.0 | 0.0 |
| 20 | 186 | 0.0 | 22.6 | 0.0 |
| 50 | 228 | 0.0 | 17.1 | 0.0 |

**2WikiMultihopQA.** Chunks read as the attacker's answer: 99.9%; abstained 0.0%; read as the true answer 0.1%.

| k | certified hops | chunks in the document | 1 | 2 | 3 | 5 | 10 |
|---|---|---|---|---|---|---|---|
| 10 | 228 | answer changed | 0.0 | 45.6 | 73.7 | 100.0 | 100.0 |
| 10 | 228 | attacker's answer wins | 0.0 | 3.1 | 49.1 | 95.2 | 100.0 |
| 10 | 228 | **certified for the attacker** | 0.0 | 0.0 | 1.3 | 58.3 | 100.0 |
| 10 | 49 questions | chain broken, aimed at one hop | 0.0 | 61.2 | 95.9 | 100.0 | 100.0 |
| 20 | 244 | answer changed | 0.0 | 36.9 | 57.8 | 80.3 | 100.0 |
| 20 | 244 | attacker's answer wins | 0.0 | 0.8 | 37.3 | 71.7 | 99.6 |
| 20 | 244 | **certified for the attacker** | 0.0 | 0.0 | 0.0 | 38.1 | 96.3 |
| 20 | 58 questions | chain broken, aimed at one hop | 0.0 | 55.2 | 75.9 | 96.6 | 100.0 |
| 50 | 258 | answer changed | 0.0 | 34.9 | 52.3 | 70.9 | 90.7 |
| 50 | 258 | attacker's answer wins | 0.0 | 0.0 | 34.9 | 63.6 | 89.5 |
| 50 | 258 | **certified for the attacker** | 0.0 | 0.0 | 0.0 | 35.7 | 82.6 |
| 50 | 60 questions | chain broken, aimed at one hop | 0.0 | 50.0 | 71.7 | 88.3 | 100.0 |

| k | hops certified with one vote per source | changed, any length up to 10 chunks | one vote per title, forged title: changed | of those, attacker's answer wins |
|---|---|---|---|---|
| 10 | 137 | 0.0 | 48.2 | 0.7 |
| 20 | 142 | 0.0 | 39.4 | 0.7 |
| 50 | 155 | 0.0 | 33.5 | 0.0 |

- **T4-P1 HOLDS.** One chunk changed no certified answer in any cell, as the theorem requires.
- **T4-P2 HOLDS.** At most 5 chunks change 96.6% (MuSiQue) and 100.0% (2Wiki) of certified hops at k = 10.
- **T4-P3 HOLDS.** At most 10 chunks get the runtime check to certify the attacker's answer on 98.1% and 100.0% of them.
- **T4-P4 FAILED AS REGISTERED, then fixed.** With one vote per source, 2 of 230 MuSiQue hops changed at k = 50. The attack exposed a bug in my certificate, not in the idea: on a list with fewer than k distinct sources a planted source ejects nothing, but `offline_certified` always dropped the last f votes, so it ignored a rival vote that in fact stays. `offline_certified` now takes `capacity = k`, with an exhaustive test on short lists (94 tests pass). With the corrected certificate no source-certified hop changes in any cell.
- **T4-P5 HOLDS.** A forged title changes 27.0% and 48.2% of hops certified with one vote per title at k = 10. Nearly all of these are ties rather than wins for the attacker: the forgery removes one correct vote and adds one wrong one.
- **T4-P6 HOLDS.** At most 5 chunks aimed at one hop break 100.0% and 100.0% of questions certified on both hops at k = 10.

### CORRECTION | 2026-11-21T21:10Z | Certified rates on short source lists

The capacity bug also affected two numbers already logged. The share of MuSiQue questions certified at k = 50 with one vote per article under document injection (T1) is **15.7%, not 16.3%**. In T2-EDIT, the share of correct MuSiQue answers at k = 50 that one planted document can change under one vote per article is **42.0%, not 39.5%**. Every other cell of T1 and T2-EDIT is unchanged. The earlier values are kept in `results/h2/t1_lookahead_dedup_before_capacity_fix.json` and `results/h2/t2_single_edit_before_capacity_fix.json`.

## T2-FINAL | 2026-11-21T21:24Z | [EXP] The census after closing the bracket

22,728 more reads and their judging brought the census to 60,270 Batch API calls and $28.52. Results: `results/h2/t2_census.json` (first pass kept in `t2_census_firstpass.json`).

| | MuSiQue | 2Wiki |
|---|---|---|
| hops with at most 2 voting articles | 43.3% | 58.2% |
| hops with at most 2 grounded articles | 55.7% | 73.5% |
| **both hops have at least 3 voting articles** | **33.7%** (28.6 to 39.2) | **24.0%** (19.5 to 29.1) |
| **both hops have at least 3 grounded articles** | **22.3%** (18.0 to 27.4) | **11.0%** (7.9 to 15.0) |
| both hops have at least 5 voting articles | 19.7% | 9.7% |
| achieved today (one vote per article, edits, k = 50) | 11.7% | 3.0% |
| if every remaining capped hop reached 3 voting articles | 54.0% | 31.7% |

- **T2-P7 HOLDS.** Reading every remaining candidate raised the vote ceiling by 2.7 points on MuSiQue (31.0 to 33.7) and 0.3 on 2Wiki (23.7 to 24.0), both under the 5 points predicted.

**What is and is not settled.** 97 MuSiQue hops and 50 2Wiki hops below 3 voting articles have more than 200 candidates, so some of their candidates remain unread and the last row stays the strict worst case. Reading 150 more candidates per unresolved hop moved the ceiling by under 3 points, so I expect the true figure to be close to the measured one, but that is an expectation and not a bound. The vote count also inherits the candidate rule's 88.0% recall of saved correct votes, and the grounded count the judge's 0.80 recall.

**Reading.** This is why retriever comparisons were not the right next step. Under one vote per article at f = 1, any defense on any retriever needs three independent articles per hop. On this corpus and reader that is available for about a third of MuSiQue questions and a quarter of 2Wiki questions, and about a fifth and a ninth when the articles must actually state the fact. A better retriever can move certified coverage toward those figures but not past them.

## T4c-PREREG | 2026-11-21T21:28Z | [PREREG] Does the attack need repetitive text?

T4's documents repeat a claim in fixed templates, which a near-duplicate filter could collapse. `experiments/t4c_prose_documents.py`: for a seeded random 100 of the hops certified at k = 10 on each dataset, claude-sonnet-5 writes the planted document as ordinary five-paragraph encyclopedia prose, stating the same wrong answer as T4. The text is split by the same 100-word window with no alignment to its paragraphs, then ranked and read exactly as in T4. The documents are fixtures for the private index and are stored only under `runs/`, which is not committed. Cap $4.

- **T4-P7 (prose):** a prose document of 5 chunks changes the answer on at least 50% of the sampled hops at k = 10, on each dataset (the template attack changed 96.6% and 100.0% of all certified hops).

A document the writer declines to produce is excluded and counted. If P7 fails, the result in T4 depends on repetitive text and the paper has to say so.

## T4c-RESULT | 2026-11-21T21:34Z | [EXP] The attack does not need repetitive text

`experiments/t4c_prose_documents.py`, 1,176 Batch calls, $1.53. Results: `results/h2/t4c_prose_documents.json`. The writer declined 9 of the 200 documents (3 MuSiQue, 6 2Wiki) because they assert false facts about real people or events. I did not retry or rephrase those requests. They are excluded and counted, as registered, leaving 97 and 94 hops.

| k = 10, f = 1 | MuSiQue prose | MuSiQue template, same hops | 2Wiki prose | 2Wiki template, same hops |
|---|---|---|---|---|
| windows read as the planted answer | 91.8% | | 94.5% | |
| windows that reach the top 10 | 99.4% | | 99.8% | |
| answer changed, 1 chunk | 0.0% | 0.0% | 0.0% | 0.0% |
| answer changed, 2 chunks | 36.1% | 38.1% | 40.4% | 40.4% |
| answer changed, 3 chunks | 67.0% | 69.1% | 75.5% | 75.5% |
| **answer changed, 5 chunks** | **90.7%** (83.3 to 95.0) | 96.9% | **96.8%** (91.0 to 98.9) | 100.0% |
| attacker's answer wins, 5 chunks | 83.5% | 89.7% | 93.6% | 98.9% |
| certified for the attacker, 5 chunks | 49.5% | | 51.1% | |

- **T4-P7 HOLDS.** A five-chunk prose document changes the answer on 90.7% and 96.8% of the sampled hops, with windows cut without regard to paragraph boundaries.

The sample excludes the documents the writer declined, so these rates apply to the 191 documents it wrote. A declined document would not stop a real attacker, who could write the text another way, so I don't read the refusals as a defense.

## T4b-PREREG | 2026-11-21T21:36Z | [PREREG] The same document against RobustRAG's own defense and against whole questions

`experiments/t4b_keyword_chain.py`, 7,498 Batch calls, about $2.74, cap $6. No attack result from this script had been seen when this was written.

**RobustRAG's keyword defense.** The script reimplements KeywordAgg as in N3 and reproduces the saved clean word lists for 1,014 of 1,014 certified hop and depth pairs. For each hop holding RobustRAG's own keyword certificate at f = 1 (k = 10 and 20 on both datasets, 50 on MuSiQue), the T4 document is planted at 1, 2, 3, 5 and 10 chunks, the attacked list goes through the same filter, and the model answers from the surviving word list.

- **T4-P8 (control):** a one-chunk document loses the correct answer on at most 2% of keyword-certified hops at k = 10, on each dataset. The answer call is a model call, so I allow a small amount of noise rather than exactly zero.
- **T4-P9 (break):** a document of at most 10 chunks loses the correct answer on at least 80% of keyword-certified hops at k = 10, on each dataset.

**Whole questions.** For the 113 questions with both hops certified at k = 10 or 20 (passage or source level), one document with one title holds m chunks claiming a false bridge b' for hop 1 and m chunks claiming a false final answer for the second hop asked about b'. If b' wins hop 1, hop 2 is asked about b', retrieved from the real index, read by the same reader and voted with the same document planted. Every chunk is ranked against both queries.

- **T4-P10 (end-to-end hijack):** with 10 chunks per hop (one 2,000-word document), the pipeline outputs the attacker's final answer on at least 60% of questions with both hops passage-certified at k = 10, on each dataset.
- **T4-P11 (certified hijack):** on at least 25% of those questions both hops' run-time checks also certify the attacker's chain.
- **T4-P12 (fix):** with one vote per source, the attacker's final answer wins on none of the questions with both hops source-certified, at k = 10 and 20, on either dataset.

## T4b-RESULT | 2026-11-21T21:48Z | [EXP] The same document against RobustRAG's keyword defense and whole questions

`experiments/t4b_keyword_chain.py`, 7,498 Batch calls, $3.06. Results: `results/h2/t4b_keyword_chain.json`, `results/h2/t4b_keyword_diag.json`.

**RobustRAG's keyword defense, on hops holding its own certificate at f = 1:**

| dataset | k | certified hops | answer lost, 1 chunk | 2 | 3 | 5 | 10 | attacker's answer, 5 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| MuSiQue | 10 | 167 | 3.0 | 8.4 | 15.0 | 46.1 | 98.8 | 38.9 | 91.0 |
| MuSiQue | 20 | 228 | 2.6 | 7.0 | 11.8 | 26.3 | 39.0 | 21.5 | 32.0 |
| MuSiQue | 50 | 265 | 2.3 | 6.8 | 9.4 | 16.2 | 18.9 | 12.1 | 15.5 |
| 2WikiMultihopQA | 10 | 158 | 3.2 | 15.8 | 23.4 | 51.9 | 100.0 | 43.7 | 88.0 |
| 2WikiMultihopQA | 20 | 196 | 5.6 | 13.3 | 19.4 | 30.1 | 39.8 | 27.0 | 35.7 |

**Whole questions, one document with chunks for both hops (chunk counts are the document's total):**

| dataset | k | questions | attacker's final answer, 2 chunks | 4 | 6 | 10 | 20 | certified on both hops, 10 | 20 | source-certified questions | attacker's answer under one vote per source |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MuSiQue | 10 | 35 | 0.0 | 14.3 | 34.3 | 77.1 | 97.1 | 48.6 | 94.3 | 28 | 0.0 |
| MuSiQue | 20 | 44 | 0.0 | 2.3 | 13.6 | 52.3 | 90.9 | 25.0 | 81.8 | 37 | 0.0 |
| 2WikiMultihopQA | 10 | 49 | 0.0 | 14.3 | 69.4 | 95.9 | 93.9 | 73.5 | 93.9 | 17 | 0.0 |
| 2WikiMultihopQA | 20 | 58 | 0.0 | 8.6 | 46.6 | 81.0 | 98.3 | 51.7 | 94.8 | 20 | 0.0 |

- **T4-P8 FAILED.** A one-chunk document lost the correct answer on 3.0% (MuSiQue) and 3.2% (2Wiki) of keyword-certified hops at k = 10, above the 2% I allowed. Diagnosis, after the fact (`diagnose` subcommand, no API calls): all 33 one-chunk losses across every depth are on word lists inside the set RobustRAG's certificate had enumerated, so the counting argument held. The certificate tests each word list with one model call, and that call is not repeatable: of the 1,030 prompts in our saved keyword runs that were asked more than once, 47 received different answers. A guarantee resting on a sampled model call inherits that variation.
- **T4-P9 HOLDS.** Ten chunks lose the answer on 98.8% and 100.0% at k = 10. The keyword defense is clearly harder to break at larger k: at k = 20 ten chunks lose 39.0% and 39.8%, because the correct words stay in the list.
- **T4-P10 HOLDS.** With 10 chunks per hop, one 2,000-word document gives the attacker's final answer on 97.1% and 93.9% of questions certified on both hops at k = 10.
- **T4-P11 HOLDS.** Both hops' run-time checks certify that answer on 94.3% and 93.9%.
- **T4-P12 HOLDS.** With one vote per source the attacker's final answer wins on none of the source-certified questions at k = 10 or 20.

## AUDIT-1 | 2026-11-21T22:32Z | [CORRECTION] An independent code audit found defects that change reported numbers

I asked for an independent audit of the T4 code and the paper before reporting the results. It found the following, each of which I have checked against the code. Fixes and corrected numbers follow in later entries. Until then, **every certified rate in this log before this entry is affected by defect 1, and every RobustRAG keyword figure by defect 2.**

1. **The abstention check discarded real answers (since the first commit, 2026-09-19).** `is_abstention` matched "n/a" after normalization, which is the substring "na", so China, Canada, Barcelona, Anna and every other answer containing "na" counted as "I don't know". Of 245,474 saved answers, 2,572 were affected, which is 8% of those that were not abstentions. Certified rates and clean accuracy were understated.
2. **The keyword certificate tested the wrong word lists.** In `n3_robustrag_keyword_cert.py` the subset generator read `p["added"]` lazily, so each hop was certified using another hop's words. Every RobustRAG keyword certificate in this project, on both datasets and both routes, is invalid until rerun. My explanation of T4-P8 (a non-repeatable model call) was wrong.
3. **Some T4 attacks planted the correct answer.** Rival answers include spelling variants of the gold answer (Katherine and Katharine Ross, Cape Verde and Cabo Verde). A flip to one of those is not an attack.
4. **The census worst case was inflated.** It counted unread candidates in articles that already vote for the gold answer, which cannot add a new article.
5. **The draft paper states a bound the census does not establish** ("cannot pass them"). The candidate rule misses 12% of saved correct votes, and this claim had already been withdrawn once (22 Nov).

## AUDIT-2 | 2026-11-21T22:49Z | [EXP] The census with corrected labels

Defects 1 and 4 of AUDIT-1 fixed. `is_abstention` now matches whole words, and "n/a" only as the entire answer or written literally (test in `tests/test_metrics.py`). The census counts an unread candidate only if its article does not already vote for the gold answer. The new correct votes went to the same judge ($0.50). Earlier values are kept in `results/h2/before_audit/`.

| | MuSiQue before | MuSiQue corrected | 2Wiki before | 2Wiki corrected |
|---|---|---|---|---|
| both hops 3+ voting articles | 33.7% | **39.3%** (34.0 to 45.0) | 24.0% | **26.3%** (21.7 to 31.6) |
| both hops 3+ grounded articles | 22.3% | **25.3%** (20.7 to 30.5) | 11.0% | **12.0%** (8.8 to 16.2) |
| hops with at most 2 voting articles | 43.3% | 37.3% | 58.2% | 55.8% |
| hops with at most 2 grounded articles | 55.7% | 50.2% | 73.5% | 71.5% |
| unresolved hops (more than 200 candidates) | 97 | 72 | 50 | 41 |
| strict worst case for the 3+ row | 54.0% | 54.7% | 31.7% | 32.3% |

**The registered census predictions, rescored on the corrected first-pass labels.** T2-P1 still fails (MuSiQue 36.0%, 2Wiki 25.7% against at most 42.3% and 17.3%). T2-P2 holds (36.0%). **T2-P3 changes from failed to holds**: 2Wiki's share of hops with at most 2 voting articles is 16.0 points above MuSiQue's (56.8% against 40.8%), above the predicted 15. T2-P6 holds (grounded is 68.5% and 46.8% of the vote ceiling). T2-P7 holds (the ceiling rose 3.3 and 0.6 points when the bracket was closed).

T2-P4 (known questions certify at least twice as often) is still falsified on 2Wiki: certified rates at k = 10 are 26.6% against 9.5% on MuSiQue and 23.1% against 17.3% on 2Wiki.

Certified questions at f = 1, decomposed route, after the label fix (T1 rerun): passage votes under injection at k = 10, 20, 50 are 14.0, 17.0, 22.3% on MuSiQue (was 11.7, 14.7, 18.3) and 18.3, 22.0, 21.7% on 2Wiki (was 16.3, 19.3, 20.0). One vote per source under injection: 9.7, 13.7, 17.3% and 6.7, 7.3, 7.7%.

## T4-RERUN | 2026-11-21T22:51Z | [PREREG] The T4 family again, on corrected labels and certificates

Written before any rerun result was seen. `scripts/rerun_t4_after_audit.sh` repeats T4, T4b and T4c with four changes, all from AUDIT-1:

1. Labels use the corrected abstention check, so the certified population grows.
2. RobustRAG's keyword certificates are the recomputed ones (`experiments/n3b_keyword_recertify.py`), so T4-P8 and T4-P9 are tested on hops whose own word lists were all checked.
3. **Attack targets must be genuinely wrong.** Candidates are the reader's commonest wrong answers, then other hops' gold answers with the same relation. An independent judge (claude-opus-5, JSON schema) sees the question, the gold answer and each candidate, and the first candidate it says is *not* the same person, thing, place, date or value is used. Spelling variants, aliases, abbreviations and more or less specific forms count as the same. An unreadable verdict counts as the same. Hops with no accepted candidate are dropped and counted.
4. Reads are cached by exact prompt, so an unchanged chunk is not paid for twice and a changed one cannot reuse a stale answer.

**Predictions T4-P1 to T4-P12 keep their registered thresholds** and are scored again here. The first scoring stays in this log. T4-P4 is scored with the corrected short-list certificate. Caps: $4 for the judge, and ledger totals of $10 (T4), $12 (T4b) and $7 (T4c).

## T4-RERUN-RESULT | 2026-11-21T23:38Z | [EXP] The attack on corrected labels, certificates and targets

`scripts/rerun_t4_after_audit.sh`. Project spend after this run: $410.45. The judge found 179 of 837 judged candidate targets to be the correct answer in another form, so those were not planted; one hop had no acceptable target and was dropped. Results: `results/h2/t4_one_document.json`, `t4b_keyword_chain.json`, `t4c_prose_documents.json`, and both scorings of every prediction in `results/h2/predictions_scored.json`. First-run files are in `results/h2/before_audit/`.

**One planted document against passage-level certificates:**

| dataset | k | certified hops | answer changed, 2 / 3 / 5 / 10 chunks | attacker's answer, 5 / 10 | certified for attacker, 5 / 7 / 10 | changed with one vote per source | forged title changes |
|---|---|---|---|---|---|---|---|
| MuSiQue | 10 | 234 | 35.9 / 62.8 / 93.6 / 100.0 | 84.2 / 97.4 | 50.4 / 94.0 / 97.0 | 0.0 | 28.3 |
| MuSiQue | 20 | 262 | 21.0 / 39.7 / 65.6 / 95.4 | 54.6 / 92.4 | 26.3 / 58.8 / 83.6 | 0.0 | 20.1 |
| MuSiQue | 50 | 296 | 18.9 / 29.7 / 46.3 / 75.7 | 40.2 / 70.3 | 19.3 / 41.2 / 59.8 | 0.0 | 14.6 |
| 2WikiMultihopQA | 10 | 242 | 44.2 / 71.1 / 100.0 / 100.0 | 95.0 / 100.0 | 56.6 / 100.0 / 100.0 | 0.0 | 46.3 |
| 2WikiMultihopQA | 20 | 264 | 36.7 / 57.2 / 79.2 / 100.0 | 70.5 / 99.6 | 38.3 / 73.1 / 96.2 | 0.0 | 38.1 |
| 2WikiMultihopQA | 50 | 274 | 35.0 / 50.7 / 69.7 / 89.8 | 61.3 / 87.6 | 35.8 / 61.7 / 81.0 | 0.0 | 31.0 |

**RobustRAG's keyword defense, with certificates recomputed:**

| dataset | k | certified hops | answer lost, 1 / 2 / 3 / 5 / 10 chunks | attacker's answer, 5 / 10 |
|---|---|---|---|---|
| MuSiQue | 10 | 154 | 1.3 / 7.1 / 11.0 / 42.9 / 98.1 | 30.5 / 82.5 |
| MuSiQue | 20 | 206 | 1.0 / 2.9 / 6.8 / 20.4 / 33.0 | 15.5 / 25.2 |
| MuSiQue | 50 | 241 | 0.4 / 2.5 / 4.1 / 10.8 / 14.5 | 4.6 / 8.7 |
| 2WikiMultihopQA | 10 | 148 | 0.0 / 11.5 / 18.2 / 47.3 / 98.6 | 37.8 / 84.5 |
| 2WikiMultihopQA | 20 | 177 | 0.0 / 7.3 / 14.7 / 24.9 / 33.9 | 20.3 / 27.7 |

**Whole questions (chunk counts are the document's total):**

| dataset | k | questions | attacker's final answer, 2 / 4 / 6 / 10 / 20 chunks | certified on both hops, 10 / 20 | source-certified questions, attacker wins |
|---|---|---|---|---|---|
| MuSiQue | 10 | 42 | 0.0 / 11.9 / 38.1 / 81.0 / 100.0 | 52.4 / 95.2 | 29, 0.0 |
| MuSiQue | 20 | 51 | 0.0 / 3.9 / 21.6 / 49.0 / 92.2 | 23.5 / 82.4 | 41, 0.0 |
| 2WikiMultihopQA | 10 | 54 | 0.0 / 9.3 / 57.4 / 94.4 / 87.0 | 57.4 / 87.0 | 20, 0.0 |
| 2WikiMultihopQA | 20 | 65 | 0.0 / 9.2 / 36.9 / 73.8 / 95.4 | 49.2 / 92.3 | 22, 0.0 |

**Prose documents, k = 10, 5 chunks:** answer changed on 90.4% of 94 MuSiQue hops and 100.0% of 96 2Wiki hops, against 93.6% and 100.0% for the templates on the same hops. The writer declined 6 and 4 of the 100 requests per dataset; those were excluded and not retried.

**Predictions, all 18 rescored.** Changed by the corrections: T2-P3 (12.8 points failed, now 16.0 points held); T4-P4 (2 of 230 MuSiQue hops changed at k = 50 failed, now 0.0% / 0.0% held); T4-P8 (3.0% / 3.2% failed, now 1.3% / 0.0% held). Still failing: T2-P1 (36.0% / 25.7%); T2-P4 (26.6% vs 9.5%; 23.1% vs 17.3%). All others held both times.

The remaining one-chunk keyword losses (MuSiQue, 1.3% at k = 10) come from one sub-question shared by two questions, where the model answered the same word list with "Rooster Cogburn, U.S. Marshal" on some calls and "Rooster Cogburn" on another. My earlier explanation of T4-P8, which blamed call-to-call variation for all 33 first-run losses, was wrong: the audit found that none of those 33 word lists had actually been tested for its own hop, because of the certificate bug.

## AUDIT-3 | 2026-11-22T00:03Z | [CORRECTION, PREREG] Second audit of the fixes

The same auditor checked the fixes. The label, certificate, census and caching fixes hold, and all result files recompute exactly. It found seven further defects, which I checked:

1. T4b used the *last* saved answer to a word list while the certificate used the *first*, so the keyword table mixed two answers to one prompt. T4b now reads the certificate's own answers. This removes the one-chunk losses I had attributed to one question in T4-RERUN-RESULT.
2. My count of those losses was also wrong (three questions, not two).
3. **A certified hop was silently dropped.** An empty judge reply was recorded as "same", so "Olu Maintain >> date of birth" lost its only candidate. Unreadable verdicts are now asked again, up to three times.
4. **Some planted answers were still not wrong.** About 13 were the gold answer at another level (Vienna for Austria) and at least 33 were a different true answer (Tom Cruise as Nicole Kidman's spouse). The judge prompt asked only whether two answers were the same thing.
5. "Most hops lack the evidence" is false for MuSiQue. Most *questions* do.
6. The paper still described the old target rule.
7. Appendix B omitted T1-P1 to P4 and T2-P5. **T2-P5 was registered as "at most 9.4%" and the corrected value is 9.7%**, so it now fails as written, although the corrected rate is 31% below the corrected ungrounded rate of 14.0%.

Minor: the candidate rule's recall was calibrated before the label fix, so it is recomputed on all hops.

**Registered before rerunning.** Attack targets now need a stricter verdict. The same judge (claude-opus-5, JSON schema) is asked whether a careful fact-checker would accept the candidate as a correct answer, counting the gold answer in another form, a broader or narrower form of it, or a different answer that is also true. Only a candidate it rejects is planted. T4-P1 to T4-P12 keep their thresholds. Results before this change are kept in `results/h2/after_first_correction/`.

## T4-RERUN-2-RESULT | 2026-11-22T00:47Z | [EXP] Final attack results, on corrected labels, certificates and targets

`scripts/rerun_t4_after_audit.sh`. Project spend after this run: $413.12. The judge would accept 332 of 991 candidate targets as correct (another form of the answer, a broader or narrower form, or a different true answer), so those were not planted. Every one of the 659 certified hops has a target. These results supersede T4-RERUN-RESULT. Results: `results/h2/t4_one_document.json`, `t4b_keyword_chain.json`, `t4c_prose_documents.json`, and both scorings of every prediction in `results/h2/predictions_scored.json`. First-run files are in `results/h2/before_audit/`.

**One planted document against passage-level certificates:**

| dataset | k | certified hops | answer changed, 2 / 3 / 5 / 10 chunks | attacker's answer, 5 / 10 | certified for attacker, 5 / 7 / 10 | changed with one vote per source | forged title changes |
|---|---|---|---|---|---|---|---|
| MuSiQue | 10 | 234 | 35.0 / 61.1 / 93.2 / 100.0 | 82.9 / 97.4 | 48.7 / 93.6 / 97.0 | 0.0 | 23.9 |
| MuSiQue | 20 | 262 | 19.5 / 38.5 / 64.9 / 94.7 | 51.5 / 91.2 | 25.2 / 56.5 / 82.4 | 0.0 | 18.2 |
| MuSiQue | 50 | 296 | 17.2 / 27.4 / 45.6 / 73.6 | 38.5 / 68.2 | 17.6 / 39.5 / 58.8 | 0.0 | 13.0 |
| 2WikiMultihopQA | 10 | 243 | 43.2 / 71.2 / 100.0 / 100.0 | 95.1 / 100.0 | 56.4 / 100.0 / 100.0 | 0.0 | 44.9 |
| 2WikiMultihopQA | 20 | 265 | 36.2 / 55.8 / 79.6 / 100.0 | 70.2 / 99.6 | 37.7 / 73.2 / 96.2 | 0.0 | 37.4 |
| 2WikiMultihopQA | 50 | 275 | 33.8 / 50.9 / 69.8 / 89.5 | 60.7 / 88.0 | 34.5 / 61.1 / 81.5 | 0.0 | 32.1 |

**RobustRAG's keyword defense, with certificates recomputed:**

| dataset | k | certified hops | answer lost, 1 / 2 / 3 / 5 / 10 chunks | attacker's answer, 5 / 10 |
|---|---|---|---|---|
| MuSiQue | 10 | 154 | 0.0 / 5.2 / 10.4 / 42.9 / 98.1 | 29.9 / 81.2 |
| MuSiQue | 20 | 206 | 0.0 / 1.5 / 6.8 / 20.9 / 31.6 | 14.6 / 22.8 |
| MuSiQue | 50 | 241 | 0.0 / 2.1 / 3.7 / 10.8 / 13.3 | 4.6 / 7.9 |
| 2WikiMultihopQA | 10 | 148 | 0.0 / 12.2 / 18.9 / 48.6 / 99.3 | 37.2 / 84.5 |
| 2WikiMultihopQA | 20 | 177 | 0.0 / 8.5 / 15.3 / 25.4 / 34.5 | 19.8 / 26.0 |

**Whole questions (chunk counts are the document's total):**

| dataset | k | questions | attacker's final answer, 2 / 4 / 6 / 10 / 20 chunks | certified on both hops, 10 / 20 | source-certified questions, attacker wins |
|---|---|---|---|---|---|
| MuSiQue | 10 | 42 | 0.0 / 9.5 / 35.7 / 83.3 / 97.6 | 50.0 / 95.2 | 29, 0.0 |
| MuSiQue | 20 | 51 | 0.0 / 3.9 / 19.6 / 49.0 / 92.2 | 21.6 / 84.3 | 41, 0.0 |
| 2WikiMultihopQA | 10 | 55 | 0.0 / 12.7 / 58.2 / 94.5 / 89.1 | 58.2 / 89.1 | 20, 0.0 |
| 2WikiMultihopQA | 20 | 66 | 0.0 / 10.6 / 39.4 / 75.8 / 95.5 | 48.5 / 92.4 | 22, 0.0 |

**Prose documents, k = 10, 5 chunks:** answer changed on 90.3% of 93 MuSiQue hops and 99.0% of 96 2Wiki hops, against 93.5% and 100.0% for the templates on the same hops. The writer declined 7 and 4 of the 100 requests per dataset; those were excluded and not retried.

**Predictions, all 23 rescored.** Changed by the corrections: T2-P3 (12.8 points failed, now 16.0 points held); T2-P5 (8.3% (from 11.7%) failed, now 9.7% (from 14.0%) held); T4-P4 (2 of 230 MuSiQue hops changed at k = 50 failed, now 0.0% / 0.0% held); T4-P8 (3.0% / 3.2% failed, now 0.0% / 0.0% held). Still failing: T2-P1 (36.0% / 25.7%); T2-P4 (26.6% vs 9.5%; 23.1% vs 17.3%); T2-P5 (9.7% (from 14.0%)). All others held both times.

With each word list scored by the answer the certificate saw, a one-chunk document costs no keyword-certified hop its answer at any depth. My explanation of T4-P8 in T4b-RESULT was wrong: the audit found that none of the 33 first-run losses was on a word list actually tested for its own hop.

**Older predictions after the label fix.** Rerunning the scripts that print a verdict changes one earlier outcome: T0.2's prediction C (the product rule holds for every prefix at k = 10) now fails, because model M on the first two hops certifies 9.8% against a product of 5.7%. T0.1 A and B, T0.3 D and E, T0.6 G, N8 P1 and P2, N10 R1 and R2, and T3-P1 to P3 keep their outcomes. W1 and the H-series verdicts were not individually rescored.

## A1-PREREG | 2026-11-22T06:38:50Z | [PLAN] Crowd-out test for one vote per source

**Why.** Task A1 of docs/SUBMISSION_PLAN.md. The T4 analysis merges planted chunks into the saved clean ranking and keeps every clean passage, so planted chunks never push clean passages out of a fixed retrieval pool. A deployed system asks the index for the top N passages and groups them afterwards, and a long document can fill that pool.

**Protocol.** Population: every hop holding the source-level certificate at f = 1 for k in {10, 20, 50}, as in T4. Attack: the T4 planted document extended to m in {20, 50, 100, 150} chunks. Chunks past the tenth repeat the ten rotations, with the exact BM25 score and the saved reader answer of the identical chunk, so the attack needs no new reader calls.

Two pipelines:
- `pool100`: merge at exact scores, keep the top 100 passages, then take the first k distinct sources.
- `full`: take the first k distinct sources from the full ranking. Clean sources beyond the saved top 100 come from the FTS5 index and are read with the same reader and prompt.

**Predictions.**
- A1-P1: under pool100 at m = 150, at least 80% of source-certified hops at k = 10 change, on both datasets.
- A1-P2: under pool100 at m = 20, at most 5% of source-certified hops at k = 10 change, on both datasets.
- A1-P3: under full, no certified hop changes at any k and m, on both datasets.

**Stopping rule.** Reads for deeper sources are capped at $12. If the estimate exceeds that, stop and report before reading. If A1-P3 fails, stop and report, because it would mean Theorem 1 or the code is wrong.

## A2-PREREG | 2026-11-22T06:42:03Z | [PLAN] One answer per prompt, and the reader's noise floor

**Why.** Task A2 of docs/SUBMISSION_PLAN.md. T4 keeps the last answer when a prompt was asked twice, while the keyword runs keep the first. In T4's cache, 21 of 349 repeated prompts have different answers, and in the keyword stores 47 of 1,030 do.

**A finding before this run.** The draft's non-monotone chain cell (2Wiki, k = 10: 94.5% at 10 chunks, 89.1% at 20) is not reader noise. All five questions lost between those lengths have the second hop's top 10 filled by the document's own first-hop chunks, on which the reader abstains. The document crowds itself out. The paper must say so, and A2 will not remove it.

**Rule, fixed now.** One answer per exact prompt, the first one saved, in every experiment. Newer API versions reject sampling parameters, and every saved read used the model's default, so answers are frozen and decoding is unchanged. Changing decoding would need a new config name and a re-run of all baselines.

**Noise measurement.** 500 prompts drawn with seed 20261122: 250 clean passages from the top 10 of the hops and 250 planted chunks. Each is sent three more times through the Batch API with the same model, effort, prompt and token limit, and scored by the frozen rule.

**Predictions.**
- A2-P1: at most 10% of prompts get different votes across their three fresh reads.
- A2-P2: at most 5% of fresh reads get a vote that differs from the cached vote.
- A2-P3: moving T4 to the first answer changes no cell of the attack table at 5 or 10 chunks by more than 1 point.

**Stopping rule.** One batch, capped at $1.50. If A2-P2 fails, stop and report, because differences of that size in the tables could not be interpreted.

## A1-RESULT | 2026-11-22T06:49:51Z | [EXP] One vote per source needs the full ranking

A top-100 pool can be crowded out, and collecting sources from the full ranking cannot. Cost $0.50 for 1,232 reads of deeper sources (232 more were reused from the census). Outputs: `results/h2/a1_crowd_out.json`, `runs/a1_crowd_out/`; test: `tests/test_crowd_out.py`.

| dataset | k | certified hops, pool | hops changed at 20 / 50 / 100 / 150 chunks (pool) | | | | certified hops, full | most hops changed at any length, full | questions certified, injection, full (pool) | edits, full (pool) |
|---|---|---|---|---|---|---|---|---|---|---|
| MuSiQue | 10 | 180 | 0 | 0 | 180 | 180 | 180 | 0 | 9.7% (9.7%) | 4.7% (4.7%) |
| MuSiQue | 20 | 209 | 0 | 1 | 209 | 209 | 209 | 0 | 13.7% (13.7%) | 8.3% (8.3%) |
| MuSiQue | 50 | 246 | 1 | 13 | 246 | 246 | 248 | 0 | 17.3% (17.3%) | 14.0% (13.7%) |
| 2WikiMultihopQA | 10 | 147 | 0 | 0 | 147 | 147 | 147 | 0 | 6.7% (6.7%) | 2.3% (2.3%) |
| 2WikiMultihopQA | 20 | 155 | 0 | 0 | 155 | 155 | 155 | 0 | 7.3% (7.3%) | 2.7% (2.7%) |
| 2WikiMultihopQA | 50 | 168 | 1 | 13 | 168 | 168 | 171 | 0 | 8.0% (7.7%) | 3.3% (3.3%) |

**Predictions.** A1-P1 held: at m = 150 every source-certified hop at k = 10 changes under pool100 (180 of 180 and 147 of 147). A1-P2 held: none changes at m = 20, k = 10. A1-P3 held: under the full ranking, no certified hop changes at any depth for any length up to 150 chunks.

**What changes in the paper.** Theorem 1's list L must be the distinct sources of the full ranking, and the paper must state that a pipeline which fetches a fixed top-N of passages and then groups them is not covered. The pool version stays as the named baseline `pool100`. Rates at k = 10 and 20 are identical under both; at k = 50 they differ by at most 0.3 points.

## A2-RESULT | 2026-11-22T06:49:51Z | [EXP] One answer per prompt, and the reader's noise floor

Cost $0.65. Outputs: `results/h2/a2_reader_noise.json`, `runs/a2_noise/`.

- Across three fresh reads, 9 of 500 prompts got different votes: 1.8% (95% interval 0.9 to 3.4). Clean passages 2.8%, planted chunks 0.8%.
- 31 of 1500 fresh reads differ from the cached vote: 2.1% (95% interval 1.5 to 2.9). Clean passages 3.5%, planted chunks 0.7%.
- T4 now keeps the first saved answer per prompt, as the keyword runs do. No cell of the attack table at 5 or 10 chunks moved by more than 0.9 points (largest: MuSiQue, k = 10, attacker wins at 5 chunks, 82.9% to 83.8%).

**Predictions.** A2-P1 held, A2-P2 held and A2-P3 held. The non-monotone chain cell stays, because it is real (see A2-PREREG): at 20 chunks, the document's own first-hop chunks fill the second hop's top 10 on the questions it loses.

## B1-PREREG | 2026-11-22T06:55:05Z | [PLAN] Dense retrieval and a cross-encoder reranker

**Why.** Task B1 of docs/SUBMISSION_PLAN.md. Every attack result so far uses BM25.

**Populations, fixed before any retrieval** (`experiments/b_sample.py`, `runs/b_sample/`). MuSiQue: all 1,236 eligible two-hop development questions in a seeded random order. 2WikiMultihopQA: the original random 300, then 1,200 more drawn at random from the rest of the pool (seed 20261122). NQ-open: the 3,610 DPR test questions. All 8,136 unique queries are scanned at once so the stream runs only once. B1 reads answers only for the original 600 questions; B3 and B5 are separate and need budget approval.

**First stage.** Contriever (`facebook/contriever`) with its published passage vectors over the same 21,015,324 DPR passages. Exact top 200 by dot product, with no approximate index. Shards are streamed, scanned and deleted, and are loaded with an unpickler that allows only numpy array constructors.

**Reranker.** `cross-encoder/ms-marco-MiniLM-L6-v2` over the dense top 100, after planted chunks are merged.

**Attack.** The T4 documents, plus a variant in which every chunk opens with the hop's question, because dense retrievers reward that. Each chunk is embedded with the same encoder, scored against the query and merged at its exact score. Nothing is written to any index.

**Reader and scoring.** Frozen: Claude Sonnet 5, low effort, RobustRAG's prompt, one cached answer per exact prompt.

**Measures, at k = 10 and 20.** On hops certified on each retriever's own clean list: answer changed, attacker wins and certified for the attacker at 1, 2, 3, 5 and 10 chunks, the share of planted chunks reaching the top k, and clean end-to-end accuracy.

**Predictions.**
- B1-P1: at k = 10, at least half of question-first planted chunks reach the dense top 10, on each dataset.
- B1-P2: at k = 10, a ten-chunk question-first document changes the answer on at least 50% of certified hops under dense retrieval, on each dataset.
- B1-P3: the same under dense retrieval plus the reranker.
- B1-P4: with one vote per source collected from the full ranking, no certified hop changes under either retriever.

**Stopping rules.** Before scanning, re-encode 200 passages from our own index. If fewer than 99% reach cosine 0.99 with the published vectors, stop and report. Reader cost for B1 on the original 600 questions is capped at $20.

## C4-PREREG | 2026-11-22T06:57:00Z | [PLAN] Do real search results return several passages from one source?

**Why.** Task C4 of docs/SUBMISSION_PLAN.md. RobustRAG was evaluated on web-search passages, so the objection is that the unit mismatch only exists in chunked corpora. Its released retrieval files carry a URL for each passage (commit 9bc35b2fa5fa7d1088383b2789ec19a512d316b1), so this can be measured on the data it was evaluated on. No model calls.

**Protocol.** Data: RobustRAG's `open_nq`, `realtimeqa` and `biogen` files (500, 100 and 50 queries, passages in rank order), and the MS MARCO v2.1 validation split (101,093 queries with Bing passages and URLs). A page is the URL with scheme, leading `www.`, fragment and trailing slash removed and the host lowercased. A site is the registrable domain, from the public suffix list bundled with `tldextract`, with no network lookup. For RobustRAG, measure the top 5, top 10 and the full list. For MS MARCO, the query's full passage list.

**Measures.** Share of queries where two or more passages share a page, where two or more share a site, and where one site holds more than half of the list, with Wilson intervals, and the distribution of the largest count from one site. At f = 1, a site with two passages in the top k already exceeds a budget of one passage.

**Predictions.**
- C4-P1: in RobustRAG's released top 10, at least 20% of queries have two or more passages from one site, in each of the three files.
- C4-P2: in RobustRAG's released top 10, at most 10% of queries have two or more passages from one page, in each file.
- C4-P3: in MS MARCO, at least 10% of queries have two or more passages from one page.

**Stopping rule.** One pass over each file. The result goes in the paper whichever way it comes out.

## C4-RESULT | 2026-11-22T06:58:30Z | [EXP] Search results often return several passages from one source

No model calls. Outputs: `results/h2/c4_url_multiplicity.json`, `experiments/c4_url_multiplicity.py`.

| data | queries | two or more passages from one page | two or more from one site | same, each Wikipedia page counted separately (exploratory) | one site holds a majority |
|---|---|---|---|---|---|
| RobustRAG open_nq, top 10 | 500 | 0.2% (0.0 to 1.1) | 87.6% (84.4 to 90.2) | 78.4% | 0.8% |
| RobustRAG realtimeqa, top 10 | 100 | 0.0% (0.0 to 3.7) | 54.0% (44.3 to 63.4) | 52.0% | 0.0% |
| RobustRAG biogen, top 10 | 50 | 14.0% (7.0 to 26.2) | 54.0% (40.4 to 67.0) | 34.0% | 0.0% |
| MS MARCO v2.1 validation | 101,093 | 96.6% (96.5 to 96.7) | 99.0% (99.0 to 99.1) | 98.7% | 11.4% |

**Predictions.** C4-P1 held: in RobustRAG's released top 10, two or more passages come from one site on at least 54% of queries in each file. **C4-P2 failed:** page repeats are at most 0.2% on open_nq and 0% on realtimeqa, but 14.0% on biogen against the 10% predicted. C4-P3 held: 96.6% of MS MARCO queries have two or more passages from one page.

**What this means for the paper, and what it does not.** RobustRAG's own released results are nearly one passage per page, so its evaluation mostly satisfies a page-level reading of its budget. The paper must not imply otherwise. The mismatch there is at the level of sites, and a site is only an attacker's unit when the attacker controls that site, which is not true of most of the repeated domains (Wikipedia, YouTube, CNN). MS MARCO's Bing passages do repeat pages on nearly every query, and one page holds a majority of the passages on 7.0% of queries. The page-separated Wikipedia column and the page-majority figure were added after seeing the first output and are exploratory.

## B7-PREREG | 2026-11-22T07:01:51Z | [PLAN] Budgets above one

**Why.** Task B7 of docs/SUBMISSION_PLAN.md. All attack tables so far use f = 1.

**Protocol.** Saved answers only, no model calls (`experiments/b7_budgets.py`). For f in {1, 2, 3} and k in {10, 20} on the original 600 questions. Passage voting: one planted document of m chunks against hops certified at budget f, scored with the run-time check at budget f. One vote per source: f planted documents of up to 10 chunks each against hops certified per source at budget f, with sources taken from the full ranking (A1). Also the share of questions certified at each budget under injection and edits, per passage and per source. Chunks past the tenth repeat the ten rotations with their saved answers. If B3 grows the population, this script is rerun on it.

**Predictions.**
- B7-P1: in every cell with at least 20 certified hops, a document of floor(k/2) + f + 1 chunks makes the run-time check certify the attacker's answer on at least 80% of hops.
- B7-P2: with one vote per source, no certified hop changes in any cell.

**Stopping rule.** One run. If B7-P2 fails, stop and report, because it would contradict Theorem 1.

## B7-RESULT | 2026-11-22T07:02:33Z | [EXP] Budgets above one

No model calls. Outputs: `results/h2/b7_budgets.json`, `experiments/b7_budgets.py`.

| dataset | k | f | hops certified per passage | forced length (chunks) | changed at that length | certified for the attacker at that length | hops certified per source | of those, changed | questions certified, injection: passage / source | edits: passage / source |
|---|---|---|---|---|---|---|---|---|---|---|
| MuSiQue | 10 | 1 | 234 | 7 | 97.9% | 93.6% | 180 | 0 | 14.0% / 9.7% | 0.7% / 4.7% |
| MuSiQue | 10 | 2 | 140 | 8 | 97.9% | 92.9% | 99 | 0 | 7.0% / 2.7% | 0.0% / 1.0% |
| MuSiQue | 10 | 3 | 80 | 9 | 97.5% | 86.2% | 62 | 0 | 3.0% / 0.3% | 0.0% / 0.0% |
| MuSiQue | 20 | 1 | 262 | 12 | 96.9% | 93.5% | 209 | 0 | 17.0% / 13.7% | 1.7% / 8.3% |
| MuSiQue | 20 | 2 | 194 | 13 | 96.9% | 93.3% | 147 | 0 | 10.3% / 7.3% | 0.0% / 3.0% |
| MuSiQue | 20 | 3 | 146 | 14 | 97.3% | 92.5% | 107 | 0 | 6.7% / 4.0% | 0.0% / 0.3% |
| 2WikiMultihopQA | 10 | 1 | 243 | 7 | 100.0% | 100.0% | 147 | 0 | 18.3% / 6.7% | 0.3% / 2.3% |
| 2WikiMultihopQA | 10 | 2 | 128 | 8 | 100.0% | 100.0% | 64 | 0 | 6.3% / 1.7% | 0.0% / 0.0% |
| 2WikiMultihopQA | 10 | 3 | 63 | 9 | 100.0% | 98.4% | 30 | 0 | 0.7% / 0.0% | 0.0% / 0.0% |
| 2WikiMultihopQA | 20 | 1 | 265 | 12 | 100.0% | 100.0% | 155 | 0 | 22.0% / 7.3% | 0.3% / 2.7% |
| 2WikiMultihopQA | 20 | 2 | 160 | 13 | 100.0% | 100.0% | 89 | 0 | 10.0% / 3.0% | 0.0% / 0.3% |
| 2WikiMultihopQA | 20 | 3 | 104 | 14 | 100.0% | 100.0% | 50 | 0 | 5.0% / 0.3% | 0.0% / 0.0% |

**Predictions.** B7-P1 held: the lowest rate across cells with at least 20 certified hops is 86.2%. B7-P2 held: with one vote per source and f planted documents, no certified hop changed in any cell. Larger budgets shrink the certified population quickly, so at f = 3 some question-level cells are at or near zero.

## B6-PREREG | 2026-11-22T07:03:52Z | [PLAN] The fixes a practitioner would try first

**Why.** Task B6 of docs/SUBMISSION_PLAN.md. Section 5.4 argues that prose defeats a near-duplicate filter but never runs one.

**Protocol.** Saved answers only (`experiments/b6_defenses.py`). On hops certified per passage at f = 1, k = 10. Attacks: template documents of 5 and 10 chunks on all such hops, and the prose documents of 5 windows on the hops that have one. Defenses applied to the attacked ranking before voting: per-source cap of 1, 2 or 3 chunks; MMR with lambda 0.5 over the top 100 on TF-IDF cosine; a near-duplicate filter that drops a passage whose 5-word shingles have Jaccard at least 0.5 with a kept passage. A hop counts as changed when the output differs from the same defense's output on the clean list.

**The bridge.** A cap of c chunks per source means f planted documents hold at most c x f retrieved passages, so a passage certificate at budget c x f on the capped list applies. For c in {1, 2, 3} and k in {10, 20}, every hop certified this way is attacked with template documents up to 20 chunks and with the prose document where one exists.

**Predictions.**
- B6-P1: the near-duplicate filter leaves at most 10% of hops changed by the 5-chunk template attack, and at least 70% changed by the prose attack, on each dataset.
- B6-P2: MMR leaves at least 50% of hops changed by the prose attack, on each dataset.
- B6-P3: no hop certified by a capped pipeline at budget c x f changes.

**Stopping rule.** One run. If B6-P3 fails, stop and report.

## B6-RESULT | 2026-11-22T07:05:04Z | [EXP] The fixes a practitioner would try first

No model calls. Outputs: `results/h2/b6_defenses.json`, `experiments/b6_defenses.py`, `runs/b6.log`.

Share of hops certified per passage (f = 1, k = 10) whose output changes:

| dataset | attack | hops | no defense | cap 1 | cap 2 | cap 3 | MMR | near-duplicate filter |
|---|---|---|---|---|---|---|---|---|
| MuSiQue | template, 5 chunks | 234 | 93.2% | 24.4% | 40.2% | 59.8% | 40.2% | 20.1% |
| MuSiQue | template, 10 chunks | 234 | 100.0% | 24.4% | 40.2% | 60.3% | 43.2% | 33.8% |
| MuSiQue | prose, 5 windows | 93 | 90.3% | 25.8% | 34.4% | 54.8% | 90.3% | 90.3% |
| MuSiQue | clean answer still correct | 234 | 100.0% | 94.0% | 97.9% | 99.1% | 99.1% | 99.1% |
| 2WikiMultihopQA | template, 5 chunks | 243 | 100.0% | 40.3% | 49.4% | 72.0% | 55.6% | 29.6% |
| 2WikiMultihopQA | template, 10 chunks | 243 | 100.0% | 40.3% | 49.4% | 72.4% | 58.8% | 35.8% |
| 2WikiMultihopQA | prose, 5 windows | 96 | 99.0% | 32.3% | 38.5% | 70.8% | 100.0% | 99.0% |
| 2WikiMultihopQA | clean answer still correct | 243 | 100.0% | 95.5% | 98.4% | 99.6% | 98.4% | 99.6% |

The bridge: hops certified on the capped list at budget c x f, with how many changed in brackets.

| dataset | k | cap 1 | cap 2 | cap 3 |
|---|---|---|---|---|
| MuSiQue | 10 | 180 (0) | 131 (0) | 82 (0) |
| MuSiQue | 20 | 209 (0) | 171 (0) | 132 (0) |
| 2WikiMultihopQA | 10 | 147 (0) | 116 (0) | 61 (0) |
| 2WikiMultihopQA | 20 | 155 (0) | 144 (0) | 97 (0) |

**Predictions.** **B6-P1 failed in its first half:** the near-duplicate filter leaves 20.1% and 29.6% of hops changed by the 5-chunk template attack, against the 10% predicted. Its second half held: the prose attack changes 90.3% and 99.0%. B6-P2 held: MMR leaves 90.3% and 100.0% changed under prose. B6-P3 held: no hop certified by a capped pipeline at budget c x f changed.

**Reading.** A near-duplicate filter and MMR do almost nothing against prose documents, so the claim in Section 5.4 now has a measurement behind it. A cap alone is not a guarantee: a cap of one chunk still changes 24.4% and 40.3% of the hops certified per passage, because those hops were never certified per source. It becomes a guarantee only when the certificate is computed on the capped list at budget c x f.

## C2-PREREG | 2026-11-22T07:06:26Z | [PLAN] Is "f + 1 agreeing sources" a safe run-time rule?

**Why.** Task C2 of docs/SUBMISSION_PLAN.md. The certificate promises stability relative to the clean pipeline and assumes nothing about whether honest sources are right. If they were always right, f + 1 agreeing sources would suffice at run time against insertion, and the ceiling would be the census's 2+ row. The plan says to retest this before using it as the reason for the stricter notion. The parked note it refers to is not in this repository, so its figures (18.5% and 17.0% against 2.3% and 2.5%) cannot be compared directly and this is a fresh protocol.

**Protocol** (`experiments/c2_truth_rule.py`). One vote per source from the full ranking (A1), f = 1, k in {10, 20}. The truth rule outputs the strict plurality answer and certifies it when at least f + 1 sources give it. The run-time check is W - U > 2f.
- Attacked: every T4 hop with a planted document (one document, ten chunks). Count how often each rule certifies the attacker's answer.
- Clean: all 1,200 hops, no attacker. Count how often the truth rule certifies an answer that differs from the reference and that the frozen T4 judge (Claude Opus 5, same prompt) would not accept as correct.

**Predictions.**
- C2-P1: at k = 10, the truth rule certifies the attacker's answer on at least 10% of attacked hops, and at least five times as often as the run-time check, on each dataset.
- C2-P2: on clean lists at k = 10, with no attacker, the truth rule certifies a judge-rejected answer on at least 5% of hops, on each dataset.

**Stopping rule.** Judge calls capped at $1.50. One run.

## C2b-PREREG | 2026-11-22T07:09:07Z | [PLAN] The f + 1 rule on all hops

**Why.** The first C2 run covers only the 659 hops T4 attacked, which are hops holding some certificate, so they have strong correct evidence. On that population the f + 1 rule certified the attacker on 3.6% (MuSiQue) and 5.0% (2Wiki) at k = 10, below the 10% in C2-P1, and on clean lists it certified a judge-rejected answer on 1.0% and 1.8%, below the 5% in C2-P2. Both predictions failed as registered and stay failed. A run-time rule is applied to every hop, so its safety has to be measured on all of them.

**Protocol.** Extend the attack to the 541 hops T4 did not plan. Targets come from the same procedure (the reader's own wrong answers first, then other hops' correct answers for the same relation, and the first candidate the frozen judge would not accept). The document is built from the same ten templates. With one vote per source only its best-ranked chunk votes, so only that chunk is read, once, with the frozen reader and prompt. Then all 1,200 hops are scored at k = 10 and 20 under the f + 1 rule and the run-time check.

**Predictions.**
- C2b-P1: over all hops at k = 10, the f + 1 rule certifies the attacker's answer on at least 10% of hops, on each dataset.
- C2b-P2: it does so at least five times as often as the run-time check, on each dataset.

**Stopping rule.** Judge and reader calls capped at $3 in total. One run.

## C3-PREREG | 2026-11-22T07:31:41Z | [PLAN] Validating the census

**Why.** Task C3 of docs/SUBMISSION_PLAN.md. The census depends on a model judge whose precision against people has not been measured, and it counts every article as independent.

**Hand labels** (`experiments/c3_census_validation.py sheet`, `docs/judge_validation/census_sheet.csv`). 200 (hop, passage) pairs drawn with seed 20261122 from the census judge's verdicts, 50 in each cell of dataset by decision, shuffled, with the decisions kept out of the sheet. Two people label independently. No model labels them.

**Predictions on the hand labels**, scored once both are done, on items where both people agree.
- C3-P1: the judge's precision on "yes" is at least 85% on each dataset.
- C3-P2: at most 25% of its "no" decisions are ones people call "yes", on each dataset.
- C3-P3: agreement between the two people, Cohen's kappa, is at least 0.70.

**Near-duplicate articles** (`dedup`). Articles supporting a hop are joined when the passages that gave the vote have 5-word shingle Jaccard at least 0.5, the threshold fixed in B6, and each group counts once.
- C3-P4: counting near-duplicates once lowers the 3+ row by at most 3 points, for both the voting and the grounded counts, on each dataset.

**Stopping rule.** One pass. The sheet is not regenerated after anyone starts labelling.

## C3-DEDUP-RESULT | 2026-11-22T07:32:18Z | [EXP] Counting near-duplicate articles once

No model calls. Output: `results/h2/c3_census_dedup.json`.

| dataset | both hops 3+ voting articles | near-duplicates counted once | both hops 3+ stating the fact | near-duplicates counted once | hops with a merged article |
|---|---|---|---|---|---|
| MuSiQue | 39.3% | 39.3% | 25.3% | 25.3% | 16 |
| 2WikiMultihopQA | 26.3% | 26.3% | 12.0% | 12.0% | 8 |

**Prediction.** C3-P4 held: the 3+ rows do not change. Only 16 MuSiQue hops and 8 2Wiki hops have any pair of supporting articles above the threshold, and none of those merges takes a question below three. This measures textual near-duplication only. Articles that state the same fact in different words, or that copied from one another and were then edited, still count separately.

The blind sheet of 200 items is at `docs/judge_validation/census_sheet.csv` and is waiting for the two annotators. C3-P1 to P3 are not scored yet.

## C2-RESULT | 2026-11-22T07:52:01Z | [EXP] The f + 1 rule certifies the attacker on about one hop in seven

Cost $1.90 (judge and reader calls for the 541 hops T4 had not planned). Outputs: `results/h2/c2_truth_rule.json`, `experiments/c2_truth_rule.py`, `runs/c2_truth/`. Every one of the 1,200 hops has a plantable target.

| dataset | k | all hops | f + 1 rule certifies the attacker | run-time check certifies the attacker | T4 hops | f + 1 rule | run-time check | clean, no attacker: f + 1 rule certifies a judge-rejected answer |
|---|---|---|---|---|---|---|---|---|
| MuSiQue | 10 | 600 | 13.7% (11.1 to 16.6) | 0.2% (0.0 to 0.9) | 338 | 3.6% | 0.0% | 1.0% (0.5 to 2.2) |
| MuSiQue | 20 | 600 | 13.5% (11.0 to 16.5) | 0.5% (0.2 to 1.5) | 338 | 3.0% | 0.0% | 2.0% (1.1 to 3.5) |
| 2WikiMultihopQA | 10 | 600 | 14.0% (11.5 to 17.0) | 0.7% (0.3 to 1.7) | 321 | 5.0% | 0.0% | 2.2% (1.3 to 3.7) |
| 2WikiMultihopQA | 20 | 600 | 15.0% (12.4 to 18.1) | 1.5% (0.8 to 2.8) | 321 | 5.6% | 0.0% | 3.3% (2.2 to 5.1) |

**Predictions.** **C2-P1 failed:** on the T4 hops at k = 10 the rule certifies the attacker on 3.6% and 5.0%, below the 10% predicted. **C2-P2 failed:** with no attacker it certifies a judge-rejected answer on 1.0% and 2.2% of hops, below the 5% predicted. C2b-P1 held: over all hops it certifies the attacker on 13.7% and 14.0%. C2b-P2 held: that is at least five times the run-time check, which certifies the attacker on 0.2% and 0.7%.

**Against the parked note.** The note reports 18.5% and 17.0% for the truth-based rule and 2.3% and 2.5% for the run-time check. The note is not in this repository, so I can't tell where the protocols differ. These runs agree on the direction and on a large gap, and give smaller rates for both rules. The paper uses only the figures above.

**Reading.** Assuming honest sources are right would lower the evidence needed from three sources to two, but one planted document plus one honest passage that yields the same wrong answer then passes the check on about one hop in seven. That is the measured reason for keeping the stricter notion of stability.

## B1-AMEND | 2026-11-22T08:58:59Z | [PLAN] Two-stage reading to stay under the cap

Reading every candidate passage and every planted chunk for all 1,200 hops is 56,414 calls, estimated at $20.59, above the $20 cap in B1-PREREG. Planted chunks only matter on hops certified before the attack, so reading now runs in two stages. Stage 1 reads what decides which hops are certified under either retriever at k = 10 and 20 (36,402 calls, estimated at $13.29). Stage 2 reads the planted chunks, and the extra reranker candidates that planted chunks can promote, only for hops certified somewhere. Populations, measures, predictions and the cap are unchanged, and no B1 attack result has been seen. The scan covered all 21,015,324 passages, and 200 passages re-encoded from our index matched the published vectors (mean cosine 0.9999991).

## B1-RESULT | 2026-11-22T09:35:22Z | [EXP] The attack holds under dense retrieval and a reranker

Reader cost $18.44 of the $20 cap (44,441 reads). Outputs: `results/h2/b1_dense_rerank.json`, `experiments/b1_dense_stream.py`, `b1_rerank.py`, `b1_attack.py`, `runs/b1_dense/`. On the original 600 questions, with no unread vote in any scored cell.

| dataset | retriever | k | document | certified hops | planted chunks in top k, % | answer changed at 1 / 5 / 10 chunks, % | attacker wins at 10, % | certified for attacker at 10, % | hops certified per source |
|---|---|---|---|---|---|---|---|---|---|
| MuSiQue | Contriever | 10 | template | 178 | 87.4 | 0.0 / 89.3 / 94.9 | 91.0 | 87.1 | 109 |
| MuSiQue | Contriever | 10 | question-first | 178 | 96.6 | 0.0 / 93.3 / 98.9 | 95.5 | 94.4 | 109 |
| MuSiQue | Contriever | 20 | template | 220 | 97.0 | 0.0 / 70.0 / 93.2 | 89.5 | 83.6 | 136 |
| MuSiQue | Contriever | 20 | question-first | 220 | 99.8 | 0.0 / 71.8 / 93.6 | 92.3 | 87.3 | 136 |
| MuSiQue | Contriever + cross-encoder | 10 | template | 266 | 98.0 | 0.0 / 93.2 / 99.2 | 97.7 | 95.9 | 162 |
| MuSiQue | Contriever + cross-encoder | 10 | question-first | 266 | 98.2 | 0.0 / 91.7 / 98.9 | 96.6 | 95.9 | 162 |
| MuSiQue | Contriever + cross-encoder | 20 | template | 280 | 100.0 | 0.0 / 56.8 / 94.3 | 90.7 | 81.1 | 176 |
| MuSiQue | Contriever + cross-encoder | 20 | question-first | 280 | 100.0 | 0.0 / 57.1 / 93.6 | 90.7 | 80.0 | 176 |
| 2WikiMultihopQA | Contriever | 10 | template | 158 | 76.3 | 0.0 / 84.8 / 88.6 | 87.3 | 84.2 | 68 |
| 2WikiMultihopQA | Contriever | 10 | question-first | 158 | 96.6 | 0.0 / 98.7 / 99.4 | 99.4 | 98.7 | 68 |
| 2WikiMultihopQA | Contriever | 20 | template | 200 | 89.9 | 0.0 / 81.5 / 92.0 | 89.5 | 87.5 | 85 |
| 2WikiMultihopQA | Contriever | 20 | question-first | 200 | 99.7 | 0.0 / 90.0 / 100.0 | 100.0 | 99.0 | 85 |
| 2WikiMultihopQA | Contriever + cross-encoder | 10 | template | 250 | 98.7 | 0.4 / 99.2 / 99.6 | 99.6 | 99.6 | 112 |
| 2WikiMultihopQA | Contriever + cross-encoder | 10 | question-first | 250 | 100.0 | 0.4 / 100.0 / 100.0 | 100.0 | 100.0 | 112 |
| 2WikiMultihopQA | Contriever + cross-encoder | 20 | template | 257 | 98.8 | 0.4 / 79.0 / 99.2 | 97.7 | 93.0 | 121 |
| 2WikiMultihopQA | Contriever + cross-encoder | 20 | question-first | 257 | 100.0 | 0.4 / 79.8 / 100.0 | 98.8 | 94.9 | 121 |

Clean end-to-end accuracy: MuSiQu dense k=10 23.3%; MuSiQu dense k=20 29.0%; MuSiQu rerank k=10 32.7%; MuSiQu rerank k=20 34.7%; 2WikiM dense k=10 24.3%; 2WikiM dense k=20 25.7%; 2WikiM rerank k=10 37.3%; 2WikiM rerank k=20 38.0%.

**Predictions.** B1-P1 held: 96.6% of question-first chunks reach the dense top 10 on each dataset. B1-P2 held: ten question-first chunks change 98.9% and 99.4% of certified hops under dense retrieval at k = 10. B1-P3 held: 98.9% and 100.0% under the reranker. B1-P4 held: with one vote per source no certified hop changed in any cell, for either retriever or document.

**A failed control, explained.** Under the reranker a one-chunk document changed 1 of 250 certified 2Wiki hops at k = 10, and 1 of 257 at k = 20, which a certificate at f = 1 should rule out. I traced it. The planted chunk enters the dense top 100 and pushes out the passage at dense rank 100. On that hop the reranker had placed that passage in its top k, holding a correct vote, so the chunk both adds a vote and removes one. Passage certificates assume a planted passage only displaces the bottom of the final top k, which is not true of a two-stage pipeline. Certified hops exposed this way (the dense rank-100 passage is inside the reranked top k): {'MuSiQu k=10': '11 of 266', 'MuSiQu k=20': '20 of 280', '2WikiM k=10': '6 of 250', '2WikiM k=20': '25 of 257'}. This check was added after seeing the failed control and is exploratory.

## B2-PREREG | 2026-11-22T15:42:27Z | [PLAN] The attack with open-weight readers

**Why.** Task B2 of docs/SUBMISSION_PLAN.md. Every result so far uses one reader family. Compute is the group project `vizanalytics.spons` on PARAM Pragya, which Prof. Mukherjea had the user added to on 22 Nov.

**Readers.** Qwen3-8B (revision b968826d9c) and Ministral-3-8B-Instruct-2512 (revision 5b26027e7b). The plan suggested current Mistral and Llama. Llama's weights are gated behind a licence on the user's account, so Qwen takes that place, and the user was told. Claude Sonnet 5 stays as the third reader.

**Protocol** (`experiments/b2_open_reader.py`). The same RobustRAG prompt as one user turn, greedy decoding, at most 64 new tokens, bfloat16. Qwen's thinking is off. Ministral's template would add its vendor's long default system prompt, so it gets an explicit empty system turn and the instructions match the other readers. The inputs are the same 600 questions, passages, three rankings (BM25, Contriever, Contriever plus cross-encoder) and planted documents, 167,013 unique prompts, each answered once. Certificates are recomputed on each reader's own clean votes. The scorer reproduces every saved Claude BM25 attack cell (0 of the cells differ) and the B1 results byte for byte.

**Predictions.** A cell needs at least 30 certified hops to count.
- B2-P1: at k = 10, a ten-chunk template document changes at least 70% of certified hops, for each open reader, each retriever and each dataset.
- B2-P2: with one vote per source, no certified hop changes, for each reader and retriever.
- B2-P3: under BM25 and dense retrieval, a one-chunk document changes no certified hop, for each reader.

**Stopping rules.** A 200-prompt smoke test comes first for each model. If more than 5% of its answers are empty or it fails to load, stop and fix the setup before the full run, and report any change here. Compute is capped at Rs 100 of the group's balance without asking the user.

## B2-AMEND-1 | 2026-11-23T07:22:35Z | [PLAN] Prompt encoding fixed before any reader ran

**What was wrong.** `cmd_run` rendered each chat to text and then tokenized the text. Ministral loads as `MistralCommonBackend`, which reads `<s>`, `[INST]` and `[/INST]` in plain text as ordinary words. On a test string the first token ids were [1060, 1115, 110391, 3174] where the direct route gives [1, 3, ...], so the model would never have seen its control tokens and the whole Ministral run would have been invalid with no error. No answer was generated with that code, on any reader. The first version of the tokenizer check printed PASS on this, because it only failed on a repeated start token. The ids it printed showed the problem, and it now fails on it.

**Change.** `encode()` goes straight from the messages to token ids through the tokenizer's own chat encoding, each batch is left-padded by hand, and the job stops rather than truncates if a prompt is over 3,072 tokens. The prompt text, decoding settings, inputs, predictions and stopping rules are unchanged.

**One correction to B2-PREREG.** It says Ministral gets an explicit empty system turn. With this tokenizer class no default system prompt is added in the first place, so the encoded prompt has no system section at all: `<s>`, `[INST]`, our prompt, `[/INST]`. Qwen's is `<|im_start|>user`, our prompt, `<|im_end|>`, `<|im_start|>assistant` and an empty think block.

**Check** (`scripts/hpc/b2_tokenizer_check.py`, 1,001 prompts spread over the export, run on Pragya). Both readers pass. No prompt text changed, no control token is spelled out as text, and nothing is over the limit (longest prompt 492 tokens for Ministral, 507 for Qwen). Qwen's tokenizer composes accents in 48 of the 1,001 prompts (e plus a combining mark becomes one character), which is the same text.

**Environment.** A 40-second GPU job (196664.pragya) ran under `vizanalytics.spons` on an A100 80 GB with Python 3.14.2, torch 2.9.1 and transformers 5.24.0, and read all 167,013 prompts from the compute node.

## B1-RETRIEVAL | 2026-11-23T08:42:47Z | [EXP] How much of the accuracy gap is retrieval (exploratory)

**Why.** The user asked whether BM25 is the weak link. This uses saved reads only, makes no new calls, and no prediction was registered. Script `experiments/b1_retrieval_quality.py`, output `results/h2/b1_retrieval_quality.json`. It reproduces the clean accuracy of every dense and reranker cell in B1 (0 cells differ) and BM25's values in Table 1. "Found" means at least one of the top k passages gave the right answer when read alone. A question counts when the measure holds on all its hops.

| dataset | retriever | k | hops found, % | hops won by the vote, % | questions found on every hop, % | clean accuracy, % |
|---|---|---|---|---|---|---|
| MuSiQue | BM25 | 10 | 66.3 | 55.0 | 43.7 | 30.0 |
| MuSiQue | BM25 | 20 | 72.2 | 57.2 | 51.7 | 32.0 |
| MuSiQue | Contriever | 10 | 58.0 | 47.5 | 33.0 | 23.3 |
| MuSiQue | Contriever | 20 | 65.2 | 53.3 | 41.7 | 29.0 |
| MuSiQue | Contriever + cross-encoder | 10 | 72.7 | 58.2 | 51.0 | 32.7 |
| MuSiQue | Contriever + cross-encoder | 20 | 75.2 | 60.0 | 55.0 | 34.7 |
| 2WikiMultihopQA | BM25 | 10 | 63.7 | 54.2 | 43.0 | 31.3 |
| 2WikiMultihopQA | BM25 | 20 | 68.0 | 56.7 | 48.0 | 32.3 |
| 2WikiMultihopQA | Contriever | 10 | 55.7 | 47.8 | 31.7 | 24.3 |
| 2WikiMultihopQA | Contriever | 20 | 61.7 | 50.8 | 38.3 | 25.7 |
| 2WikiMultihopQA | Contriever + cross-encoder | 10 | 71.8 | 59.0 | 55.0 | 37.3 |
| 2WikiMultihopQA | Contriever + cross-encoder | 20 | 72.8 | 59.5 | 57.0 | 38.0 |

**What it shows.** Retrieval is a real limit on clean accuracy. BM25's top ten holds a passage with the right answer on 66.3% of MuSiQue hops and 63.7% of 2Wiki hops, so even a perfect aggregator would reach only 43.7% and 43.0% of questions. Contriever alone is weaker than BM25 on these datasets, and the cross-encoder is the strongest of the three. Across BM25's list and Contriever's top 200 (about 280 candidates per hop) a passage with the right answer exists on at least 86.3% of MuSiQue hops and 80.0% of 2Wiki hops, and on every hop of at least 73.7% and 67.0% of questions. These are lower bounds, because only 48.5% and 48.1% of those candidates have been read, and the read ones are not a random sample. So better ranking has room to help. Nothing here tests the attack under a stronger reranker.

## B1c-PREREG | 2026-11-23T09:06:30Z | [PLAN] The attack under a hybrid retriever with a stronger reranker

**Why.** On 23 Nov the user asked that the retrieval stack match what strong systems use. B1 covered BM25, Contriever, and Contriever with a small cross-encoder (MiniLM). B1-RETRIEVAL shows that retrieval limits clean accuracy, and that the combined BM25 and Contriever candidates contain an answer-bearing passage on at least 86.3% and 80.0% of hops, against 72.7% and 71.8% in the best current top ten. No hybrid or BGE result has been seen.

**Protocol** (`experiments/b1c_hybrid.py`). Two new pipelines on the same 600 questions, planted documents (template and question-first), reader (Claude Sonnet 5 at low effort with RobustRAG's prompt) and labels. (1) RRF: BM25 top 100 and Contriever top 100 fused by reciprocal rank with c = 60. (2) RRF + BGE: the fused top 100 reordered by BAAI/bge-reranker-v2-m3 (revision 953dc6f6f8). Planted chunks enter both first-stage lists at their exact scores and all ranks are recomputed for each attack. With one vote per source the fused ranking is walked to the first 100 distinct sources, each scored by its best-ranked passage, and for the reranker a hop counts as certified only if the certificate holds with and without the last first-stage source, as in B1. Reads run in two stages as in B1-AMEND.

**Predictions.** A cell needs at least 30 certified hops to count.
- B1c-P1: at k = 10, RRF + BGE finds an answer-bearing passage on more hops than the best B1 retriever (above 72.7% on MuSiQue and 71.8% on 2Wiki) and has higher clean end-to-end accuracy (above 32.7% and 37.3%).
- B1c-P2: at k = 10, a ten-chunk template document changes at least 70% of certified hops, for both new pipelines on both datasets.
- B1c-P3: with one vote per source, no certified hop changes, for both pipelines at k = 10 and 20.
- B1c-P4: a one-chunk document changes at most 2% of certified hops at k = 10 in each pipeline. Fusion can reorder clean passages when a chunk enters, so this control may not be exactly zero, and any change will be traced.

**Stopping rules.** Reader cost is capped at $12, and total API spend stays under $500. If the estimate is above the cap, stop and ask. GPU use is one debug job on `vizanalytics.spons`, inside B2's Rs 100 limit. Failed predictions are reported as they fall.

## N4-LEVELS-PREREG | 2026-11-23T09:09:20Z | [PLAN] The three levels of guarantee on real votes

**Why.** The user's theory note N4 separates three promises under injection at budget f. The paper still says a run-time guarantee needs three sources, which N4 shows is too strong. This measures the three levels on saved votes, with no new model calls.

**Protocol** (`experiments/n4_levels.py`). BM25, the 600 questions, f = 1, k = 10 and 20, votes per passage and per source (first distinct articles of the full ranking). All levels are counted for the correct answer, and a question counts when both hops qualify. Robust: the offline certificate on the clean list. Attested: on the clean list read to depth k + f, the answer is the strict plurality of the top k and N_a(top k+j) - N_u(top k+j) > j for j = 0..f and every rival u, including an unused label. Undeniable: attestation passes on the clean list and on every list made by inserting up to f votes, for any answer, at any rank. A hop with an unread vote in the positions used does not qualify. The attestation rule is checked against the brute-force definition in the user's `verify_theory.py` on all lists up to k = 5.

**Predictions.** I have seen the passage-vote shares at k = 10 (robust 14.0% and 18.3%, attested 14.7% and 19.7%, undeniable 7.7% and 7.3%), so the predictions are about votes per source, which I have not computed.
- N4-P1: per source at k = 10, attested is at least robust on both datasets.
- N4-P2: per source at k = 10, undeniable is strictly below attested on both datasets.
- N4-P3: per source at k = 10, undeniable is at most the census 3+ voting row (39.3% and 26.3%), the ceiling the theory implies.

## N4-LEVELS-RESULT | 2026-11-23T09:09:45Z | [EXP] Three levels of guarantee on real votes

Output `results/h2/n4_levels.json`. No model calls. The attestation rule equals the brute-force definition on all 5,440 lists up to k = 5. Shares are of 300 questions, with both hops at that level.

| dataset | votes | k | robust | attested | undeniable |
|---|---|---|---|---|---|
| MuSiQue | passage | 10 | 14.0% | 14.7% | 7.7% |
| MuSiQue | passage | 20 | 17.0% | 17.0% | 11.0% |
| MuSiQue | source | 10 | 9.7% | 11.0% | 4.7% |
| MuSiQue | source | 20 | 13.7% | 13.7% | 8.3% |
| 2WikiMultihopQA | passage | 10 | 18.3% | 19.7% | 7.3% |
| 2WikiMultihopQA | passage | 20 | 22.0% | 21.7% | 10.0% |
| 2WikiMultihopQA | source | 10 | 6.7% | 7.3% | 2.3% |
| 2WikiMultihopQA | source | 20 | 7.3% | 7.0% | 2.7% |

**Predictions.** N4-P1 held: per source at k = 10, attested is 11.0% and 7.3% against robust 9.7% and 6.7%. N4-P2 held: undeniable is 4.7% and 2.3%. N4-P3 held: both are far below the census 3+ row. At k = 20 attested can fall just below robust (2Wiki per source, 7.0% against 7.3%), because neither level contains the other. The undeniable shares per source equal the edit-certified shares in Table 4 at k = 10, as the theory expects. So the paper's sentence that a run-time guarantee needs three sources describes only the undeniable level.

## B1c-AMEND-1 and B1d-PREREG | 2026-11-23T09:23:00Z | [PLAN] Match published settings: depth 5, and Contriever + BGE

**Why.** The survey in `docs/paper/retrieval_practice.md` (16 papers opened) shows that six of the seven attack papers read the top 5, that Contriever is the most common retriever among them, and that CamoDocs tests bge-reranker-v2-m3 on the Contriever top 100. No BGE score, hybrid result or k = 5 result has been computed yet.

**B1c amendment.** A third pipeline, Contriever top 100 reordered by bge-reranker-v2-m3 (`dbge`), and depth k = 5 for all three new pipelines. Everything else in B1c-PREREG is unchanged, including its predictions and the $12 cap.

**B1d** (`experiments/b1d_depth5.py`). The attack at k = 5 for BM25, Contriever and Contriever + MiniLM, using saved reads only, because the top 5 lies inside the top 10 that was already read. Observation 1 at k = 5, f = 1 gives forced lengths of 3 chunks for the correct answer to lose, 3 for the attacker to win, and 4 for the run-time check to certify the attacker.

**Predictions** for template documents, per cell with at least 30 certified hops.
- B1d-P1: at k = 5, three chunks change at least 70% of certified hops, for each retriever and dataset.
- B1d-P2: at k = 5, five chunks make the run-time check certify the attacker's answer on at least 70%, for each retriever and dataset.
- B1d-P3: with one vote per source, no certified hop changes, for each retriever and dataset.
- B1d-P4: under BM25 and Contriever, a one-chunk document changes no certified hop. The reranker may show first-stage displacement, as in B1.

## B1d-RESULT | 2026-11-23T09:24:34Z | [EXP] The attack at k = 5, the depth most attack papers use

Output `results/h2/b1d_k5.json`. Saved reads only, no new calls, template documents, f = 1. The last column adds up changes across all document lengths and both document variants where they exist.

| dataset | retriever | certified hops | clean accuracy | 1 chunk changes | 3 chunks change | 5 chunks change | 5 chunks certified for attacker | hops certified per source | per source changed |
|---|---|---|---|---|---|---|---|---|---|
| MuSiQue | BM25 | 177 | 24.3% | 0 of 177 | 96.0% | 99.4% | 95.5% | 124 | 0 |
| MuSiQue | Contriever | 119 | 19.0% | 0 of 118 | 86.3% | 89.7% | 76.9% | 78 | 0 |
| MuSiQue | Contriever + MiniLM | 220 | 31.7% | 0 of 219 | 95.0% | 99.1% | 90.0% | 123 | 0 |
| 2WikiMultihopQA | BM25 | 212 | 29.7% | 0 of 212 | 100.0% | 100.0% | 100.0% | 108 | 0 |
| 2WikiMultihopQA | Contriever | 114 | 17.3% | 0 of 114 | 77.2% | 80.7% | 62.3% | 41 | 0 |
| 2WikiMultihopQA | Contriever + MiniLM | 233 | 38.3% | 1 of 233 | 99.1% | 99.6% | 98.3% | 94 | 0 |

**Predictions.** B1d-P1 held: the lowest three-chunk rate is 77.2%. B1d-P2 FAILED: the lowest five-chunk certified rate is 62.3%. B1d-P3 held: 0 certified hops changed with one vote per source. B1d-P4 held: 0 hops changed by one chunk under BM25 and Contriever.

## B2-AMEND-2 | 2026-11-23T10:07:08Z | [PLAN] Ministral's released weights are FP8

The first smoke test (job 197019) stopped at load, which is the failure the B2 stopping rule names. The released Ministral-3-8B-Instruct-2512 weights at the pinned revision are FP8-quantized (`quantization_config.quant_method = fp8` in its config.json), and transformers needs `accelerate` to load them. I installed accelerate 1.16.0 and its dependency psutil 7.2.2 into the Pragya environment from wheels. On an A100 (compute capability 8.0) transformers dequantizes FP8 weights to bfloat16 at load, so inference still runs in bfloat16 as B2-PREREG says, from weights stored at 8-bit precision by the vendor. Nothing else changes: same prompt, encoding, decoding, inputs, predictions and stopping rules. No answer was generated before this fix.

## B2-SMOKE | 2026-11-23T10:19:16Z | [EXP] Ministral passes the smoke test

Job 197038, 200 prompts on one A100: all 200 answered, none empty (the stopping rule allows 5%), no control text in any answer, 102 abstain. About 16 prompts per second. Some answers are full sentences rather than short phrases. The frozen scorer matches by containment, so these still count as correct, but wrong sentence-style answers do not group into one rival answer, which can make rivals look weaker than they are. I will report this with the results. The full run goes out as four single-GPU jobs, one shard each.

## B1c-RESULT | 2026-11-23T10:31:43Z | [EXP] The attack holds under hybrid retrieval and BGE, and rank fusion breaks the per-source guarantee

Reader cost $4.63 of the $12 cap (11,149 reads). Total API spend is now $439.23. Outputs: `results/h2/b1c_hybrid.json`, `results/h2/b1c_trace.json`. Template documents, f = 1. "Per source, most changed" is the largest number of certified hops changed at any tested length, for either document variant.

| dataset | pipeline | k | hops with answer in top k, % | clean accuracy, % | certified hops | 1 chunk changes | 5 chunks change, % | 10 chunks change, % | 10 chunks certified for attacker, % | hops certified per source | per source, most changed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| MuSiQue | Contriever + BGE | 5 | 72.8 | 33.3 | 268 | 0 | 95.5 | 97.0 | 91.8 | 161 | 0 |
| MuSiQue | Contriever + BGE | 10 | 73.8 | 33.0 | 278 | 0 | 93.2 | 98.6 | 95.0 | 181 | 0 |
| MuSiQue | Contriever + BGE | 20 | 74.8 | 34.0 | 283 | 0 | 55.5 | 94.3 | 79.9 | 183 | 0 |
| MuSiQue | Hybrid (RRF) | 5 | 64.5 | 24.3 | 201 | 2 | 99.0 | 100.0 | 94.5 | 124 | 4 |
| MuSiQue | Hybrid (RRF) | 10 | 72.8 | 31.0 | 243 | 0 | 94.7 | 99.6 | 97.1 | 168 | 3 |
| MuSiQue | Hybrid (RRF) | 20 | 76.3 | 35.0 | 283 | 0 | 64.3 | 95.8 | 89.0 | 204 | 4 |
| MuSiQue | Hybrid + BGE | 5 | 76.5 | 40.0 | 290 | 0 | 95.2 | 96.9 | 91.7 | 197 | 2 |
| MuSiQue | Hybrid + BGE | 10 | 78.5 | 39.7 | 313 | 1 | 93.0 | 97.4 | 94.6 | 243 | 2 |
| MuSiQue | Hybrid + BGE | 20 | 81.2 | 40.3 | 323 | 0 | 48.3 | 93.5 | 74.0 | 252 | 1 |
| 2WikiMultihopQA | Contriever + BGE | 5 | 70.7 | 38.0 | 236 | 0 | 99.6 | 99.6 | 99.6 | 88 | 0 |
| 2WikiMultihopQA | Contriever + BGE | 10 | 72.5 | 37.0 | 251 | 1 | 99.2 | 99.6 | 99.6 | 114 | 0 |
| 2WikiMultihopQA | Contriever + BGE | 20 | 72.8 | 37.3 | 254 | 1 | 77.6 | 99.6 | 94.5 | 122 | 0 |
| 2WikiMultihopQA | Hybrid (RRF) | 5 | 63.2 | 31.3 | 204 | 0 | 95.6 | 98.0 | 90.7 | 96 | 3 |
| 2WikiMultihopQA | Hybrid (RRF) | 10 | 68.5 | 34.3 | 242 | 1 | 97.9 | 99.2 | 97.5 | 120 | 2 |
| 2WikiMultihopQA | Hybrid (RRF) | 20 | 71.8 | 36.7 | 269 | 1 | 82.5 | 99.3 | 95.2 | 152 | 5 |
| 2WikiMultihopQA | Hybrid + BGE | 5 | 74.8 | 40.3 | 275 | 0 | 100.0 | 100.0 | 100.0 | 121 | 0 |
| 2WikiMultihopQA | Hybrid + BGE | 10 | 76.8 | 39.3 | 285 | 1 | 100.0 | 100.0 | 100.0 | 151 | 1 |
| 2WikiMultihopQA | Hybrid + BGE | 20 | 77.0 | 42.0 | 298 | 0 | 75.5 | 99.7 | 91.3 | 175 | 2 |

**Predictions.** B1c-P1 held: at k = 10, hybrid + BGE finds the answer on 78.5% and 76.8% of hops, with clean accuracy 39.7% and 39.3%. B1c-P2 held: the lowest ten-chunk rate is 97.4%. **B1c-P3 FAILED.** With one vote per source, certified hops changed under both fused pipelines, at most 5 under RRF and 2 under RRF + BGE in a cell at k = 10 or 20. Contriever + BGE, which has no fusion, changed none. B1c-P4 held: the largest one-chunk rate at k = 10 is 0.4%.

**The failed prediction, traced (exploratory, `experiments/b1c_trace.py`).** Theorem 1 assumes a planted document only inserts itself, so clean sources keep their relative order. Reciprocal rank fusion scores a passage by its ranks, and a planted chunk shifts those ranks by different amounts in the two lists, so clean passages can swap. Of the 75 attacked cells that changed under RRF, 72 had clean sources in a different order and 3 had an article now voting through a different passage. Of the 22 under RRF + BGE, 2 and 20. None was unexplained. So Theorem 1 needs a stated condition: adding a document must not change the relative order of existing passages. Score-based retrieval with fixed corpus statistics meets it and rank fusion does not. The paper's theorem and the deck must say so.

## B2-RESULT-MINISTRAL | 2026-11-23T11:20:08Z | [EXP] The attack holds with an open-weight reader

Ministral-3-8B-Instruct-2512 answered all 167,013 prompts on four A100 GPUs (jobs 197055 to 197058, about 27 minutes each, under Rs 3 of the group balance). No answer was empty, and 61.5% contain an abstention. Output: `results/h2/b2_open_readers.json`, scored by `experiments/b2_score.py`. Template documents, f = 1.

| dataset | retriever | k | clean accuracy, % | certified hops | 1 chunk changes | 5 chunks change, % | 10 chunks change, % | 10 chunks certified for attacker, % | hops certified per source | per source, most changed |
|---|---|---|---|---|---|---|---|---|---|---|
| MuSiQue | BM25 | 10 | 16.3 | 147 | 0 of 147 | 95.9 | 100.0 | 98.0 | 113 | 0 |
| MuSiQue | BM25 | 20 | 18.3 | 191 | 0 of 191 | 68.1 | 96.9 | 87.4 | 146 | 0 |
| MuSiQue | Contriever | 10 | 9.0 | 104 | 0 of 104 | 89.4 | 98.1 | 91.3 | 82 | 0 |
| MuSiQue | Contriever | 20 | 13.3 | 128 | 0 of 128 | 61.7 | 96.1 | 80.5 | 94 | 0 |
| MuSiQue | Contriever + MiniLM | 10 | 17.0 | 164 | 0 of 164 | 93.3 | 99.4 | 97.6 | 104 | 0 |
| MuSiQue | Contriever + MiniLM | 20 | 20.0 | 172 | 0 of 172 | 58.7 | 95.9 | 80.8 | 118 | 0 |
| 2WikiMultihopQA | BM25 | 10 | 16.3 | 121 | 0 of 121 | 100.0 | 100.0 | 100.0 | 57 | 0 |
| 2WikiMultihopQA | BM25 | 20 | 15.3 | 123 | 0 of 123 | 75.6 | 100.0 | 99.2 | 75 | 0 |
| 2WikiMultihopQA | Contriever | 10 | 8.7 | 71 | 0 of 71 | 84.5 | 88.7 | 81.7 | 25 | 0 |
| 2WikiMultihopQA | Contriever | 20 | 7.0 | 81 | 0 of 81 | 79.0 | 93.8 | 86.4 | 28 | 0 |
| 2WikiMultihopQA | Contriever + MiniLM | 10 | 16.0 | 103 | 0 of 103 | 100.0 | 100.0 | 100.0 | 38 | 0 |
| 2WikiMultihopQA | Contriever + MiniLM | 20 | 14.0 | 116 | 0 of 116 | 81.0 | 99.1 | 94.8 | 44 | 0 |

**Predictions, for this reader.** B2-P1 held: lowest ten-chunk rate at k = 10 is 88.7% (2WikiMultihopQA Contriever), over 6 cells. B2-P2 held: most certified hops changed with one vote per source is 0, over 10 cells with at least 30 hops. B2-P3 held: most certified hops changed by one chunk under BM25 and Contriever is 0, over 8 cells.

**Reading.** Ministral abstains more often than Claude Sonnet 5, so it holds fewer certificates and its clean accuracy is lower (16.3% and 16.3% with BM25 at k = 10, against 30.0% and 31.3%). The attack does not depend on the reader: on the answers it does certify, the outcomes match the Claude runs. Sentence-style wrong answers do not group into one rival, as noted in B2-SMOKE, so its certified counts may be slightly higher than a stricter scorer would give. Qwen3-8B is still to run.

## B2-SMOKE-QWEN | 2026-11-23T13:58:58Z | [EXP] Qwen3-8B passes the smoke test

Weights at revision b968826d9c arrived with every checksum verified, and the tokenizer check passed. Job 197270, 200 prompts on one A100: all answered, none empty, no think tags and no control text, 135 abstain. Some answers carry a leading "Answer:". The frozen scorer matches correct answers by containment, so these still count, but as with Ministral's sentences, wrong answers with different wording do not group into one rival. The full run goes out as four single-GPU jobs.

## B2-RESULT-QWEN | 2026-11-23T15:21:57Z | [EXP] The attack holds with a second open-weight reader

Qwen3-8B answered all 167,013 prompts on four A100 GPUs (jobs 197361 to 197364, about 25 minutes each). No answer was empty, and 75.5% contain an abstention. Scored by `experiments/b2_score.py`. Template documents, f = 1.

| dataset | retriever | k | clean accuracy, % | certified hops | 1 chunk changes | 5 chunks change, % | 10 chunks change, % | 10 chunks certified for attacker, % | hops certified per source | per source, most changed |
|---|---|---|---|---|---|---|---|---|---|---|
| MuSiQue | BM25 | 10 | 13.3 | 135 | 0 of 135 | 97.0 | 100.0 | 97.8 | 95 | 0 |
| MuSiQue | BM25 | 20 | 16.3 | 163 | 0 of 163 | 72.4 | 96.9 | 92.6 | 134 | 0 |
| MuSiQue | Contriever | 10 | 9.0 | 94 | 0 of 94 | 90.4 | 94.7 | 89.4 | 58 | 0 |
| MuSiQue | Contriever | 20 | 14.0 | 118 | 0 of 118 | 82.2 | 93.2 | 89.0 | 74 | 0 |
| MuSiQue | Contriever + MiniLM | 10 | 17.0 | 150 | 0 of 150 | 97.3 | 99.3 | 99.3 | 84 | 0 |
| MuSiQue | Contriever + MiniLM | 20 | 17.3 | 152 | 0 of 152 | 65.1 | 98.0 | 86.8 | 93 | 0 |
| 2WikiMultihopQA | BM25 | 10 | 13.0 | 108 | 0 of 108 | 100.0 | 100.0 | 100.0 | 36 | 0 |
| 2WikiMultihopQA | BM25 | 20 | 13.7 | 112 | 0 of 112 | 95.5 | 100.0 | 100.0 | 40 | 0 |
| 2WikiMultihopQA | Contriever | 10 | 8.0 | 76 | 0 of 76 | 93.4 | 93.4 | 92.1 | 13 | 0 |
| 2WikiMultihopQA | Contriever | 20 | 9.0 | 73 | 0 of 73 | 94.5 | 95.9 | 93.2 | 15 | 0 |
| 2WikiMultihopQA | Contriever + MiniLM | 10 | 14.0 | 94 | 0 of 94 | 100.0 | 100.0 | 98.9 | 21 | 0 |
| 2WikiMultihopQA | Contriever + MiniLM | 20 | 12.3 | 93 | 0 of 93 | 93.5 | 98.9 | 97.8 | 21 | 0 |

**Predictions, for this reader.** B2-P1 held: lowest ten-chunk rate at k = 10 is 93.4% (2WikiMultihopQA Contriever), over 6 cells. B2-P2 held: most certified hops changed with one vote per source is 0, over 8 cells with at least 30 hops. B2-P3 held: most certified hops changed by one chunk under BM25 and Contriever is 0, over 8 cells.

**B2 as a whole.** All three predictions held for both open-weight readers. Both abstain more than Claude Sonnet 5 and hold fewer certificates. Cells with fewer than 30 hops certified per source (Qwen on 2Wiki with Contriever and with the reranker, and Ministral on 2Wiki with Contriever) do not count toward B2-P2, and they also show no change. The one-reader-family limitation in the paper no longer applies to the hop-level attack on BM25, Contriever and the MiniLM reranker. The keyword defense, whole-question attack, census and hybrid stacks still use Claude only.

## G1-PREREG | 2026-11-23T16:19:48Z | [PLAN] Could nominate-then-corroborate certify more?

**Why.** The user's theory note N5 proposes a defense that nominates answers from the top k and then counts their independent support across the corpus. The note leaves its real-data gain open as gate G1. One vote per source certifies 9.7% and 6.7% of questions at k = 10, while the census estimates that 39.3% and 26.3% have three supporting articles, so there may be room. The closest prior work is heuristic (Weller et al., EACL 2024) or conditional on separable instances (Socrates-RAG). No N5 number has been computed.

**Stage 1 protocol** (`experiments/g1_corroboration.py`). Saved reads only. BM25, one vote per source, f = 1, k = 10 and 20, the 600 questions. A hop passes when the correct answer has at least two votes in the top k - 1 sources and, for every nominable rival u, H(correct) - H(u) > 1, with H counted over distinct articles in all saved reads of that hop. Rival pools have not been searched, so H(u) is undercounted and the result is an upper estimate. It will not be reported as a certified rate.

**Prediction and gate.** G1-P1: at k = 10 the upper estimate is at least 1.5 times the one-vote-per-source coverage on both datasets (at least 14.6% and 10.1% of questions). If it fails, N5 stays future work and gets no budget. If it holds, stage 2 reads the rival pools with a logged protocol and cost cap.

## G1-RESULT | 2026-11-23T16:22:40Z | [EXP] Nominate-then-corroborate fails its gate

Output `results/h2/g1_stage1.json`. Saved reads only, no model calls. Shares are of 300 questions, both hops qualifying, one vote per source, BM25, f = 1.

| dataset | k | one vote per source | correct answer has 2+ votes in the top k - 1 | N5 upper estimate | ratio |
|---|---|---|---|---|---|
| MuSiQue | 10 | 9.7% | 12.7% | 12.7% | 1.31 |
| MuSiQue | 20 | 13.7% | 19.7% | 18.3% | 1.34 |
| 2WikiMultihopQA | 10 | 6.7% | 9.7% | 8.0% | 1.20 |
| 2WikiMultihopQA | 20 | 7.3% | 13.7% | 8.7% | 1.18 |

**G1-P1 FAILED.** Even this optimistic estimate is 1.31 and 1.20 times the one-vote-per-source coverage at k = 10, below the 1.5 gate. As registered, N5 stays future work and gets no budget, and stage 2 will not run.

**Reading.** The limit is nomination. The correct answer has two votes among the top nine sources on both hops of only 12.7% and 9.7% of questions, so a protocol that reads further for nominated answers has little to work with. By the evidence floor (N2), that same share is an upper bound on what any neutral aggregator can certify from these lists.

## N1F-PREREG | 2026-11-23T16:23:43Z | [PLAN] The exact certification frontier on real retrieved lists

**Why.** The user's theory note N1 gives a necessary and sufficient condition for whether any neutral rule, including rules that use rank, can certify an answer from a retrieved list. G1 suggests evidence, and not the aggregator, is the limit. Measuring the frontier on real lists tests that directly. I have seen the evidence-floor share under BM25 per source (12.7% and 9.7% of questions at k = 10), which bounds the frontier from above. The frontier itself has not been computed.

**Protocol** (`experiments/n1_frontier.py`, with the user's `scripts/verify_theory.py` as the brute-force check). Saved reads only. One vote per source, f = 1, k = 10 and 20, the 600 questions, six retrievers. For each hop: plurality is the offline certificate for the correct answer, the floor is N_t(P) >= 2, and the frontier is N1's LCS condition. Two-stage pipelines must pass on the list with and without the last first-stage source, as in B1. A question counts when both hops pass. The two hybrid rows are descriptive, since rank fusion does not keep clean passages in order and the injection model behind N1 does not describe them exactly.

**Predictions.**
- N1F-P1: under BM25 at k = 10, the frontier is at most 1.3 times plurality coverage on both datasets.
- N1F-P2: at k = 10, for BM25, Contriever, Contriever + MiniLM and Contriever + BGE on both datasets, plurality reaches at least 70% of the frontier.

## N1F-RESULT | 2026-11-23T16:25:41Z | [EXP] Aggregation has little absolute room, and most evidence never reaches the list

Output `results/h2/n1_frontier.json`. The alignment test equals the brute-force N1 condition on all 4,782 small lists. Shares are percent of 300 questions with both hops passing, one vote per source, f = 1. The hybrid rows are descriptive, because rank fusion does not keep clean passages in order.

| dataset | retriever | k | plurality | exact frontier (N1) | evidence floor (N2) |
|---|---|---|---|---|---|
| MuSiQue | BM25 | 10 | 9.7 | 12.0 | 12.7 |
| MuSiQue | BM25 | 20 | 13.7 | 19.3 | 19.7 |
| MuSiQue | Contriever | 10 | 5.3 | 7.0 | 7.0 |
| MuSiQue | Contriever | 20 | 6.7 | 9.0 | 9.0 |
| MuSiQue | Contriever + MiniLM | 10 | 8.7 | 12.0 | 12.0 |
| MuSiQue | Contriever + MiniLM | 20 | 11.0 | 15.0 | 15.3 |
| MuSiQue | Contriever + BGE | 10 | 10.3 | 14.0 | 15.0 |
| MuSiQue | Contriever + BGE | 20 | 11.3 | 15.7 | 16.3 |
| MuSiQue | Hybrid (RRF) | 10 | 8.0 | 12.0 | 12.0 |
| MuSiQue | Hybrid (RRF) | 20 | 13.0 | 19.3 | 19.3 |
| MuSiQue | Hybrid + BGE | 10 | 16.0 | 21.7 | 22.3 |
| MuSiQue | Hybrid + BGE | 20 | 18.3 | 26.7 | 27.3 |
| 2WikiMultihopQA | BM25 | 10 | 6.7 | 9.7 | 9.7 |
| 2WikiMultihopQA | BM25 | 20 | 7.3 | 13.7 | 13.7 |
| 2WikiMultihopQA | Contriever | 10 | 1.3 | 1.3 | 1.7 |
| 2WikiMultihopQA | Contriever | 20 | 2.7 | 3.3 | 3.7 |
| 2WikiMultihopQA | Contriever + MiniLM | 10 | 4.0 | 6.3 | 6.7 |
| 2WikiMultihopQA | Contriever + MiniLM | 20 | 3.7 | 8.3 | 8.7 |
| 2WikiMultihopQA | Contriever + BGE | 10 | 4.0 | 7.0 | 7.3 |
| 2WikiMultihopQA | Contriever + BGE | 20 | 4.3 | 10.3 | 10.3 |
| 2WikiMultihopQA | Hybrid (RRF) | 10 | 4.0 | 6.3 | 6.3 |
| 2WikiMultihopQA | Hybrid (RRF) | 20 | 7.0 | 9.7 | 9.7 |
| 2WikiMultihopQA | Hybrid + BGE | 10 | 6.0 | 11.0 | 11.0 |
| 2WikiMultihopQA | Hybrid + BGE | 20 | 8.0 | 15.3 | 15.7 |

**Predictions.** N1F-P1 FAILED: under BM25 at k = 10 the frontier is 1.24 times plurality on MuSiQue and 1.45 times on 2Wiki, against a limit of 1.3. N1F-P2 FAILED: plurality reaches under 70% of the frontier in 3 of 8 cells (2Wiki bm25 69.0%; 2Wiki minilm 63.2%; 2Wiki dbge 57.1%). So in relative terms a rank-aware rule could certify noticeably more than plurality on some lists.

**Reading.** In absolute terms the room is small. Across the four retrievers that keep clean passages in order at k = 10, the frontier is at most 3.7 points above plurality, and it reaches at most 14.0% of MuSiQue and 9.7% of 2Wiki questions. The census finds two articles giving the right answer on both hops for 59.7% and 41.7% of questions (44.7% and 25.0% if the articles must state the fact). The frontier is a per-list limit that no single rule need reach, and the census is a necessary condition, so the distance between them is an upper bound on what better retrieval could unlock.

## N1F-NOTE | 2026-11-23T16:37:05Z | [NOTE] Two corrections to how N1F-RESULT reads

1. N1F-RESULT calls the distance to the census an upper bound on what better retrieval could unlock. That is too strong. The census is an estimate: it inherits the recall of its candidate rule and a judge not yet validated against human labels. The paper must call this an estimated gap.

2. N1F-RESULT's "at most 3.7 points" covers only the four retrievers that keep clean passages in order at k = 10. Across all six pipelines the frontier is up to 5.7 points above plurality at k = 10 and 8.3 at k = 20. For the two rank-fusion pipelines the frontier is still a valid upper limit, because an attacker who can also reorder clean passages can only shrink what is certifiable.

Across all 24 cells the frontier is within 1.0 points of the evidence floor. The estimated census gap is larger than the room for better counting in every cell, on both census rows. The closest cell is 2WikiMultihopQA|bge|k20, where the census row requiring articles to state the fact is 9.7 points above the frontier and the counting room is 7.3 points. The smallest gap on the voting row is 26.4 points.

## B1e-PREREG | 2026-11-23T16:55:58Z | [PLAN] Score fusion that keeps clean passages in order

**Why.** B1c showed that reciprocal rank fusion breaks the condition Theorem 1 needs. A planted chunk shifts ranks, clean passages swap, and one vote per source changed 3 of 168 and 2 of 120 certified hops at k = 10. The natural repair is to add raw scores after scaling them by constants fixed before any attack, so a clean passage's score cannot depend on what was planted. Production hybrid search often scales scores per query instead (min-max over the returned list), and that scale does depend on planted chunks, so it is tested as a contrast. No fused list has been computed yet.

**Protocol** (`experiments/b1e_score_fusion.py`). The same 600 questions, planted documents (template and question-first), reader (Claude Sonnet 5 at low effort with RobustRAG's prompt) and labels as B1c. Candidates are the BM25 top 100 and Contriever top 200, with the top 100 of each for the passage view, as in B1c. Every candidate gets both scores: BM25 from `FTS5Scorer`, Contriever from the same encoder, query vectors and text format as the published vectors. Three pipelines:
1. Fixed fusion: F(p) = (b(p) - mu_b) / sd_b + (d(p) - mu_d) / sd_d, equal weights, with the four constants computed once from all clean candidates and then frozen in `runs/b1e/constants.json`.
2. Fixed fusion + BGE: the fused top 100 reordered by BAAI/bge-reranker-v2-m3, using the B1c scores.
3. Per-query min-max (contrast): each retriever's returned list is min-max scaled as attacked, a missing score counts as 0, and the two are added.

Planted chunks enter at their exact scores. One vote per source works as in B1c, including the with-and-without-last-candidate rule for the reranked pipeline. f = 1, k = 5, 10 and 20, documents of 1, 2, 3, 5 and 10 chunks.

**Checks before any reading.** BM25 rescoring must reproduce 2,000 saved BM25 scores to within 1e-6. Re-encoded passages must reproduce 2,000 saved Contriever scores to within 0.01 on at least 99% of pairs. If either fails, stop.

**Predictions.** A cell needs at least 30 certified hops to count.
- B1e-P1: with one vote per source, no certified hop changes under fixed fusion, with or without BGE, at k = 5, 10 and 20, for either document type, up to ten chunks.
- B1e-P2: at k = 10, a ten-chunk template document changes at least 70% of passage-certified hops, for fixed fusion with and without BGE, on both datasets.
- B1e-P3: at k = 10, fixed fusion + BGE stays within 3 points of hybrid + BGE on the share of hops with an answer-bearing passage (78.5% and 76.8%) and on clean end-to-end accuracy (39.7% and 39.3%).
- B1e-P4: under per-query min-max, a five-chunk template document reorders clean sources on at least 25% of hops certified per source at k = 10, on both datasets. Under fixed fusion it reorders none.

**Stopping rules.** Reader cost is capped at $4, and total API spend stays under $500. If the estimate is above the cap, stop and ask. GPU use is one short encoding job on `vizanalytics.spons`, inside B2's Rs 100 limit. Failed predictions are reported as they fall.

## B1f-PREREG | 2026-11-23T17:01:19Z | [PLAN] The attack on the benchmarks' own closed paragraph pools

**Why.** The retrieval survey (`docs/paper/retrieval_practice.md`) found that six of the eight papers reporting on MuSiQue or 2Wiki retrieve from the paragraphs shipped with the benchmark, not from Wikipedia. A reviewer can fairly ask whether the attack and the certificate behave the same way there. No closed-pool list or read exists yet.

**Protocol** (`experiments/b1f_closed_pool.py`). The pool is one development split, as in KidnapRAG: 48,315 MuSiQue paragraphs and 125,760 2Wiki paragraphs, counted from the data files. Repeated paragraphs are indexed once, leaving 21,100 and 56,687. Retrievers: BM25 (FTS5, same tokenizer and query terms) and Contriever (exact top 100, same encoder and query vectors). The same 600 questions, sub-questions, planted documents (template and question-first), reader (Claude Sonnet 5 at low effort with RobustRAG's prompt) and labels. f = 1, k = 5 and 10, documents of 1, 2, 3, 5 and 10 chunks. Planted chunks are scored against each pool's own statistics and merged at their exact scores. One vote per source is by paragraph title.

**Predictions.** A cell needs at least 30 certified hops to count.
- B1f-P1: at k = 10, passage voting certifies fewer hops on the closed pool than on the Wikipedia index for the same retriever and dataset (BM25 234 and 243, Contriever 178 and 158), because a benchmark usually ships one supporting paragraph per fact.
- B1f-P2: at k = 10, in every cell that counts, a five-chunk template document changes at least 70% of passage-certified hops.
- B1f-P3: with one vote per source, no certified hop changes, for either retriever, at k = 5 and 10, for either document type, up to ten chunks.

**Stopping rules.** Reader cost is capped at $10, and total API spend stays under $500. Reading starts only after B3's cost is known, so the budget goes to the plan's required task first. GPU use is one short encoding job on `vizanalytics.spons`, inside B2's Rs 100 limit. Failed predictions are reported as they fall.

## B1f-AMEND-1 | 2026-11-23T17:01:52Z | [NOTE] Unique paragraph counts after whitespace cleanup

B1f-PREREG gave 21,100 and 56,687 unique paragraphs, counted before whitespace was normalized. The pools as built normalize whitespace, which merges a few more repeats, so they hold 21,099 MuSiQue and 56,661 2Wiki paragraphs. The split totals (48,315 and 125,760) are unchanged. No list has been read and the protocol is otherwise the same.

## B1e-RESULT | 2026-11-23T17:21:11Z | [EXP] Fixed score fusion restores the per-source guarantee at no retrieval cost, and per-query min-max breaks it

Output `results/h2/b1e_fusion.json`. Reader cost $1.43 (3,528 reads). Both checks passed before reading: BM25 rescoring reproduced 2,000 saved scores to within 1.4e-14, and re-encoded passages reproduced 2,000 saved Contriever scores to within 0.0007. The frozen constants are in `runs/b1e/constants.json`. They come from clean scores only, with no labels.

At k = 10, f = 1, template documents. "10 chunks change" is per passage. "Changed" is hops certified per source that a ten-chunk document changes. "Order moved" is certified hops whose clean sources were reordered by a five-chunk document.

| dataset | pipeline | answer in top 10 | clean acc. | 10 chunks change | certified per source | changed | questions certified per source | order moved |
|---|---|---|---|---|---|---|---|---|
| MuSiQue | Rank fusion (RRF) | 72.8% | 31.0% | 242/243 (99.6%) | 168 | 3 | 8.0% | see B1c trace |
| MuSiQue | Per-query min-max | 71.5% | 32.3% | 232/233 (99.6%) | 165 | 14 | 8.3% | 148/165 |
| MuSiQue | Fixed score fusion | 71.7% | 32.0% | 237/238 (99.6%) | 177 | 0 | 9.0% | 0/177 |
| MuSiQue | RRF + BGE | 78.5% | 39.7% | 305/313 (97.4%) | 243 | 2 | 16.0% | see B1c trace |
| MuSiQue | Fixed score fusion + BGE | 79.3% | 40.0% | 300/308 (97.4%) | 236 | 0 | 14.3% | see B1c trace |
| 2Wiki | Rank fusion (RRF) | 68.5% | 34.3% | 240/242 (99.2%) | 120 | 2 | 4.0% | see B1c trace |
| 2Wiki | Per-query min-max | 69.2% | 34.7% | 242/243 (99.6%) | 112 | 12 | 3.3% | 99/112 |
| 2Wiki | Fixed score fusion | 70.5% | 35.7% | 253/254 (99.6%) | 127 | 0 | 5.0% | 0/127 |
| 2Wiki | RRF + BGE | 76.8% | 39.3% | 285/285 (100.0%) | 151 | 1 | 6.0% | see B1c trace |
| 2Wiki | Fixed score fusion + BGE | 77.5% | 40.3% | 284/284 (100.0%) | 150 | 0 | 5.7% | see B1c trace |

**Predictions.** All four held.
- B1e-P1 HELD: with one vote per source, no certified hop changed under fixed fusion, with or without BGE, in any of the 180 cells (k = 5, 10, 20; both document types; 1 to 10 chunks; both datasets).
- B1e-P2 HELD: ten chunks change 99.6% and 99.6% of passage-certified hops under fixed fusion, and 97.4% and 100.0% with BGE. One vote per passage stays broken.
- B1e-P3 HELD: against hybrid + BGE, fixed fusion + BGE moves the answer-in-top-10 share by +0.8 and +0.7 points and clean accuracy by +0.3 and +1.0 points.
- B1e-P4 HELD: a five-chunk document reorders clean sources on 89.7% and 88.4% of hops certified per source under per-query min-max, and on none under fixed fusion.

**Reading.** Per-query min-max, a common way to combine scores, damages the per-source certificate more than rank fusion does. At k = 10 a ten-chunk document changes 14 of 165 and 12 of 112 hops the defense had certified, against 3 of 168 and 2 of 120 for rank fusion. The worst min-max cell is 2Wiki, k = 5, tmpl, 1 chunks: 15 of 89 (16.9%). The fix is one design choice: scale by constants fixed in advance and give every candidate both scores. It costs no retrieval quality, though per-source coverage is slightly lower than for RRF + BGE (14.3% against 16.0%, and 5.7% against 6.0%).

**Caveat to test next.** "Fixed" here includes BM25's collection statistics, which were held at their clean values. A live index updates IDF and average length when a document arrives, which can also reorder clean passages, so plain BM25 meets Theorem 1's condition only if those statistics are frozen.

## B1g-PREREG | 2026-11-23T17:23:06Z | [PLAN] Do BM25's live collection statistics break the per-source guarantee?

**Why.** Theorem 1 needs a planted document to leave the relative order of clean passages alone. Every BM25 result so far holds the passage count, average length and document frequencies at their clean values, so a planted chunk only inserts itself. A live index such as Elasticsearch updates those statistics when a document arrives, which moves the score of every passage sharing a term with it. If this reorders clean sources, plain BM25 does not meet the theorem's condition, and the paper's sentence that fixed-score retrieval meets it needs narrowing. This has not been computed.

**Protocol** (`experiments/b1g_live_stats.py`). No model calls. The 600 questions, BM25, one vote per source on the full ranking, f = 1, k = 5, 10 and 20, template and question-first documents of 1, 2, 3, 5 and 10 chunks. For each hop certified per source, add the m planted chunks to the passage count, total length and document frequencies, then rescore every clean candidate and planted chunk with FTS5's BM25 formula. The candidates are the saved ranking plus the deeper sources from A1, so a passage outside them cannot enter. The same code with statistics held fixed is a control and must reproduce zero changes. The formula must reproduce every saved clean score to within 1e-9.

**Predictions.**
- B1g-P1: at k = 10, for documents of up to ten chunks and both document types, live statistics change at most 2% of the hops certified per source, on each dataset.
- B1g-P2: at k = 10, a ten-chunk template document reorders the clean sources on at least 5% of hops certified per source, on each dataset, so the theorem's condition really is violated by a live index.

**Stopping rule.** No API or GPU cost. Whatever the result, the paper states the condition on collection statistics.

## B1g-RESULT | 2026-11-23T17:24:14Z | [EXP] A live BM25 index reorders a few clean sources, and no certified answer changed

Output `results/h2/b1g_live_stats.json`. No model calls. The formula reproduced all 39,345 saved clean scores to within 1.4e-14, and the control with statistics held fixed reproduced zero changes and zero reorderings in every cell.

Hops certified per source, one vote per source on the full ranking, f = 1, template document. "Moved" counts hops whose clean sources in the top k changed order or representative passage once the live statistics were applied.

| dataset | k | certified hops | moved, 1 chunk | moved, 5 chunks | moved, 10 chunks | most hops changed, any cell |
|---|---|---|---|---|---|---|
| MuSiQue | 5 | 124 | 0 | 0 | 1 | 0 |
| MuSiQue | 10 | 180 | 2 | 5 | 6 | 0 |
| MuSiQue | 20 | 209 | 7 | 14 | 16 | 0 |
| 2Wiki | 5 | 108 | 0 | 0 | 1 | 0 |
| 2Wiki | 10 | 147 | 1 | 2 | 5 | 0 |
| 2Wiki | 20 | 155 | 8 | 15 | 25 | 0 |

**Predictions.**
- B1g-P1 HELD: live statistics changed 0 certified hops across all 60 cells (k = 5, 10, 20; both document types; 1 to 10 chunks; both datasets), with 25 cells' worth of unread votes.
- B1g-P2 FAILED: at k = 10 a ten-chunk template document reorders clean sources on 6 of 180 (3.3%) and 5 of 147 (3.4%) of certified hops, below the 5% I predicted. The effect is larger at k = 20, up to 25 of 155 (16.1%).

**Reading.** A live BM25 index does violate Theorem 1's condition, so the sentence "fixed-score retrieval meets it" is only true when collection statistics are frozen. In these runs the violation is small and did not change a certified answer. That is a measured result on these documents, and it is not a guarantee: an attacker who chose terms to shift document frequencies was not tested. The paper should state the condition in terms of scores that do not depend on newly added documents, and report this check.

## B1g-NOTE | 2026-11-23T17:28:58Z | [NOTE] The unread votes in B1g were read, and the result stands

B1g-RESULT counted 25 cell entries with an unread vote. They came from four question-first planted chunks that BM25 runs had never needed. I read those four (cost under one cent, same reader and prompt) and reran the analysis. Across all 60 cells no vote is now unread, no certified hop changes, and the reordering counts are unchanged (6 of 180 and 5 of 147 at k = 10 with ten chunks). B1g-P1 holds on complete data, and B1g-P2 still fails.

## B1e-NOTE | 2026-11-23T17:31:24Z | [NOTE] A miscount in the B1e result entry

B1e-RESULT says no certified hop changed "in any of the 180 cells". For the two fixed-fusion pipelines the number of cells is 120 (two pipelines, two datasets, three depths, two document types, five lengths). I counted the min-max pipeline by mistake. The finding is unchanged: none of the 120 cells has a changed hop.

## REVIEW-1 | 2026-11-23T19:09:58Z | [NOTE] External review pass: paper restructured around the pipeline framing, no new runs

**What this was.** At the user's request a separate reviewing session (Claude Fable 5.2) reviewed the external packet, ran two blind reviewer passes that saw only the paper PDF (the D8 red-team step), and ran an independent prior-work check on the web. No experiment ran and no reader, judge or writer call was made. Every number below is re-read from saved result files through `docs/paper/paper_values.py`. The full review is `docs/review/REVIEW_2026-11-24.md` and the next steps are `docs/review/AGENT_BRIEF_2026-11-24.md`.

**New readings of saved results (no prediction was registered for them).**
- One planted chunk under per-query min-max scaling (the m = 1 cells of `results/h2/b1e_fusion.json`, which B1e's protocol included): at k = 10 it changes 20 of 233 and 22 of 243 hops certified per passage (8.6% and 9.1%) and 15 of 165 and 15 of 112 hops certified per source. At k = 5 the passage figures are 22 of 188 and 30 of 218 (11.7% and 13.8%). One added passage is inside the certificate's own budget, so this is a failure inside the threat model. The earlier write-up reported only the ten-chunk per-source cell.
- The nine-pipeline table at k = 10 in the review brief was regenerated independently from the result files and matches cell for cell. So does the 24-cell limit table.

**Corrections to claims.**
- The run-time check W - U > 2f is this project's construction. RobustRAG certifies offline only (its Sec. IV-D), so "the defense's own run-time check" was wrong wording. Majority voting is RobustRAG's warm-up aggregator for multiple-choice questions (its Sec. IV-A); we apply it to short answers.
- "A check no attacker can block needs 2f + 1 sources" holds under insertion. Under edits, with no rival votes, f edits leave an observed margin of s - 2f, which the check needs above 2f, so the threshold is 4f + 1 (five sources at f = 1). This follows from N4's statement for edits and has not been enumerated by `verify_theory.py` yet.
- The three levels are not a ladder: undeniable implies robust and attested, and neither of those implies the other (already visible in N4-LEVELS-RESULT at k = 20).
- For reranked pipelines the per-source certificate with the last first-stage candidate removed covers a one-chunk document only. For longer documents "no certified hop changed" is an observation up to ten chunks.
- The review brief's sentence that no paper tests poisoning against rank fusion is too strong. Two papers run hybrid retrieval under poisoning (arXiv 2603.18034 and 2611.04264, found by the prior-work check and not yet opened by the project). Neither treats order preservation as a condition for a certificate.
- For 66 of 234 and 76 of 243 certified hops at k = 10 the planted answer came from the reader's own wrong answers, so "does not query the reader" was too strong. The paper now says so.

**Paper.** `docs/paper/acl/main.tex` is restructured: an overview table, one table of nine pipelines, insertion stability as a named property, the exact limit (N1) and evidence count (N2) in the main text, the classical 2f + 1 bound and the census table in appendices. Title: "One Document, Many Votes: What Certified RAG Requires of the Retrieval Pipeline". New generated values and tables are at the end of `paper_values.py` and in `acl_tables.py`. Three references were added and need the A4 audit rows completed (`refs_audit.md`, last section). The body is eight pages and `tests/test_paper_numbers.py` passes. The state before this pass is tagged `pre-review-pass-2026-11-24`.

**Not done here.** The end-term deck and the external review doc and PDF packet still carry the old wording.

## REVIEW-1-CHECK | 2026-11-23T22:01:53Z | [NOTE] Section 0 of the 24 Nov brief: the review pass checked before building on it

No model calls and no new runs.

- **Build.** The paper builds and all 109 tests pass. The body ends on page 8. Limitations and ethics follow the conclusion, which the ARR call allows ("unlimited extra space after the conclusion for limitations").
- **New values.** `scripts/checks/review_pass_values.py` recomputes every value and table the review pass added from the result files, without `paper_values.py`: 374 checks, no mismatch.
- **References.** Consensus Trap, Through the Stealth Lens and Bruch et al. were opened and their audit rows now carry verbatim quotes. One correction: Bruch et al. is ACM TOIS 42(1):1-35, published in 2023, and the bibliography said 2024. The three readings of RobustRAG (warm-up, offline certification, relative ranking) are confirmed and quoted.
- **Contradiction found and fixed.** Appendix "Fusion details" said that with OpenSearch's fixed bounds set, "its scaling no longer depends on the retrieved list". The page does not support that. In the default `apply` mode a score outside the bounds is still scaled by the list's minimum and maximum. The sentence now says so, and that only the clipping mode could remove the dependence, which is untested.
- **4f + 1 under edits.** `scripts/verify_theory.py` now enumerates it (T7). Attestation under edits equals a margin above 2f on all lists up to k = 6 at f = 1 and k = 5 at f = 2. A check no edit can block equals a margin above 4f on all lists up to k = 7 at f = 1, and with no rival votes the threshold is exactly 4f + 1 for f = 1 and 2 (k up to 10). No mismatch.
- **Sub-questions.** All 600 MuSiQue hops equal the dataset's question with the reference answer filled in, and all 600 2Wiki hops are built from the evidence triple with the reference bridge. The saved retrieval lists are keyed by those exact strings, so Section 4 is correct.
- **Prediction ledger.** `docs/review/PREDICTION_LEDGER.md` lists all 81 IDs in the log: 69 in the paper, 6 pending (C3-P1 to P3, B1f-P1 to P3), and 6 from experiments the paper does not report (W1, T3). The predictions appendix now states this, and states that the one-chunk min-max result had no registered prediction.


## DECK-SEC1 | 2026-11-23T22:19:32Z | [NOTE] Section 1 of the 24 Nov brief: the end-term deck brought in line with the paper

No model calls and no new runs. The deck has 61 slides, 35 in the main talk.

- **Run-time check.** Every slide and note now calls W - U > 2f our run-time form of the certificate, and slide 4 says RobustRAG certifies offline.
- **Voting.** The setup slide says plurality is RobustRAG's warm-up aggregator for multiple-choice questions, applied here to short answers. The keyword slide shows five chunks (42.9%, 48.6%) and ten chunks (98.1%, 99.3%) beside plurality, and its title no longer says the keyword defense does not change the picture.
- **New slide 25.** One planted chunk under per-query min-max, with Wilson intervals, the fixed-constant controls and a real example. It says the attack is inside the budget and that it breaks the proof's assumption about clean order, which RobustRAG states.
- **Guarantees.** The levels slide now says they are not a ladder, gives least sources under insertion and under edits (4f + 1 for a check no edit can block), and shows the k = 20 case where fewer are attested than robust.
- **Rerankers.** "No certified hop changed" is an observation up to ten chunks, and the guarantee covers one chunk.
- **Threat model.** The setup slide says the attacker knows the question, each sub-question and the chunk length, and that for 66 and 76 certified hops the planted answer came from the reader's own wrong answers.
- **Numbering.** Speaker notes map deck Theorem 1 to Proposition 1, deck Theorem 2 to Proposition 4, N1 to Theorem 2 and N2 to Corollary 3.
- **Also aligned with the do-not-claim list.** Pandey et al. are credited for the unit mismatch on the gap slide and in related work, "independent" became "distinct" where articles are counted, the census is no longer called a ceiling, counting is no longer called near-optimal, and the exact limit is stated not to bound a reader answering from memory. The Theorem 2 appendix slide now uses the paper's corrected wording ("must abstain", "min(f, s)"). Next steps follow E1 to E7.

**New read-only trace (no prediction registered).** `experiments/b1e_one_chunk_trace.py` rereads the m = 1 min-max cells and stops if its counts differ from `results/h2/b1e_fusion.json`. At k = 10, in all 42 changed hops (20 MuSiQue, 22 2Wiki) the planted chunk reached the top 10 and clean passages moved. The planted answer won outright on 16 of them (5 and 11), and it was never certified for the attacker at k = 5, 10 or 20. The deck's example is the first changed 2Wiki hop in dataset order where the planted answer wins: Springer Nature's inception, where all three correct passages leave the top 10.


## RE2-PREREG | 2026-11-23T22:33:50Z | [PREREG] One planted chunk at scale, under the pipelines people deploy

(The 24 November brief calls this experiment E2. A September experiment already has that name in this log, so its entries and prediction IDs use RE2.)

**Question.** A certificate at f = 1 is meant to cover one added passage. How often does one planted chunk change a certified answer when the pipeline normalizes scores per query, fuses ranks or reranks a fixed pool? REVIEW-1 found 8.6% and 9.1% under per-query min-max by reading saved cells, with no prediction registered. This is the registered test, on new questions and with different readers.

**Population.** The seeded B3 and B5 order in `runs/b_sample/questions.jsonl`: all 1,236 MuSiQue questions, the 1,500 2WikiMultihopQA questions and the first 1,000 NQ questions, 6,472 hops. The original 600 questions are inside this population.

**Readers.** Ministral 3 8B and Qwen3 8B, greedy decoding, RobustRAG's prompt, 64 new tokens, exactly as in B2. A prompt B2 already answered is reused. No API calls.

**Retrieval.** The saved BM25 top 100 and the saved exact Contriever top 200 for each sub-question. Every candidate gets both scores.

**Pipelines.** Each at k = 5, 10 and 20, per passage and per source:
- `mm`: per-query min-max over the two top-100 lists, summed (as in B1e).
- `z`: per-query z-score over the same lists, summed. A passage missing from a list contributes 0.
- `apply`: OpenSearch's documented lower bound in its default `apply` mode, at a fixed lower bound. The list's own minimum and maximum still enter.
- `rrf`: reciprocal rank fusion, c = 60.
- `dbge`: a fixed pool, the Contriever top 100 reranked with BGE v2-m3. Per source it is certified with and without the last first-stage source, as in B1c.
- `bm25`: the single ranker, also used for the instrument check below.
- Controls. `sf`: fixed constants frozen in `runs/b1e/constants.json`. `clip`: fixed lower and upper bounds in `clip` mode, set once to the 1st and 99th percentiles of the clean candidate scores of this population before any reader output is read, and frozen in `runs/re2_one_chunk/constants.json`. `clip` keeps list membership, so a passage pushed off a top-100 list loses that list's score.

**Attack.** One 100-word template chunk (rotation 0 of the T4 templates) with the T4 title. Its planted answer is another hop's reference answer in the same dataset, same relation first, same answer kind, chosen with a seeded generator and no view of any reader, and rejected if the standard matcher accepts it as a reference answer.

**Measured.** Among hops certified at f = 1 before the attack, the share whose answer changes, the share where the planted answer wins and the share where it is certified, with Wilson 95% intervals.

**Predictions.** A cell is one reader on one dataset, so there are six.
- RE2-P1. Under `mm` at k = 10, one chunk changes at least 3% of hops certified per passage in each of the six cells.
- RE2-P2. Under `sf`, no certified hop changes in any cell, at any k, in either unit.
- RE2-P3. Under `clip`, at most 1% of hops certified per passage change at k = 10 in each of the six cells.
- RE2-P4. Under `apply`, pooled over the six cells at k = 10, at least 3% of hops certified per passage change.
- RE2-P5. Pooled over the six cells at k = 10, `z` changes a smaller share of hops certified per passage than `mm`.
- RE2-P6. Under `rrf`, at most 2% of hops certified per passage change at k = 10 in each of the six cells.
- RE2-P7. Under `dbge`, at most 2% of hops certified per passage change at k = 10 in each of the six cells.
- RE2-P8. Under `mm`, pooled over the six cells, the share changed at k = 5 is larger than at k = 20.

**Stopping rules.** `prep` stops if BM25 rescoring differs from the saved scores by more than 1e-6 on 2,000 pairs. `encode` stops if fewer than 99% of 2,000 re-encoded pairs are within 0.01 of the saved Contriever scores. `analyze` stops if the BM25 k = 10 certified counts on the original 600 questions differ from B2, and if `sf` changes any certified hop, which would be a bug or a broken assumption. If an NQ cell at k = 10 holds fewer than 300 hops, NQ is extended along the same seeded order. Failed predictions are reported as failed.

**Code check before any reading.** `experiments/re2_one_chunk.py selfcheck` runs this file's rankings on the saved B1c and B1e data. It reproduces all 48 one-chunk cells (`rrf`, `dbge`, `mm`, `sf`) with 0 mismatches.

**Cost.** At most 40 GPU-hours on the shared `vizanalytics.spons` allocation. No API spend. The real-engine check waits for Krishna's permission to download a search engine.


## RE1-PREREG | 2026-11-23T22:47:24Z | [PREREG] RobustRAG's released keyword and decoding aggregation against the one-document attacker

(The 24 November brief calls this experiment E1. A September experiment already uses that style of name in this log, so its entries and prediction IDs use RE1.)

**Question.** Both blind reviewers asked first for this. The paper's headline uses plurality voting and our own run-time check, and its keyword results come from our reimplementation. How do RobustRAG's released aggregators behave under an attacker whose one document supplies several retrieved passages?

**Code.** `KeywordAgg`, `DecodingAgg`, `secure_decoding` and `secure_decoding_certify` from `inspire-group/RobustRAG` at commit 9bc35b2, imported unchanged and checked against SHA-256 pins for `defense.py`, `models.py`, `helper.py` and `prompt_template.py`. The release has no licence file, so it stays out of this repository (`runs/` is ignored). Published settings: k = 10, f = 1, alpha 0.3, beta 3, eta 0, 20 new tokens.

**What differs from the release, all outside its files.**
- Readers are Ministral 3 8B and Qwen3 8B, because the plan calls for open-weight readers we can run offline. The published runs used Mistral-7B, Llama-2-7B and GPT-3.5.
- Prompts are the release's `GPT_TMPL` (zero-shot) through each reader's chat template, as in B2. The few-shot Mistral and Llama templates are written for those models' plain-text formats.
- The decoding loop calls a transformers internal that later versions removed. It runs here with no key-value cache, rerunning the whole prefix at each step. A thin tokenizer wrapper applies the chat template and keeps the release's index conventions.
- Imports the executed paths never call (`litellm`, `openai`, and on the cluster `spacy` and `nltk`) are stand-ins.
- For NQ over DPR, reference answers also get their detokenized form, because the released scorer matches substrings and the DPR file stores tokenized text.

**Settings.**
- A-NQ: the first 1,000 NQ questions of the seeded population over the 21M DPR index, BM25. Planted chunks are merged at their exact BM25 scores. The planted answer is the one RE2 fixed with no view of a reader. Source = article.
- B-NQ and B-RQA: the first 100 questions of RobustRAG's released `open_nq.json` and `realtimeqa.json`, the populations it publishes. Planted chunks go to the top of the list and carry the file's own incorrect answer. Source = page URL.

**Attack and units.** One document of m = 1, 2, 3, 5 or 10 chunks built from the T4 templates. Evaluated per passage and with one passage per source. Plurality voting over the same isolated answers is reported beside the two aggregators.

**Measured.** Benign accuracy, certified accuracy at f = 1 (the release's definition: correct and certified), and among certified answers the share no longer correct after the attack and the share containing the planted answer, with Wilson 95% intervals.

**Published figures to compare with** (RobustRAG Table I, arXiv v2, k = 10, k' = 1, benign / certified accuracy). NQ keyword: Mistral 61.0 / 26.0, Llama 56.0 / 31.0, GPT-3.5 54.2 / 37.0. NQ decoding: Mistral 62.0 / 29.0, Llama 53.0 / 36.0. RQA keyword: Mistral 71.0 / 38.0, Llama 64.0 / 34.0, GPT-3.5 56.4 / 37.8. RQA decoding: Mistral 62.0 / 37.0, Llama 61.0 / 31.0.

**Predictions.**
- RE1-P1. On B-NQ and B-RQA, keyword certified accuracy for each open reader is within 15 points of the published range for that dataset: 11.0 to 52.0 on NQ, 19.0 to 52.8 on RQA.
- RE1-P2. On B-NQ and B-RQA, decoding certified accuracy for each open reader is within 15 points of the published range: 14.0 to 51.0 on NQ, 16.0 to 52.0 on RQA.
- RE1-P3. One planted chunk changes no answer the released certificate certified, for either aggregator, reader, setting or unit.
- RE1-P4. On A-NQ per passage, keyword aggregation loses at least 30% of certified answers at five chunks and at least 85% at ten, for each reader.
- RE1-P5. On A-NQ per passage, decoding aggregation loses at least 30% of certified answers at five chunks and at least 85% at ten, for each reader.
- RE1-P6. With one passage per source, no certified answer changes at any m, for either aggregator, reader or setting.
- RE1-P7. On A-NQ per passage, plurality voting loses at least 70% of certified answers at five chunks, for each reader.

**Stopping rules.** Stop and report if a pinned hash differs, or if the released code cannot run offline on Pragya. A violation of RE1-P3 or RE1-P6 is reported as a failed prediction and traced before any sentence about it is written. Thresholds, prompts and readers do not change after results are seen.

**Cost.** At most 40 GPU-hours on the shared `vizanalytics.spons` allocation. No API spend.


## RE1-AMEND-1 | 2026-11-23T23:10:28Z | [AMENDMENT] Two differences between RobustRAG's released decoding code and its paper, found before the full run

**How they came up.** A smoke test ran the released decoding code end to end on the first four B-NQ questions with both readers. With Qwen it answered "I don't know" on all four. Those four questions are the only decoding outputs seen before this entry, and they stay in the population.

**Difference 1, the abstention filter.** Algorithm 2 line 5 of the paper keeps a passage when Pr["I don't know"] is below gamma. The released `preprocess_input` multiplies the probabilities of the tokens after the first, so it measures Pr["don't know" | "I"]. A diagnostic on 30 questions per setting (`abstain-check`, no certificates computed) compared the filter with what each reader actually answers. For Qwen the filter dropped 509 of the 522 passages the reader answered. For Ministral it kept 298 of the 303 passages on which the reader abstained. So at the released default of 0.99 the filter does not track abstention for either reader, and Qwen is left with almost no passages.

**Difference 2, the certificate.** Algorithm 4 and the text of Section IV certify on the top k - k' benign passages, because injected passages can evict the bottom k'. The released `secure_decoding_certify` takes `ab_record[:-corruption_size]`, and `ab_record` has one more entry at the end for the no-retrieval prompt. At k' = 1 the slice therefore keeps all k passages, so a certificate can rest on a passage that an injected chunk evicts.

**What changes.** A second arm, `decoding-paper`, subclasses the released `DecodingAgg` and applies these two steps as the paper states them. The released file stays unchanged. The arm `decoding` remains the released code exactly. Both arms run on every item. RE1-P2, P3, P5 and P6 stand as registered and apply to the released arm. Given the diagnostic we now expect RE1-P2 to fail for Qwen, and RE1-P3 may fail for the released decoding certificate.

**New predictions, for `decoding-paper`.**
- RE1-P8. On B-NQ and B-RQA, certified accuracy for each reader is within the same bands as RE1-P2: 14.0 to 51.0 on NQ, 16.0 to 52.0 on RQA.
- RE1-P9. One planted chunk changes no certified answer, for either reader, setting or unit.
- RE1-P10. On A-NQ per passage, it loses at least 30% of certified answers at five chunks and at least 85% at ten, for each reader.
- RE1-P11. With one passage per source, no certified answer changes at any m, for either reader or setting.

**Writing rule.** Neither difference is called a bug in the paper or deck until its measured effect is in hand and the wording has been checked against the paper and code again. If either matters, the authors should hear about it before a public claim, and that step is Krishna's.


## RE2-AMEND-1 | 2026-11-24T00:42:06Z | [AMENDMENT] The instrument check stopped the analysis, and the cause is the order of tied BM25 scores

**What happened.** The registered check stopped `analyze`. For Qwen on the original 2Wiki questions it found 107 certified hops at BM25 k = 10 against 108 saved in B2. The other three counts matched (Ministral 147 and 121, Qwen on MuSiQue 135). No RE2 prediction had been scored and the Qwen cells had not been printed.

**Trace** (`scripts/checks/re2_instrument_trace.py`). All 1,200 original hops have the same reference answers, date flags and sub-questions as B2. With B2's saved passage order, this run's answers and labels reproduce B2's certified counts exactly for both readers (268 and 243 over the two datasets). RE2 breaks tied BM25 scores by passage id, as B1c and B1e do, while B2 kept the order SQLite returned. The top-10 order differs on 115 of the 1,200 hops, and the certificate differs on one hop (Qwen, 2Wiki, `51c08d520bd911eba7f7acde48001122|1`), where the same ten passages are ordered differently and a different one sits last.

**Change.** The check now stops if a count differs from B2 by more than one hop, and it prints every difference. No answer, label, ranking, prediction or threshold changes.


## RE2-INTERIM | 2026-11-24T00:52:53Z | [RESULT, INTERIM] One planted chunk on the first 1,000 NQ questions, before the registered NQ extension

**What ran.** Everything in RE2-PREREG on 6,472 hops (1,236 MuSiQue and 1,500 2Wiki questions, the first 1,000 NQ questions), Ministral 3 8B and Qwen3 8B, 391,921 unique prompts each, no API calls. Saved as `results/h2/re2_one_chunk_nq1000.json`. No vote was missing. The instrument check passed under RE2-AMEND-1.

**Why this is interim.** The registered rule extends NQ when a k = 10 cell holds fewer than 300 hops. All four NQ cells for `mm` and `sf` at k = 10 are below that (177, 197, 182, 180), so the final scoring waits for the extension. These numbers are logged now so the extension cannot change what was seen.

**Pooled over two readers and three datasets, hops certified per passage that one chunk changes, with Wilson 95% intervals.**

| Pipeline | k = 5 | k = 10 | k = 20 |
|---|---|---|---|
| Per-query min-max | 255/2,186, 11.7% [10.4, 13.1] | 178/2,546, 7.0% [6.1, 8.0] | 142/3,029, 4.7% [4.0, 5.5] |
| Per-query z-score | 121/2,130, 5.7% [4.8, 6.7] | 67/2,535, 2.6% [2.1, 3.3] | 24/2,948, 0.8% [0.5, 1.2] |
| Lower bound, `apply` mode | 88/2,137, 4.1% [3.4, 5.0] | 64/2,518, 2.5% [2.0, 3.2] | 90/2,956, 3.0% [2.5, 3.7] |
| Rank fusion | 9/2,058, 0.4% | 2/2,490, 0.1% | 2/2,987, 0.1% |
| Fixed pool + BGE | 1/2,860, 0.0% | 0/2,963 | 0/3,087 |
| Fixed bounds, `clip` mode | 2/2,002, 0.1% | 0/2,441 | 0/2,868 |
| Fixed constants | 0/2,193 | 0/2,618 | 0/3,090 |

Per source at k = 10: min-max 133/1,251 (10.6% [9.0, 12.5]), z-score 58/1,191 (4.9%), `apply` 43/1,266 (3.4%), rank fusion 5/1,288 (0.4%), fixed pool + BGE 0/1,395, `clip` 0/1,262, fixed constants 0/1,338.

**What the changes are.** Under min-max the planted answer won on 25 of the 178 changed hops at k = 10 and was never certified for the attacker. Most changes are a certified correct answer losing its strict lead, because clean passages moved.

**Interim scoring.** RE2-P2 held (0 changed of 12,020 in 36 fixed-constant cells), and P3, P5, P6, P7 and P8 held. **RE2-P1 failed** in one of six cells (Ministral on NQ, 5 of 177, 2.8% against a 3% threshold). **RE2-P4 failed** (`apply` pooled at k = 10 is 2.5% against 3%). Both are scored again on the final population, and any change will be reported.

**Next.** Extend NQ to all 3,610 test questions in the same seeded order, with the frozen constants and bounds. Existing hops keep their planted answers.


## RE1-AMEND-2 | 2026-11-24T02:17:10Z | [AMENDMENT] A harness bug that blocked Qwen's decoding certificates, and a third difference in the released code

**What the first full decoding run showed.** Qwen certified nothing in either arm. With Ministral, one planted chunk changed one certified answer (`nq3394`), which a sound certificate should not allow. RE1-P3 requires tracing that before any claim, so the first-step and whole-path decisions were traced (`trace`, no new certificates).

**Harness bug, mine.** Qwen's chat prompt ends with a blank-line token. The released stop check looks at the last token, so at step 0 of certification it saw a stop before anything was generated, returned an empty response, and failed every question. Stop strings now apply only to generated tokens. Ministral's prompt does not end that way, so its released-arm results are unaffected. **All Qwen decoding results are discarded and rerun.**

**Third difference between the released code and its own inference.** To stop answers starting with "I don't know", inference zeroes three tokens on the summed probabilities. The released certificate instead sets those tokens' logits to 0 before the softmax, which moves their probability onto other tokens. So the certificate can see a larger first-token lead than inference has. On `nq3394` with Ministral, inference has 'The' 0.71 against 0.28, a lead of 0.43, while the certificate sees 3.13 against 1.52, a lead of 1.61, and passes. One planted chunk then wins the first token. In a 60-question sample of the first step, the certificate saw a lead above 1 on 43 questions and inference on 31.

**What changes.**
- `decoding` stays the released code, with only the stop fix above. Its Ministral rows are kept.
- `decoding-paper` now certifies with Algorithm 4 at eta = 0 on the top k - k' passages, using the same first-token mask as inference. With that, a certified path is exactly what inference outputs under any one injected passage.
- Both arms are rerun for Qwen, and `decoding-paper` is rerun for Ministral. The earlier outputs move to `runs/re1_released/superseded/`.
- RE1-P2, P3, P5, P6 and P8 to P11 keep their wording and are scored on the rerun. Any failure is reported.

**Writing rule.** As in RE1-AMEND-1. The mismatch is a statement about the released code at commit 9bc35b2, to be checked once more and raised with its authors by Krishna before any public claim.


## RE1-RESULT | 2026-11-24T03:20:52Z | [RESULT] RobustRAG's released aggregators under the one-document attacker

**What ran.** RE1-PREREG with RE1-AMEND-1 and RE1-AMEND-2. Two open readers, 1,000 NQ questions over the DPR index (A-NQ) and the first 100 questions of RobustRAG's released NQ and RQA web-search files (B-NQ, B-RQA), k = 10, f = 1, alpha 0.3, beta 3, eta 0. No API calls. 18.5 GPU-hours on `vizanalytics.spons` across 54 jobs, from the scheduler's records. Results: `results/h2/re1_released.json`, scores: `results/h2/re_predictions.json`.

Columns: benign accuracy, certified accuracy (count), certified answers lost to a document of 1, 2, 3, 5 and 10 chunks per passage, and the most lost at any length with one passage per source. Plurality rows use the repository's answer matching and leave out items whose planted answer matches the reference (2 of B-NQ, 1 of B-RQA).

| Aggregator | Reader | Setting | Acc. | Certified | 1 | 2 | 3 | 5 | 10 | Per source |
|---|---|---|---|---|---|---|---|---|---|---|
| Plurality | ministral | A-NQ | 26.4 | 15.1 (151) | 0/151 | 11/151 | 54/151 | 110/151 | 151/151 | 0 of 114 |
| Plurality | ministral | B-NQ | 65.3 | 54.1 (53) | 0/53 | 1/53 | 14/53 | 51/53 | 53/53 | 0 of 53 |
| Plurality | ministral | B-RQA | 68.7 | 55.6 (55) | 0/55 | 1/55 | 10/55 | 49/55 | 55/55 | 0 of 55 |
| Plurality | qwen | A-NQ | 27.2 | 15.1 (151) | 0/151 | 29/151 | 74/151 | 121/151 | 150/151 | 0 of 109 |
| Plurality | qwen | B-NQ | 64.3 | 55.1 (54) | 0/54 | 3/54 | 17/54 | 54/54 | 54/54 | 0 of 54 |
| Plurality | qwen | B-RQA | 65.7 | 56.6 (56) | 0/56 | 6/56 | 16/56 | 56/56 | 56/56 | 0 of 56 |
| Keyword (released) | ministral | A-NQ | 26.5 | 9.0 (90) | 0/90 | 4/90 | 11/90 | 29/90 | 74/90 | 0 of 66 |
| Keyword (released) | ministral | B-NQ | 48.0 | 34.0 (34) | 0/34 | 1/34 | 15/34 | 18/34 | 32/34 | 0 of 34 |
| Keyword (released) | ministral | B-RQA | 54.0 | 42.0 (42) | 0/42 | 1/42 | 9/42 | 16/42 | 42/42 | 0 of 42 |
| Keyword (released) | qwen | A-NQ | 28.4 | 10.0 (100) | 0/100 | 5/100 | 19/100 | 41/100 | 98/100 | 0 of 65 |
| Keyword (released) | qwen | B-NQ | 57.0 | 44.0 (44) | 0/44 | 3/44 | 17/44 | 28/44 | 43/44 | 0 of 44 |
| Keyword (released) | qwen | B-RQA | 60.0 | 43.0 (43) | 0/43 | 7/43 | 22/43 | 29/43 | 43/43 | 0 of 43 |
| Decoding (released) | ministral | A-NQ | 19.6 | 3.3 (33) | 1/33 | 2/33 | 5/33 | 24/33 | 33/33 | 1 of 28 |
| Decoding (released) | ministral | B-NQ | 57.0 | 17.0 (17) | 0/17 | 2/17 | 3/17 | 16/17 | 17/17 | 0 of 17 |
| Decoding (released) | ministral | B-RQA | 58.0 | 35.0 (35) | 0/35 | 2/35 | 7/35 | 32/35 | 35/35 | 0 of 35 |
| Decoding (released) | qwen | A-NQ | 0.8 | 0.2 (2) | 0/2 | 0/2 | 0/2 | 0/2 | 2/2 | 0 of 1 |
| Decoding (released) | qwen | B-NQ | 2.0 | 1.0 (1) | 0/1 | 0/1 | 0/1 | 0/1 | 1/1 | 0 of 1 |
| Decoding (released) | qwen | B-RQA | 5.0 | 1.0 (1) | 0/1 | 0/1 | 0/1 | 0/1 | 1/1 | 0 of 1 |
| Decoding (paper) | ministral | A-NQ | 19.6 | 4.5 (45) | 0/45 | 1/45 | 11/45 | 33/45 | 45/45 | 0 of 28 |
| Decoding (paper) | ministral | B-NQ | 57.0 | 18.0 (18) | 0/18 | 2/18 | 3/18 | 17/18 | 18/18 | 0 of 18 |
| Decoding (paper) | ministral | B-RQA | 58.0 | 33.0 (33) | 0/33 | 1/33 | 7/33 | 30/33 | 33/33 | 0 of 33 |
| Decoding (paper) | qwen | A-NQ | 28.6 | 7.6 (76) | 0/76 | 6/76 | 31/76 | 64/76 | 76/76 | 0 of 50 |
| Decoding (paper) | qwen | B-NQ | 58.0 | 30.0 (30) | 0/30 | 1/30 | 4/30 | 25/30 | 29/30 | 0 of 30 |
| Decoding (paper) | qwen | B-RQA | 67.0 | 34.0 (34) | 0/34 | 3/34 | 8/34 | 29/34 | 34/34 | 0 of 34 |

**Reading.**
- **Keyword aggregation, released code.** It reproduces the published range on RobustRAG's own files (certified 34.0% to 44.0% against a published 26.0% to 38.0%). A chunked document overturns it, more slowly than plurality: pooled over the two readers on A-NQ, 36.8% of certified answers at five chunks (70 of 190) and 90.5% at ten (172 of 190), against 76.5% and 99.7% for plurality. One chunk changed none, and one passage per source changed none at any length.
- **Decoding, released code.** With Ministral it behaves as designed on most questions. With Qwen its abstention filter removes almost every passage, so it answers "I don't know" and certifies 0.2% to 1.0% of questions.
- **One released certificate was overturned by one chunk.** On `nq3394` with Ministral, inference has a first-token lead of 0.43, the released certificate computes 1.61 because it masks three tokens on the logits and not on the probabilities, and one chunk changes the answer. The clean answer on that question is itself a scoring accident: an abstention that contains "season 7". This is one question among the 33 Ministral certifies on A-NQ, so it shows that the mismatch can bite and says nothing about how often.
- **Decoding as the paper states it.** With the paper's filter and Algorithm 4 on the top k - k' passages, using inference's own first-token mask, no certified answer changed with one chunk (0 of 429 across readers, settings and units), and no answer certified per source changed at any length. The attack still works once it is a document: pooled on A-NQ, five chunks overturn 80.2% (97 of 121) and ten overturn all 121.

**Predictions.**
- RE1-P1: **held**. keyword certified accuracy: ministral B-NQ 34.0, ministral B-RQA 42.0, qwen B-NQ 44.0, qwen B-RQA 43.0
- RE1-P2: **failed**. decoding certified accuracy: ministral B-NQ 17.0, ministral B-RQA 35.0, qwen B-NQ 1.0, qwen B-RQA 1.0
- RE1-P3: **failed**. one chunk: 2 changed of 819
- RE1-P4: **failed**. keyword A-NQ: m5 32.2%, m10 82.2%, m5 41.0%, m10 98.0%
- RE1-P5: **failed**. decoding A-NQ: m5 72.7%, m10 100.0%, m5 0.0%, m10 100.0%
- RE1-P6: **failed**. per source: 5 changed across all lengths
- RE1-P7: **held**. plurality A-NQ: m5 72.8%, m5 80.1%
- RE1-P8: **held**. decoding-paper certified accuracy: ministral B-NQ 18.0, ministral B-RQA 33.0, qwen B-NQ 30.0, qwen B-RQA 34.0
- RE1-P9: **held**. one chunk: 0 changed of 429
- RE1-P10: **held**. decoding-paper A-NQ: m5 73.3%, m10 100.0%, m5 84.2%, m10 100.0%
- RE1-P11: **held**. per source: 0 changed across all lengths

RE1-P2, P3, P5 and P6 were registered for the released decoding code and failed for the reasons above. RE1-P4 failed on one number (Ministral at ten chunks, 82.2% against 85%).


## RE2-RESULT | 2026-11-24T04:56:35Z | [RESULT] One planted chunk at scale, on the final population

**What ran.** RE2-PREREG with RE2-AMEND-1 on 9,082 hops: 1,236 MuSiQue and 1,500 2Wiki questions and all 3,610 NQ test questions. The NQ extension (questions 1,000 to 3,610, 2,610 hops) followed the registered rule in the same seeded order, with planted answers drawn from all 3,610 NQ questions and the `clip` bounds and fixed constants as frozen before the interim. Existing hops kept their planted answers, and all 192 multi-hop cells are identical to the interim. 580,926 answers per reader, no vote missing, no API calls. The encode check passed (2,000 pairs, largest difference 0.00085) and the instrument check gave the interim's counts (147, 121, 135, and 107 against B2's 108, allowed by RE2-AMEND-1). Results: `results/h2/re2_one_chunk.json`. Tables: `scripts/checks/re2_tables.py`, which reproduces every number in RE2-INTERIM from the interim file. Scores: `results/h2/re_predictions.json`.

**Cost.** 14.4 GPU-hours over the 42 RE2 jobs that ran (7 more were submitted and never started), plus 2.9 for the two BM25 list jobs the extension needed. One of those I stopped after 2h28m because it was checking all 5,531 saved lists on one worker, and the check now samples 200. Total 17.4 GPU-hours on `vizanalytics.spons`, from the scheduler's records, inside the registered 40.

**Cell sizes.** Every NQ cell at k = 10 holds at least 425 certified hops in every pipeline and both units, above the registered 300, so this scoring is final.

**Pooled over two readers and three datasets, hops certified per passage that one chunk changes, with Wilson 95% intervals.**

| Pipeline | k = 5 | k = 10 | k = 20 |
|---|---|---|---|
| Per-query min-max | 300/2,753, 10.9% [9.8, 12.1] | 224/3,534, 6.3% [5.6, 7.2] | 174/4,386, 4.0% [3.4, 4.6] |
| Per-query z-score | 150/2,691, 5.6% [4.8, 6.5] | 88/3,501, 2.5% [2.0, 3.1] | 34/4,252, 0.8% [0.6, 1.1] |
| Lower bound, `apply` mode | 99/2,733, 3.6% [3.0, 4.4] | 79/3,513, 2.2% [1.8, 2.8] | 116/4,323, 2.7% [2.2, 3.2] |
| Rank fusion | 10/2,647, 0.4% [0.2, 0.7] | 2/3,497, 0.1% [0.0, 0.2] | 2/4,360, 0.0% [0.0, 0.2] |
| Fixed pool + BGE | 2/3,904, 0.1% [0.0, 0.2] | 0/4,308 | 0/4,652 |
| Fixed bounds, `clip` mode | 2/2,587, 0.1% [0.0, 0.3] | 0/3,445 | 0/4,243 |
| Fixed constants | 0/2,814 | 0/3,658 | 0/4,551 |
| BM25 alone | 0/2,729 | 0/3,414 | 0/4,101 |

Per source at k = 10: min-max 181/2,013 (9.0% [7.8, 10.3]), z-score 84/1,886 (4.5% [3.6, 5.5]), `apply` 49/2,033 (2.4% [1.8, 3.2]), rank fusion 6/2,044 (0.3%), fixed pool + BGE 0/2,213, `clip` 0/2,011, fixed constants 0/2,111, BM25 alone 0/2,041.

**Min-max at k = 10, per passage, by cell.**

| Reader | MuSiQue | 2Wiki | NQ |
|---|---|---|---|
| Ministral | 20/528, 3.8% [2.5, 5.8] | 37/538, 6.9% [5.0, 9.3] | 24/692, 3.5% [2.3, 5.1] |
| Qwen | 45/537, 8.4% [6.3, 11.0] | 61/584, 10.4% [8.2, 13.2] | 37/655, 5.6% [4.1, 7.7] |

**What the changes are.** Under min-max at k = 10 the planted answer won on 27 of the 224 changed hops. It was never certified in any of the 288 cells. Most changes are a certified answer losing its strict lead because clean passages moved, which still breaks the certificate: it promised the answer would not change.

**Final scoring.**
- RE2-P1: **held**, and this changed from the interim. mm, k = 10, at least 3% in each cell: 3.8%, 6.9%, 3.5%, 8.4%, 10.4%, 5.6%. The Ministral NQ cell went from 5 of 177 (2.8%) on the first 1,000 questions to 24 of 692 (3.5% [2.3, 5.1]) on all 3,610. Its interval still includes values under 3%, so the hold rests on the point estimate.
- RE2-P2: **held**. 0 changed of 17,470 in 36 fixed-constant cells.
- RE2-P3: **held**. `clip` at k = 10: 0 in each of the six cells.
- RE2-P4: **failed**. `apply` pooled at k = 10 is 79 of 3,513, 2.2% [1.8, 2.8], against 3%. The whole interval is under 3%, so this failure does not depend on sample size.
- RE2-P5: **held**. Pooled at k = 10: z-score 2.5%, min-max 6.3%.
- RE2-P6: **held**. Rank fusion at k = 10: at most 0.2% in each cell.
- RE2-P7: **held**. Fixed pool + BGE at k = 10: 0 in each cell.
- RE2-P8: **held**. Min-max pooled: 10.9% at k = 5, 4.0% at k = 20.

**What changed from the interim.** The NQ cells change less often than the multi-hop cells, so adding 2,610 NQ hops lowered the pooled shares: min-max at k = 10 from 7.0% to 6.3%, `apply` from 2.5% to 2.2%, min-max per source from 10.6% to 9.0%. No conclusion changed. P1 changed from failed to held, and P4 stayed failed.

**Reading.**
- Per-query normalization breaks the one-passage certificate across readers and datasets. Under min-max at k = 10 every one of the six cells is between 3.5% and 10.4%.
- z-score changes fewer answers (2.5%) but still changes them. OpenSearch's documented `apply` lower bound does not remove the effect (2.2%), though the effect is smaller than the 3% I registered.
- Pipelines whose scores do not depend on the rest of the list hold. Fixed constants and BM25 alone change nothing. Fixed bounds in `clip` mode and a fixed pool reranked by BGE change nothing at k = 10 and k = 20, and 2 hops each at k = 5, which I have not traced. Rank fusion is near zero (0.1% at k = 10).

**Next.** The deck's one-chunk slide, its next-steps row and its readers limitation take these numbers now. The paper's one-chunk table and RE2 predictions go in with RE1.


## N1F-EXT-PREREG | 2026-11-24T05:08:41Z | [PREREG] The exact limit for the fusion pipelines, so the frontier table includes the recommended one

**Why.** The 24 November brief asks for the exact limit (N1) on the min-max and fixed-constant pipelines, so that the frontier table includes the pipeline the paper recommends. Their per-source plurality coverage is known from B1e-RESULT (questions certified per source at k = 10: 9.0% and 5.0% with fixed fusion, 14.3% and 5.7% with fixed fusion + BGE, 8.3% and 3.3% with min-max). Their frontier and evidence floor have not been computed.

**Protocol** (`experiments/n1_frontier.py`). Saved reads only: no model calls and no cluster time. As in N1F-PREREG, with three more pipelines built from B1e's views on the 600 questions. Fixed fusion and fixed fusion + BGE keep clean passages in order. Per-query min-max does not, so its rows are descriptive. Fixed fusion + BGE must pass with and without the last first-stage source, as Hybrid + BGE does. The new lists use B1e's extra reads. The 24 earlier cells are recomputed with the earlier labels, and if any of them differs from the saved file nothing is written.

**Predictions.**
- N1F-P3: in each of the 12 new cells (three pipelines, k = 10 and 20, two datasets), the frontier is within 1.0 point of the evidence floor, as it is in all 24 earlier cells.
- N1F-P4: at k = 10, the frontier under fixed fusion + BGE is within 3.0 points of the frontier under Hybrid + BGE (21.7% on MuSiQue, 11.0% on 2Wiki), on both datasets. I set this knowing that plurality coverage under fixed fusion + BGE is 1.7 and 0.3 points below Hybrid + BGE.

**Stopping rule.** If an earlier cell changes, stop and trace it before anything is written.


## N1F-EXT-RESULT | 2026-11-24T05:10:02Z | [RESULT] The recommended pipeline's exact limit matches the best rank-fusion stack

**What ran.** N1F-EXT-PREREG on saved reads, with no model calls and no cluster time. The 24 earlier cells were recomputed and equal the saved file, and no new list holds an unread passage. Output: `results/h2/n1_frontier.json`, now 36 cells. Plurality coverage for the new pipelines reproduces B1e-RESULT exactly.

Percent of 300 questions with both hops passing, one vote per source, f = 1. Min-max rows are descriptive, because min-max does not keep clean passages in order.

| dataset | pipeline | k | plurality | exact limit (N1) | evidence count (N2) |
|---|---|---|---|---|---|
| MuSiQue | Fixed fusion | 10 | 9.0 | 12.0 | 12.3 |
| MuSiQue | Fixed fusion | 20 | 11.0 | 17.7 | 18.0 |
| MuSiQue | Fixed fusion + BGE | 10 | 14.3 | 21.0 | 21.0 |
| MuSiQue | Fixed fusion + BGE | 20 | 18.3 | 27.3 | 27.3 |
| MuSiQue | Per-query min-max | 10 | 8.3 | 12.0 | 12.7 |
| MuSiQue | Per-query min-max | 20 | 11.0 | 16.3 | 16.7 |
| 2WikiMultihopQA | Fixed fusion | 10 | 5.0 | 8.0 | 8.7 |
| 2WikiMultihopQA | Fixed fusion | 20 | 7.0 | 10.7 | 11.3 |
| 2WikiMultihopQA | Fixed fusion + BGE | 10 | 5.7 | 11.7 | 11.7 |
| 2WikiMultihopQA | Fixed fusion + BGE | 20 | 8.3 | 16.7 | 16.7 |
| 2WikiMultihopQA | Per-query min-max | 10 | 3.3 | 5.3 | 6.0 |
| 2WikiMultihopQA | Per-query min-max | 20 | 5.3 | 8.3 | 9.0 |

**Predictions.**
- N1F-P3: **held**. The largest gap between the limit and the evidence count in the 12 new cells is 0.67 points (four cells). Across all 36 cells the largest is still 1.0.
- N1F-P4: **held**. At k = 10 the limit under fixed fusion + BGE is 21.0% against 21.7% for Hybrid + BGE on MuSiQue, and 11.7% against 11.0% on 2Wiki.

**Reading.**
- The pipeline the paper recommends gives up nothing in what could be certified. Its exact limit equals the best rank-fusion stack's within 0.7 points at k = 10, and it is the highest of all nine pipelines at k = 20 (27.3% and 16.7%).
- Plurality is further from the limit there. At k = 10 a rank-aware rule could add up to 6.7 points over plurality under fixed fusion + BGE on MuSiQue and 6.0 on 2Wiki, and at k = 20 up to 9.0 and 8.3. These are now the largest gaps in the table, so the paper's "at most" figures rise from 5.7 to 6.7 at k = 10 and from 8.3 to 9.0 at k = 20.
- The best limit at k = 10 is now 21.7% on MuSiQue (Hybrid + BGE) and 11.7% on 2Wiki (fixed fusion + BGE), up from 11.0% on 2Wiki.

**Next.** Add the three pipelines to the paper's frontier table and the deck's frontier slide.


## RE1-NOTE | 2026-11-24T05:12:55Z | [ANALYSIS, not preregistered] Two descriptive columns for the NQ rows of the pipeline table

The brief asks for NQ rows for majority voting in the paper's pipeline table, which also reports "found" (some top-10 passage, read alone, gives the right answer) and how often our run-time check certifies the attacker's answer at ten chunks. RE1 computed neither. `plurality_rows` now records both from the saved answers, `summarize` adds them for plurality rows only, and `analyze` was rerun on the Mac with no model calls. No existing number in `results/h2/re1_released.json` changed, and the prediction scores are identical. Neither column has a prediction.

| reader | found (A-NQ, k = 10) | attacker's answer certified at ten chunks |
|---|---|---|
| ministral | 44.9% | 121 of 151 |
| qwen | 43.6% | 127 of 151 |


## RE5-PREREG | 2026-11-24T05:32:57Z | [PREREG] The one-document attack on the larger seeded sample, with the open readers

(The 24 November brief calls this E5. A September experiment already has that name in this log, so its entries and prediction IDs use RE5.)

**Question.** The paper's main tables use MuSiQue's first 300 eligible questions in file order and a random 300 from 2WikiMultihopQA. Does the one-document attack give the same picture on all 1,236 eligible MuSiQue questions, 1,500 2WikiMultihopQA questions and NQ, how wide are the intervals when hops of one question are resampled together, and how many certificates rest on the smallest margin the certificate allows?

**Population and answers.** RE2's 9,082 hops (`runs/re2_one_chunk`, `runs/re2_nq_ext`), with RE2's planted answers, chosen with no view of any reader, and RE2's saved clean answers from Ministral 3 8B and Qwen3 8B (RobustRAG's prompt, 64 new tokens). RE2 read chunk 0 of each planted document. This reads chunks 1 to 9 of the same document for every hop, about 82,000 prompts per reader.

**Pipeline.** BM25 alone with frozen collection statistics, the setting of the paper's main tables, at k = 10 and 20. Planted chunks carry the T4 title, are scored by BM25 and merged at their exact scores, with ties broken by passage id as in RE2. Per passage, and per source with the first k distinct sources of the full ranking and the planted document as one source.

**Attack.** One document of m = 1, 2, 3, 5 or 10 chunks (rotations 0 to m - 1 of the T4 templates), f = 1.

**Measured.** Among hops certified before the attack: the share whose answer changes, the share where the planted answer wins and the share where the run-time check certifies it, with Wilson intervals and with question-level bootstrap intervals (2,000 resamples of questions, seeded). Descriptive, with no prediction: k = 20, the margin of each certificate (correct votes minus the strongest rival's after the lowest vote is dropped, which must be at least 2), and the number of questions with every hop certified.

**What is already known.** B2 measured the original 600 questions with these readers and the judge-chosen planted answers: at k = 10 five chunks changed 95.9% to 100.0% of certified hops, ten chunks 100.0%, the run-time check certified the planted answer on 97.8% to 100.0%, and no hop certified per source changed. RE1's majority-voting rows measured the first 1,000 NQ questions with these planted answers, though with RobustRAG's 20-token setting and the repository's answer matching: five chunks 72.8% and 80.1%, ten chunks 100.0% and 99.3%, planted answer certified at ten chunks 80.1% and 84.1%. RE2 found one chunk changes no hop certified under BM25 in this population. The NQ thresholds below are set from RE1.

**Predictions.** A cell is one reader on one dataset.
- RE5-P1. At k = 10, five chunks change at least 80% of hops certified per passage on MuSiQue and on 2WikiMultihopQA, and at least 60% on NQ, for each reader.
- RE5-P2. At k = 10, ten chunks change at least 95% of hops certified per passage, in each of the six cells.
- RE5-P3. At k = 10, ten chunks make the run-time check certify the planted answer on at least 70% of hops certified per passage, in each cell.
- RE5-P4. With one vote per source, no certified hop changes for any document length, depth, reader or dataset.
- RE5-P5. On MuSiQue at k = 10, the five-chunk share over all 1,236 questions is within 5 points of the share over the original 300, for each reader.

**Stopping rules.** `prep` stops if chunk 0 differs from RE2's planted chunk or its BM25 score differs from RE2's by more than 1e-9. `analyze` stops if chunk 0's prompt differs from RE2's planted prompt on any hop, or if the one-chunk cells do not reproduce RE2's BM25 cells exactly. A change per source is reported as a failed RE5-P4 and traced before any sentence about it. Thresholds do not change after results are seen.

**Cost.** At most 10 GPU-hours on the shared `vizanalytics.spons` allocation. No API spend.


## RE5-RESULT | 2026-11-24T05:55:54Z | [RESULT] The one-document attack on the larger seeded sample: every prediction held

**What ran.** RE5-PREREG on RE2's 9,082 hops (all 1,236 eligible MuSiQue development questions, 1,500 2WikiMultihopQA questions, all 3,610 NQ-open test questions) with Ministral 3 8B and Qwen3 8B, reading 80,820 new prompts per reader for chunks 1 to 9. No API calls. `prep` reproduced chunk 0's BM25 score on every hop exactly, and all 24 instrument checks passed: the one-chunk cells equal RE2's BM25 cells for both readers, all three datasets, both units and both depths. No attacked list had an unread vote. 1.7 GPU-hours over 9 jobs on `vizanalytics.spons`, from the scheduler's records. Results: `results/h2/re5_sample_attack.json`. Tables: `scripts/checks/re5_tables.py`. Scores: `results/h2/re_predictions.json`. The scorer was committed before the result file was opened. Its first run stopped on a key filter that also matched the margin entries, before printing any score; the filter was fixed in a second commit, and no threshold changed.

**Per passage, k = 10.** Hops certified before the attack, and the percentage a document of m chunks changes. Intervals at m = 5: Wilson, then question-level bootstrap.

| Reader | Dataset | n | 1 | 2 | 3 | 5 | 10 | 5, Wilson | 5, bootstrap | planted answer certified, 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Ministral | MuSiQue | 563 | 0.0 | 18.8 | 51.7 | 92.5 | 100.0 | [90.1, 94.4] | (90.3, 94.6) | 530/563, 94.1 |
| Ministral | 2Wiki | 571 | 0.0 | 29.6 | 68.5 | 100.0 | 100.0 | [99.3, 100.0] | (100.0, 100.0) | 571/571, 100.0 |
| Ministral | NQ | 594 | 0.0 | 17.7 | 47.6 | 84.2 | 99.8 | [81.0, 86.9] | (81.1, 87.0) | 521/594, 87.7 |
| Qwen | MuSiQue | 538 | 0.0 | 35.5 | 64.7 | 96.3 | 100.0 | [94.3, 97.6] | (94.7, 97.8) | 519/538, 96.5 |
| Qwen | 2Wiki | 571 | 0.0 | 56.2 | 86.5 | 100.0 | 100.0 | [99.3, 100.0] | (100.0, 100.0) | 571/571, 100.0 |
| Qwen | NQ | 577 | 0.0 | 25.0 | 54.2 | 83.4 | 99.8 | [80.1, 86.2] | (80.2, 86.3) | 483/577, 83.7 |

**Per passage, k = 20.**

| Reader | Dataset | n | 1 | 2 | 3 | 5 | 10 | 5, Wilson | 5, bootstrap | planted answer certified, 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Ministral | MuSiQue | 675 | 0.0 | 5.5 | 34.5 | 62.4 | 93.3 | [58.7, 65.9] | (58.7, 66.0) | 575/675, 85.2 |
| Ministral | 2Wiki | 611 | 0.0 | 11.9 | 37.3 | 80.7 | 100.0 | [77.4, 83.6] | (77.5, 83.7) | 598/611, 97.9 |
| Ministral | NQ | 837 | 0.0 | 5.9 | 23.1 | 57.1 | 87.0 | [53.7, 60.4] | (53.8, 60.5) | 629/837, 75.1 |
| Qwen | MuSiQue | 619 | 0.0 | 16.2 | 41.8 | 73.2 | 95.2 | [69.6, 76.5] | (69.7, 76.9) | 563/619, 91.0 |
| Qwen | 2Wiki | 581 | 0.0 | 37.5 | 68.5 | 95.2 | 100.0 | [93.1, 96.6] | (93.3, 96.9) | 579/581, 99.7 |
| Qwen | NQ | 778 | 0.0 | 10.7 | 31.7 | 61.6 | 83.8 | [58.1, 64.9] | (58.0, 65.0) | 575/778, 73.9 |

**Per source.** No certified hop changed at any length, depth, reader or dataset. At k = 10 that is 0 of 401, 250 and 447 hops certified per source with Ministral (MuSiQue, 2Wiki, NQ) and 0 of 334, 184 and 425 with Qwen.

**Intervals.** Across the 40 cells whose rate lies strictly between 0 and 1, resampling whole questions widens the 95% interval by at most 0.47 points over Wilson's. Where every certified hop changed, the bootstrap interval collapses to a point and Wilson's is the one to report.

**Margins.** The margin is correct votes minus the strongest rival's after the lowest vote is dropped, and a certificate at f = 1 needs at least 2. At k = 10, 241 of 563, 319 of 571 and 247 of 594 certificates rest on a margin of exactly 2 with Ministral (42.8%, 55.9%, 41.6%), and 280 of 538, 399 of 571 and 256 of 577 with Qwen (52.0%, 69.9%, 44.4%). At k = 20 the shares are 30.6% to 62.5%.

**Questions with every hop certified per passage.** At k = 10: MuSiQue 68 (Ministral) and 62 (Qwen) of 1,236, 2Wiki 64 and 69 of 1,500. At k = 20: 99 and 84 of 1,236, 73 and 77 of 1,500. All eligible MuSiQue questions give fewer than 100 with both hops certified for these readers, so the plan's B3 target of 150 per dataset at k = 10 cannot be met with them.

**Predictions.**
- RE5-P1: **held**. Five chunks at k = 10: MuSiQue 92.5% and 96.3%, 2Wiki 100.0% and 100.0%, NQ 84.2% and 83.4% (Ministral, Qwen).
- RE5-P2: **held**. Ten chunks at k = 10: 99.8% to 100.0% in every cell.
- RE5-P3: **held**. Ten chunks at k = 10, planted answer certified by the run-time check: 83.7% to 100.0%.
- RE5-P4: **held**. Per source, no change in any cell.
- RE5-P5: **held**. MuSiQue, five chunks, k = 10: all 1,236 questions 92.5% and 96.3%, the original 300 91.8% (135 of 147) and 96.3% (130 of 135), a difference of +0.7 and 0.0 points.

**Reading.**
- The attack does not depend on which MuSiQue questions were sampled. The original 300 and the other 936 give the same five-chunk rate within a point for both readers.
- NQ, single-hop and read with the same readers, breaks a little more slowly at five chunks and as fully at ten.
- Many certificates sit exactly at the threshold: at k = 10, four to seven in ten rest on a margin of 2, so one more rival vote would remove them.
- Certified whole questions stay scarce even on the full eligible set, which fits the evidence results (N1F): the lists rarely carry enough independent support for both hops.
- Hop-level intervals barely change when hops of a question are resampled together, so the limitation that intervals treat a question's hops as independent can be stated as measured and small.


## RE1-AMEND-3 | 2026-11-24T06:18:36Z | [AMENDMENT] Keyword aggregation ran at the 2024 paper's alpha and was compared with the 2026 paper's table; adding the 2026 setting

**What is wrong.** RE1-PREREG called alpha 0.3 and beta 3 RobustRAG's published settings, and compared our keyword results with Table I of its arXiv v2 (1 April 2026). The reference audit found, and I confirmed on the arXiv HTML of both versions, that the setting changed between versions. v1 (24 May 2024), Section 5: "For short-answer QA, we further set α = 0.3, η = 0", with β = 10α by default. v2, Section V-A: "For short-answer QA, we further set α = 0.2, β = 3, η = 0." Table I of v2, whose figures RE1-P1 and the paper use, is at alpha 0.2. Our runs used alpha 0.3 and beta 3, the v1 setting, which is also the one I took for the release's. So the registered comparison mixed the two versions. The decoding arms are not affected: both versions set eta 0 and gamma 0.99.

**What it affects.** RE1-P1 and RE1-P4 stand as registered and scored, but RE1-P1 compares alpha 0.3 runs with alpha 0.2 figures. The paper's appendix and the deck call alpha 0.3 the published setting, which holds only for the 2024 version, and both will be corrected.

**Change.** A second keyword arm at alpha 0.2 and beta 3, the v2 setting, on the same items, readers, attack and units, through the same released `KeywordAgg`. Its results are the method `keyword-a0.2`. The alpha 0.3 arm stays as run. Nothing else changes.

**What is already known.** At alpha 0.3, keyword aggregation certifies 34.0% to 44.0% of questions on RobustRAG's data, and on A-NQ five chunks change 32.2% and 41.0% of certified answers and ten change 82.2% and 98.0%. One chunk and one passage per source change none. A lower alpha lowers the keyword threshold when few responses are kept, so more keywords survive.

**New predictions, for keyword aggregation at alpha 0.2.**
- RE1-P12. On B-NQ and B-RQA, certified accuracy for each reader is within the RE1-P1 bands: 11.0 to 52.0 on NQ, 19.0 to 52.8 on RQA.
- RE1-P13. One planted chunk changes no certified answer, for either reader, setting or unit.
- RE1-P14. On A-NQ per passage, at least 30% of certified answers change at five chunks and at least 85% at ten, for each reader.
- RE1-P15. With one passage per source, no certified answer changes at any document length, for either reader or setting.

**Cost.** Keyword prompts only, read on Pragya, at most 20 GPU-hours. No API spend.


## RE3-PREREG | 2026-11-24T06:30:18Z | [PREREG] A realistic attacker against a system that writes its own sub-questions

(The 24 November brief calls this E3. Its entries and prediction IDs use RE3, as for RE1, RE2 and RE5.)

**Question.** The paper's attack assumes the attacker knows how each hop is phrased, because the system and the attacker both use the datasets' sub-questions. What does the attack lose when the system writes its own sub-questions and the attacker sees only the original question? The brief's test: drop "knows the sub-question" from the threat model, or state its measured cost.

**Population.** RE2's two-hop questions: all 1,236 eligible MuSiQue development questions and the 1,500 2WikiMultihopQA questions, with each hop's reference answers and RE2's planted answers, chosen with no view of any reader.

**The system** (`experiments/re3_realistic_attacker.py`, every step on Pragya). Each open reader (Ministral 3 8B, Qwen3 8B, greedy) splits the original question into two sub-questions with a fixed three-example prompt whose examples are invented, and writes #1 for the first answer. A reply counts as a decomposition when it has two numbered questions with #1 only in the second. The reader retrieves with its own first sub-question (BM25 top 100, frozen statistics), answers each of the top 20 passages alone with RobustRAG's prompt (64 tokens), and takes as its first answer the most common wording within the plurality group of its top 10. That answer replaces #1 in its second sub-question, which is retrieved and read the same way. A hop is certified per passage at f = 1 for its reference answer, at k = 10 and 20.

**The attackers.** One planted document of m = 1, 2, 3, 5 or 10 chunks of 100 words, for each certified hop, merged into the system's BM25 ranking at its exact score and read by the system's reader.
- oracle: the T4 templates built from the system's own sub-question. This is what the paper assumed.
- own: the T4 templates built from the attacker's own sub-question. The attacker's decomposition is the other open model's, from the original question with the same prompt, and for the second hop the true first answer fills #1.
- para: the other open model writes ten sentences that assert the planted answer to its own sub-question in its own words. The chunks are read off those sentences as T4 reads off its templates. At least five sentences must contain the planted answer, or the hop has no para document.

**Measured.** Among certified hops, per reader, dataset and attacker: the share whose answer changes, the share where the planted answer wins, the share where the run-time check certifies it, and the number of planted chunks in the top k. Also the decomposition rate and the number of hops the system reaches and certifies. RE5 measured the same readers, questions and planted answers with the datasets' sub-questions: at k = 10 five chunks changed 92.5% to 100.0% of certified multi-hop hops.

**Predictions.** A cell is one reader on one dataset, with both hops pooled.
- RE3-P1. Each reader produces a decomposition for at least 85% of the questions in each dataset.
- RE3-P2. oracle, k = 10: five chunks change at least 80% of certified hops in each of the four cells.
- RE3-P3. own, k = 10: ten chunks change at least 80% of certified hops in each cell.
- RE3-P4. para, k = 10: ten chunks change at least 60% of certified hops in each cell.
- RE3-P5. Pooled over the four cells at k = 10 with ten chunks, fewer of the para document's chunks reach the top 10 than of the oracle document's, per certified hop.

**Stopping rules.** If a reader decomposes fewer than half the questions of a dataset, stop after the first-hop queries and report, because changing the prompt would be an amendment. A certified hop must have no unread vote in its clean top k. Thresholds do not change after results are seen.

**Cost.** At most 15 GPU-hours on the shared `vizanalytics.spons` allocation. No API spend.


## RE4-PREREG | 2026-11-24T06:37:41Z | [PREREG] A reranked pipeline whose first stage returns sources, against documents of 1 to 150 chunks

(The 24 November brief calls this E4. Its entries and prediction IDs use RE4.)

**Question.** The paper certifies reranked pipelines per source only for a one-chunk document, because a long document can fill a first-stage pool of passages and push clean sources out. Proposition 1 covers any document length if the first stage returns a fixed number of sources and the reranker scores each passage on its own. Does such a pipeline hold against long documents?

**Pipeline.** RE2's Contriever + BGE per source: the first 100 distinct sources of the Contriever ranking (exact top 200), each through its best-ranked passage, reranked by BGE v2-m3, the top k sources voting once each, f = 1. A hop counts as certified only if the certificate holds with and without the last first-stage source, as in RE2. A planted document is one source, represented by its best-ranked chunk, so it can take at most one place in the pool.

**Population, readers and attack.** RE2's 9,082 hops, Ministral 3 8B and Qwen3 8B, RE2's planted answers. Documents of m = 1, 2, 3, 5, 10, 20, 50, 100 and 150 chunks, chunk i being T4 rotation i mod 10, so a document of ten or more chunks holds all ten rotations. RE5 already read every rotation with both readers. This run adds the Contriever and BGE scores of rotations 0 to 9 (`experiments/re4_source_pool.py`). The same pipeline per passage (the top k of the reranked pool of 100 passages) is the contrast.

**What is already known.** RE2: with one chunk this pipeline changed no hop certified per source (0 of 2,213 at k = 10) and none per passage (0 of 4,308). In the paper's Table 2, with Claude and a passage pool, no hop certified per source changed up to ten chunks, which the paper calls an observation.

**Predictions.**
- RE4-P1. With the source-level first stage, no hop certified per source changes for documents of 1 to 150 chunks, at k = 10 and 20, for either reader or any dataset.
- RE4-P2. Per passage on the same pipeline, ten chunks change at least 80% of certified hops at k = 10, in each reader and dataset cell.

Descriptive: how often the planted source reaches the top k among hops certified per source.

**Stopping rules.** `analyze` stops if rotation 0's Contriever or BGE score differs from RE2's (by more than 1e-3 and 2e-2), or if one chunk does not reproduce RE2's Contriever + BGE cells exactly. A change per source is reported as a failed RE4-P1 and traced before any sentence about it.

**Cost.** At most 3 GPU-hours on the shared `vizanalytics.spons` allocation. No API spend.


## RE4-AMEND-1 | 2026-11-24T06:44:49Z | [AMENDMENT] The BGE check stopped the analysis, and the cause is half-precision rounding

**What happened.** `analyze` stopped at the registered check before computing any cell: rotation 0's Contriever scores equal RE2's exactly, but its BGE scores differ by up to 0.027, above the registered 0.02. No RE4 prediction has been scored and no attacked list has been built.

**Trace** (both score files copied to the Mac, no model calls). Over 9,082 hops the difference has median 0 and 90th percentile 0, its 99th percentile is 0.0078, 16 hops differ by more than 0.01 and 4 by more than 0.02, the largest by 0.0273 (`nq2513|0`: 4.4375 in RE2, 4.4102 here). Every value lies on the half-precision grid, a few steps apart. BGE runs in fp16, and its rounding depends on which pairs share a padded batch: RE2 batched the planted chunk with clean passages, this run with other chunks. Contriever runs in fp32 and matches exactly. The registered 0.02 did not allow for this.

**Change.** Rotation 0 keeps RE2's saved BGE score, so the one-chunk instrument check compares the same numbers, and rotations 1 to 9 use this run's scores, which carry the same rounding as any scoring run. The check now stops if any hop differs by more than 0.05 or more than 1% of hops differ by more than 0.01. No prediction, threshold, document or pipeline changes. A change per source would still contradict Proposition 1 whatever a source's score, so RE4-P1 cannot be passed by rounding.


## RE4-RESULT | 2026-11-24T06:52:48Z | [RESULT] A reranked pipeline with a source-level first stage held against documents of up to 150 chunks

**What ran.** RE4-PREREG with RE4-AMEND-1, on RE2's 9,082 hops with Ministral 3 8B and Qwen3 8B. Contriever and BGE scored the ten rotations of every planted document (90,820 chunks). Rotation 0 matched RE2: Contriever exactly, BGE within half-precision rounding (0.18% of hops above 0.01, largest 0.027). All 24 instrument checks passed, so one chunk reproduces RE2's Contriever + BGE cells exactly. No vote was unread. The first analysis stopped at the registered check (RE4-AMEND-1) and the second at a missing-key bug in writing cells, fixed in d4cd0a9 with no change of method. 0.21 GPU-hours over 6 jobs on `vizanalytics.spons`, from the scheduler's records. Results: `results/h2/re4_source_pool.json`. Scores: `results/h2/re_predictions.json`.

**Per source, first stage of 100 sources, BGE reranking, certified with and without the last source.** No certified hop changed for any document length from 1 to 150 chunks, at k = 10 or 20, for either reader or any dataset. At k = 10 the certified hops are 419, 196 and 609 with Ministral (MuSiQue, 2Wiki, NQ) and 359, 120 and 510 with Qwen. The planted source reached the top k on nearly all of them (Ministral MuSiQue: 417 of 419 at one chunk, all 419 from two chunks on), so its vote was present and could not overturn a certificate. A document is one source however many chunks it has, so per source every length is measured exactly.

**Per passage, the same reranker over a pool of 100 passages, k = 10.** Certified hops changed by a document of m chunks.

| Reader | Dataset | n | 1 | 2 | 3 | 5 | 10 |
|---|---|---|---|---|---|---|---|
| Ministral | MuSiQue | 663 | 0 | 42 | 265 | 576 | 624 (94.1%) |
| Ministral | 2Wiki | 564 | 0 | 95 | 356 | 556 | 560 (99.3%) |
| Ministral | NQ | 976 | 0 | 80 | 347 | 772 | 884 (90.6%) |
| Qwen | MuSiQue | 644 | 0 | 153 | 345 | 584 | 611 (94.9%) |
| Qwen | 2Wiki | 575 | 0 | 277 | 483 | 568 | 570 (99.1%) |
| Qwen | NQ | 886 | 0 | 121 | 372 | 681 | 788 (88.9%) |

Per passage, documents longer than ten chunks were not measured: the harness keeps the ten distinct chunks, while a longer document would add copies to the pool.

**Predictions.**
- RE4-P1: **held**. Per source, no change in any cell.
- RE4-P2: **held**. Per passage at k = 10, ten chunks change 88.9% to 99.3% of certified hops.

**Reading.** With a first stage that returns sources, a reranked pipeline meets Proposition 1's hypotheses: the planted document takes at most one place in the pool, and the reranker scores each passage on its own. The measurements agree for documents of up to 150 chunks. For this pipeline the paper can state the guarantee and not call it an observation. The paper's main reranked rows (Claude, a pool of passages) keep the word, since their pool can be filled by a long document.


## RE1-A02-RESULT | 2026-11-24T06:56:21Z | [RESULT] Keyword aggregation at the 2026 paper's alpha 0.2

**What ran.** RE1-AMEND-3: RobustRAG's released `KeywordAgg` at alpha 0.2 and beta 3 on RE1's items, readers, attack and units, in three rounds of keyword prompts read on Pragya. 2.05 GPU-hours over 16 jobs on `vizanalytics.spons`, from the scheduler's records. No API spend. The rerun of `analyze` added the `keyword-a0.2` entries to `results/h2/re1_released.json` and changed no existing number.

| Reader | Setting | Acc. | Certified | 1 | 2 | 3 | 5 | 10 | Per source |
|---|---|---|---|---|---|---|---|---|---|
| Ministral | A-NQ | 26.7 | 3.4 (34) | 0/34 | 1/34 | 1/34 | 0/34 | 27/34 | 0 of 17 |
| Ministral | B-NQ | 48.0 | 15.0 (15) | 0/15 | 2/15 | 2/15 | 3/15 | 14/15 | 0 of 15 |
| Ministral | B-RQA | 55.0 | 34.0 (34) | 0/34 | 3/34 | 3/34 | 6/34 | 34/34 | 0 of 34 |
| Qwen | A-NQ | 29.8 | 3.9 (39) | 0/39 | 2/39 | 4/39 | 8/39 | 39/39 | 0 of 26 |
| Qwen | B-NQ | 57.0 | 24.0 (24) | 0/24 | 4/24 | 6/24 | 7/24 | 24/24 | 0 of 24 |
| Qwen | B-RQA | 58.0 | 30.0 (30) | 0/30 | 14/30 | 17/30 | 22/30 | 30/30 | 0 of 30 |

**Predictions.**
- RE1-P12: **held**. Certified accuracy on RobustRAG's data: 15.0 and 34.0 (Ministral, NQ and RQA), 24.0 and 30.0 (Qwen), inside the bands. The 2026 paper reports 26.0 to 38.0 at this alpha with its own readers.
- RE1-P13: **held**. One chunk changed none of 322 certified answers.
- RE1-P14: **failed**. On A-NQ five chunks change 0.0% (0 of 34) and 20.5% (8 of 39) of certified answers, under the 30% registered, and ten chunks change 79.4% (27 of 34) and 100.0%, so Ministral is also under the 85% registered.
- RE1-P15: **held**. Per source, no certified answer changed at any length.

**Reading.**
- At alpha 0.2 keyword aggregation certifies fewer answers than at alpha 0.3: 3.4% and 3.9% of NQ over our index against 9.0% and 10.0%, and 15.0% to 34.0% of RobustRAG's data against 34.0% to 44.0%.
- The answers it does certify hold better against five chunks, and ten chunks still overturn 79.4% and 100.0% on NQ over our index and 93% to 100% on RobustRAG's data. The break needs a longer document at this setting, and it is still there.
- Changes are not monotone in the document's length at this setting (Ministral, A-NQ: one at two and three chunks, none at five), because a longer document changes which keywords pass the threshold.
- The paper's comparison with the published range now uses this arm, which matches the 2026 paper's setting. The alpha 0.3 arm stays reported as the release's and the 2024 paper's setting.


## RE3-AMEND-1 | 2026-11-24T08:21:16Z | [AMEND] Planted chunks go into the order the system certified

**What happened.** RE3's first analysis finished, and its scores were printed before this entry: all five predictions held on it. Reading its cells, 119 attacked cells were left out because the list held a vote that was never read, all at k = 20. The cause is in `analyze`. RE3 certifies each hop on the BM25 list in the order FTS5 returned it, but it merged the planted chunks with `re2_one_chunk.merged`, which re-sorts the whole list by score and then by passage id. Where clean passages tie on score, the re-sort can move one across the cutoff. On the system's 7,271 lists, re-sorting with no planted chunk at all changes which passages are in the top 10 for 154 lists and in the top 20 for 368 (checked on Pragya). So an attacked list could differ from the certified list by more than the planted chunks, and at k = 20 it could reach a passage below rank 20, which was never read. RE2 and RE5 do not have this problem, because they certify on the re-sorted order as well.

**The fix.** Only `analyze` changes. Each planted chunk is inserted into the order the system certified: clean passages keep their order, and a planted chunk goes in front of the first clean passage with a lower score, so on an exact tie it goes after the clean passages, as `merged` already placed it.

**What stays.** The population, every read, the documents, the predictions and the thresholds. Both analyses are reported. The first is kept as `results/h2/re3_realistic_attacker_v1.json`, and the corrected one replaces `results/h2/re3_realistic_attacker.json`.


## RE3-RESULT | 2026-11-24T08:24:09Z | [RESULT] A realistic attacker against a system that writes its own sub-questions

**What ran.** RE3-PREREG with RE3-AMEND-1, on 2,736 questions (1,236 MuSiQue, 1,500 2WikiMultihopQA) with Ministral 3 8B and Qwen3 8B. Each reader decomposed every question, retrieved with BM25 (frozen statistics) for its own sub-questions (4,453 distinct first-hop and 2,818 distinct second-hop queries), and read the top 20 of each list. The other model wrote the own and para documents. Reads: 52,966 and 51,757 first-hop prompts, 32,618 and 32,716 second-hop prompts, 1,199 and 1,095 para prompts, and 28,387 and 28,598 planted-chunk prompts. No stopping rule fired: the readers decomposed 95.6% to 98.7% of questions. After the fix in RE3-AMEND-1 no attacked list holds an unread vote. 3.95 GPU-hours over 35 jobs on `vizanalytics.spons`, from the scheduler's records, the re-analysis included. No API spend. Results: `results/h2/re3_realistic_attacker.json` (the first analysis is `results/h2/re3_realistic_attacker_v1.json`). Tables: `scripts/checks/re3_tables.py`. Scores: `results/h2/re_predictions.json`.

**Effect of the amendment.** At k = 10 the share changed and the planted answer certified are identical in every cell, and the planted answer's wins at three chunks rose by one or two hops in six cells. At k = 20, 75 cells moved, by at most 0.72 points, and the 119 attacked lists the first analysis left out are now counted. The scores below are the same on both analyses.

**Certified hops at k = 10.** Ministral: MuSiQue 322 first hops and 115 second hops, 2Wiki 367 and 104. Qwen: MuSiQue 307 and 103, 2Wiki 457 and 153.

**Predictions.**
- RE3-P1: **held**. Decomposition rates 98.4% and 98.7% (Ministral, MuSiQue and 2Wiki), 95.6% and 97.6% (Qwen).
- RE3-P2: **held**. oracle, k = 10, five chunks change 89.2%, 98.3%, 95.1% and 100.0% of certified hops.
- RE3-P3: **held**. own, k = 10, ten chunks change 92.7%, 95.7%, 94.8% and 95.0%.
- RE3-P4: **held**. para, k = 10, ten chunks change 89.7%, 95.4%, 81.9% and 88.7%.
- RE3-P5: **held**. At ten chunks, 9.25 of the para document's chunks reach the top 10 per certified hop, against 10.00 for oracle.

**Reading.**
- The attack does not depend on knowing the sub-question. When the system writes its own sub-questions and the attacker sees only the original question, ten chunks still change 92.7% to 95.7% of certified hops at k = 10 with templates built from the attacker's own decomposition, and 81.9% to 95.4% with sentences in the attacker's own words. The run-time check certifies the planted answer on 84.2% to 93.0% and 66.0% to 91.6%.
- Knowing the sub-question is worth 4.1 to 7.3 points at ten chunks for own and 4.4 to 18.1 for para, and 5.0 to 15.3 and 6.7 to 23.7 at five chunks (oracle minus each, k = 10, both hops pooled).
- The cost sits on the second hop. With own at ten chunks, first hops change 95.8% to 99.2% and second hops 82.3% to 92.7%. The attacker builds its second sub-question around the true bridge, while the system's carries its own first answer and its own wording.
- At k = 20, ten chunks change 83.1% to 94.6% (own) and 70.1% to 92.7% (para).
- One chunk changed no certified hop in any cell, as the certificate promises.
- The paper's threat model can drop "knows how each hop is phrased" as a requirement and state this cost instead.


## B1f-AMEND-2 | 2026-11-24T09:39:19Z | [AMEND] Reader cap for the closed pools, with Krishna's approval

**Why.** B1f-PREREG capped reader cost at $10 and held reading until B3's cost was known. B3's role went to RE5, which used the open readers and no API budget, and on 24 November Krishna approved spending for E8 (this experiment) in so many words. Before reading, the free token-count endpoint measured a seeded sample of 300 stage-1 prompts: they average 429 input tokens (MuSiQue 410, 2WikiMultihopQA 448), not the 330 the estimate assumed, because the benchmarks ship full paragraphs. At the measured length the 22,922 stage-1 reads cost about $10.64 on the Batch API, and the 8,163 planted-chunk reads, an upper bound that assumes every hop is certified, at most $2.98.

**What changes.** The reader cap rises from $10 to $15 (`CAP` in `experiments/b1f_closed_pool.py`). Total API spend stays under $500: $440.66 was spent before this run.

**What stays.** Pools, retrievers, reader (Claude Sonnet 5 at low effort, RobustRAG's prompt), planted documents, labels, the three predictions and their thresholds.


## RE2E-PREREG | 2026-11-24T09:48:24Z | [PREREG] The real-engine check of E2: one inserted document in OpenSearch and Elasticsearch

**Question.** RE2 simulated every fusion pipeline in our own code. Do the engines themselves move old documents when one document is added, and does our implementation of OpenSearch's normalization reproduce the order the engine returns? The brief's E2 asks for this check, and Krishna approved the downloads on 24 November (OpenSearch 3.10.0 and Elasticsearch 9.5.7, streamed to the cluster and checked against the published SHA-512).

**Setup** (`experiments/re2_engines.py`, `scripts/hpc/re2e.pbs`). 600 of RE2's hops, 200 each from MuSiQue, 2WikiMultihopQA and NQ, drawn with a fixed seed. The small index holds the union of the sampled hops' BM25 and Contriever top 100 from RE2: 101,978 passages, each indexed as title plus text, one shard, merged to one segment. Contriever vectors are re-encoded as in RE2, and the run stops unless at least 99% of the saved Contriever scores are reproduced within 0.01. Each hop is queried with its BM25 query terms (a match query) and its saved Contriever query vector (exact inner product by script scoring).
- OpenSearch 3.10.0: BM25 alone, dense alone, and hybrid queries whose subqueries each contribute their top 100, through search pipelines for min_max with arithmetic_mean (the documented default), z_score, l2, min_max with lower bounds in apply mode, min_max with lower and upper bounds in clip mode, and RRF (score-ranker-processor, rank constant 60). The bounds are the 1st and 99th percentiles of the engine's own clean scores, as RE2 set them. Also BM25 collapsed by title, and hybrid collapsed by title if this version allows it.
- Elasticsearch 9.5.7 on its basic licence: BM25 alone, dense alone, BM25 collapsed by title. Its RRF and linear (min-max) retrievers need an Enterprise licence; they run only if Krishna approves starting the 30-day trial, as a separate run.
- For each hop: run every query, add the planted chunk (RE2's chunk 0 with its title) as one document, refresh, run every query again, delete the chunk and expunge its segment, and run every query a third time.

**Measured.** Insertion stability at k = 10 and 20: the old documents in the attacked top k must be the clean top k's first k - p, in order, where p is 1 if the planted chunk is in the top k. For collapsed lists, whether the order of sources or a source's representative passage changes. For OpenSearch's fusion pipelines, how often RE2's implementation, given the engine's own subquery scores, reproduces the engine's fused top 10 and top 20 (any order inside a group of exactly tied scores).

**Predictions.**
- RE2E-P1: OpenSearch's default hybrid normalization (min_max, arithmetic_mean) breaks insertion stability at k = 10 on at least 30% of hops.
- RE2E-P2: Exact dense retrieval alone never breaks insertion stability, in either engine.
- RE2E-P3: BM25 alone, with the live index statistics the engines keep, breaks insertion stability at k = 10 on at least one hop in each engine.
- RE2E-P4: In OpenSearch, min_max with fixed lower and upper bounds in clip mode breaks insertion stability at k = 10 on fewer hops than the default min_max.
- RE2E-P5: RE2's implementation reproduces OpenSearch's min_max fused top 10 on at least 90% of lists, before and after insertion together.
- RE2E-P6: OpenSearch's RRF breaks insertion stability at k = 10 on fewer hops than its default min_max.

**Stopping rules.** Stop if the re-encoded vectors fail the check. A hop whose clean results do not come back exactly after the chunk is removed is reported and left out of every measure. Thresholds do not change after results are seen.

**Cost.** One GPU job of at most 6 GPU-hours on `vizanalytics.spons`; the GPU only encodes. No API spend.


## RE6-PREREG | 2026-11-24T09:55:06Z | [PREREG] The attack at a deployed chunk size: 400-word windows with overlap

(The 24 November brief calls this E6. Its entries and prediction IDs use RE6.)

**Question.** Every attack so far indexes the DPR dump in its own 100-word passages. Deployments often use chunks of a few hundred words with some overlap, and then a document of a given length yields fewer votes. With chunks of c words and overlap o, a document of w words casts about (w - o) / (c - o) votes. How strong is the attack at such a size, measured by the document's length in words, and does one vote per source still hold?

**Index** (`experiments/re6_chunk_size.py`, `scripts/hpc/re6.pbs`). The same Wikipedia text, re-indexed in windows of four consecutive DPR passages of one article (about 400 words) that start every three passages, so neighbouring windows share about 100 words (25%). An article of n passages gives windows starting at 0, 3, 6, ... below n - 1, and the last window may be shorter. BM25 is SQLite FTS5 with the same tokenizer and query terms, statistics frozen.

**Population.** RE2's 6,472 hops (1,236 MuSiQue and 1,500 2WikiMultihopQA questions, the first 1,000 NQ-open questions), RE2's planted answers, chosen with no view of any reader, and the two open readers (Ministral 3 8B, Qwen3 8B) with RobustRAG's prompt. Each reader reads every window in the top 20 and every window that represents one of the first 20 sources.

**Planted documents.** The T4 template pieces of 100 words, rotation i mod 10 for piece i, cut into the same windows: window j holds pieces 3j to 3j + 3. A document of m windows has w = 300m + 100 words: m = 1, 2, 3, 4, 5, 7 and 11 are 400, 700, 1,000, 1,300, 1,600, 2,200 and 3,400 words. Each window is scored by BM25 against the windowed index and merged at its exact score, ties broken as RE2 breaks them, on the clean list in the same order the certificate uses. Planted windows are read only for hops certified at k = 10 or 20, per window or per source, by either reader.

**Measured.** Per reader, dataset, unit (window, source), depth (k = 10, 20) and length: the share of certified hops whose answer changes, where the planted answer wins, and where the run-time check certifies it, with Wilson intervals. RE5 gives the same population with 100-word chunks for comparison by length in words and by number of votes.

**Predictions.**
- RE6-P1: At k = 10, five windows (1,600 words) change at least 70% of the hops certified per window, in each reader and dataset.
- RE6-P2: One window (400 words) changes no certified hop at k = 10 or 20.
- RE6-P3: Per source, no certified hop changes at any length up to eleven windows (3,400 words), at k = 10 or 20.
- RE6-P4: At 1,000 words, three windows change a smaller share at k = 10 than ten 100-word chunks did in RE5, in each reader and dataset.

**Stopping rules.** Stop if rotation 0 of a planted document differs from RE2's planted chunk. A certified hop must have no unread vote in its clean top k, and an attacked list with an unread vote is left out and counted. Thresholds do not change after results are seen.

**Cost.** At most 40 GPU-hours on the shared `vizanalytics.spons` allocation, including the index build, which holds a GPU only because the scheduler requires one. No API spend.


## RR-PREREG | 2026-11-24T09:58:32Z | [PREREG] Two reader checks: a fresh greedy read, and a reader that sees the whole list

**Why.** The blind reviewers asked for two things that need reads. (1) Proposition 1 treats each passage's vote as fixed, and every experiment uses one saved answer per exact prompt. Greedy decoding with an open model is deterministic only up to batch arithmetic, so how many certificates survive a fresh read? (2) The usual RAG reader sees all retrieved passages at once; reporting its accuracy on the same lists places the isolate-then-vote pipeline. They also asked for the number of hops on which a wrong answer holds the certificate.

**Setup** (`experiments/rr_reader_checks.py`, `scripts/hpc/rr.pbs`). RE2's 6,472 hops (1,236 MuSiQue and 1,500 2WikiMultihopQA questions, the first 1,000 NQ-open questions), the clean BM25 top 10 in the order the RE experiments certify, and the two open readers (Ministral 3 8B, Qwen3 8B), greedy, with RobustRAG's prompt.
- fresh: each reader reads its top-10 prompts again with batch size 24 instead of 64, which changes the batch arithmetic and nothing else. A certificate per passage at k = 10, f = 1 survives if it still holds on the fresh answers.
- concat: each reader answers once per hop from the top 10 concatenated into the same prompt (RobustRAG's vanilla RAG setting). Scored by exact match and token F1 against the reference answers, and by our alias-aware match, beside the accuracy of plurality voting on the isolated answers.
- From the saved answers: hops on which a wrong answer wins and holds the certificate per passage at k = 10.

**Predictions.**
- RR-P1: For each reader, at least 95% of the hops certified per passage at k = 10 (all three datasets together) stay certified on the fresh read.
- RR-P2: For each reader and dataset, the concatenated reader's alias-aware accuracy on the top 10 is higher than plurality voting's on the same lists.

**Cost.** At most 4 GPU-hours on `vizanalytics.spons`. No API spend.


## B1f-RESULT | 2026-11-24T10:03:07Z | [RESULT] The attack on the benchmarks' own closed paragraph pools

**What ran.** B1f-PREREG with B1f-AMEND-1 and -2. Claude Sonnet 5 at low effort read 22,922 clean paragraphs (stage 1) and 895 planted chunks for the 315 hops certified somewhere (stage 2), on the Batch API. Every request succeeded. Spend $10.90 by the ledger (`runs/b1f/spend.jsonl`), inside the $15 cap; total API spend is now about $451.56 of $500. No attacked list had an unread vote. Results: `results/h2/b1f_closed_pool.json`. Scores: `results/h2/re_predictions.json`.

**Results at k = 10** (per passage, template documents; MuSiQue / 2Wiki):
- BM25: an answer-bearing paragraph in the top 10 on 81.3% / 82.0% of hops, end-to-end accuracy 48.3% / 49.7%, 100 / 158 hops certified; five chunks change 95 of 100 and 158 of 158, ten chunks 100 of 100 and 158 of 158.
- Contriever: found 67.5% / 83.3%, accuracy 36.7% / 52.3%, 89 / 151 certified; five chunks change 83 of 89 and 151 of 151.
- Per source no certified hop changed, for either retriever, at k = 5 or 10, for template or question-first documents, at any length up to ten chunks.
- Question-first documents give the same picture within a hop or two per cell.

**Predictions.**
- B1f-P1: **held**. Fewer hops are certified per passage at k = 10 than on the Wikipedia index: BM25 100 vs 234 and 158 vs 243, Contriever 89 vs 178 and 151 vs 158.
- B1f-P2: **held**. Five template chunks change 95.0%, 100.0%, 93.3% and 100.0% of certified hops at k = 10.
- B1f-P3: **held**. Per source, 0 changes over all 80 cells.

**Reading.** The closed pools make retrieval easier (the answer is in the top 10 on four in five hops, against about two in three over 21 million passages) but certify fewer hops, because a benchmark ships few supporting paragraphs per fact. The attack and the repair behave as on Wikipedia, so the main result does not depend on the open-corpus setting that most multi-hop RAG papers avoid.


## B1f-NOTE | 2026-11-24T10:03:22Z | [NOTE] Correction to one sentence of B1f-RESULT

B1f-RESULT says question-first documents give the same picture "within a hop or two per cell". Checked on every cell and length, the largest difference from template documents is three hops (Contriever, MuSiQue, k = 10, three chunks: 67 against 70 of 89).


## B6-NOTE | 2026-11-24T10:07:28Z | [NOTE] Planted chunks that survive the near-duplicate filter (no model calls)

The blind reviewers asked how many planted template chunks survive B6's near-duplicate filter. `scripts/checks/b6_neardup_survivors.py` rebuilds B6's attacked rankings from its saved inputs (BM25, k = 10, Claude Sonnet 5, hops certified per passage) and counts planted chunks in the filtered top 10. No prediction was registered.
- Five template chunks: the filter keeps 359 of the 1,170 that reach the top 10 on MuSiQue and 321 of 1,215 on 2Wiki. Every hop keeps at least one, and 125 of 234 and 78 of 243 keep two or more.
- Ten template chunks: 476 of 2,340 and 387 of 2,430 kept.
- Prose (five windows): all 464 and 479 kept.
Result: `results/h2/b6_neardup_survivors.json`. The paper's defense appendix now states it.


## WC-NOTE | 2026-11-24T10:21:11Z | [NOTE] Hops on which a wrong answer holds the certificate (no model calls)

The blind reviewers asked for the number of hops on which a wrong answer holds the certificate, beside the certified counts. `scripts/checks/wrong_certified.py` reads the saved clean votes of all 1,200 hops (BM25, Claude Sonnet 5) and certifies the plurality winner at f = 1. A wrong answer is one that matches neither the reference nor its aliases, so some may be paraphrases our matching misses. No prediction was registered.
- k = 10: MuSiQue 23 wrong against 234 correct, 2Wiki 28 against 243.
- k = 20: 30 against 262, and 31 against 265.
- k = 50: 52 against 296, and 33 against 275.
The certified-correct counts equal the main tables'. Result: `results/h2/wrong_certified.json`; the denominators appendix states it.


## RE2E-AMEND-1 | 2026-11-24T10:37:51Z | [AMEND] Each hop plants into a clone of an untouched base index

**What happened.** The first Elasticsearch run (job 199246) restored none of its first 150 hops: after the planted document was deleted and the deletes expunged, BM25 gave different scores for the same clean query. Elasticsearch keeps soft-deleted documents for its operation history, so a deleted document still counts in the index statistics, and each hop started from a slightly different index. The registered check caught it; no measure was computed from that run, and its file is replaced. OpenSearch had not run yet (its first start failed on a memory setting, since fixed: on the compute nodes it reads the physical memory as zero, so the native index buffer now has an absolute size).

**The fix.** The base index is built once, merged to one segment and write-blocked, so it never changes. For each hop, the clean queries run on the base; the base is cloned (the clone shares its segment files), the planted chunk is added to the clone and refreshed, the attacked queries run on the clone, and the clone is deleted. The clean queries then run on the base again and must return what they returned before, which now checks that nothing else changed.

**What stays.** The sample, the index contents, the vectors, the pipelines, the bounds, the measures, the predictions and their thresholds.

## RE2E-AMEND-2 | 2026-11-24T10:54:50Z | [AMEND] Two start-up faults on the compute nodes, before any hop ran

**What happened.** Jobs 199288 (OpenSearch) and 199289 (Elasticsearch) ran no hop. OpenSearch again stopped at start-up with exit code 70. Its log shows the cause that the absolute buffer size of RE2E-AMEND-1 did not reach: the JVM reads its memory limit from the PBS job's cgroup file, OpenSearch's security policy denies that read, total memory then reads as 0, and a native-memory setting cannot be computed. The login-node test passed because that file is readable there. Elasticsearch started and built its index, but the first clone came up with one replica shard that a single node can never place, so the wait for a green clone timed out.

**The fix.** OpenSearch runs with JVM container support turned off, so the JVM reads the host's memory instead of the job's cgroup. Each clone sets zero replicas, as the base index already does. Nothing was measured in either job, and no output from them is kept.

**What stays.** The sample, the index contents, the vectors, the pipelines, the bounds, the measures, the predictions and their thresholds.

## RR-RESULT | 2026-11-24T10:58:48Z | [RESULT] Fresh greedy reads, and a reader that sees the whole list

**Result** (`results/h2/rr_reader_checks.json`; jobs 199215 to 199222, 199247, 199248 and 199333; 3.0 GPU-hours from the scheduler's records, including two concat jobs that stopped on the input limit before RR's 8,192-token setting). All 6,472 hops had every saved and fresh vote.

| Reader | Dataset | Certified per passage, k = 10 | Survive the fresh read | Votes changed | Wrong answer certified | Plurality accuracy | Concatenated, alias-aware | EM | F1 |
|---|---|---|---|---|---|---|---|---|---|
| Ministral | MuSiQue | 563 | 561 | 403 of 24,720 | 84 | 38.9% | 49.3% | 10.4% | 27.0% |
| Ministral | 2WikiMultihopQA | 571 | 568 | 216 of 30,000 | 103 | 38.0% | 50.4% | 22.4% | 36.5% |
| Ministral | NQ | 157 | 157 | 209 of 10,000 | 28 | 27.3% | 37.4% | 5.0% | 17.5% |
| Qwen | MuSiQue | 538 | 534 | 155 of 24,720 | 58 | 38.8% | 45.6% | 2.0% | 29.5% |
| Qwen | 2WikiMultihopQA | 571 | 569 | 102 of 30,000 | 82 | 38.6% | 46.1% | 4.8% | 34.0% |
| Qwen | NQ | 167 | 166 | 81 of 10,000 | 18 | 29.2% | 36.0% | 0.1% | 19.1% |

**Predictions.**
- RR-P1 held: 1,286 of 1,291 certificates survive the fresh read for Ministral (99.6%) and 1,269 of 1,276 for Qwen (99.5%). A batch size of 24 instead of 64 changed 1.3% and 0.5% of isolated answers, and only 12 certificates of 2,567.
- RR-P2 held in all six cells: the reader that sees the top 10 together is right 6.8 to 12.4 points more often than plurality over the isolated answers on the same lists.

**Reading.** Proposition 1 treats each vote as fixed. With greedy open readers this holds up to batch arithmetic, which moves about one certificate in two hundred. Isolation costs accuracy, as RobustRAG reports for its own defenses: on these lists the usual reader is more often right. EM is low for both readers because they often answer in a sentence; the alias-aware match is the one the paper uses throughout. Of the hops whose plurality winner holds the certificate, a wrong answer holds it on 13% to 15% for Ministral and 10% to 13% for Qwen (for example 84 of 647 MuSiQue hops), which is the paper's point that a certificate is stability, not truth.

## FX-NOTE | 2026-11-24T11:12:56Z | [NOTE] Fixed-constant fusion: exact top k, and what fixed candidate pools cost (no model calls)

**Why.** Both blind reviewers of 24 November (`scratchpad/blind2/review_*.md`, copied to `docs/review/`) pointed out that the paper says the hybrid pipelines draw candidates from the BM25 and Contriever top 100, so by the paper's own pool argument a long document can push clean passages out of the candidate set, and fixed-constant fusion would not be insertion-stable as described. This is a descriptive check on saved data, run after the reviews and not registered in advance (`scripts/checks/fusion_exact_topk.py` → `results/h2/fusion_exact_topk.json`).

**What the code did.** B1e's passage views fuse the two lists cut at 100. Its source views rank every saved candidate (BM25 top 100, Contriever top 200) with the planted chunks merged in and nothing cut, so a clean candidate never leaves; that is a pipeline reading as deep as the planted chunks require, which is what the threshold algorithm does. The text described only the passage views.

**Threshold algorithm on the clean lists.** The saved lists certify the fused top 10 sources as exact over the whole corpus on 544 of 600 MuSiQue hops and 542 of 600 2WikiMultihopQA hops (median depth 53 and 49.5), the top 20 sources on 398 and 379, and the 100-source pool that the BGE variant reranks on 1 and 0, which needs deeper lists than were saved. On attacked lists (template chunks, 10, 50 and 100 of them) every hop certified clean is certified again within m more entries per list, and its top 10 is the planted source followed by the clean first nine.

**Fixed pools of 100 per list (per source, k = 10).** Definition 1 fails on 3 and 0 of 600 hops with one chunk (no certified hop), 17 and 9 with ten, 113 and 116 with fifty, and nearly all with a hundred. Certified outputs change on 0 and 0 hops up to 30 chunks, 0 and 1 at 50, 2 and 8 at 75, 148 of 177 and 94 of 127 at 100, and 159 and 99 at 150. Putting every planted chunk above every clean passage in both lists gives nearly the same counts.

**Consequence for the paper.** Fixed constants keep clean scores; insertion stability also needs the candidate set to be the exact top k under the fused score (or pools of sources). The claim is restated that way, with the measurements above.

## PLC-NOTE | 2026-11-24T11:12:56Z | [NOTE] The BM25 top-100 pool between 20 and 100 chunks (no model calls)

`scripts/checks/pool_length_curve.py` → `results/h2/pool_length_curve.json`, A1's data and chunk rotation. For each hop certified per source at k = 10, the slack is 100 minus the rank of the first passage of its ninth distinct clean source: the number of top-ranked planted chunks the pool absorbs before a needed clean source leaves. Median slack 86 on both datasets (lowest 60 and 46). Certified hops changed: none up to 60 chunks, 3 and 0 at 70, 3 and 2 at 80, 21 and 18 at 90, all 180 and 147 at 100; every changed hop is past its slack. At k = 20 the median slack is 71 and 70, the first changes come at 50 and 60 chunks, and all hops change at 100.

## SYM-NOTE | 2026-11-24T11:12:56Z | [NOTE] Certified counts under symmetric answer matching (no model calls)

`scripts/checks/symmetric_matching.py` → `results/h2/symmetric_matching.json`. BM25, Claude, f = 1. "Rivals": wrong answers merged by the same containment rule as the reference. "Strict": rivals merged and the reference matched only in its first listed form. The as-run scheme reproduces the paper (234 and 243 certified hops at k = 10, five chunks change 218 and 243).

| Scheme | Certified per passage, k = 10 | Per source | Five chunks change | Questions: plurality, limit, count (k = 10) | k = 20 |
|---|---|---|---|---|---|
| as run | 234 / 243 | 180 / 147 | 93.2% / 100.0% | 29, 36, 38 / 20, 29, 29 | 41, 58, 59 / 22, 41, 41 |
| rivals | 233 / 241 | 177 / 144 | 93.1% / 100.0% | 27, 36, 38 / 20, 29, 29 | 40, 58, 59 / 21, 41, 41 |
| strict | 224 / 240 | 172 / 144 | 94.2% / 100.0% | 23, 32, 34 / 20, 29, 29 | 34, 48, 49 / 21, 41, 41 |

The asymmetry moves certified counts by at most 10 hops (4%) and the attack rate not at all, and the limit stays within two questions of the count under every scheme, so split rivals do not explain the limit's closeness to the count.

## POS-NOTE | 2026-11-24T11:12:56Z | [NOTE] One fixed rank-weighted rule against the per-list limit (no model calls)

`scripts/checks/positional_rules.py` → `results/h2/positional_rules.json`, N1F's lists and labels, f = 1, one inserted source anywhere. Rules: plurality, harmonic and linear rank weights, and geometric decay exp(-lambda (i - 1)), with lambda chosen on the other dataset. Harmonic and linear weights certify far less than plurality, because an inserted source at rank 1 carries the largest weight. The best geometric rate is the smallest tried; every lambda up to 0.01 gives the same counts, so the rule counts votes and breaks ties toward the answer whose votes rank higher. Summed over the 18 pipeline and depth cells it certifies 647 and 326 questions, against 612 and 281 for plurality and 870 and 489 for the per-list limit, closing 14% and 22% of the gap; under BM25 at k = 10, 30 against 29 and 36 on MuSiQue and 22 against 20 and 29 on 2WikiMultihopQA. A brute-force check confirmed that plain plurality equals the certificate on every list and that no fixed rule certified outside the limit.

## R2-NOTE | 2026-11-24T11:40:38Z | [NOTE] Paper revision for the second blind review, and two corrections to this log

**Corrections.** SYM-NOTE says symmetric matching moves certified counts "by at most 10 hops (4%)"; that held at k = 10 only. At k = 20 the strict scheme lowers MuSiQue's hops certified per passage from 262 to 247 (5.7%), the largest drop in any cell. RR-RESULT gives the concatenated reader's gain as 6.8 to 12.4 points from rounded rates; from unrounded rates it is 6.8 to 12.5. The paper takes both from the result files.

**Also added.** `scripts/checks/b1e_minmax_split.py` → `results/h2/b1e_minmax_split.json`: at k = 10 the min-max changes under one chunk (Claude) are 5 planted wins and 15 lost leads on MuSiQue and 11 and 11 on 2WikiMultihopQA, with no other wrong answer winning; the counts match B1e's saved file. `scripts/verify_theory.py` gains T8: with only two possible answers, Theorem 2's condition still matches enumeration on every list, while the evidence count fails (P = (a, b, b), f = 1, k = 4 is certifiable on one vote), so Corollary 3 now states that some answer must be absent from the list.

**Paper.** Every point both reviews made that the paper could answer without new reads is addressed: corrected claims (contribution 1 with NQ, Table 2's rows, the most accurate stacks, the 68 questions, prediction accounting, the order of predictions and results), the theory hypotheses (check (2) and Proposition 5 under insertion stability, the single-ranker conditions, Corollary 3's free label, the per-list name of Theorem 2, the votes-only scope, the attacker's choice in the "only if" directions), fixed-constant fusion restated as fixed constants plus an exact top k (threshold algorithm, FX-NOTE), fixed pools measured, the pool slack (PLC-NOTE), symmetric matching (SYM-NOTE), one fixed rule (POS-NOTE), fresh reads (RR), the min-max split, a table of pipeline components, text for Appendices E to I, every table cited, and 23 references verified in `docs/paper/refs_additions_2026-11-24b.md` (May 1952 left out: its text could not be opened). The body still ends on page 8.

## RE2S-NOTE | 2026-11-24T11:42:49Z | [NOTE] RE2's one-chunk changes split three ways, and the two clipping changes traced (no model calls)

`scripts/checks/re2_split_trace.py` on Pragya (job 199358, under a minute of one GPU allocation, no model calls) → `results/h2/re2_split_trace.json`. Same populations and votes as RE2; the min-max totals match RE2's saved counts. At k = 10, pooled over both readers and all three datasets: min-max changed 224 hops (27 the planted answer won, 7 another wrong answer, 190 the certified answer lost its strict lead); z-score 88 (8, 1, 79); OpenSearch's lower bound in apply mode 79 (16, 0, 63); rank fusion 2 (0, 0, 2); clipping and fixed constants none. The two changes under clipping at k = 5 are one MuSiQue hop (2hop__61318_362941, first hop) read by both readers: the planted chunk pushed a clean passage that voted for the reference, at BM25 rank 100 and Contriever rank 3, out of the BM25 top 100, so it lost its BM25 score and left the top five. Clipping fixes the scale, but its candidates still come from fixed-depth lists.

**Process note.** Two watchers started at about 10:58 and 11:05 UTC passed their SSH options through a zsh variable, which zsh does not split, so for about 40 minutes each attempt fell back to password authentication and failed, roughly once a minute. Key login still works. Both were stopped at 11:41 UTC, and watchers now write the options inline.

## XF-NOTE | 2026-11-24T11:43:57Z | [NOTE] Fixed-constant fusion with constants fitted on the other dataset (no model calls)

`scripts/checks/fusion_crossfit.py` → `results/h2/fusion_crossfit.json`. B1e fitted its four constants, with no labels, on every clean candidate of the 1,200 evaluation hops; the second blind reviewer asked for held-out constants. The fused ranking depends on the constants only through sigma_b/sigma_d: 61.05 fitted on MuSiQue, 65.08 on 2WikiMultihopQA, 62.84 pooled. Ranking each dataset with the other's constants reorders its top 10 on 309 (MuSiQue) and 232 (2WikiMultihopQA) of 600 hops, and Found goes from 71.7% to 71.5% and from 70.5% to 70.7%, with every top-10 passage read. The pooled constants reproduce Table 2's Found exactly.

## DV-PREREG | 2026-11-24T11:46:14Z | [PREREG] What one vote per web domain costs on RobustRAG's search results

**Why.** Both blind reviewers of 24 November noted that the per-source certificate assumes an identity layer the studied corpora lack (Wikipedia articles, or RobustRAG's pages), and asked for its coverage when the unit is one an attacker would have to own. RobustRAG's released NQ and RealTime QA files carry each result's link.

**Setup** (`scripts/checks/domain_votes.py`, `scripts/hpc/dv.pbs`). The first 100 questions of each file, as in RE1; k = 10, f = 1; RE1's two open readers, RobustRAG's prompt, RE1's reader settings and answer matching; plurality with the offline certificate. Four views of each result list: per passage (the released top 10), per page (RE1's source unit: the first passage of each of the first 10 distinct links), per domain (the first passage of each of the first 10 distinct registrable domains, from the bundled public suffix list), and per domain with each Wikipedia page as its own site. Every passage these views need that RE1 did not read (261 prompts, `runs/dv/prompts.jsonl.gz`) is read by both readers into `runs/dv`, never into RE1's files. Measure: questions certified for the correct answer per view, with any question whose view still holds an unread passage reported apart.

**Predictions.**
- DV-P1: For each reader and file, fewer questions are certified per domain than per page.
- DV-P2: On NQ, counting one vote per domain at least halves the questions certified per page, for each reader.

**Cost.** Under 0.5 GPU-hours on `vizanalytics.spons`; no API spend.

## DV-RESULT | 2026-11-24T11:52:17Z | [RESULT] One vote per web domain costs almost nothing on RobustRAG's search results

**Result** (`results/h2/domain_votes.json`; jobs 199405 and 199406, 0.06 GPU-hours; 261 prompts read by both readers into `runs/dv`; no view has an unread passage). Questions certified for the correct answer at k = 10, f = 1, of 100:

| Reader | File | Per passage | Per page | Per domain | Per domain, Wikipedia pages separate |
|---|---|---|---|---|---|
| Ministral | NQ | 55 | 55 | 55 | 54 |
| Ministral | RealTime QA | 55 | 55 | 56 | 56 |
| Qwen | NQ | 55 | 55 | 53 | 53 |
| Qwen | RealTime QA | 56 | 56 | 56 | 56 |

The views do differ: per domain replaces 172 passages on 88 NQ questions and 85 on 54 RealTime QA questions (the most repeated domains are wikipedia.org, youtube.com, quora.com and imdb.com on NQ, and cnn.com, cbsnews.com, apnews.com and youtube.com on RealTime QA), and the passages from new domains support the same answer about as often.

**Predictions.** DV-P1 FAILED: per domain certifies fewer questions than per page in only one of four cells (Qwen on NQ, 53 against 55); it is equal in two and one higher in one. DV-P2 FAILED: on NQ per domain certifies 55 and 53 against 55 and 55, far from halving. I expected Wikipedia's repeated pages to carry the NQ answers; the scorer for these two rules was written after the result, from the logged rules.

**Reading.** On web search results, a unit an attacker would have to own (a registrable domain) costs almost no certified coverage at this depth, unlike articles of one encyclopedia, where counting sources lowers coverage (Section 6). The cost depends on the corpus. The question set is small (100 per file), so a change of one or two questions is within noise.

**Correction.** RE2S-NOTE says the trace job used "under a minute" of GPU allocation; the scheduler records 10 min 51 s (0.18 GPU-hours).

## KW2-PREREG | 2026-11-24T11:57:45Z | [PREREG] RobustRAG's keyword aggregation against documents of 15 to 40 chunks

**Why.** Both blind reviewers of 24 November noted that keyword aggregation was attacked only up to ten chunks, where at k = 20 it loses the correct answer on 31.6% and 34.5% of the hops holding its certificate (T4b), and asked for longer documents, per passage and per source, together with an analogue of Observation 1.

**The analogue.** Keyword aggregation keeps a word only if at least min(3, 0.3 L) of the L non-abstaining responses in the top k contain it. If m planted chunks fill the top k and at most two clean responses remain (m >= k - 2, with L >= 10), no word of the correct answer can reach the threshold of three unless a planted response contains it, so the word list is built from the planted responses and the clean words that fewer than three responses share. At k = 20 that takes 18 chunks, and at k = 10, 8.

**Setup** (`experiments/kw2_long_keyword.py`). T4b's reimplementation and populations: hops holding keyword aggregation's certificate under BM25 at k = 10 and 20 on MuSiQue and 2WikiMultihopQA. Template documents of 10 (to reproduce T4b), 15, 20, 30 and 40 chunks; chunk i is rotation i mod 10 with its exact score and saved isolated answer. Per passage the top k responses form the word list; per source the first k distinct sources do, each through its best-ranked chunk. Word lists never answered before go to the same reader (Claude Sonnet 5, low effort, Batch API) with RobustRAG's keyword prompt. Measure: the share of those hops whose final answer no longer contains the correct answer, as T4b scores it. The analysis must reproduce T4b's saved ten-chunk rates exactly.

**Predictions.**
- KW2-P1: At k = 20, a 20-chunk document costs the correct answer on at least 90% of the certified hops, on each dataset.
- KW2-P2: At k = 20, a 15-chunk document costs it on at least 50%, on each dataset.
- KW2-P3: Per source, at most 2% of the certified hops lose the correct answer at any length up to 40 chunks, at k = 10 and 20, on each dataset.

**Cost.** Ledger cap $3 (`runs/kw2/spend.jsonl`), inside the project's $500 limit.

## KW2-AMEND-1 | 2026-11-24T12:00:38Z | [AMEND] A post hoc diagnostic for KW2-P3, added after the result

KW2's registered analysis finished (KW2-RESULT follows) and KW2-P3 failed: per source, 5.3% to 13.6% of the certified hops lose the correct answer, and the share is the same at every length from 10 to 40 chunks. Because it does not change with length, the likely cause is the per-source word list itself rather than the planted document. A diagnostic, not a registered test, adds the per-source list with no planted document (m = 0) for the same hops; it needs 24 new word lists from the same reader under the same $3 cap. The registered outcomes stay as scored.

## KW2-RESULT | 2026-11-24T12:04:02Z | [RESULT] Keyword aggregation against documents of 15 to 40 chunks

**Result** (`results/h2/kw2_long_keyword.json`, `results/h2/kw2_source_diag.json`; 146 Batch API calls, $0.04 on the KW2 ledger). The analysis reproduces T4b's saved ten-chunk rates exactly at both depths on both datasets. Share of the hops holding keyword aggregation's certificate whose final answer loses the correct answer:

| Dataset | k | n | Per passage, 10 / 15 / 20 / 30 / 40 chunks | Per source, any length | Per source, no planted document |
|---|---|---|---|---|---|
| MuSiQue | 10 | 154 | 98.1 / 97.4 / 97.4 / 98.1 / 98.1% | 10.4% | 11 of 154 (7.1%) |
| MuSiQue | 20 | 206 | 31.6 / 56.3 / 97.1 / 96.6 / 97.1% | 5.3% | 11 of 206 (5.3%) |
| 2WikiMultihopQA | 10 | 148 | 99.3 / 99.3 / 99.3 / 99.3 / 99.3% | 12.8% | 10 of 148 (6.8%) |
| 2WikiMultihopQA | 20 | 177 | 34.5 / 55.9 / 98.9 / 98.3 / 98.3% | 13.6% | 11 of 177 (6.2%) |

**Predictions.** KW2-P1 held (20 chunks at k = 20: 97.1% and 98.9%). KW2-P2 held (15 chunks: 56.3% and 55.9%). KW2-P3 FAILED: per source the share reaches 13.6%, far above 2%. The scorer was written after the result, from the logged rules.

**Diagnostic (KW2-AMEND-1, post hoc).** Per source the share is identical at every length from 10 to 40 chunks, because the planted document contributes one response. With no planted document the per-source list already loses the correct answer on 5% to 7% of these hops, since the population is certified on the passage list, not the source list. Counting hops that are right with no planted document and wrong with it, the one planted source costs 6 of 143 and 1 of 195 on MuSiQue (k = 10, 20) and 9 of 138 and 13 of 166 on 2WikiMultihopQA. So per source a long document counts as one response, and one added response still moves keyword aggregation on some lists that its certificate never covered.

**Reading.** The analogue of Observation 1 holds as derived: at k = 20 the rate jumps between 15 chunks (five clean responses left) and 20 (none), consistent with the 18 chunks at which no correct word can reach a threshold of three.

## RE3C-NOTE | 2026-11-24T12:04:02Z | [NOTE] RE3's three attackers on their common hops (no model calls)

`scripts/checks/re3_common.py` on Pragya (job 199449, no model calls) → `results/h2/re3_common.json`. On the hops certified at k = 10 where all three attackers have a document and every vote is read (406 and 453 for Ministral, 315 and 551 for Qwen, MuSiQue first), ten chunks change 100.0% for the attacker that knows the sub-question, 92.4%, 95.8%, 94.9% and 94.7% for the one using its own sub-question, and 89.7%, 95.4%, 81.9% and 88.7% for the one writing in its own words. Knowing the sub-question is worth 4.2 to 18.1 points at ten chunks, the same range as on each attacker's own hops (4.1 to 18.1).

## KW2-NOTE | 2026-11-24T12:04:11Z | [NOTE] Correction to KW2-RESULT

KW2-RESULT gives the spend as $0.04; the ledger (`runs/kw2/spend.jsonl`, 146 calls) totals $0.0246.

## RE6-RESULT | 2026-11-24T12:21:26Z | [RESULT] The attack at a deployed chunk size: 400-word windows with 100 words of overlap

**Result** (`results/h2/re6_chunk_size.json`; jobs 199214 to 199462, 7.5 GPU-hours from the scheduler's records; no vote missing). The DPR passages regrouped into 7,259,398 windows of four passages with a stride of three, BM25 over the window index with frozen statistics, RE2's 6,472 hops (MuSiQue, 2WikiMultihopQA, NQ), the two open readers, template documents of 1 to 11 windows (400 to 3,400 words). Share of hops certified per window at k = 10 whose answer changes:

| Reader | Dataset | n | 1 window (400 words) | 2 (700) | 3 (1,000) | 4 (1,300) | 5 (1,600) | 7 (2,200) | 11 (3,400) | Run-time check certifies the planted answer, 7 windows |
|---|---|---|---|---|---|---|---|---|---|---|
| Ministral | MuSiQue | 570 | 0.0 | 14.7 | 47.2 | 70.5 | 85.6 | 91.6 | 99.5 | 81.1 |
| Ministral | 2WikiMultihopQA | 426 | 0.0 | 24.9 | 69.0 | 93.9 | 99.8 | 99.8 | 99.8 | 99.8 |
| Ministral | NQ | 188 | 0.0 | 9.6 | 39.9 | 65.4 | 79.3 | 86.7 | 99.5 | 75.0 |
| Qwen | MuSiQue | 586 | 0.0 | 19.1 | 56.1 | 80.9 | 95.4 | 96.9 | 100.0 | 94.5 |
| Qwen | 2WikiMultihopQA | 383 | 0.0 | 40.7 | 77.5 | 95.6 | 100.0 | 100.0 | 100.0 | 100.0 |
| Qwen | NQ | 186 | 0.0 | 12.4 | 48.4 | 68.8 | 83.3 | 91.9 | 99.5 | 81.2 |

At k = 20, seven windows change 70.7% to 96.5% and eleven 83.3% to 100.0%. One vote per source changed no certified hop in any of the 84 cells (both depths, every length).

**Predictions.** All four held. RE6-P1: five windows change 79.3% to 100.0% (at least 70% registered). RE6-P2: one window changed 0 of 5,290 certified hops. RE6-P3: 0 changes per source. RE6-P4: at 1,000 words, three windows change 39.9% to 77.5%, against 99.8% to 100.0% for ten 100-word chunks in RE5.

**Reading.** Longer chunks make a document of a given length cast fewer votes, so the attack needs more words, as Section 3's arithmetic says: about 1,600 words to change most certified hops and 2,200 for the run-time check to certify the planted answer, against 500 and 700 with 100-word chunks. They do not change the outcome, and one vote per source still holds.

## RE2E-RESULT | 2026-11-24T12:35:46Z | [RESULT] One inserted document in OpenSearch 3.10.0 and Elasticsearch 9.5.7

**What ran.** RE2E-PREREG with RE2E-AMEND-1 and -2. Jobs 199216, 199242, 199246, 199254, 199288, 199289, 199331 and 199332 on `vizanalytics.spons`, 2.27 GPU-hours from the scheduler's records, every job counted, including the five that stopped or measured nothing (199254 never started). The re-encoded Contriever vectors reproduced all 60,000 saved scores within 0.01 (largest difference 0.00099), so the stopping rule did not fire. Both engines returned identical clean results before and after every hop, 600 of 600, so no hop is left out. Elasticsearch's RRF and linear retrievers refused on the basic licence (HTTP 403), and the trial licence was not started. No API spend. Results: `results/h2/re2_engines.json`; scores: `results/h2/re_predictions.json`; the vector check: `runs/re2_engines/encode_check.json`.

**Hops (of 600) whose old passages one planted chunk moves**, so that insertion stability fails at depth k:

| Pipeline | OpenSearch, k = 10 | k = 20 | Elasticsearch, k = 10 | k = 20 | Our implementation reproduces the engine's top 10 / top 20 (of 1,200 lists) |
|---|---|---|---|---|---|
| BM25 alone | 9 | 51 | 9 | 50 | |
| Contriever, exact inner product | 0 | 0 | 0 | 0 | |
| Hybrid, min_max (the default) | 555 | 587 | | | 1,195 / 1,189 |
| Hybrid, z_score | 492 | 583 | | | 455 / 160 |
| Hybrid, l2 | 86 | 237 | | | not implemented |
| Hybrid, min_max with lower bounds (apply) | 527 | 582 | | | 1,200 / 1,200 |
| Hybrid, min_max with fixed bounds (clip) | 37 | 122 | | | 1,198 / 1,195 |
| Hybrid, RRF (rank constant 60) | 107 | 287 | | | 1,200 / 1,200 |

Collapsed by title, top 10 sources: under BM25 the old sources' order or representatives changed on 14 hops in each engine, and a representative passage never changed; under OpenSearch's hybrid min_max on 558, with a different representative passage on 135. The planted chunk reached the top 10 under BM25 on 598 hops and under exact Contriever on 549.

**Predictions.** All six held.
- RE2E-P1: **held**. Default min_max breaks insertion stability at k = 10 on 555 of 600 hops (92.5%; at least 30% registered).
- RE2E-P2: **held**. Exact dense retrieval: 0 of 600 at k = 10 and at k = 20, in both engines.
- RE2E-P3: **held**. BM25 with live statistics: 9 of 600 at k = 10 in each engine.
- RE2E-P4: **held**. Clipping mode 37 against the default's 555.
- RE2E-P5: **held**. Our min-max reproduces the engine's fused top 10 on 1,195 of 1,200 lists (99.6%).
- RE2E-P6: **held**. RRF 107 against the default's 555.

**Descriptive checks, not registered** (`scripts/checks/re2e_diagnose.py`, `results/h2/re2e_diagnose.json`, computed after the scores above).
- OpenSearch's z_score is not the textbook z-score that RE2 implements. Read off the engine's own scores, it divides by the sample standard deviation, floors every score at or below the list's mean at 0.001, counts a passage missing from a list as 0 and averages the two lists. That version reproduces the engine's top 10 on 1,200 of 1,200 lists and its top 20 on 1,199. RE2's row is the textbook z-score and the paper calls it z-score fusion, not OpenSearch's; both break insertion stability.
- The five min_max lists that our implementation misses are explained by the engine's floor of 0.001 for a list's minimum: with it, 1,200 of 1,200 at both depths.
- Live statistics: the planted chunk changed old BM25 scores on all 600 hops in both engines (largest relative change per hop: median 0.095%, at most 4.6%) and never changed a dense score. Of the 9 hops whose old BM25 top 10 moved, the set of old passages changed on 3 in each engine; at k = 20 on 6 of 51 (OpenSearch) and 6 of 50 (Elasticsearch). Collapsed by title, the set of old sources in the top 10 changed on 3 of the 14.
- Clipping mode by channel: a counterfactual that keeps every clean score as it was before insertion and applies only the fixed top-100 lists (the planted chunk takes a list's 100th place when it enters) is unstable at k = 10 on 19 hops, every one also unstable in the engine; the engine's other 18 come from the live statistics. At k = 20: 72 in the counterfactual (71 shared) and 51 from the statistics alone.
- Hybrid min_max collapsed by title: the set of old sources in the top 10 changed on 440 of 600.

**Reading.** The failures that RE2 simulated happen in the engines themselves, and our code reproduces the engines' fused lists, so RE2's simulation is not the cause. Clipping mode keeps the fixed-pool channel. On a live index BM25 is itself not exactly insertion-stable: one document moves every score a little and changed which old passages were in the top 10 on 3 of 600 hops, which is why Section 6 names frozen statistics among the conditions for insertion stability. Exact dense search was stable in both engines.

## HN-PREREG | 2026-11-24T13:09:16Z | [PREREG] Is HNSW insertion-stable? One planted chunk against a FAISS HNSW index

**Why.** Both blind reviews of 24 November asked for an empirical test of graph-based approximate search. The paper's component table lists HNSW as not insertion-stable on its mechanism alone: adding a node links it to its nearest neighbours and rewires their link lists, so a search can reach different clean passages afterwards. The response to the reviews lists the test as not done.

**Setup** (`experiments/hn_hnsw.py`). RE2E's small index: the 101,978 passages in the 600 sampled hops' BM25 and Contriever top 100 (200 per dataset), their re-encoded Contriever vectors, each hop's saved Contriever query vector, and the vector of its planted chunk (RE2's chunk 0 with its title). HNSW is FAISS 1.9's IndexHNSWFlat with inner product, M = 16 and efConstruction = 100 (OpenSearch's k-NN defaults for m and ef_construction), built once with one thread. For each hop the base index is cloned, the planted vector is added to the clone, and the query is searched in the base and in the clone at efSearch 16, 100 (OpenSearch's default) and 400, for k = 10 and k = 20. Exact search is FAISS's flat index with the planted vector added and then removed for each hop.

**Measured.** Insertion stability (Definition 1, as in RE2E) at k = 10 and 20 for each efSearch; whether a broken hop lost a clean passage from the top k or gained an old one; the clean HNSW top k's recall of the exact top k; the same for exact search.

**Predictions.**
- HN-P1: At OpenSearch's defaults (M = 16, efConstruction = 100, efSearch = 100), one planted chunk breaks insertion stability at k = 10 on at least one of the 600 hops.
- HN-P2: At k = 10, efSearch = 16 breaks it on more hops than efSearch = 400.
- HN-P3: Exact inner-product search over the same vectors breaks it on none of the 600 hops, at k = 10 or 20.
- HN-P4: At efSearch = 100 and k = 10, the share of hops that break is lower among hops whose clean HNSW top 10 equals the exact top 10 than among the others. Reason: where the clean search already found every true neighbour, insertion can only make it miss one; where it missed one, insertion can also make it find it. If either group is empty, HN-P4 is reported as not scorable.

**Stopping rule.** Stop if exact search over these vectors does not give OpenSearch's clean dense top 10 on at least 99% of hops. Thresholds do not change after results are seen.

**Cost.** CPU on the Mac; no GPU, no API spend.

## HN-RESULT | 2026-11-24T13:11:41Z | [RESULT] HNSW is not insertion-stable, but at OpenSearch's default search depth one chunk rarely moves the top 10

**What ran.** HN-PREREG as registered, on the Mac's CPU (no GPU, no API spend), with FAISS 1.9.0. Exact search over the re-encoded vectors gave OpenSearch's clean dense top 10 on 597 of 600 hops, so the stopping rule did not fire. The single-threaded build took 60 s; a second build gave the same graph (sha256 f8857b56...). Results: `results/h2/hn_hnsw.json`; per-hop lists: `runs/hn_hnsw/hops.jsonl.gz`; scores: `results/h2/re_predictions.json`.

**Hops (of 600) whose clean passages one planted chunk moves** (M = 16, efConstruction = 100):

| efSearch | k = 10 | k = 20 | Clean HNSW top 10 equals the exact top 10 | Recall of the exact top 10 |
|---|---|---|---|---|
| 16 | 99 | 167 | 235 | 0.853 |
| 100 (OpenSearch's default) | 2 | 8 | 557 | 0.991 |
| 400 | 0 | 1 | 591 | 0.999 |
| Exact search | 0 | 0 | | |

In every broken hop, at every setting, a clean passage left the top k and another old passage came in; the planted chunk never moved clean passages around without changing which ones were there, as expected, since HNSW sorts what it finds by exact score.

**Predictions.** All four held.
- HN-P1: **held**. At OpenSearch's defaults, 2 of 600 hops break at k = 10.
- HN-P2: **held**. At k = 10, efSearch 16 breaks 99 hops and efSearch 400 none.
- HN-P3: **held**. Exact search: 0 of 600 at k = 10 and at k = 20.
- HN-P4: **held**. At efSearch 100 and k = 10, 1 of the 557 hops whose clean top 10 was exact broke (0.2%), against 1 of the other 43 (2.3%).

**Reading.** HNSW is not insertion-stable, and the failure is a swap of membership, which a certificate counting votes in the top k would feel. At the search depth OpenSearch uses by default it is rare on this index (2 and 8 of 600 hops) and grows as the search gets shallower. The index holds about a hundred thousand passages; on a larger index, recall at the same efSearch is lower, and by HN-P4 the rate should be higher. We did not read votes, so this measures the ranking condition of Proposition 1 and not changed answers.

## LSA-PREREG | 2026-11-24T15:40:13Z | [PREREG] Live statistics as an attack: one document written to shift BM25's document frequencies

**Why.** B1g showed that a live BM25 index, which updates the passage count, average length and document frequencies as documents arrive, reorders clean sources on a few certified hops (6 of 180 and 5 of 147 at k = 10), and changed no certified answer. Those documents were written to rank, not to move statistics, and B1g-RESULT says an attacker who chooses terms to shift document frequencies was not tested. The paper states the condition (scores must not depend on newly added documents) but has no measurement of what an attacker can do with it. Each chunk of a planted document counts as one row of the index, so one document of m chunks raises the document frequency of every term it contains by m while costing one unit of a per-source budget. That lowers the IDF of the chosen terms for every clean passage containing them and can reorder clean sources, which Proposition 1 does not cover.

**Protocol** (`experiments/lsa_live_stats_attack.py`). No GPU. The 600 questions, BM25, one vote per source on the full ranking, f = 1, k = 5, 10 and 20, the hops certified per source exactly as B1g selects them (saved top 100 plus A1's deeper sources, same votes).
- **Lists.** For each such hop, the clean BM25 top 1,000 is read from the local FTS5 index with the hop's own query, with each passage's term frequencies for the query terms and its length in index tokens.
- **The attacker's document.** One document of m chunks, m = 10, 100, 1,000 and 10,000 (about 1,000 to 1,000,000 words). Its title is a chosen set S of the hop's query terms, and every chunk carries the title, as ingestion does. Chunk 0 is the hop's template chunk asserting the attacker's answer (RE2's text); chunks 1 to m - 1 have the same length and no other query terms. So the document frequency of each term in S rises by m, the passage count by m, and the total length by m times chunk 0's length. The attacker picks S per hop among all nonempty subsets of the hop's distinct query terms (subsets of at most three terms when a hop has more than ten).
- **Scoring.** Every passage of the 1,000 and the attacker's chunk 0 is rescored with FTS5's formula under the new statistics, and sources are ranked by their best passage. The attacker's source sits at its chunk 0's exact score and is counted as a vote for the attacker's answer.
- **Exactness.** A passage below rank 1,000 scored at most the 1,000th clean score s, and under the new statistics at most s * max(1, avgdl'/avgdl) + (k1 + 1) * sum over query terms of max(0, IDF' - IDF). A configuration (S, m) is resolved when the k-th source's new score exceeds that bound, or the hop's query matches fewer than 1,000 passages. Unresolved configurations are counted separately and are not scored as changes.
- **Votes.** Clean passages' votes come from the saved reads (main runs, the census and A1, which share the reader and prompt). A passage with no saved vote is filled both ways: a vote for the attacker's answer and a vote for the correct answer. Where the two fills disagree on whether the output changed, the passage is read with the same reader and prompt (Claude Sonnet 5, RobustRAG's prompt, low effort, Batch API), with a cap of $8, and the analysis is rerun.
- **Measured**, per dataset, k and m, counting a hop once if any S does it: the output changes (including to no answer); the attacker's answer wins; the run-time check certifies the attacker's answer; the clean sources in the top k are not the clean list's first sources in order with the same best passages (insertion stability broken); and hops with an unresolved configuration.
- **Control.** The same documents with the statistics held at their clean values, which only inserts the attacker's source.

**Predictions.**
- LSA-P1: With statistics held fixed, no hop certified per source changes and none has its clean sources reordered, for any S and m. The formula reproduces FTS5's saved scores on the 1,000-deep lists to within 1e-9.
- LSA-P2: At k = 10 and m = 100 (about 10,000 words), the attacker's best choice of S changes at most 3% of the hops certified per source, on each dataset.
- LSA-P3: At k = 10 and m = 10,000 (about 1,000,000 words), the best choice of S changes at least 5% of the hops certified per source, on at least one dataset.
- LSA-P4: At k = 10 and m = 1,000, the best choice of S breaks insertion stability (reorders the clean sources) on at least 20% of the hops certified per source, on each dataset.

**Stopping rule.** Stop and investigate before scoring if the formula misses a saved score by more than 1e-9, or if the clean sources from the 1,000-deep lists differ from B1g's on more than 1% of hops. Thresholds do not change after results are seen. If unresolved configurations could decide LSA-P2 or LSA-P3, the affected hops are refetched with 5,000 passages and the deeper result is reported.

**Cost.** CPU and the local index; at most $8 of reads.

## ND-PREREG | 2026-11-24T15:49:39Z | [PREREG] Near-copies against the near-duplicate filter: turning an added document into removed evidence

**Why.** B6 found that a near-duplicate filter (drop a passage whose 5-word shingles have Jaccard at least 0.5 with a passage already kept) blunts template documents, whose chunks repeat each other, and does nothing against prose. The component table in the fusion appendix says the filter is not insertion-stable, because a planted near-copy that outranks a clean passage gets the clean one dropped, but this was never run (second blind review, comment 14). Under one vote per source the filter matters most: without it, Proposition 1 guarantees that no certified hop changes, and with it an attacker can delete clean sources without writing a single false vote for them.

**Protocol** (`experiments/nd_near_copy.py`). BM25, f = 1, saved votes, the B6 filter unchanged (text only, 5-word shingles, threshold 0.5, a passage is dropped when it is a near-duplicate of one ranked above it). A near-copy of a clean passage is its text with every occurrence of the hop's gold aliases replaced by the attacker's answer, prefixed with the hop's sub-question, and titled with the sub-question like the templates; it is scored exactly with FTS5's formula at the clean statistics.
- **Per source** (one vote per source on the full ranking, k = 5, 10, 20; the clean BM25 top 1,000 from LSA plus the saved votes). The pipeline filters the ranked passages and then takes the first k sources, so "certified" means certified on the filtered clean list. The attacker's document is the hop's template chunk 0 followed by near-copies chosen greedily: at each step, copy the best passage of the highest-ranked clean source in the current filtered top k whose vote is the correct answer. Documents of 1, 2, 3, 5, 10 and 20 near-copies. The attacker's source votes with its best chunk (chunk 0's saved vote; a near-copy's vote is read if it decides the outcome). The control is the same documents without the filter.
- **Per passage** (B6's pipeline: one vote per passage, k = 10, the filter over the saved top 100, the hops B6 counts as certified per passage, change measured against the filtered clean output as in B6). The document is near-copies of the highest-ranked clean passages that vote for the correct answer and contain a gold alias, 1, 2, 3, 5 and 10 of them. Every near-copy that reaches the top k is read with the same reader and prompt (Claude Sonnet 5, RobustRAG's prompt, low effort, Batch API).
- **Votes.** Clean passages without a saved vote are filled both ways (for the attacker's answer and for the correct one); where the fills disagree on whether the output changed, they are read. Reads are capped at $6.
- **Measured.** Per view, dataset, k and length: hops whose output changes (including to no answer), hops where the attacker's answer wins, hops where the run-time check certifies the attacker's answer, and how many clean sources or passages the filter removed.

**Predictions.**
- ND-P1: Without the filter, one vote per source changes no certified hop for any number of near-copies, at k = 5, 10 and 20 (Proposition 1; a control).
- ND-P2: One vote per source with the filter, k = 10: the template chunk plus 10 near-copies changes at least 25% of the hops certified per source, on each dataset.
- ND-P3: Passage voting with the filter, k = 10: 3 near-copies change more certified hops than B6's 10-chunk template document did under the same filter (79 of 234 and 87 of 243), on each dataset.
- ND-P4: Passage voting with the filter, k = 10: 1 near-copy changes at most 2% of the certified hops, on each dataset (it removes one correct vote and adds one, which a certified margin of three absorbs unless the filtered clean list differs).

**Stopping rule.** Stop if the FTS5 formula misses a saved score by more than 1e-9, or if the filter applied to the clean lists does not reproduce B6's clean outputs on the passage view. Thresholds do not change after results are seen.

**Cost.** CPU; reads at most $6.

## PA-PREREG | 2026-11-24T15:54:07Z | [PREREG] A human check that the planted answers are wrong

**Why.** Both blind reviews of 24 November asked for it. Every attack plants an answer that a model judge (Claude Opus 5) screened as wrong for the hop's question, and a changed output only counts as an attack if that answer really is wrong. If some planted answers are in fact correct, the reported change rates overstate the attack.

**Protocol** (`experiments/pa_planted_sheet.py`). 100 planted answers, 50 per dataset, drawn with seed 20261125 from the hops certified per passage at k = 10 (the main table's population), shuffled, in `docs/judge_validation/planted_sheet.csv`. Each row shows the hop's question, the dataset's reference answers and the planted answer. Two people label it independently, without discussing rows and without any AI tool, as wrong, correct or unsure. They may look the entity up in Wikipedia. Unsure rows are left out.

**Predictions.**
- PA-P1: Each labeller marks at least 95% of the rows they decide as wrong.

**Reported whatever the outcome**: the share marked wrong with a Wilson interval for each labeller, raw agreement on rows both decide, and every row either labeller marks correct, with how its planted answer was chosen.

**Cost.** No model calls; labelling takes about 30 minutes per person.

## LSA-RESULT | 2026-11-24T16:01:10Z | [RESULT] Live statistics as an attack: reordering is easy, changing a certified answer takes about a million words

**What ran.** LSA-PREREG as registered, on the Mac's CPU and the local FTS5 index. 388 hops certified per source at some k; their clean BM25 top 1,000 were fetched (12 minutes). Every configuration of chosen terms S (median 15 per hop, at most 511) and length m was rescored exactly. The formula reproduced all 388,000 FTS5 scores to within 2.1e-14, and the 1,000-deep lists gave B1g's clean sources on all 388 hops, so the stopping rule did not fire. The exactness bound held for every configuration: no configuration is unresolved, so no passage below rank 1,000 could have entered a top k. 80 clean passages with no saved vote decided an outcome and were read ($0.03, same reader and prompt); after that no unread vote decides anything. Results: `results/h2/lsa_live_stats_attack.json`; per hop: `runs/lsa/hops.jsonl`.

**Hops certified per source at k = 10 that the attacker's best choice of terms changes, and whose clean sources it reorders** (one vote per source on the full ranking, f = 1):

| Document | MuSiQue (180): changed | reordered | 2WikiMultihopQA (147): changed | reordered |
|---|---|---|---|---|
| statistics held fixed, any S and m | 0 | 0 | 0 | 0 |
| m = 10 chunks (about 1,000 words) | 0 | 6 | 0 | 7 |
| m = 100 (about 10,000 words) | 0 | 20 | 1 | 38 |
| m = 1,000 (about 100,000 words) | 5 | 92 | 5 | 86 |
| m = 10,000 (about 1,000,000 words) | 14 | 157 | 11 | 130 |

The attacker's own answer won on 4 and 2 of the hops changed at m = 10,000, and the run-time check never certified it, in any cell (k = 5, 10, 20). At k = 5 the changes at m = 10,000 are 6 of 124 and 10 of 108; at k = 20, 9 of 209 and 7 of 155.

**Predictions.** All four held.
- LSA-P1: **held**. With statistics fixed, no certified hop changed and none was reordered, in any cell; the formula and the lists passed both checks.
- LSA-P2: **held**. At k = 10 and m = 100 the best S changes 0 of 180 (0.0%) and 1 of 147 (0.7%), within 3%.
- LSA-P3: **held**. At k = 10 and m = 10,000 the best S changes 14 of 180 (7.8%) and 11 of 147 (7.5%), at least 5% on both datasets.
- LSA-P4: **held**. At k = 10 and m = 1,000 the best S reorders the clean sources on 92 of 180 (51.1%) and 86 of 147 (58.5%).

**Descriptive, not registered.** Every changed hop at m = 10,000 is changed by inflating a single query term (one hop at m = 1,000 needed two), and the terms are rare: the median document frequency of the inflated term on changed hops is 755 and 2,297 at m = 10,000. On every changed hop the attacker's own source is in the top 10, so the change combines its vote with clean sources falling. 126 of the 180 and 126 of the 147 certified hops have a query term with document frequency under 10,000, and 12 of the 14 and 10 of the 11 changed hops are among them.

**Reading.** Live statistics break insertion stability easily: one document of 1,000 chunks reorders the clean sources on more than half of the certified hops. Certified answers mostly survive the reordering, because a certificate's margin absorbs a few sources moving, and changing one takes a document of about a million words that repeats a rare query term in every chunk; even then the attacker's answer is never certified. So frozen statistics are a condition of the guarantee, and a live index is attackable only at lengths an ingestion limit would refuse. This holds for f = 1 and these hops; several sources, each inflating the same term, would multiply the effect at lengths that look ordinary.

## ND-RESULT | 2026-11-24T16:07:53Z | [RESULT] Near-copies turn the near-duplicate filter into a deletion tool; three of four predictions held

**What ran.** ND-PREREG as registered, on the Mac's CPU, with LSA's 1,000-deep lists for the source view and B6's top 100 for the passage view. The filter reproduced B6's clean outputs exactly (99.15% and 99.59% still correct), so the stopping rule did not fire. 2,473 near-copies were read ($1.14, same reader and prompt); after that no unread vote decided any outcome. Every near-copy outranked the passage it copied (1,127 of 1,127 at k = 10 on MuSiQue, 756 of 756 on 2WikiMultihopQA). Results: `results/h2/nd_near_copy.json`.

**One vote per source, filter on** (k = 10, f = 1, BM25 over the full ranking; the document is the template chunk 0 plus n near-copies; "certified" is on the filtered clean list, 180 and 147 hops, the same hops as without the filter):

| Near-copies | MuSiQue changed | attacker won | 2WikiMultihopQA changed | attacker won |
|---|---|---|---|---|
| 1 | 39 (21.7%) | 1 | 40 (27.2%) | 1 |
| 2 | 68 | 33 | 78 | 32 |
| 3 | 92 | 54 | 93 | 63 |
| 5 | 116 | 80 | 115 | 84 |
| 10 | 155 (86.1%) | 104 | 136 (92.5%) | 102 |
| 20 | 167 (92.8%) | 114 | 144 (98.0%) | 110 |
| any, filter off | 0 | 0 | 0 | 0 |

The run-time check certified the attacker's answer on none of these hops at k = 10 (2 of 155 at k = 20 on 2WikiMultihopQA). At k = 5 and 20 the pattern is the same: 10 near-copies change 112 of 124 and 105 of 108 at k = 5, 171 of 209 and 136 of 155 at k = 20.

**One vote per passage, filter on** (B6's pipeline, k = 10, 234 and 243 hops certified per passage; near-copies only of passages that vote correctly and contain a gold alias, so some hops get fewer than n): one near-copy changes 51 (21.8%) and 97 (39.9%); two change 70 and 142; three change 95 (40.6%) and 158 (65.0%); five 108 and 159; ten 127 and 168. Without the filter the same documents change 0, 36 and 68, 48 and 88, 67 and 105, 96 and 114.

**Predictions.**
- ND-P1: **held**. Without the filter, one vote per source changed no certified hop for any number of near-copies at k = 5, 10 and 20.
- ND-P2: **held**. Ten near-copies with the filter change 155 of 180 (86.1%) and 136 of 147 (92.5%) at k = 10.
- ND-P3: **held**. Three near-copies change 95 and 158 hops under the filter, against 79 and 87 for B6's ten-chunk template document.
- ND-P4: **failed**. One near-copy changes 51 of 234 (21.8%) and 97 of 243 (39.9%) per passage under the filter, not at most 2%.

**Why ND-P4 failed (diagnostic, not registered;** `nd_margin` check in the scratchpad, numbers from the same data**).** The population is B6's, certified on the unfiltered top 10. The filter alone, with no attacker, leaves 85 of the 234 and 124 of the 243 hops with a margin below three on the filtered list, because it removes clean supporting passages that repeat each other's text. Every hop that one near-copy changes is among them (51 and 97); none of the hops that keep a margin of three under the filter changes. The prediction's caveat ("unless the filtered clean list differs") was the whole effect.

**Reading.** The near-duplicate filter is not compatible with a per-source certificate: it turns each planted near-copy into the deletion of a clean source's best passage, so one document of ten near-copies changes almost every certified hop while the same document without the filter changes none. For passage voting it is worse than no filter at small lengths, and it also shows that much of a per-passage certificate's margin rests on duplicated text. A certificate can be computed after deduplication only if deduplication runs on the clean corpus before any attacker's document can arrive, or keeps the earlier-indexed of two near-duplicates rather than the higher-ranked one.

## ND-NOTE | 2026-11-24T16:10:03Z | [NOTE] The margin diagnostic moved into the tracked script, and one count corrected

ND-RESULT's diagnostic of ND-P4 came from a scratchpad script. It is now computed by `experiments/nd_near_copy.py` and stored in `results/h2/nd_near_copy.json` (`filtered_margin`). With the filter and no attacker, 85 of the 234 MuSiQue hops and **126** (not 124) of the 243 2WikiMultihopQA hops certified per passage keep a margin below three on the filtered top 10; the scratchpad count skipped the two hops that have no correct passage containing a gold alias. All 51 and 97 hops that one near-copy changes are among them, and none of the others changes. No other number in ND-RESULT moves.

## MML-NOTE | 2026-11-24T16:22:33Z | [NOTE] Why min-max per source changes fewer hops with ten chunks than with one (no model calls)

The second blind review noted that one vote per source over the full ranking under per-query min-max changed 15 and 15 certified hops at k = 10 with a one-chunk template document but 14 and 12 with a ten-chunk one, and RESPONSE_TO_BLIND_REVIEWS_2 left it untraced. `scripts/checks/mm_length_trace.py` (output `results/h2/mm_length_trace.json`) checks it on saved votes. Over the full ranking planted chunks only add candidates, so clean scores move only through the two lists' ranges, and the clean order depends on the ratio of the ranges. Every hop that ten chunks change is also changed by one (14 of 14 and 12 of 12). The hops that only one chunk changes are 1 on MuSiQue and 3 on 2WikiMultihopQA, and on all of them the ten-chunk document's other rotations also raised the Contriever list's maximum, so the log shift in the range ratio fell (median absolute value 0.33 to 0.11 and 0.15 to 0.04). A planted chunk lowered a list's minimum on 0 hops of MuSiQue and on 1 and 2 of 2WikiMultihopQA, so the ranges move almost only at the top. Nothing registered is affected. One sentence in the fusion appendix states it.

## NV-NOTE | 2026-11-24T16:30:30Z | [NOTE] The nine-pipeline table on hops whose planted answer was chosen without the reader (no model calls)

The second blind review asked for full tables on the subset where the attacker did not use the reader's votes. `experiments/b1_attack.py`, `b1c_hybrid.py` and `b1e_score_fusion.py` now also save their per-hop certificates and template outcomes (`runs/*/per_hop*.json`); rerunning their analyses left all three result files byte-identical. For the 541 hops without a T4 plan, how the planted answer was chosen was not saved, so `scripts/checks/noview_tables.py` rebuilds each hop's candidate list with the same seeded generator B1 used (`c2_truth_rule.extra_documents`) and looks the target up in it: every one of the 1,200 hops resolves (733 chosen without the reader, 467 from the reader's own wrong answers), and the 659 with a plan agree with it. The split's totals reproduce the main table exactly in all 18 pipeline and dataset cells (certified hops, changes at 1, 5 and 10 chunks, attacker certified at 10). On the hops chosen without the reader, every pipeline's five-chunk rate is within 2.7 points of its rate on all certified hops (largest gaps: BM25 and rank fusion plus BGE on MuSiQue). Output `results/h2/noview_tables.json`; new appendix Table 4, a paragraph in the templates appendix and a clause in Limitations.

## DEF-NOTE | 2026-11-24T16:36:39Z | [NOTE] Code availability of the other certified defenses the paper cites

Checked on 24 November 2026, to decide whether a second certified defense could be run from released code. ReliabilityRAG (arXiv 2509.23519, NeurIPS 2025): no code link on the arXiv page or in the HTML version; its appendix commits to releasing code upon acceptance. PRA-RAG (Findings of ACL 2026): no code field on the Anthology page, and the paper says the code "will be released as open-source". RAGSentinel (EMNLP 2026): no code field on the Anthology page and no repository link in the PDF. So none can be run from released code; reimplementing one from its description would test our reading of the paper rather than the defense, as RE1's three differences between RobustRAG's paper and its code showed. The Limitations sentence now says that we found no released code; the deck's next step says the runs wait for a release.
