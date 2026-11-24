# What is waiting on you, in order

This is the one page the 24 November brief asks for. Everything here is yours or Naman's to do or decide. The agent keeps working on the rest.

| # | What | Who | Time | By when |
|---|---|---|---|---|
| 1 | Rehearse the talk: `slides/btp_endterm_talk.pptx`, 23 slides, about 26 minutes with the speaker notes. If the slot turns out shorter, slides 13, 17 and 19 can be skipped live, and they stay in the deck. | You and Naman | 1 to 2 hours | 27 Nov |
| 2 | Label the census sheet, `docs/judge_validation/census_sheet.csv`, 200 rows each, independently. Instructions are below. | You and Naman | 2 to 3 hours each | 10 Dec |
| 3 | Choose the title: "What Certified RAG Requires of the Retrieval Pipeline" or "Why Certified RAG Needs Independent Evidence". | You | 5 minutes | Any time before 20 Dec |
| 4 | Commit hashes in the prediction tables: keep them in the paper, or move them to supplementary material. | You | 5 minutes | Before 20 Dec |
| 5 | The AI-use statement (draft is in the paper), and whether one of you rewrites the abstract and introduction by hand. | You | 15 minutes to decide, a few hours to rewrite | Before 20 Dec |
| 6 | Which ARR cycle: 4 January 2027 if the 20 December cut line holds, otherwise the next cycle. | You, with the advisor | 15 minutes | Mid-December |
| 7 | Say yes or no to downloading a search engine for the real-engine check: OpenSearch 3.10.0 (about 1.1 GB, artifacts.opensearch.org) and Elasticsearch 9.5.7 (about 840 MB, artifacts.elastic.co), on the cluster only. | You | 1 minute | When convenient |
| 8 | Say yes or no to about $11 of API budget for the closed-pool benchmark (E8). $59.34 of the $500 cap is left. | You | 1 minute | When convenient |
| 9 | Whether to write to RobustRAG's authors about the three places where their released decoding code differs from their paper. The paper describes this neutrally and does not call it a bug. | You | 15 minutes | Before any public version |
| 10 | The advisor's read of the full draft (`docs/paper/acl/main.pdf`). | Prof. Mukherjea | About a week | Send by early December |
| 11 | The submission form on OpenReview, authors' profiles and the final upload. The agent does not submit anything. | You | About an hour | The cycle's deadline |

## The census labels (item 2)

**Why it matters.** The paper estimates how many questions have two or three independent articles in the whole corpus that support the answer. A judge model (Claude Opus 5) decided whether each passage actually states the fact. Until two people check a sample by hand, the paper and the deck have to say "the judge has not been validated", and a reviewer can dismiss the estimate. With your labels we can report the judge's precision and recall with intervals, and score three predictions registered in advance: precision on "yes" of at least 85% (C3-P1), at most 25% of its "no" decisions being ones you call "yes" (C3-P2), and agreement between the two of you of at least 0.70 kappa (C3-P3).

**What to do.**

1. Each of you copies `census_sheet.csv` to your own file, `census_sheet_krishna.csv` or `census_sheet_naman.csv`. Excel or Google Sheets is fine, as long as you save it back as CSV with the same columns.
2. For each row, read the question, the proposed answer and the passage, and write `yes`, `no` or `unsure` in `label_yes_no_unsure`. A question written as `X >> relation` means "what is the relation of X", so `Green >> performer` asks who performed Green.
3. Mark **yes** only when the passage by itself states or directly implies that the proposed answer answers the question. Mark **no** when it doesn't, even if you know the answer is right or the passage merely mentions the entity. Mark **unsure** when you can't tell, and those rows are skipped.
4. Label without looking at the other person's file, without discussing rows, and without any AI tool. Half the rows are ones the judge accepted and half it rejected, shuffled, and the judge's decisions aren't in the sheet.
5. Put both files in `docs/judge_validation/` (or send them to me) and I'll run the scorer: `PYTHONPATH=src .venv-api/bin/python experiments/c3_census_validation.py score docs/judge_validation/census_sheet_krishna.csv docs/judge_validation/census_sheet_naman.csv`.

The older 150-row `sheet.csv` in the same folder is no longer needed.
