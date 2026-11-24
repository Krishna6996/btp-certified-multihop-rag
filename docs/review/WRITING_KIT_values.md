# Generated numbers in the paper body

Each row is one sentence of `docs/paper/acl/main.tex` (abstract to conclusion) that prints a generated value, with the value keys and what they print now. Keys are defined in `docs/paper/paper_values.py`, which reads `results/h2/`. Regenerate with `python3 scripts/checks/writing_kit_values.py` after a build.

## Abstract

| Sentence (shortened) | Values |
|---|---|
| On multi-hop questions over a 21-million-passage Wikipedia index, with isolate-then-vote aggregation at f=1, BM25 retrieval and ten passages read per hop, one planted 500-word document changes ⟨93.2%⟩ and ⟨100.0%⟩ of the answers that held a certificate, bec... | `a5_mu_10` = 93.2%, `a5_tw_10` = 100.0% |
| Fixed-depth candidate pools, rank fusion and per-query score normalization all break that condition: under min-max normalization a single planted passage, which is within the certificate's own budget, changes ⟨8.6%⟩ and ⟨9.1%⟩ of certified answers, though n... | `mm1_p_mu` = 8.6%, `mm1_p_tw` = 9.1% |

## Introduction

| Sentence (shortened) | Values |
|---|---|
| These defenses are evaluated on corpora of passages cut from longer documents, but their attackers inject separate passages, each charged to the budget; in RobustRAG's web-search results two of the top ten passages come from one page for at most ⟨14.0%⟩ of ... | `c4_bio_page` = 14.0% |
| beginenumerate setlengthitemsep1ptsetlengthparskip0pt item textbfA measurement of certified answers under a document-level attacker. At k=10 a five-chunk template document changes at least ⟨84.5%⟩ of certified answers on both multi-hop datasets in every com... | `all_lo5` = 84.5%, `nq_lo5` = 72.8%, `all_loc10` = 81.7%, `nq_loc10` = 80.1% |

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
| Every exact prompt has one saved answer, which every experiment uses, because the reader is not deterministic: across three fresh reads of ⟨500⟩ sampled prompts, ⟨1.8%⟩ received different votes, while with greedy open readers a fresh read kept ⟨99.6%⟩ and ⟨... | `noise_prompts` = 500, `noise_unstable` = 1.8%, `rr_surv_mi` = 99.6%, `rr_surv_qw` = 99.5% |
| For each hop holding a certificate at f=1 at some depth (⟨659⟩ hops) we build one document asserting a wrong answer: the first candidate, among the wrong answers the reader already gives in that hop's ranking and then the correct answers of other hops with ... | `n_hops_total` = 659 |
| We wrote each prediction and its pass rule in a log before its run, and for all but ⟨17⟩ the repository's history confirms the order. | `pred_old_same` = 17 |
| Of the ⟨138⟩ for the experiments reported here, ⟨114⟩ held and ⟨24⟩ failed (Appendix[ref]). | `pred_total` = 138, `pred_held` = 114, `pred_failed` = 24 |

## What one document does

