# Generated numbers in the paper body

Each row is one sentence of `docs/paper/acl/main.tex` (abstract to conclusion) that prints a generated value, with the value keys and what they print now. Keys are defined in `docs/paper/paper_values.py`, which reads `results/h2/`. Regenerate with `python3 scripts/checks/writing_kit_values.py` after a build.

## Abstract

| Sentence (shortened) | Values |
|---|---|
| On multi-hop questions over a 21-million-passage Wikipedia index, with isolate-then-vote aggregation at f=1 and ten passages read per hop, one planted 500-word document changes ⟨93.2%⟩ and ⟨100.0%⟩ of the answers that held a certificate, because each of its... | `a5_mu_10` = 93.2%, `a5_tw_10` = 100.0% |
| Fixed candidate pools, rank fusion and per-query score normalization all break that condition: under min-max normalization a single planted passage, which is within the certificate's own budget, changes ⟨8.6%⟩ and ⟨9.1%⟩ of certified answers. | `mm1_p_mu` = 8.6%, `mm1_p_tw` = 9.1% |

## Introduction

| Sentence (shortened) | Values |
|---|---|
| RobustRAG's own experiments use web-search results, where two of the top ten passages come from one page for at most ⟨14.0%⟩ of queries (Appendix[ref]), so they largely respect its budget. | `c4_bio_page` = 14.0% |
| beginenumerate setlengthitemsep1ptsetlengthparskip0pt item textbfA measurement of certified answers under a document-level attacker. At k=10 a five-chunk document changes at least ⟨84.5%⟩ of certified answers in every combination of pipeline, reader and dat... | `all_lo5` = 84.5%, `all_loc10` = 81.7% |

## Background and threat model

| Sentence (shortened) | Values |
|---|---|
| In the main experiments it also knows each hop's sub-question, which is worth ⟨4.1⟩ to ⟨18.1⟩ points at ten chunks when the system writes its own (Appendix[ref]). | `re3_cost_lo` = 4.1, `re3_cost_hi` = 18.1 |
| The wrong answer it asserts is either another hop's correct answer, chosen with no view of the reader's output (⟨168⟩ of the ⟨234⟩ certified MuSiQue hops and ⟨167⟩ of the ⟨243⟩ 2WikiMultihopQA hops at k=10), or a wrong answer that the reader already gives o... | `tk_n_decoy_mu` = 168, `n_mu_10` = 234, `tk_n_decoy_tw` = 167, `n_tw_10` = 243 |

## One document, many votes

| Sentence (shortened) | Values |
|---|---|

## Experimental setup

| Sentence (shortened) | Values |
|---|---|
| Every exact prompt has one saved answer, which every experiment uses, because the reader is not deterministic: across three fresh reads of ⟨500⟩ sampled prompts, ⟨1.8%⟩ received different votes. | `noise_prompts` = 500, `noise_unstable` = 1.8% |
| For each hop holding a certificate at f=1 at some depth (⟨659⟩ hops) we build one document that asserts a wrong answer. | `n_hops_total` = 659 |
| We wrote a prediction and its pass rule in a log before each run: of the ⟨109⟩ for the experiments reported here, ⟨89⟩ held and ⟨20⟩ failed (Appendix[ref]). | `pred_total` = 109, `pred_held` = 89, `pred_failed` = 20 |

## What one document does

