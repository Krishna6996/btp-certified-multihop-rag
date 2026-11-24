# A plain-language guide to the project

Written 17 November 2026 for Krishna and Naman. Every number here comes from
`logs/RESEARCH_LOG.md`; where a number is a cost estimate, it says so.

## 1. The project in plain words

Think of the AI as a student who answers questions by first looking things up in
a library of 21 million short Wikipedia passages. An attacker can slip fake
pages into the library, or edit real ones, so the student repeats a lie.

The defense we study, RobustRAG, turns answering into an election. The AI reads
each retrieved passage on its own and gives one answer per passage, so each
passage is one voter. A passage that doesn't contain the answer says "I don't
know" and doesn't vote. The most common answer wins, and a fake passage only
ever casts its own vote.

The certificate is a guarantee about that election: even if f of the voters
are fake, the winner can't change. At worst each fake voter takes one vote from
the winner and gives it to the runner-up, a swing of 2, so if the winner leads
by more than 2f, f fake voters can't flip the result. "Certified" means proven
safe against every possible attack of that size, including ones nobody has
tried yet.

Multi-hop questions need two facts from different places. "Who is the father of
the performer of Qui de nous deux?" needs the performer (Matthieu Chedid) and
then his father (Louis Chedid). Hardly any passage states both facts, so if each
passage is asked the whole question, nearly all of them say "I don't know". Our
approach splits the question into two small questions (hops), runs a certified
election for each, and chains them, and Theorem 1 gives the rules for doing that
safely.

What we found:

- It certifies few questions: 11.7% on MuSiQue and 16.3% on 2Wiki when the AI
  reads 10 passages per hop.
- It fails mainly because too few passages support the answer; rival answers
  are rarely the problem.
- When it does certify it's right about 97% of the time, and our attack never
  flipped a certified answer (0 of 614).
- Splitting the question beats asking it whole, and the gap grows when the AI
  reads more passages.
- The usual counting overstates the protection: passages from one article
  aren't independent voters, and a deployed system can't check everything the
  offline number promises.

## 2. Every term, in plain words

### The setup

- **RAG** (retrieval-augmented generation): the AI looks documents up and
  answers from them, rather than from memory alone.
