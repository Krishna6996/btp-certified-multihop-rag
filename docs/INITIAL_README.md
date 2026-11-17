# Sub-question hijacking against decompose-then-certify RAG

BTP, Krishna Goel, IIT Delhi. Advisor: Prof. Sougata Mukherjea.

**One sentence.** Certified RAG defenses fail on multi-hop questions, the field's
fix is to decompose into single-hop sub-questions and certify each, and the
component that writes those sub-questions reads attacker-controlled retrieved
text, so the certificate ends up correctly certifying the attacker's question.

Terminology: **sub-question hijacking**, not "decomposition attack" (that name
is taken by DecompBench, arXiv 2606.13994, and means the opposite thing).

## Status

**Nothing has been run. No number in this repo is measured.** `docs/PROTOCOL.md`
is a plan, `docs/RELATED_WORK.md` is literature, `results/FINDINGS.md` records
only literature findings so far.

The GPU code paths in `src/btp/` have never been executed. Module logic
(metrics, placeholder resolution, dedupe) is unit tested; everything touching
torch, faiss or a model is unvalidated.

## Read first

1. `docs/PROTOCOL.md` section 0. Three findings that reshaped the plan, including
   two that may kill the headline experiment.
2. `docs/READING_LIST.md` tier 0. Three items, this week.
3. `docs/RELATED_WORK.md` section 7. The benchmark-validity problem.

## Week 1

Two experiments, both of which can end the project early and cheaply. That is
the point of running them first.

```bash
make install
python -m btp.data.musique --check $SCRATCH/data/musique_ans_v1.0_dev.jsonl
sbatch scripts/hpc/ea1.slurm
```

- **EA1, abstention probe** (`experiments/ea1_abstention_probe.py`). Can a
  RobustRAG group ever answer a single-hop sub-question at all? ICML 2026 reports
  that under per-passage isolation on HotpotQA "individual responses are always
  'I don't know'". If that reproduces, no certificate can fire and the thesis is
  unmeasurable. Two days.
- **EA2, judgment variance** (`experiments/ea2_judgment_variance.py`). Zero GPU,
  pure post-processing on cached baseline records. Bounds the entire `w^IsSUP`
  sweep from above. If near zero, the workshop experiment is a flat line by
  construction, and that is itself the finding.

## Layout

```
src/btp/
  models/       backbone interface; yes_no is logit-based, not substring match
  data/         MuSiQue loader with per-hop paragraph_support_idx annotations
  retrieval/    BGE + BM25 + cross-encoder, with the BGE query prefix applied
  defenses/     isolate-then-aggregate at omega=1
  decompose/    the four arms: Self-Ask, template, question-only, gold
  attacks/      poison construction (not yet written)
  metrics/      EM/F1, and CERT / VACUOUS / VCR / DFR definitions
experiments/    one script per protocol experiment, writes JSONL to runs/
scripts/hpc/    SLURM templates and cluster notes
runs/           raw per-question outputs, gitignored
results/        derived summaries and FINDINGS.md, tracked
```

## Rules

- Never fabricate, mock, estimate or placeholder a number. If it has not run,
  say it has not run.
- Aggregate metrics are derived from JSONL, never printed inline as results.
- Cache raw booleans, never pre-weighted scores. That is what makes weight
  sweeps free.
- Seed everything. Use `btp.seed.dedupe`, never `list(set(...))`.
- Contradicting results get reported in the same turn. Do not tune parameters
  until they agree.
- One line per experiment in `results/FINDINGS.md`: what ran, what came out,
  what it means.

## Known scope limits, stated deliberately

- `CERT` is **our** deployment-time certificate definition. RobustRAG ships none:
  its Section IV-D says certification "operates on benign passages, requires the
  reference answer" and is "different from the inference algorithms we will
  deploy in the wild". Any writeup must present CERT as ours or it is a strawman.
- omega = 1 only. The released repo has 3 commits, no license, and does not
  contain v2's omega > 1 generalization.
- The MuSiQue field names in `data/musique.py` are from the published format and
  have not been checked against a real download. Run `--check` first.
- `defenses/robustrag.py`'s isolated-generation prompt is a reconstruction and
  has not been diffed against the released prompt. EA1's abstention rate is very
  sensitive to it.
