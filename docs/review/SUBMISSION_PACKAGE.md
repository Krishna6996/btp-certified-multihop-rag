# Submission package (item 4 of the brief's "ready" list)

Prepared for Krishna. Nothing here has been uploaded or submitted; the submission, the OpenReview form and any public release are Krishna's steps.

## 1. Anonymized supplementary material

`python3 scripts/make_supplement.py` builds `runs/supplement/one_document_many_votes.zip` locally (git ignores `runs/`). It copies the library (`src/btp`), every experiment and check script, the tests, the paper's generation scripts and LaTeX source, the result summaries (`results/h2`), the research log and the errata, replaces names, institution, cluster, project codes, user ids and e-mail with placeholders, and refuses to finish if any identifying string remains. On 24 November, late, it held 467 files (5.9 MB, 1.4 MB zipped) and passed the check.

- **Cached reader outputs** (44 files, about 119 MB) are listed in the archive's `MANIFEST.json` and added with `--with-outputs`. Check the call's size limit for supplementary software and data before adding them.
- **Prompts** are inside the experiment scripts and RobustRAG's template, which is pinned by hash and not redistributed (the release has no licence file); the supplement says where to get it.
- **Seeds**: every sampling step uses a fixed seed written in its script (for example `SEED = 20261124`), and every prediction's commit is in the predictions tables.
- **Not included**: the planted prose documents (false statements about real people, see Ethics), RobustRAG's code, the Wikipedia index (public, DPR release), and model weights.

## 2. One command per table and figure

All tables and figures are rebuilt by `slides/.venv-qa/bin/python docs/paper/build_main.py` from `results/h2/`. The experiment behind each, with the command that produced its result file:

| Paper item | Result file | Produced by | Log entry |
|---|---|---|---|
| Table 2, nine pipelines | `b1c_*.json`, `b1e_fusion.json`, `t4_one_document.json`, `b1_retrieval_quality.json`, `b2_open_readers.json` | `experiments/b1c_hybrid.py`, `b1e_score_fusion.py`, `t4_one_document.py`, `b2_open_reader.py` | B1c, B1e, T4, B2 RESULT entries |
| Figure 2, attack curves | `t4_one_document.json` | `experiments/t4_one_document.py analyze` | T4-RESULT |
| Table 3, exact limit | `n1_frontier.json` | `experiments/n1_frontier.py` | N1F and N1F-EXT RESULT |
| Released aggregators | `re1_released.json` | `experiments/re1_released_defenses.py` | RE1-RESULT, RE1-A02-RESULT |
| One chunk at scale | `re2_one_chunk.json` | `experiments/re2_one_chunk.py` | RE2-RESULT |
| Larger sample, margins | `re5_sample_attack.json` | `experiments/re5_sample_attack.py` | RE5-RESULT |
| Reranking over sources | `re4_source_pool.json` | `experiments/re4_source_pool.py` | RE4-RESULT |
| A realistic attacker | `re3_realistic_attacker.json` | `experiments/re3_realistic_attacker.py` | RE3-RESULT |
| Closed paragraph pools | `b1f_closed_pool.json` | `experiments/b1f_closed_pool.py` | B1f-RESULT |
| Census | `t2_census.json` | `experiments/t2_census_read.py` | T2-RESULT |
| Common defenses | `b6_defenses.json`, `b6_neardup_survivors.json` | `experiments/b6_defenses.py`, `scripts/checks/b6_neardup_survivors.py` | B6-RESULT, B6-NOTE |
| Near-copies against the filter (Table 33) | `nd_near_copy.json` | `experiments/nd_near_copy.py analyze` (reads with `read`) | ND-RESULT, ND-NOTE |
| Live statistics as an attack (Table 28) | `lsa_live_stats_attack.json` | `experiments/lsa_live_stats_attack.py fetch`, then `analyze` | LSA-RESULT |
| Planted-answer check (pending labels) | `pa_planted_check.json` once labelled | `experiments/pa_planted_sheet.py score` | PA-PREREG |
| Predictions tables | `re_predictions.json`, `prediction_commits.json` | `scripts/checks/score_re_predictions.py`, `scripts/prediction_commits.py` | every PREREG entry |

## 3. Cost

- **API** (Claude, all experiments since September): the per-experiment ledgers under `runs/*/spend.jsonl` sum to $448.02 on 24 November, and the log's running total is $451.56; the Console's billing page is the authoritative figure. The largest items, by ledger: W1 on 2WikiMultihopQA ($74.98), N8 deeper chains ($45.75), the H2 judge runs ($43.20 and $2.88), H3 ($38.92 and $33.26), E5 ($29.45), the T2 census ($29.01), N5 whole questions ($24.87), H4 depth ($23.09), the B1 dense reads ($18.44) and the B1f closed pools ($10.90). Since then: the near-copy reads ($1.14) and the live-statistics reads ($0.03).
- **GPU** on the shared allocation, from the scheduler's records as logged: RE1 18.5, RE2 17.4, RE3 3.95, RE1 at alpha 0.2 2.05, RE5 1.7, RE4 0.21, RE6 7.5, RR 3.0, RE2E 2.27, DV 0.06 GPU-hours. HN ran on a laptop CPU.