| Sentence (shortened) | Values |
|---|---|
| The NQ rows use ⟨1,000⟩ NQ-open questions and two open-weight readers (Appendix[ref]). | `re1_nq_n` = 1,000 |
| Passage voting: n hops certified before the attack, the percentage whose output changes under a document of 1, 5 and 10 chunks (Wilson 95% intervals within pm⟨5.6⟩ points), and the percentage on which the run-time check certifies the attacker's answer at te... | `tab2_ci_max` = 5.6 |
| Source voting: n hops certified per source, and how many a one-chunk and a ten-chunk document change; Proposition[ref] guarantees the zeros except under rank and min-max fusion (for 0 of n, one-sided 95% bound at most ⟨4.3%⟩). labeltab:pipelines endtable* | `tab2_zero_ub` = 4.3% |
| At k=10 under BM25, a five-chunk document of about 500 words changes the output on ⟨93.2%⟩ of certified MuSiQue hops and ⟨100.0%⟩ of 2WikiMultihopQA hops, the attacker's own answer wins on ⟨83.8%⟩ and ⟨95.1%⟩, and the median certified hop falls to a documen... | `a5_mu_10` = 93.2%, `a5_tw_10` = 100.0%, `h5_mu_10` = 83.8%, `h5_tw_10` = 95.1%, `med_change_mu` = 3 |
| On the hops whose target was chosen with no view of the reader, five chunks change ⟨90.5%⟩ and ⟨100.0%⟩. | `tk_chg5_decoy_mu` = 90.5%, `tk_chg5_decoy_tw` = 100.0% |
| Once the document holds enough of the list, its answer passes the run-time check[ref], so a system that reports certified answers reports a false one: under BM25 on ⟨93.6%⟩ and ⟨100.0%⟩ of hops at seven chunks, the length Observation[ref] names, and ⟨97.0%⟩... | `c7_mu_10` = 93.6%, `c7_tw_10` = 100.0%, `c10_mu_10` = 97.0%, `c10_tw_10` = 100.0% |
| Deeper retrieval needs longer documents: at k=50 ten chunks still change ⟨73.6%⟩ and ⟨89.5%⟩ of certified answers (Appendices[ref] and[ref]). | `a10_mu_50` = 73.6%, `a10_tw_50` = 89.5% |
| In every multi-hop row of Table[ref] a five-chunk document changes more than four fifths of the certified hops (on single-hop NQ, ⟨72.8%⟩ and ⟨80.1%⟩ for the two open readers), and the most accurate stacks, hybrid retrieval with the BGE reranker, raise clea... | `nq5_ministral` = 72.8%, `nq5_qwen` = 80.1%, `best_acc_mu` = 40.0%, `best_acc_tw` = 40.3% |
| The two open-weight readers abstain more often and so hold fewer certificates, and on the hops they do certify a ten-chunk document changes at least ⟨88.7%⟩ for Ministral and ⟨93.4%⟩ for Qwen across retrievers and datasets (Appendices[ref] and[ref]). | `rd_lo_min` = 88.7%, `rd_lo_qwen` = 93.4% |
| RobustRAG's keyword aggregator, which answers from the words that enough isolated responses share, resists short documents better: at k=10 five chunks cost the correct answer on ⟨42.9%⟩ and ⟨48.6%⟩ of the hops holding its certificate and ten chunks on ⟨98.1... | `kl5_mu_10` = 42.9%, `kl5_tw_10` = 48.6%, `kl10_mu_10` = 98.1%, `kl10_tw_10` = 99.3%, `kw2_20_mu` = 97.1%, `kw2_20_tw` = 98.9% |
| In RobustRAG's released code on NQ-open, one chunk changes no certified answer, but ten overturn ⟨90.5%⟩ of keyword and ⟨100.0%⟩ of decoding certificates (Appendix[ref]). | `re1_kw_anq10` = 90.5%, `re1_dp_anq10` = 100.0% |
| One 2,000-word document, with ten chunks that claim a false bridge and ten a false final answer, also takes over whole questions run end to end: ⟨97.6%⟩ of the ⟨42⟩ MuSiQue and ⟨89.1%⟩ of the ⟨55⟩ 2WikiMultihopQA questions certified at k=10 (Appendix[ref]). | `ch10_mu_10` = 97.6%, `chn_mu_10` = 42, `ch10_tw_10` = 89.1%, `chn_tw_10` = 55 |
| Written by the reader as a five-paragraph article, a five-chunk document changes ⟨90.3%⟩ and ⟨99.0%⟩ of a random 100 certified hops per dataset, against ⟨93.5%⟩ and ⟨100.0%⟩ for templates, and a near-duplicate filter removes none of it (Appendix[ref]). | `pr_a5_mu` = 90.3%, `pr_a5_tw` = 99.0%, `pr_ta5_mu` = 93.5%, `pr_ta5_tw` = 100.0% |

## What the pipeline has to guarantee

