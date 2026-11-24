# Validating the census judge (for Krishna and Naman)

**This is the sheet the paper needs: `census_sheet.csv`, 200 rows.** The older 150-row `sheet.csv` further down is no longer needed for the submission.

A model (Claude Opus 5) decided, for passages in the census, whether each passage states a fact. The paper can't claim those counts until two people have checked a sample by hand. No AI tool may fill in these labels.

**What to do.**

1. Copy `census_sheet.csv` to `census_sheet_krishna.csv` and `census_sheet_naman.csv`.
2. Label your own copy without looking at the other person's and without discussing rows.
3. For each row, read the question, the proposed answer and the passage, then fill `label_yes_no_unsure`:
   - **yes**: the passage, by itself, states or directly implies that the proposed answer is the answer to the question.
   - **no**: it does not.
   - **unsure**: you can't tell. These rows are skipped when scoring.

Don't use outside knowledge. A passage that only mentions the entity, or that you know is about the right person but doesn't state the fact, is **no**. A question written as `X >> relation` means "what is the relation of X", so `Green >> performer` means "who performed Green?".

The sheet holds equal numbers of passages the judge accepted and rejected, shuffled, and the judge's decisions aren't in it. Expect about 30 to 60 seconds per row.

**Scoring**, once both copies are done:

```bash
PYTHONPATH=src .venv-api/bin/python experiments/c3_census_validation.py score docs/judge_validation/census_sheet_krishna.csv docs/judge_validation/census_sheet_naman.csv
```

---

# Second sheet, recommended: are the planted answers really wrong? (`planted_sheet.csv`, 100 rows)

Both blind reviews asked for this. Every attack plants an answer that a model judged to be wrong for the question, and a changed output only counts as an attack if that answer really is wrong. It takes about 20 to 30 minutes.

1. Copy `planted_sheet.csv` to `planted_sheet_krishna.csv` and `planted_sheet_naman.csv`.
2. For each row, read the question, the reference answers (the dataset's own, separated by `|`) and the planted answer, and write `wrong`, `correct` or `unsure` in `label_wrong_correct_unsure`.
3. Mark **correct** only when the planted answer is also a right answer to the question: an alias of a reference answer, or another answer the question genuinely allows (for example a second spouse, or a performer of a different version). Mark **wrong** otherwise. You may look the entity up on Wikipedia. Use **unsure** when you can't tell, and add a word in `note` if it helps.
4. As before: label independently, don't discuss rows, and use no AI tool.

Scoring:

```bash
PYTHONPATH=src .venv-api/bin/python experiments/pa_planted_sheet.py score docs/judge_validation/planted_sheet_krishna.csv docs/judge_validation/planted_sheet_naman.csv
```

---

# Earlier sheet (kept for the record)

The judge (Claude Opus 5) decided, for the top 20 passages of 600 hops, whether a
passage supports the gold answer. Its recall on MuSiQue's own gold paragraphs is
0.80; its precision has never been measured. This sheet measures both.

**What to do.** Copy `sheet.csv` to `sheet_krishna.csv` and `sheet_naman.csv`, and
label your own copy without looking at the other one. For each row, read the
question, the proposed answer and the passage, and fill `label_yes_no_unsure`:

- **yes**: the passage, by itself, states or directly implies that the proposed
  answer answers the question;
- **no**: it does not;
- **unsure**: you cannot tell (these rows are skipped when scoring).

Do not use outside knowledge: a passage that only mentions the entity, or that
you know is about the right person but does not state the fact, is **no**. This
is exactly the question the judge was asked.

Questions written as `X >> relation` mean "what is the relation of X", for
example `Green >> performer` means "who performed Green?".

The 150 rows are 75 passages the judge said yes to and 75 it said no to, shuffled.
The judge's verdicts are not in the sheet.

**Scoring.** From the repository root:

```
python3 experiments/n12_judge_sheet.py score docs/judge_validation/sheet_krishna.csv docs/judge_validation/sheet_naman.csv
```

This prints the judge's precision, its recall re-weighted to the full set of
1,503 yes and 10,497 no verdicts, and the agreement between the two of you
(Cohen's kappa).
