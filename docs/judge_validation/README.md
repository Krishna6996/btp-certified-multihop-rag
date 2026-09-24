# Validating the support judge (for Krishna and Naman)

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