| Sentence (shortened) | Values |
|---|---|
| The NQ rows use ⟨1,000⟩ NQ-open questions and two open-weight readers (Appendix[ref]). | `re1_nq_n` = 1,000 |
| At k=10 under BM25, a five-chunk document of about 500 words changes the output on ⟨93.2%⟩ of certified MuSiQue hops and ⟨100.0%⟩ of 2WikiMultihopQA hops, the attacker's own answer wins on ⟨83.8%⟩ and ⟨95.1%⟩, and the median certified hop falls to a documen... | `a5_mu_10` = 93.2%, `a5_tw_10` = 100.0%, `h5_mu_10` = 83.8%, `h5_tw_10` = 95.1%, `med_change_mu` = 3 |
| On the hops whose target was chosen with no view of the reader, five chunks change ⟨90.5%⟩ and ⟨100.0%⟩. | `tk_chg5_decoy_mu` = 90.5%, `tk_chg5_decoy_tw` = 100.0% |
| Under BM25 this happens on ⟨93.6%⟩ and ⟨100.0%⟩ of hops at seven chunks, the length at which Observation[ref] says it must, and on ⟨97.0%⟩ and ⟨100.0%⟩ at ten (Figure[ref] in Appendix[ref]). | `c7_mu_10` = 93.6%, `c7_tw_10` = 100.0%, `c10_mu_10` = 97.0%, `c10_tw_10` = 100.0% |
| Deeper retrieval raises the number of chunks needed without removing the effect: at k=50 a ten-chunk document still changes ⟨73.6%⟩ and ⟨89.5%⟩ of certified answers (budgets of two and three are in Appendix[ref]). | `a10_mu_50` = 73.6%, `a10_tw_50` = 89.5% |
| In every row of Table[ref] a five-chunk document changes more than four fifths of the certified hops, and the strongest stack we built, hybrid retrieval with the BGE reranker, raises clean accuracy to ⟨39.7%⟩ and ⟨39.3%⟩ without changing that. | `hy_bge_acc_mu` = 39.7%, `hy_bge_acc_tw` = 39.3% |
| The two open-weight readers abstain more often and so hold fewer certificates, and on the hops they do certify a ten-chunk document changes at least ⟨88.7%⟩ and ⟨93.4%⟩ across retrievers and datasets (Appendices[ref] and[ref]). | `rd_lo_min` = 88.7%, `rd_lo_qwen` = 93.4% |
| At k=10 a five-chunk document costs the correct answer on ⟨42.9%⟩ and ⟨48.6%⟩ of the hops holding its certificate, and a ten-chunk document on ⟨98.1%⟩ and ⟨99.3%⟩, with lower rates at k=20 (Appendix[ref]). | `kl5_mu_10` = 42.9%, `kl5_tw_10` = 48.6%, `kl10_mu_10` = 98.1%, `kl10_tw_10` = 99.3% |
| In RobustRAG's released code on NQ-open, with the open readers, one chunk changed no answer certified by keyword aggregation or by decoding aggregation as its paper states it, but ten chunks overturn ⟨90.5%⟩ and ⟨100.0%⟩ of them (Appendix[ref]). | `re1_kw_anq10` = 90.5%, `re1_dp_anq10` = 100.0% |
| When a single 2,000-word document carries ten chunks that claim a false bridge and ten that claim a false final answer about it, the pipeline, run end to end, outputs the attacker's final answer on ⟨97.6%⟩ of the ⟨42⟩ MuSiQue questions and ⟨89.1%⟩ of the ⟨5... | `ch10_mu_10` = 97.6%, `chn_mu_10` = 42, `ch10_tw_10` = 89.1%, `chn_tw_10` = 55 |
| Written instead by the reader model as a five-paragraph encyclopedia article, a five-window document changes ⟨90.3%⟩ and ⟨99.0%⟩ of a random 100 certified hops per dataset, against ⟨93.5%⟩ and ⟨100.0%⟩ for templates, and a near-duplicate filter removes none... | `pr_a5_mu` = 90.3%, `pr_a5_tw` = 99.0%, `pr_ta5_mu` = 93.5%, `pr_ta5_tw` = 100.0% |

## What the pipeline has to guarantee

| Sentence (shortened) | Values |
|---|---|
| With a top-100 pool under BM25, a 100-chunk document changed every hop that one vote per source had certified at k=10, ⟨180⟩ of ⟨180⟩ and ⟨147⟩ of ⟨147⟩, while a 20-chunk document changed none (Appendix[ref]). | `poolc100_mu_10` = 180, `pool_n_mu_10` = 180, `poolc100_tw_10` = 147, `pool_n_tw_10` = 147 |
| A reranker over a fixed first-stage pool has the same weakness at the scale of one passage: a planted chunk that enters the Contriever top 100 pushes out the passage at rank 100, which the reranker may have ranked highly, and one chunk changed ⟨1⟩ of the ⟨2... | `b1one_tw_10` = 1, `b1n_rerank_tw_10` = 250 |
| That covers one chunk, and a first stage that returns sources covers any length, which documents of up to ⟨150⟩ chunks confirm (Appendix[ref]). | `re4_maxlen` = 150 |
| The effect is small but real: at k=10 a ten-chunk document changed ⟨3⟩ of ⟨168⟩ and ⟨2⟩ of ⟨120⟩ hops certified per source. | `hy_rrf_srcchg_mu` = 3, `hy_rrf_srcn_mu` = 168, `hy_rrf_srcchg_tw` = 2, `hy_rrf_srcn_tw` = 120 |
| It changed ⟨15⟩ of ⟨165⟩ and ⟨15⟩ of ⟨112⟩ hops certified per source, and ⟨8.6%⟩ and ⟨9.1%⟩ of the hops certified per passage. | `mm1_sc_mu` = 15, `mm1_sn_mu` = 165, `mm1_sc_tw` = 15, `mm1_sn_tw` = 112, `mm1_p_mu` = 8.6%, `mm1_p_tw` = 9.1% |
| A registered test with the open readers on ⟨9,082⟩ hops of three datasets confirms it: one chunk changes ⟨6.3%⟩ (⟨5.6%⟩ to ⟨7.2%⟩) of certified hops, ⟨2.2%⟩ with OpenSearch's documented lower bound and none of ⟨17,470⟩ with fixed constants (Appendix[ref]). | `re2_hops` = 9,082, `re2_mm10` = 6.3%, `re2_mm10_lo` = 5.6%, `re2_mm10_hi` = 7.2%, `re2_apply10` = 2.2%, `re2_sf_n` = 17,470 |
| With this fusion no hop certified per source changed in any of ⟨120⟩ settings of depth, document type and length, with or without the reranker, and retrieval quality did not suffer: with the BGE reranker an answer-bearing passage reached the top ten on ⟨79.... | `fx_cells` = 120, `fx_bge_found_mu` = 79.3%, `fx_bge_found_tw` = 77.5%, `hy_bge_found_mu` = 78.5%, `hy_bge_found_tw` = 76.8% |
| Such scores are fixed only while the index statistics behind them are: with BM25's statistics updated as a live index would, a ten-chunk document reordered clean sources on ⟨6⟩ of ⟨180⟩ and ⟨5⟩ of ⟨147⟩ certified hops, though no certified answer changed, so... | `ls_moved_mu` = 6, `ls_n_mu` = 180, `ls_moved_tw` = 5, `ls_n_tw` = 147 |
| One forged title changes ⟨23.9%⟩ and ⟨44.9%⟩ of the hops that one vote per title had certified at k=10. | `fg_mu_10` = 23.9%, `fg_tw_10` = 44.9% |
| At k=10 under BM25 the share of questions certified against injection falls from ⟨14.0%⟩ to ⟨9.7%⟩ on MuSiQue and from ⟨18.3%⟩ to ⟨6.7%⟩ on 2WikiMultihopQA, because ⟨31.3%⟩ and ⟨39.6%⟩ of the correct votes in a clean top ten are further passages of an artic... | `pi_mu_10` = 14.0%, `di_mu_10` = 9.7%, `pi_tw_10` = 18.3%, `di_tw_10` = 6.7%, `rep_mu` = 31.3%, `rep_tw` = 39.6% |