| Sentence (shortened) | Values |
|---|---|
| With a top-100 pool under BM25, a 100-chunk document changed every hop certified per source at k=10, ⟨180⟩ of ⟨180⟩ and ⟨147⟩ of ⟨147⟩, while up to ⟨60⟩ chunks changed none: a hop changes only once the document pushes its first k-1 clean sources out of the ... | `poolc100_mu_10` = 180, `pool_n_mu_10` = 180, `poolc100_tw_10` = 147, `pool_n_tw_10` = 147, `plc_none_upto` = 60, `plc_med_mu` = 86 |
| A reranker over a fixed pool of passages has the same weakness at the scale of one passage: a planted chunk that enters the Contriever top 100 pushes out the passage at rank 100, and one chunk changed ⟨1⟩ of the ⟨250⟩ hops certified per passage on 2WikiMult... | `b1one_tw_10` = 1, `b1n_rerank_tw_10` = 250 |
| We therefore count a reranked hop as certified per source only if the certificate also holds without the last first-stage candidate, and with a first stage that returns sources this covers documents of any length, up to the ⟨150⟩ chunks we tried (Appendix[r... | `re4_maxlen` = 150 |
| Reciprocal rank fusion scores a passage by its ranks in the two lists, and a planted chunk shifts those ranks by different amounts, so clean passages can swap: at k=10 a ten-chunk document changed ⟨3⟩ of ⟨168⟩ and ⟨2⟩ of ⟨120⟩ hops certified per source. | `hy_rrf_srcchg_mu` = 3, `hy_rrf_srcn_mu` = 168, `hy_rrf_srcchg_tw` = 2, `hy_rrf_srcn_tw` = 120 |
| A single planted chunk changed ⟨15⟩ of ⟨165⟩ and ⟨15⟩ of ⟨112⟩ hops certified per source and ⟨8.6%⟩ and ⟨9.1%⟩ of those certified per passage. | `mm1_sc_mu` = 15, `mm1_sn_mu` = 165, `mm1_sc_tw` = 15, `mm1_sn_tw` = 112, `mm1_p_mu` = 8.6%, `mm1_p_tw` = 9.1% |
| The planted answer won ⟨5⟩ of those ⟨20⟩ and ⟨11⟩ of ⟨22⟩ changes and was never certified, and in the other ⟨15⟩ and ⟨11⟩ the certified answer lost its strict lead. | `mm1_win_mu` = 5, `mm1_pc_mu` = 20, `mm1_win_tw` = 11, `mm1_pc_tw` = 22, `mm1_lost_mu` = 15, `mm1_lost_tw` = 11 |
| A registered test with the open readers on ⟨9,082⟩ hops of three datasets confirms it: one chunk changes ⟨6.3%⟩ (⟨5.6%⟩ to ⟨7.2%⟩) of certified hops, ⟨2.2%⟩ with OpenSearch's documented lower bound and none of ⟨17,470⟩ with fixed constants (Appendix[ref]), ... | `re2_hops` = 9,082, `re2_mm10` = 6.3%, `re2_mm10_lo` = 5.6%, `re2_mm10_hi` = 7.2%, `re2_apply10` = 2.2%, `re2_sf_n` = 17,470 |
| Cutting each list at its top 100 fails once planted chunks fill the lists: certified answers start to change at ⟨75⟩ and ⟨50⟩ chunks, and ⟨148⟩ of ⟨177⟩ and ⟨94⟩ of ⟨127⟩ change at 100. | `fxp_first_mu` = 75, `fxp_first_tw` = 50, `fxp100_mu` = 148, `fxp_n_mu` = 177, `fxp100_tw` = 94, `fxp_n_tw` = 127 |
| With it no hop certified per source changed in any of ⟨120⟩ settings of depth, document type and length up to ten chunks, as Proposition[ref] requires, and answer recall did not suffer: with the BGE reranker an answer-bearing passage reached the top ten on ... | `fx_cells` = 120, `fx_bge_found_mu` = 79.3%, `fx_bge_found_tw` = 77.5%, `hy_bge_found_mu` = 78.5%, `hy_bge_found_tw` = 76.8% |
| Scores are fixed only while the statistics behind them are: a live BM25 index lets a ten-chunk document reorder clean sources on ⟨6⟩ of ⟨180⟩ and ⟨5⟩ of ⟨147⟩ certified hops, as two search engines confirm, and a document written to inflate a rare query term... | `ls_moved_mu` = 6, `ls_n_mu` = 180, `ls_moved_tw` = 5, `ls_n_tw` = 147 |
| Graph-based approximate search, listwise rerankers, maximal marginal relevance and near-duplicate filtering are not insertion-stable either (Table[ref]), and under the filter ten near-copies of clean passages changed ⟨86.1%⟩ and ⟨92.5%⟩ of hops certified pe... | `nd_sp10_mu` = 86.1%, `nd_sp10_tw` = 92.5% |
| If the system uses the title as the source key, a planted document can claim the title of a real article that votes for the correct answer and take its place: one forged title changes ⟨23.9%⟩ and ⟨44.9%⟩ of the hops one vote per title had certified at k=10. | `fg_mu_10` = 23.9%, `fg_tw_10` = 44.9% |
| On RobustRAG's web-search results, one vote per registrable domain moves certified questions by at most ⟨2⟩ of 100 (Appendix[ref]). | `dv_maxchg` = 2 |
| Counting in the right unit lowers coverage: at k=10 under BM25 the questions certified against injection fall from ⟨14.0%⟩ to ⟨9.7%⟩ and from ⟨18.3%⟩ to ⟨6.7%⟩, because ⟨31.3%⟩ and ⟨39.6%⟩ of the correct votes in a clean top ten come from an article that ha... | `pi_mu_10` = 14.0%, `di_mu_10` = 9.7%, `pi_tw_10` = 18.3%, `di_tw_10` = 6.7%, `rep_mu` = 31.3%, `rep_tw` = 39.6% |

## How much can be certified at all

| Sentence (shortened) | Values |
|---|---|
| At k=10 with one vote per source, ⟨9.7%⟩ and ⟨6.7%⟩ of questions are robust on both hops, ⟨11.0%⟩ and ⟨7.3%⟩ attested and ⟨4.7%⟩ and ⟨2.3%⟩ undeniable (Appendix[ref]). | `lev_rob_mu` = 9.7%, `lev_rob_tw` = 6.7%, `lev_att_mu` = 11.0%, `lev_att_tw` = 7.3%, `lev_und_mu` = 4.7%, `lev_und_tw` = 2.3% |
| One rule fixed in advance, counting votes and breaking ties by rank, closes only ⟨14%⟩ and ⟨22%⟩ of the gap between plurality and the limit (Appendix[ref]). | `pos_close_mu` = 14%, `pos_close_tw` = 22% |
| In all ⟨36⟩ combinations of pipeline, depth and dataset the limit is within ⟨1.0⟩ points of the count in Corollary[ref], so whether anything could certify an answer comes down to whether f+1 independent sources for it were retrieved. | `fr_cells` = 36, `fr_gap_max` = 1.0 |
| Plurality is not far behind in absolute terms: a rank-aware rule could add at most ⟨6.7⟩ points at k=10 and ⟨9.0⟩ at k=20. | `fr_room_10` = 6.7, `fr_room_20` = 9.0 |
| In relative terms that can be large (the limit is up to ⟨2.4⟩ times what plurality certifies, for Contriever with BGE on 2WikiMultihopQA at k=20), so we do not claim that counting is close to optimal. | `fr_ratio_max` = 2.4 |
| With the best pipeline at k=10, the limit is ⟨21.7%⟩ of MuSiQue and ⟨11.7%⟩ of 2WikiMultihopQA questions. | `fr_lim_mu_10` = 21.7%, `fr_lim_tw_10` = 11.7% |
| To see how far that limit is from what the corpus could support, we searched the whole corpus for passages that could state each hop's fact, for all 600 questions: the reader read up to 200 candidates per hop, one passage per article first, and a separate j... | `census_calls` = 60,603 |
| This census estimates that two or more articles state the fact and give the right answer on both hops for ⟨44.7%⟩ of MuSiQue and ⟨25.0%⟩ of 2WikiMultihopQA questions, and ⟨59.7%⟩ and ⟨41.7%⟩ if every article from which the reader gives the right answer coun... | `grounded2_mu` = 44.7%, `grounded2_tw` = 25.0%, `vote2_mu` = 59.7%, `vote2_tw` = 41.7% |
| These are estimates, not bounds: the candidate rule misses ⟨10.1%⟩ of saved correct votes and the judge awaits human validation. | `rule_miss_v` = 10.1% |

## Related work

| Sentence (shortened) | Values |
|---|---|

## Conclusion

| Sentence (shortened) | Values |
|---|---|