## 4. Responsible NLP checklist: draft answers

Check each against the checklist as ARR publishes it for the cycle; the section names refer to `main.tex`.

- **A1 Limitations**: Yes, section "Limitations".
- **A2 Risks**: Yes. The attack is described with the conditions for its repair, nothing was written to a live index, and the prose documents are not released (section "Ethical considerations").
- **B Artifacts used**: MuSiQue, 2WikiMultihopQA, NQ-open, the DPR Wikipedia passages, RobustRAG's released code and data, Contriever, MiniLM and BGE rerankers, Ministral 3 8B and Qwen3 8B (Section 4 and appendices).
- **B2 Licences**, read from each official page on 24 November 2026 (our use is non-commercial research in every case, which every licence below permits):

  | Artifact | Licence as stated | Restriction | Where |
  |---|---|---|---|
  | MuSiQue | CC BY 4.0 | none | github.com/StonyBrookNLP/musique |
  | 2WikiMultihopQA | Apache-2.0 | none | github.com/Alab-NII/2wikimultihop |
  | NQ-open | CC BY-SA 3.0 | share-alike | natural-questions repository, nq_open README |
  | DPR code; psgs_w100 passages | CC BY-NC 4.0 (code); no separate licence stated for the passages, which are Wikipedia text (CC BY-SA) | non-commercial (code) | github.com/facebookresearch/DPR |
  | MS MARCO (MiniLM's training data) | terms of use, no licence name | non-commercial research only | microsoft.github.io/msmarco |
  | RealTime QA (RobustRAG's files) | no licence stated | | github.com/realtimeqa/realtimeqa_public |
  | Contriever (`facebook/contriever`) | code CC BY-NC 4.0; the model card states no licence | non-commercial (code) | github.com/facebookresearch/contriever |
  | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Apache-2.0 | none | Hugging Face card |
  | `BAAI/bge-reranker-v2-m3` | Apache-2.0 | none | Hugging Face card |
  | `mistralai/Ministral-3-8B-Instruct-2512` | Apache-2.0 | do not infringe third-party rights | Hugging Face card |
  | `Qwen/Qwen3-8B` | Apache-2.0 | none | Hugging Face card |
  | RobustRAG code | no licence file | | github.com/inspire-group/RobustRAG |
  | OpenSearch 3.10.0 | Apache-2.0 | none | github.com/opensearch-project/OpenSearch |
  | Elasticsearch 9.5.7 | AGPL-3.0, SSPL v1 or Elastic License 2.0, at the user's choice | per the chosen licence; no paid feature was used | elastic/elasticsearch LICENSE.txt |
  | FAISS 1.9 | MIT | none | github.com/facebookresearch/faiss |

  Answer for the items without a licence (RobustRAG's code, RealTime QA, Contriever's weights): used unmodified for research, not redistributed; the supplement says where to get them.
- **B3 Intended use**: research on certified defenses, consistent with each artifact's terms.
- **B4 Personal information**: the planted documents assert false answers about real entities; they are not released.
- **B5 and B6 Documentation and statistics of data**: questions, splits and counts in Section 4 and the denominators appendix.
- **C1 Models and compute**: reader models and sizes in Section 4; GPU-hours in section 3 above; API spend likewise.
- **C2 Experimental setup**: depths, budgets, chunk length, decoding (greedy for open readers, low effort for Claude) in Section 4 and appendices.
- **C3 Descriptive statistics**: Wilson 95% intervals throughout; question-level bootstrap in the larger-sample appendix; every prediction registered before its run.
- **C4 Packages**: SQLite FTS5 BM25, PyTorch and Transformers versions are in the supplement's environment notes.
- **D Human annotators**: the census validation labels are made by two members of the project, unpaid, with the instructions in `docs/judge_validation/README.md` (add an appendix line once the labels exist). Word this to match the final author list: if one labeller is not an author, say so.
- **E AI assistants**: Yes, section "Use of AI assistants" (decision 3 in `FOR_KRISHNA.md`).

## 5. Suggested entries for the ARR form

- **Area**: choose from the cycle's list; the closest fits are the area for information retrieval and question answering, and the one for safety, security or robustness of language models.
- **Keywords**: retrieval-augmented generation; certified robustness; corpus poisoning; multi-hop question answering; hybrid retrieval; score normalization; evidence aggregation.
- **One-sentence summary**: Certified RAG defenses count the attacker's budget in retrieved passages, but one planted document cut into chunks overturns nearly every certified answer, and an exact certificate that counts sources holds only when the retrieval pipeline keeps clean passages in order and identities unforgeable, within a limit set by how much independent evidence the corpus holds.