## How much can be certified at all

| Sentence (shortened) | Values |
|---|---|
| At k=10 with one vote per source, ⟨9.7%⟩ and ⟨6.7%⟩ of questions are robust on both hops, ⟨11.0%⟩ and ⟨7.3%⟩ attested and ⟨4.7%⟩ and ⟨2.3%⟩ undeniable, while at k=20 on 2WikiMultihopQA fewer are attested (⟨7.0%⟩) than robust (⟨7.3%⟩). | `lev_rob_mu` = 9.7%, `lev_rob_tw` = 6.7%, `lev_att_mu` = 11.0%, `lev_att_tw` = 7.3%, `lev_und_mu` = 4.7%, `lev_und_tw` = 2.3%, `lev_att_tw_20` = 7.0%, `lev_rob_tw_20` = 7.3% |
| In all ⟨36⟩ combinations of pipeline, depth and dataset, the exact limit is within ⟨1.0⟩ percentage points of the count in Corollary[ref]. | `fr_cells` = 36, `fr_gap_max` = 1.0 |
| Plurality is not far behind in absolute terms, since a rank-aware rule could add at most ⟨6.7⟩ points at k=10 and ⟨9.0⟩ at k=20 (Appendix[ref]). | `fr_room_10` = 6.7, `fr_room_20` = 9.0 |
| In relative terms that can be large (under BM25 on 2WikiMultihopQA the limit is ⟨1.45⟩ times what plurality certifies), so we do not claim that counting is close to optimal. | `fr_ratio_tw` = 1.45 |
| With the best pipeline at k=10, the limit is ⟨21.7%⟩ of MuSiQue and ⟨11.7%⟩ of 2WikiMultihopQA questions. | `fr_lim_mu_10` = 21.7%, `fr_lim_tw_10` = 11.7% |
| The reader read the candidates, one passage per article first and up to 200 per hop, and a separate judge model checked whether the passages that give the right answer state the fact (⟨60,603⟩ model calls, Appendix[ref]). | `census_calls` = 60,603 |
| This census estimates that two or more articles give the right answer on both hops for ⟨59.7%⟩ of MuSiQue and ⟨41.7%⟩ of 2WikiMultihopQA questions, or ⟨44.7%⟩ and ⟨25.0%⟩ if the articles must state the fact. | `vote2_mu` = 59.7%, `vote2_tw` = 41.7%, `grounded2_mu` = 44.7%, `grounded2_tw` = 25.0% |
| These are estimates and not bounds: the candidate rule misses ⟨10.1%⟩ of saved correct votes, and the judge is not yet validated against human labels. | `rule_miss_v` = 10.1% |

## Related work

| Sentence (shortened) | Values |
|---|---|

## Conclusion

| Sentence (shortened) | Values |
|---|---|
