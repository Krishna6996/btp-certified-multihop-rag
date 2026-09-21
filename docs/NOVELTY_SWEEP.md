# Novelty sweep: forward citations of the anchor papers

Run 2026-09-21. Reproduce with `python experiments/s13_forward_citation_sweep.py`
over `results/novelty/forward_citations_2026-09-21.json`. This satisfies
pre-registration standing rule 5 (four-anchor forward-citation sweep before the
first paragraph is drafted), and replaces the arXiv abstract-field zeros of
S9/S10, which S9 showed miss papers one citation away.

## What was swept

| anchor | citing papers fetched |
|---|---|
| RobustRAG (2405.15556) | 166 |
| PoisonedRAG (2402.07867) | 324 |
| ReliabilityRAG (2509.23519) | 22 |
| Weller et al. CAR (2212.10002) | 16 |
| KidnapRAG (2607.00422) | **0, rate-limited, known gap** |
| Through the Stealth Lens (2506.04390) | **0, rate-limited, known gap** |

453 unique papers, 415 with abstracts. Title and abstract only; a decomposition
certificate buried in a section of a paper about something else would not show.

## Result per claim

**Certifying the decomposition step; the composition theorem.** No paper in the
453 combines a multi-hop or agentic setting with a certificate. Set A (multi-hop
AND certified) contains 17 titles; every one is an attack, a survey, or an
incidental use of "formal" or "guarantee". Multi-hop defenses that exist are
empirical: CARE (ACL Findings 2026, adversarial RL for multi-step RAG),
HoG-GRAG (ACL 2026, hop-wise consistency for GraphRAG, no certificate),
Cordon-MAS (2605.26754, information-flow control, "certified claims" informal).
**Open as far as this sweep reaches.**

**The feasibility bound r >= 2f+1.** Not novel, and the sweep made it less so.
arXiv 2607.01280 (programming by example, July 2026) states the same
condition verbatim in another domain: "semantic partition aggregation helps
only when the clean semantics keep a partition vote margin, which often fails
on realistic tasks." Present as the known condition; cite that paper as the
same phenomenon elsewhere; put the contribution in the independent
measurement (H0) and the multi-hop application.

**The runtime reference-free stability certificate.** Standard machinery.
Randomized smoothing certifies at inference without the true label (the
certified radius says the prediction will not change, not that it is right);
RobustRAG's decoding aggregation does the same per token. What is new is the
object: a discrete (relation, slot) decomposition where no reference exists at
deployment and stability is exactly what the composition theorem consumes.

**Retrieved redundancy r_ret on decomposed sub-questions.** Not found. arXiv
2608.13956 (Aug 2026) studies redundancy vs diversity for answer correctness
and finds near-duplicates add nothing while diverse sources help; consequence
for this project: near-duplicates must not count as independent support.

**The bridge-vs-answer asymmetry.** Not found anywhere.

## Must-read before writing (closest titles in the set)

1. **InceptionRAG** (2609.16818, 16 Sep 2026). Attack that fragments a false
   claim across individually harmless passages the LLM combines by multi-hop
   reasoning; proposes **HODOR, "a document isolation-based defense which
   decouples adversarial logical dependencies."** Isolation for multi-hop is
   now in someone else's paper. Mirror image of this thesis (attacker composes
   across passages; we decompose across hops). Read HODOR, position explicitly.
2. **SecureCollaRAG** (2608.04366). Byzantine-tolerant collaborative RAG with
   "formal analysis". Byzantine tolerance is the 2f+1 framing; check what their
   bound covers.
3. **Composable Trust for Language Models** (2607.13149). "Composable" and
   "proven boundary" in a RAG-adjacent title; it is about trust levels between
   sources, not composing certificates across hops. One sentence of
   differentiation.
4. **Lazy Grounding** (2608.30303). Steers search agents with FACTUAL but
   distracting evidence. A bait passage that tells no lies is a stronger
   adversary for E5 than KidnapRAG's; the stability certificate handles it iff
   the votes hold.
5. **Fixed-Set Robustness in PBE** (2607.01280). See above.

Also in set B and worth a paragraph in related work: Architecture Matters
(2605.05632), Deep-Research Agents Can Be Poisoned via UGC (2605.24245),
HAE-GEO (2609.06027), DRNOISE (2607.17291), Evaluating Deep-Search Agents
(2609.06027), the SLOT taxonomy survey (2604.08304, which lists "evaluation for
agentic RAG" as an open direction), Retrieved But Not Reliable survey
(2608.24977).

## Known gaps in this sweep

- KidnapRAG and Stealth Lens citers not fetched. KidnapRAG is two months old,
  so its list is short, but it is exactly where a defense written against it
  would sit. Re-run with `S2_API_KEY` set.
- Abstract-only.
- Papers citing none of the anchors are invisible (e.g. an NN-verification
  group applying compositional bounds to LLM pipelines).
- No Google Scholar, no OpenReview. ICLR 2027 submissions become visible on
  OpenReview around October 2026.
- Five of the relevant papers are from the last ten weeks. The gap is real
  today and is not guaranteed in six months. That argues for a dated arXiv
  preprint establishing the framing as soon as Tier 0 is done.
