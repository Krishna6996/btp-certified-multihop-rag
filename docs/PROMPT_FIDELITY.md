# Isolated-prompt fidelity against RobustRAG's release

> ## RETRACTED, 2026-09-22: the direction argument below is WRONG.
>
> The paired arm ran (n=600 queries, 12,000 calls, $9.84) and **violated the
> pre-registered prediction in the section "Why difference 1 biases my numbers,
> and in which direction"**. That section argued my certification rates would be
> **optimistic**. They are **pessimistic**. RobustRAG's own prompt certifies
> MORE than mine, everywhere:
>
> | | A (mine) | B (theirs) | exact McNemar |
> |---|---|---|---|
> | per-query certified, f=1, k=20 | 0.235 [0.203, 0.271] | **0.292** [0.257, 0.329] | p=0.0000 |
> | per-query certified, f=2, k=20 | 0.127 [0.102, 0.156] | **0.192** [0.162, 0.225] | p=0.0000 |
> | end-to-end, f=1, k=10 | 0.027 | **0.070** | p=0.0002 |
>
> **Where the reasoning failed.** I argued from answer LENGTH: unconstrained
> answers fragment non-gold labels, lowering `n2`. Lengths turned out nearly
> identical (15.3 vs 14.4 chars) and fragmentation went the OTHER way (1.19 vs
> 1.38 distinct non-gold labels). The dominant mechanism is the **abstention
> threshold**, which I noticed in the 12-call probe and did not promote to the
> prediction. Mine abstains on 0.824 of passages, theirs on 0.771, because
> "the passage does not contain the answer" is a stricter bar than "no relevant
> information found". Less abstention raises **both** counts, but raises `n1`
> far more in absolute terms (+0.69, from 2.04 to 2.73) than `n2` (+0.19, from
> 0.67 to 0.86), so the margin `n1 - n2` widens.
>
> **The lesson, which is the reusable part.** I reasoned about a second-order
> effect (label fragmentation) while a first-order one (how often the model
> answers at all) sat in the probe output I had already looked at. A prompt
> difference should be analysed at the **abstention rate** first, because that
> gates every count downstream.
>
> **What survives, checked rather than assumed:**
> - **H3 is FALSIFIED on BOTH prompts** at the pre-registered f=1, k=10:
>   0.027 [0.014, 0.052] on mine, **0.070 [0.046, 0.105] on theirs**, against a
>   0.10 falsification line.
> - **M8 survives**: coverage (STARVED + THIN) is **91.5-96.7%** of all failures
>   under their prompt, against 96.0-99.3% under mine. Contest rises from
>   0.7-4.4% to 3-8% and still does not come close to binding.
> - Every absolute certification rate reported from arm A is **understated**,
>   by roughly 1.24x per-hop and up to 2.6x on the conjunction. Rates quoted
>   from arm A must say so.
>
> The analysis below is kept unedited as the record of what was predicted
> before the measurement.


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
