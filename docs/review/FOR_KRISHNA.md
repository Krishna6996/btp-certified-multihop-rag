# What is waiting on you, in order

Updated 24 November, late, after the second pair of blind reviews (`RESPONSE_TO_BLIND_REVIEWS_2.md`). The paper changed in several places a careful reader should check before the advisor sees it: the abstract, contribution 1, Section 6 (the fusion repair now needs an exact top k), Corollary 3 (now needs a free answer label) and the Limitations.

This is the one page the 24 November brief asks for. Everything here is yours or Naman's to do or decide. The agent keeps working on the rest.

| # | What | Who | Time | By when |
|---|---|---|---|---|
| 1 | Rehearse the talk: `slides/btp_endterm_talk.pptx`, 23 slides, about 26 minutes with the speaker notes. If the slot turns out shorter, slides 13, 17 and 19 can be skipped live, and they stay in the deck. | You and Naman | 1 to 2 hours | 27 Nov |
| 2 | Label the census sheet, `docs/judge_validation/census_sheet.csv`, 200 rows each, independently. Instructions are below. Both blind reviews also ask for a human check that the planted answers are really wrong: that is `planted_sheet.csv` in the same folder, 100 rows, about 30 minutes each, instructions in its README (recommended, registered as PA-PREREG). | You and Naman | 2 to 3 hours each, plus 30 minutes | 10 Dec |
| 3 | Choose the title: "What Certified RAG Requires of the Retrieval Pipeline" or "Why Certified RAG Needs Independent Evidence". | You | 5 minutes | Any time before 20 Dec |
| 4 | Commit hashes in the prediction tables: keep them in the paper, or move them to supplementary material. | You | 5 minutes | Before 20 Dec |
| 5 | The AI-use statement (draft is in the paper), and whether one of you rewrites the abstract and introduction by hand. | You | 15 minutes to decide, a few hours to rewrite | Before 20 Dec |
| 6 | Which ARR cycle: 4 January 2027 if the 20 December cut line holds, otherwise the next cycle. | You, with the advisor | 15 minutes | Mid-December |
| 7 | Done: the engine check ran (RE2E, all six predictions held; new appendix on production search engines). Optional now: yes or no to Elasticsearch's free 30-day trial licence on the cluster copy, which would add Elasticsearch's own rank-fusion and linear retrievers. OpenSearch already shows the same failures, so the paper does not need it. It means accepting Elastic's trial terms; no account, no payment, nothing leaves the cluster. | You | 1 minute | When convenient |
| 8 | Done: the closed-pool benchmark ran for $10.90. About $48 of the $500 cap is left by the ledgers; the Console's billing page is the authoritative figure (I could not open it). | You | 1 minute | When convenient |
| 9 | Whether to write to RobustRAG's authors about the three places where their released decoding code differs from their paper. The paper describes this neutrally and does not call it a bug. | You | 15 minutes | Before any public version |
| 10 | The advisor's read of the full draft (`docs/paper/acl/main.pdf`). | Prof. Mukherjea | About a week | Send by early December |
| 11 | The submission form on OpenReview, authors' profiles and the final upload. The agent does not submit anything. | You | About an hour | The cycle's deadline |
| 12 | **A qualified ARR service contributor.** Since October 2026 each submission names one person, an author or not, who vouches that the paper is ready and serves as a reviewer or chair. They need at least 2 papers at major CL venues (ACL, EMNLP, NAACL, EACL, COLING, CoNLL, TACL, CL, LREC and others; 3 for a doctoral student or an industry researcher), can cover at most 2 submissions per cycle, and must fill in the form within 48 hours after the deadline. Without one, the paper goes into a lottery for spare reviewing capacity and is desk-rejected if not drawn. Undergraduates cannot qualify, so ask Prof. Mukherjea whether they qualify and will do it, and if not, who could. | You, with the advisor | 10 minutes to ask | Before 20 Dec (form by 6 Jan) |
| 13 | OpenReview profiles with ORCID, affiliation history and email: the submitting author's by the deadline, every other author's within a week of it. | You and each author | 20 minutes each | 4 Jan (others by 11 Jan) |
| 14 | The Responsible NLP checklist is now a separate form in the author console, due within 48 hours after the deadline. Draft answers, with licences checked on 24 November, are in `SUBMISSION_PACKAGE.md`; the annotator answer (D) depends on the final author list. | You | 30 minutes | 6 Jan |

