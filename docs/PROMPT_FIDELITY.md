# Isolated-prompt fidelity against RobustRAG's release

Status: **diffed against source, 2026-09-22.** This closes the live gap flagged
in the handover ("the isolated prompt in src/btp/defenses/robustrag.py has not
been diffed against RobustRAG's released prompt").

Source: `inspire-group/RobustRAG`, `src/prompt_template.py` and `src/models.py`
at `main`. Paper: Xiang et al., arXiv 2405.15556.

## Which of their templates is the right comparison

`src/defense.py:142` runs the isolated per-passage generation as
`wrap_prompt(data_item, as_multi_choice=False, seperate=True)`.
`src/models.py:186` shows `seperate=True` fills the SAME template once per
passage, with `{context_str}` set to a single passage. `models.py:177-184`
resolves mode `'qa'`, and the per-family dicts map it to different strings:

| family | template | shots |
|---|---|---|
| Llama, Mistral | `QA_PROMPT_TMPL` | **4-shot**, one exemplar answered "I don't know" |
| Vicuna | `QA_PROMPT_TMPL_VICUNA` | zero-shot, "no more than ten words" |
| GPT / API | `QA_PROMPT_TMPL_GPT` | **zero-shot** |

I use an API model (claude-sonnet-5), so `QA_PROMPT_TMPL_GPT` is the
comparison. **I initially read `QA_PROMPT_TMPL` and concluded my prompt was
zero-shot against their 4-shot. That is wrong for the path I actually run.**
On the API path RobustRAG is zero-shot too. The few-shot abstention exemplar is
an open-weight-path property and does not apply to my setting.

## The real diff, API path

Theirs (`QA_PROMPT_TMPL_GPT`), structurally: query first, then the passage
between `---------------------` rules, then one instruction block requiring the
answer be based "solely on evidence found in the context information", that it
be "as short as possible and can only use words found in the context
information", and that the model say "I don't know" if nothing relevant is
found. Then `Answer:`.

Mine (`ISOLATED_PROMPT`): passage first, then question; "Answer the question
using ONLY the passage below"; abstention instructed as "reply exactly: I don't
know". Then `Answer:`.

Three differences that survive:

1. **No extractive constraint in mine.** Theirs requires the answer be as short
   as possible and use only words found in the context. Mine constrains neither
   length nor vocabulary. **This is the one with a measurable consequence and it
   is analysed below.**
2. **Abstention wording.** "reply exactly: I don't know" is stricter than "make
   sure to say". Mine should yield cleaner abstention strings, so
   `is_abstention` should mis-detect fewer, which if anything favours my
   measurement's precision.
3. **Ordering.** Question-then-passage vs passage-then-question. No mechanism
   predicts a direction; untested.

## Why difference 1 biases my numbers, and in which direction

The certificate is `n1 - n2 > 2f`, where `n1` counts groups voting the gold
answer and `n2` is the **largest count of any single non-gold label**. Labels
are the normalized surface form of the extracted answer.

Unconstrained answers are longer and more varied, so two passages that are both
wrong in the same way still produce two *different* normalized labels. That
**fragments `n2`**: it pushes the max count of any single wrong label down
toward 1. A smaller `n2` makes `n1 - n2 > 2f` **easier** to satisfy.

So my measured certification rates are, if anything, **optimistic** relative to
a keyword-constrained implementation of the same defense. H3 was falsified on
these numbers, so the falsification is robust to this gap: closing it can only
push the rates down.

### The central mechanism claim does not depend on `n2` at all

`h3_failure_modes.py` splits every failure into STARVED (`n1 = 0`), THIN
(`1 <= n1 <= 2f`) and CONTESTED (`n1 >= 2f+1` but margin `<= 2f`). STARVED and
THIN are defined **on `n1` alone** and are unaffected by how `n2` fragments.
They are 96-99% of all failures at every `(f, k)` measured. The paper's claim
is that the bottleneck is retrieved redundancy, and that claim rests entirely
on the `n1` side of the inequality, which this fidelity gap does not touch.

The gap does mean the measured CONTESTED share (0.7-4.0%) is a **lower bound**
on what a keyword-constrained implementation would show.

## What is still not claimed

- Not claimed that my prompt reproduces RobustRAG's reported numbers. Different
  model, different dataset, different retriever.
- EA0's 0.33 gold-abstention rate remains a property of **my** prompt. Even now
  that both are zero-shot, the extractive constraint differs, so that number is
  not a property of RobustRAG.
- The direction argument above is a mechanism argument, not a measurement. The
  measurement is the prompt-sensitivity arm (`experiments/h3_prompt_fidelity.py`),
  which runs RobustRAG's exact `QA_PROMPT_TMPL_GPT` as a second arm at matched
  `k` and items.