- **Corpus, passage, article**: the corpus is the whole library, 21,015,324
  passages of 100 words cut from Wikipedia articles (DPR's December 2018 split).
  One article becomes several passages, which matters later.
- **BM25**: our search engine. It ranks passages by the keywords they share with
  the question, like a classic search box. **Dense re-ranking** reorders the
  results by meaning with a small embedding model (bge-small).
- **k**: how many top passages the AI reads (we tried 10, 20, 50 and 100). A
  bigger k gives more chances to find support, at more cost.
- **Hop, bridge, decomposition**: a hop is one fact-finding step, the bridge is
  hop 1's answer that hop 2 needs (Matthieu Chedid), and decomposition is
  splitting the question into hops. The **whole-question route** is RobustRAG on
  the full question without splitting: our baseline.
- **Reader and judge**: the reader (Claude Sonnet 5) answers from each passage
  separately. The judge (Claude Opus 5) decides whether a passage really states
  the fact. It's a different model, so "support" isn't measured with the same
  votes we certify.
- **MuSiQue and 2Wiki**: our two question sets, 300 questions each, both built on
  Wikipedia. The MuSiQue sample is the first 300 two-hop questions in file
  order; the 2Wiki sample is random.

### The attack and the guarantee

- **Poisoning**: planting or editing documents so the AI gives a chosen wrong
  answer. PoisonedRAG showed 5 planted texts per question work about 90% of the
  time.
- **f**: the attacker's budget, how many fake passages (or articles) they
  control. Most of our numbers use f = 1.
- **Injection (model I)**: the attacker adds fake passages, which push the
  lowest-ranked real ones out; real passages can't be touched, so the winner
  needs a lead of more than f among the top k - f. This is RobustRAG's default.
- **Modification (model M)**: the attacker edits any f of the retrieved passages.
  That's stronger, so the lead must be more than 2f.
- **W, U, margin**: the winner's votes, the runner-up's votes, and W - U.
- **Certified accuracy**: the share of questions that are certified and correct.
  It's our main number.
- **Theorem 1**: our rule for chaining hops. Certify hop 1 first, so the attacker
  can't change the question hop 2 asks, and certify every hop against the full
  budget f, because one fake document can show up in both hops' results.
- **Offline vs runtime certificate**: offline is what we compute in evaluation,
  knowing which passages are clean and what the right answer is. Runtime is what
  a deployed system can check alone, knowing neither.
- **Lookahead check** (new, section 4): the deployed system also reads f extra
  passages (ranks k+1 to k+f), so it can see the real passages a fake one would
  have pushed out.
- **Keyword certificate**: RobustRAG's actual method. It keeps words that appear
  in many answers and builds the answer from them; we reimplemented it from
  their code.
- **One vote per article** (new, section 4): keep one passage per Wikipedia
  article, so one article can't vote five times.
- **Hijacking and stability**: hijacking means the attacker changes hop 1's
  answer so hop 2 asks about the wrong person (the KidnapRAG attack). Stability
  means the answer doesn't move under attack, which is what a certificate
  guarantees; it isn't the same as being right.

### Why it fails

- **Support, r**: a passage supports an answer if it actually states the fact,
  and r counts such passages in the top k. Under edits at f = 1 you need at
  least 3. At k = 10, 38% of hops have no supporting passage and 74% have fewer
  than 3.
- **eta = 0.72**: of the passages that really support the answer, 72% produce
  the right vote; the reader misses the rest.
- **Starved, thin, contested**: the three ways a certificate fails. Starved means
  no correct votes, thin means some but fewer than 2f + 1, contested means enough
  correct votes but a rival eats the margin. At k = 10, 91% of failures are
  starved or thin (72% at k = 100).
- **Answer-rich, support-poor**: the answer's name appears in a median of 412
  passages across Wikipedia, yet the median hop has 1 supporting passage in its
  top 10. Mentioning a name usually isn't stating the fact you asked about.

### The statistics

- **AUROC**: how well a score separates two groups. Pick one certified hop and one
  uncertified hop at random; AUROC is the chance the certified one has the higher
  score (0.5 is a coin flip, 1.0 is perfect). In H0 the judged support count
  scores 0.916, so it nearly tells you whether a hop will certify. How often the
  answer's name appears in the corpus scores 0.540, barely better than a coin
  flip, and that contrast is the evidence for "answer-rich, support-poor".
- **95% confidence interval (Wilson)**: where the true value probably lies,
  given only 300 questions. H3's 2.7% has the interval 1.4% to 5.2%.
- **Bootstrap interval**: the same idea for ratios, found by resampling the
  questions many times. H1's ratio of 0.91 has the interval 0.68 to 1.19, and
  since 1 lies inside, we can't say the hops differ.
- **p-value**: if there were truly no difference, how surprising would our result
  be? Below 0.05 usually means it's unlikely to be chance.
- **McNemar test**: compares two methods on the same questions, looking only at
  the questions where they disagree. At k = 100, 52 questions certify only with
  decomposition and 21 only with the whole question: p = 0.0004.
- **Bonferroni correction**: with many tests some look significant by luck, so you
  divide the threshold by the number of tests. We ran 11, so the bar was
  0.05 / 11 = 0.0045, and two cleared it.
- **Pre-registration**: each prediction and its pass/fail rule goes into the log
  before running, so nobody can move the goalposts. Confirmed means it met the
  pass rule, falsified means it hit the fail rule, inconclusive means neither.
- **Product rule**: if hops succeed independently, the chance both certify is the
  product of their chances. At k = 10: 37.0% x 32.0% = 11.8%, measured 11.7%. It
  broke for 4-hop chains at k = 50 (6.6% measured vs 2.8% predicted), because
  consecutive hops often share one article that states both facts.
- **phi**: a correlation for yes/no outcomes, from -1 to +1. In those 4-hop chains
  it was +0.27 when consecutive hops shared an article, -0.20 when they didn't,
  and -0.05 overall.
- **Binomial model**: a small formula predicting certification from support counts
  and eta. It predicted 16.9% of hops certify at k = 10, and we measured 17.0%.
- **Precision when certified**: when the certificate fires, the answer is right
  97% of the time, against 32% when it doesn't (hop 1, k = 20).

## 3. The hypotheses and what they mean

These are the five on slide 11, with pass and fail rules fixed before running.

| | Claim | Result | Verdict |
|---|---|---|---|
| H0 | Retrieved support predicts certification | AUROC 0.916 with judged support, 0.540 with corpus frequency | Confirmed |
| H1 | The bridge hop has more support than the final hop | MuSiQue ratio 0.91 (0.68 to 1.19), the wrong way; 2Wiki 1.50 (1.13 to 2.05) | Falsified |
| H2 | The decomposer can be hijacked, and certification blocks it | Undefended hijacked 23% to 43%; 0 of 614 certified answers changed; with one supporting passage and f = 2, isolation did worse than no defense (52.7% vs 42.7%) | Inconclusive |
| H3 | At least 20% certified end to end at f = 1, k = 10 | 2.7% (model M, our prompt); 11.7% (injection, RobustRAG's prompt); whole question 4.0% to 8.7% | Falsified |
| H4 | Deeper retrieval raises certification at no accuracy cost | 2.7% to 11.0% from k = 10 to 100; accuracy 43.7% to 53.0% | Confirmed |

Later registered predictions, in brief:

- **Deeper chains (N8)**: the product rule held at k = 10 for 3 and 4 hops (1.7% and
  0.8% certified) and broke at k = 50 where consecutive hops share an article.
- **Second dataset (W1)**: decomposition beat the whole question at every depth on
  2Wiki (16.3% vs 8.3% at k = 10, p = 0.0005).
- **Dense re-ranking (N10, W1)**: helped on MuSiQue (14.7% to 20.0% at k = 20) but not
  on 2Wiki, where BM25 already finds the evidence.
- **Tier 0 (T0)**: combining routes loses 2 to 3 questions on 2Wiki; configurations
  spread from 0.7% to 14.3%; the article budget collapses model M.

## 4. What the free analyses of 25 October found (T1)

Both were registered in advance and all four predictions held (log entries
`T1-PREREG` and `T1-RESULT`).

**What a deployed system can check.** On clean inputs, a system that also reads
ranks k+1 to k+f certifies 12.0% (MuSiQue) and 17.3% (2Wiki) at k = 10, which is
the full offline injection level (11.7% and 16.3%). Under attack it's
different: if the clean lead is at most 2f, an attacker who plants f rival
passages produces exactly what another corpus would show (one where f of the
correct passages are the planted ones), so no check can tell the two apart and
none can certify. The coverage any sound check can guarantee under attack is
therefore exactly the model M set; the lookahead check reaches it, and the
obvious check (lead above 2f on the k passages read) reaches less than half,
3.0% of 7.0% at k = 10 on both datasets.

**One vote per article.** Decomposed route, f = 1:

| | MuSiQue k=10 | k=50 | 2Wiki k=10 | k=50 |
|---|---|---|---|---|
| Our headline (passage votes, injection) | 11.7% | 18.3% | 16.3% | 20.0% |
| Passage votes, edits counted in articles | 0.7% | 2.7% | 0.3% | 0.3% |
| One vote per article, edits counted in articles | 4.7% | 11.7% | 2.0% | 3.0% |
| One vote per article, injection counted in documents | 9.3% | 15.7% | 5.7% | 7.0% |

The deck's own certified example (slide 14) shows why. Hop 2, "father of
Matthieu Chedid", has 8 correct votes in 10 passages, but 5 of those 10 passages
come from the Matthieu Chedid article, so one edit flips all five and the hop
fails. With one vote per article, 6 of the first 10 articles vote Louis Chedid
and none vote for a rival, so it certifies again. At k = 100, extra passages of
an article that already voted are 34.5% of correct votes on MuSiQue and 40.6% on
2Wiki, and on 2Wiki the median hop's correct votes come from one article.

## 5. Is it publishable?

"We extended RobustRAG to multi-hop and checked that it holds" isn't publishable
on its own: the headline (multi-hop certifies less, roughly the product of the
hops) is what anyone would guess, and Theorem 1 is a short argument. What is
publishable is underneath it, and none of it is specific to multi-hop:

- decomposing certifies more than the whole question, although it needs two
  certificates instead of one;
- most failures are missing evidence, so a better voting rule can't help;
- counting the budget in articles drops certification about tenfold;
- the same answers support any figure from 0.7% to 14.3%;
- under attack a deployed system can guarantee much less than the offline number.

**Working thesis**: a certified RAG answer is only as strong as the number of
independent sources behind it that the system can check, and standard counting
overstates both. Multi-hop questions are the stress test, because every hop
needs its own sources.

**Contributions**:

1. Independent sources: article accounting and one vote per article. Done;
   reading each article as one unit is next.
2. Verifiable guarantees: the tight runtime bound and the lookahead check. Done.
3. The corpus ceiling (Tier 1.1): for sampled hops, judge every Wikipedia passage
   that contains the answer, to learn whether the corpus or retrieval is the
   limit. Not done.
4. Multi-hop: Theorem 1, decomposition vs whole question, the product rule and
   shared articles. Done.
5. Reporting: the 0.7% to 14.3% spread and a checklist of what papers must state.
   Done.

**What reviewers will attack**: one reader model, BM25 only, Wikipedia only; no
adaptive attacker against one vote per article; a support judge checked only for
recall; 300 questions per dataset. With today's results it's a solid workshop
paper; with the ceiling, article reading and the generality runs it's a credible
main-venue submission, with no promise of acceptance.

## 6. Ideas from other fields

An idea from another field helps when it hands us a tool that does work in the
paper; reviewers notice quickly when an analogy only renames things.

| Field | Tool | Use here | Status |
|---|---|---|---|
| Distributed computing | Two-worlds lower-bound proof (Byzantine generals) | Proves no runtime check beats model M | Used (T1) |
| Distributed computing | Sybil resistance: count identities, not messages | One vote per article | Used (T1) |
| Distributed computing | Quorums: 2f+1 if data can be forged, f+1 if signed | Signed Wikipedia passages would shrink the lead the check needs | Free to simulate |
| Statistics | Horvitz-Thompson sampling estimator | Corpus ceiling for answers in thousands of passages | Use in Tier 1.1 |
| Ecology | Capture-recapture | Estimate unseen sources | Skip: needs random samples, and BM25 rankings aren't |
| Reliability engineering | Correlated failures in redundant software (Knight and Leveson) | Framing for the article finding | Related work |
| Social choice | Margin of victory, bribery | Our certificate is a plurality margin of victory | Vocabulary |
| Coding theory | Errors cost 2, erasures cost 1 | The same conditions in EE terms | No new result |
| Robust optimization, physics | Price of robustness; nothing for physics | | Decorative here |

We tested one tempting import and it failed: the idea that hop outcomes are
correlated because some questions are simply easier was prediction E in Tier 0,
and it came out at phi = -0.05. What holds is the specific common cause, one
article stating two consecutive facts.

## 7. Papers we build on

Every ID and DOI was checked on 25 October 2026.

**The defense, the attack and the counting trick**

- Xiang et al., RobustRAG, [2405.15556](https://arxiv.org/abs/2405.15556): "answer from each passage, then vote", and its certificate.
- Zou et al., PoisonedRAG, [2402.07867](https://arxiv.org/abs/2402.07867): a few planted texts fool RAG about 90% of the time.
- Weller et al., [2212.10002](https://arxiv.org/abs/2212.10002): trust answers many passages agree on, assuming corpora repeat facts. We test that assumption.
- Levine and Feizi, Deep Partition Aggregation, [2006.14768](https://arxiv.org/abs/2006.14768); Jia et al., bagging, [2008.04495](https://arxiv.org/abs/2008.04495); Wang et al., finite aggregation, [2202.02628](https://arxiv.org/abs/2202.02628): the vote-and-count trick for poisoned training data.
- Cohen et al., randomized smoothing, [1902.02918](https://arxiv.org/abs/1902.02918): where "certified accuracy" reporting comes from.
- Kang et al., C-RAG, [2402.03181](https://arxiv.org/abs/2402.03181); Kumar et al., erase-and-check, [2309.02705](https://arxiv.org/abs/2309.02705).

**Multi-hop and the closest 2026 work**

- Choudhary et al., Stealth Lens, [2506.04390](https://arxiv.org/abs/2506.04390): isolated passages almost always say "I don't know" on multi-hop questions.
- Choi et al., KidnapRAG, [2607.00422](https://arxiv.org/abs/2607.00422): hijacking the question-splitting step.
- Kumar, "Verification Without Sufficiency", [2608.00585](https://arxiv.org/abs/2608.00585): splitting the question repairs per-passage filtering. Closest to our decomposition result.
- Pathak et al., "Coverage Is Not Containment", [2608.16044](https://arxiv.org/abs/2608.16044): 10 coordinated documents take the whole top 10.
- Nie et al., CRCP, [2606.11265](https://arxiv.org/abs/2606.11265), and Chen et al., "Divide and Doubt", [2609.27090](https://arxiv.org/abs/2609.27090): attacks one vote per article must survive.
- Tan et al., PRA-RAG, [2607.00012](https://arxiv.org/abs/2607.00012); Li et al., "Consistency Is the Attack Surface", [2610.24834](https://arxiv.org/abs/2610.24834).
- Surveys: [2604.08304](https://arxiv.org/abs/2604.08304), [2608.24977](https://arxiv.org/abs/2608.24977).
- Other attacks and defenses: [2310.19156](https://arxiv.org/abs/2310.19156), BadRAG [2406.00083](https://arxiv.org/abs/2406.00083), blocker documents [2406.05870](https://arxiv.org/abs/2406.05870), Astute RAG [2410.07176](https://arxiv.org/abs/2410.07176), TrustRAG [2501.00879](https://arxiv.org/abs/2501.00879).

**Question sets and multi-hop QA**

- MuSiQue [2108.00573](https://arxiv.org/abs/2108.00573), 2WikiMultihopQA [2011.01060](https://arxiv.org/abs/2011.01060), HotpotQA [1809.09600](https://arxiv.org/abs/1809.09600).
- Shortcuts: DiRe [2005.00789](https://arxiv.org/abs/2005.00789); Min et al. [1906.02900](https://arxiv.org/abs/1906.02900).
- Decomposition: Self-Ask [2210.03350](https://arxiv.org/abs/2210.03350), IRCoT [2212.10509](https://arxiv.org/abs/2212.10509). Background: DPR [2004.04906](https://arxiv.org/abs/2004.04906), RAG [2005.11401](https://arxiv.org/abs/2005.11401).

**Other fields**

- Lamport, Shostak and Pease, The Byzantine Generals Problem, [doi](https://doi.org/10.1145/357172.357176).
- Malkhi and Reiter, Byzantine Quorum Systems, [doi](https://doi.org/10.1007/s004460050050).
- Douceur, The Sybil Attack, [doi](https://doi.org/10.1007/3-540-45748-8_24).
- Knight and Leveson, independence in multiversion programming, [doi](https://doi.org/10.1109/TSE.1986.6312924).
- Horvitz and Thompson, sampling without replacement, [doi](https://doi.org/10.1080/01621459.1952.10483446).
- Xia, margin of victory, [doi](https://doi.org/10.1145/2229012.2229086); Faliszewski et al., bribery, [doi](https://doi.org/10.1613/jair.2676).
- Provenance as the route to guarantees: Pant et al., [2606.27567](https://arxiv.org/abs/2606.27567); Bhattarai et al., [2602.09947](https://arxiv.org/abs/2602.09947).

## 8. Other paper ideas

Separate from the main paper, ranked by what they give for what they cost.

1. **Is the certificate trusting the corpus or the model's memory?** In 32% of
   whole-question correct votes (10% per hop), the passage contains neither the
   right answer nor the model's own answer, so the model answered from memory.
   Those votes inflate certification on facts the model already knows, which
   won't carry over to new or rare facts. Re-score counting only supported votes
   (free on MuSiQue, where the judge labelled every top-20 passage), and compare
   questions the model can answer without passages against ones it can't (about
   900 cheap calls per dataset).
2. **Count sources, not passages, in single-hop RAG.** Run RobustRAG's setting on
   Natural Questions, which fits our index, and test article budgets, one vote
   per article and the lookahead check. If certified accuracy drops there too,
   the finding applies to every certified-RAG paper. Roughly $12 to $25 of
   reading (estimate from our past per-call cost) plus a dataset download.
3. **How redundant is Wikipedia?** For sampled facts (2Wiki labels each with a
   Wikidata relation such as "spouse"), judge every passage containing the
   answer and count distinct articles, then report which kinds of facts can be
   certified at all. About $40 to $70 for a sample (estimate).
4. **Is certified safety only for English?** Certificates need several
   independent sources, and Hindi Wikipedia is far smaller than English, so the
   same defense may protect Hindi users much less. Compare matched questions
   built from Wikidata facts present in both. Needs a Hindi passage index and a
   reader that handles Hindi.
5. **Breaking one vote per article.** Test many small fake documents, a fake
   document carrying a real article's title, edits that move an article up the
   ranking, and a coordinated cluster that takes the whole top k. This is also
   the adaptive-attacker section the main paper needs.
6. **Signed sources.** If Wikipedia passages are fingerprinted when the index is
   built, fakes can't pose as them and the runtime check needs a smaller lead
   (quorum theory: f + 1 instead of 2f + 1). Theory plus a free simulation.
7. **A reporting checklist.** A 4-page position paper on the six choices every
   certified-RAG paper must state, with the 0.7% to 14.3% spread as evidence.
   Nearly free, but it counts for less than an experimental paper.

## 9. Plan and open decisions (as of 17 November 2026)

**Venues** (checked 25 October; re-verify before relying on them):

- AAAI-27 workshops: default paper deadline 20 November 2026, which is now only
  days away.
- ICLR 2027 workshops: suggested paper deadline about 1 February 2027.
- NeurIPS 2027: about mid-May 2027 (an estimate; no official call yet).

The realistic first target is an ICLR 2027 workshop, unless a specific AAAI
workshop has a later date.

**Next steps**:

1. Label the judge sheet (both of us, independently).
2. Approve and run two paid experiments, each registered first:
   - the corpus ceiling (Tier 1.1, about $40 to $70);
   - reading each article as one unit (about 10,500 calls at 10 articles per
     list over both datasets, roughly $20 to $30). Both are estimates, to be
     confirmed by a token count before spending.
   Together they fit in the $137.37 left of the $500 budget.
3. Fix slide 17's note and the paper's runtime sentence; add T1 to the paper.
4. Run a full novelty search on the two T1 results (only the five closest 2026
   abstracts have been checked so far, and none overlaps).
5. December to February: HotpotQA, one corpus outside Wikipedia, an open-weights
   reader on the IIT Delhi HPC, dense retrieval and an adaptive attacker. These
   need more than the remaining API budget, so decide between raising it and
   moving the reader to HPC.
6. February to May: the full paper.

**Still to decide**: the first venue, the two approvals, budget or HPC for the
generality runs, and the BTP final evaluation date.

## 10. Update, 17 November: a limit for every defense, and how often Wikipedia meets it

**New results (all free, logged as T2-*):**

- **A bound for any defense** (`docs/THEORY.md` section 13). A guarantee that a
  system can check at runtime, under the worst attack, needs at least 2f + 1
  independent sources for the answer, whatever the aggregation rule. It is the
  classical honest-majority bound, so the theorem alone is modest, but it turns
  a corpus measurement into a limit for every defense and every retriever.
- **The census (corrected 22 November).** An earlier version of this guide said
  that at least about half of MuSiQue and three quarters of 2Wiki cannot be
  certified by any defense. That was wrong. The candidate rule behind it missed
  17% of the passages the independent judge accepts and a third of the saved
  correct votes, and 20 questions already beat the supposed bound. The census has
  been rebuilt to measure two counts per hop: articles that produce a correct
  vote, and articles whose passage the judge accepts as stating the fact. See
  `T2-AMEND-2` and the results in the research log.
- **Grounded votes.** 25.3% of correct votes come from passages the independent
  judge didn't accept as stating the fact; counting only supported votes drops
  certification from 11.7% to 8.3% (MuSiQue, k = 10, injection).
- **One edit is enough.** Among correct answers at k = 10, editing a single
  article can change or block 97.4% (MuSiQue) and 98.8% (2Wiki). With one vote
  per article, scored on the answers that design gets right, it's 78.8% and 91.3%.

**The paper this points to.** Working title: "How many sources does a
guarantee need? Certified RAG on multi-hop questions."

1. Threat model and certificates, with the attacker's unit made explicit.
2. Theorem 2 (no defense beats 2f + 1 independent sources) and Theorem 1
   (composition across hops).
3. The census: how often Wikipedia supplies 2f + 1 independent sources per hop,
   an estimate of the ceiling for any retriever and any defense (it has a measured
   recall, so it is not a hard bound).
4. What BM25 + RobustRAG reach against that ceiling, with one vote per article
   and the lookahead check as the constructive pieces.
5. What certificates actually count: grounded votes and closed-book knowledge.
6. Single-edit fragility, and the reporting checklist.

**Waiting on**:

- the census reads (27,232 calls, about $25) and the closed-book run (about
  $1.6), which need the `ant` login renewed;
- the open-weights reader on PADUM (Qwen3-8B, about 1.5 to 2 GPU-hours), which
  needs the HPC login;
- reading each article as one unit, and an adaptive attack on one vote per
  article.

**New ideas, ranked:**

1. Treat the model's own knowledge as a source the attacker can't edit (cheap
   once the closed-book run exists).
2. Report certified coverage against the census ceiling, and release the
   per-hop source counts as a resource for other certified-RAG papers.
3. Other-language Wikipedias as independent sources, to raise the ceiling.
4. Signed snapshots as provenance.
5. An adaptive attack on one vote per article.

## 11. Update, 22 November: the main result, in plain words

We stopped comparing retrievers, because a better retriever would not change the central question. The question that matters is whether the guarantee survives the way real systems store documents.

**The problem we found.** A certified defense says "an attacker who controls one passage can't change the answer". Real systems cut every document into chunks before searching them. So an attacker who adds one web page may control five of the ten passages the system retrieves, and the guarantee, which counted passages, no longer applies. It's like a vote that is safe against one fake ballot, in a system where one voter can hand in five ballots.

**What we measured, on hops that held the guarantee (k = 10):**

| One planted document | MuSiQue | 2Wiki |
|---|---|---|
| 5 chunks (about 500 words): answer changes | 93.2% | 100.0% |
| 10 chunks: the system certifies the attacker's answer | 97.0% | 100.0% |
| 2,000 words covering both hops: attacker's final answer comes out | 97.6% | 89.1% |
| RobustRAG's own keyword defense, 10 chunks: right answer lost | 98.1% | 99.3% |
| Same attack, one vote per source: answer changes | 0.0% | 0.0% |

**The three-part story of the paper:**

1. *The guarantee breaks.* We also prove that a document with floor(k/2) + f + 1 top-ranked chunks forces a false certificate whatever the corpus says (7 chunks at k = 10).
2. *The fix.* Give each source one vote, using an id the attacker can't write. We give the exact certificate. If the "id" is just the title, an attacker can copy a real article's title, and that breaks 23.9% and 44.9% of hops.
3. *The ceiling.* A guarantee you can check at run time needs three independent sources per hop at f = 1. Our census of Wikipedia found that for 39.3% of MuSiQue questions and 26.3% of 2Wiki questions (and 25.3% and 12.0% if the articles must actually state the fact). That's an estimate and not a hard limit, but it says how far better retrieval could plausibly go, which is why comparing retrievers wasn't the right next step.

**What is new, honestly.** The idea that an attacker can exceed RobustRAG's budget isn't ours: CamoDocs (arXiv 2608.28389) points this out in passing. What we haven't found elsewhere is the measurement on certified answers, the false certificate, the whole-chain takeover, the exact source-level certificate, and the census.

**What went wrong along the way.** Before calling these results final we had an independent audit of the code, and it found real bugs. The abstention check threw away every answer containing the letters "na" (China, Canada, Anna), our copy of RobustRAG's keyword certificate tested the wrong word lists, and some of our attacks planted the correct answer in another spelling. Our own attack also exposed a bug in the certificate on short lists. All four are fixed and everything was rerun. Certified rates moved by a few points, and `docs/ERRATA.md` lists the old and new value of every figure from the midterm deck. Of our 23 registered predictions, 5 failed as first run and 3 still fail after the corrections (T2-P1, T2-P4, T2-P5).

**What's left before submission:** a second reader family (Qwen3-8B is already on the HPC, waiting for a project code), the hand-labelled judge sheet, and the choice of venue. ICLR 2027 workshops (about 1 February 2027) remain the realistic first target.

## 12. Update, 24 November: what the newer experiments add, in plain words

Sections 1 to 11 describe the project up to 22 November. Since then the paper was restructured around one idea: a certificate is proved about a list of votes, and a real pipeline has to deliver the kind of list the proof assumed. The current draft is `docs/paper/acl/main.pdf`, and `docs/ERRATA.md` lists the statements we corrected.

- **The attack is not a quirk of our setup.** Two open models (Ministral 3 8B and Qwen3 8B) repeat it, on about 9,000 hops including Natural Questions. RobustRAG's own released code falls to it, more slowly. It also works on the small paragraph pools the benchmarks ship, which is where most multi-hop papers retrieve from.
- **The attacker does not need to know how the system phrases each step.** When the system writes its own sub-questions and the attacker sees only the original question, ten planted chunks still change 82% to 96% of certified hops. Knowing the sub-question is worth roughly 4 to 18 percentage points, mostly on the second hop.
- **One chunk can be enough when scores are rescaled per query.** Per-query min-max fusion, OpenSearch's default way of mixing keyword and vector scores, rescales the whole list by its top and bottom score, so one planted passage moves every honest one. One chunk then changes about 6% of certified hops, which is inside the certificate's own budget. Fixing the scaling constants in advance removes it, at no cost in retrieval quality.
- **Rerankers can keep the guarantee** if their first stage returns 100 sources instead of 100 passages. Then documents of up to 150 chunks changed nothing.
- **What is still open.** The hand labels for the census (`docs/judge_validation/census_sheet.csv`), checks in real search engines and at larger chunk sizes (running as of 24 November), and the decisions listed in `docs/review/FOR_KRISHNA.md`.