## ARR rules checked on 24 November 2026

Read from aclrollingreview.org (cfp, authors, dates, qualifications, the September 2026 sustainable-reviewing post), 2027.aclweb.org and the ACL publication-ethics policy. Re-check in the week of submission.

- **Deadline**: 4 January 2027, 11:59 pm anywhere on earth (UTC-12). The ACL 2027 commitment date is not announced. The next cycle's date is not listed yet.
- **Length**: 8 pages of content for a long paper; Limitations (required, titled "Limitations", before the references), an optional ethics section and the references do not count. Appendices go after the references in the same PDF, double-column, and reviewers need not read them, so anything needed to judge the claims must be in the body. **Limitations must not introduce new methods, analysis or results**: every number in ours also appears in an appendix (checked by script on 24 November).
- **Supplement**: one .zip or .tgz for software and one for data, anonymized; links must be anonymous (Anonymous GitHub style), not Google Drive or Dropbox. No size limit is stated.
- **Anonymity and preprints**: no anonymity period; a non-anonymous preprint is allowed, and the form asks about it. If you answer that there is none, you may not post one until the metareviews are out.
- **AI assistants**: disclosed in the checklist (section E); the ACL policy puts the details in the Acknowledgements. ACL's template omits Acknowledgements in the review version, so the paper keeps its "Use of AI assistants" section now and moves it into Acknowledgements for the camera-ready.
- **Dual submission**: no paper under review elsewhere while ARR reviews it. Check whether an ICLR 2027 workshop is archival before planning to send it there at the same time.
- **Style files**: ours are at the official repository's latest commit (d5adc823, 29 June 2026).

## The census labels (item 2)

**Why it matters.** The paper estimates how many questions have two or three independent articles in the whole corpus that support the answer. A judge model (Claude Opus 5) decided whether each passage actually states the fact. Until two people check a sample by hand, the paper and the deck have to say "the judge has not been validated", and a reviewer can dismiss the estimate. With your labels we can report the judge's precision and recall with intervals, and score three predictions registered in advance: precision on "yes" of at least 85% (C3-P1), at most 25% of its "no" decisions being ones you call "yes" (C3-P2), and agreement between the two of you of at least 0.70 kappa (C3-P3).

**What to do.**

1. Each of you copies `census_sheet.csv` to your own file, `census_sheet_krishna.csv` or `census_sheet_naman.csv`. Excel or Google Sheets is fine, as long as you save it back as CSV with the same columns.
2. For each row, read the question, the proposed answer and the passage, and write `yes`, `no` or `unsure` in `label_yes_no_unsure`. A question written as `X >> relation` means "what is the relation of X", so `Green >> performer` asks who performed Green.
3. Mark **yes** only when the passage by itself states or directly implies that the proposed answer answers the question. Mark **no** when it doesn't, even if you know the answer is right or the passage merely mentions the entity. Mark **unsure** when you can't tell, and those rows are skipped.
4. Label without looking at the other person's file, without discussing rows, and without any AI tool. Half the rows are ones the judge accepted and half it rejected, shuffled, and the judge's decisions aren't in the sheet.
5. Put both files in `docs/judge_validation/` (or send them to me) and I'll run the scorer: `PYTHONPATH=src .venv-api/bin/python experiments/c3_census_validation.py score docs/judge_validation/census_sheet_krishna.csv docs/judge_validation/census_sheet_naman.csv`.

The older 150-row `sheet.csv` in the same folder is no longer needed.
