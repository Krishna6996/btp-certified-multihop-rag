# Certified robustness for multi-hop RAG

B.Tech Project, Department of Electrical Engineering, IIT Delhi.
Krishna Goel (2023EE30213) and Naman Sharma (2023EE10728). Advisor: Prof. Sougata Mukherjea.

## What this is

A RAG system answers a question from passages it retrieves, so anyone who can
plant or edit documents can try to steer the answer. RobustRAG's defense
answers from each passage separately and takes a vote, which gives a
certificate: if the right answer leads by more than 2f votes, no attacker who
controls f passages can change it. We study whether that guarantee extends to
multi-hop questions (two facts from different places) by certifying each hop
and chaining them, and what limits it.

## Where things stand

- **One planted document breaks certified RAG.** Pipelines split documents into chunks, so one document can hold many of the retrieved passages. At k = 10, a 5-chunk document changes 93.2% (MuSiQue) and 100.0% (2Wiki) of certified hops, and a 10-chunk document gets the system to certify the attacker's answer on 97.0% and 100.0%.
- **One vote per source fixes it**, provided the source id can't be forged. No certified hop changed under the same attack.
- **There is an estimated ceiling.** A guarantee checkable at run time needs three independent sources per hop at f = 1. Both hops have them on about 39.3% of MuSiQue and 26.3% of 2Wiki questions (25.3% and 12.0% when the articles must state the fact).

## Read first

1. `docs/GUIDE.md`: the project, every term and statistic in plain words, the
   papers we build on, paper ideas, and the plan.
2. `slides/btp_midterm.pdf`: the midterm deck (38 slides; the `.pptx` is next to it).
3. `docs/paper/paper.pdf`: the main paper, with corrected numbers (`docs/ERRATA.md` explains what changed). `docs/paper/technical_report.pdf` is the longer record of the earlier work.
4. `results/FINDINGS.md` (top block), then `logs/RESEARCH_LOG.md` from
   `T0-PREREG` onward. The log is the authoritative record.
5. `docs/THEORY.md` (the certificates and Theorem 1), `docs/REVIEW.md` (our own
   reviewer-style audit) and `docs/NOVELTY_LEDGER.md` (what's ours and what's
   prior work).

## Repository map

| Path | What's there |
|---|---|
| `src/btp/` | The library. `theory/runtime.py` holds every certificate (offline, runtime, article-level, lookahead). |
| `experiments/` | One script per experiment, named after its log entry (`n5_`, `w1_`, `t01_` to `t07_`, `t1_` to `t4e_`). `common_labels.py` loads every experiment's saved answers in one shape. |
| `tests/` | 101 tests, including proofs checked by enumeration. |
| `results/` | Derived summaries (JSON) that the deck and paper read. |
| `logs/RESEARCH_LOG.md` | Every prediction, written before running, and every result, in order. |
| `slides/` | Deck source (`build_deck.js`), numbers (`extract_numbers_v2.py` writes `deck_v2.json`), deck files. |
| `docs/paper/` | The main paper (`build_main.py`, `paper.pdf`) and the long technical report (`build_paper.py`, `technical_report.pdf`). |
| `docs/judge_validation/` | The 150-passage sheet we still have to label by hand. |
| `data/musique_ans_v1.0_dev.jsonl` | The MuSiQue dev set. |
| `prof_baseline.py`, `CLAUDE.md` | The advisor's original Self-RAG baseline (fixed) and the original brief. `docs/INITIAL_README.md` is the README from before any experiment ran. |

## Not in git, and how to get it

- **`runs/` and `data/2wiki/dev.json`** (about 540 MB): every saved model answer and
  retrieval list, plus the 2Wiki dev set. They're one tarball (143 MB) in this
  repo's GitHub release `runs-2026-11-17`. Unpack it at the repository root:
  `gh release download runs-2026-11-17 --repo Krishna6996/btp-certified-multihop-rag`,
  then `tar -xzf btp-runs-2026-11-17.tar.gz`. Every analysis reads from these
  files. (2Wiki's official download is `data.zip` from
  github.com/Alab-NII/2wikimultihop.)
- **`data/wiki/psgs_fts5.db`** (24 GB): the BM25 index over DPR's 21,015,324
  Wikipedia passages, needed only for new retrieval. Download
  `psgs_w100.tsv.gz` (4.7 GB) from
  https://dl.fbaipublicfiles.com/dpr/wikipedia_split/psgs_w100.tsv.gz into
  `data/wiki/`, then run
  `python scripts/build_fts5_wiki.py --gz data/wiki/psgs_w100.tsv.gz --db data/wiki/psgs_fts5.db`
  (about 28 minutes on a laptop).

## Running the analyses

Analyses of saved answers need no API key and no index, only Python 3.12 with
three packages:

```bash
python3.12 -m venv .venv-api
.venv-api/bin/pip install anthropic==1.7.0 numpy==1.26.4 pytest==8.3.4
PYTHONPATH=src .venv-api/bin/python -m pytest -q tests
PYTHONPATH=src .venv-api/bin/python experiments/t1_lookahead_dedup.py
```

Experiments that call Claude go through `scripts/with_env.sh`, which uses an
active `ant` login or `ANTHROPIC_API_KEY` from `.env` (copy `.env.example`).
Never commit `.env`. The full research stack (torch, dense retrieval) is
`make install`.

House rules: every number comes from a saved run, predictions go into the log
before running, contradictions get reported at once, and seeds are fixed
(`src/btp/seed.py`).

## Open items

- Label `docs/judge_validation/sheet.csv` (instructions in its README).
- Erratum: slide 17 of the presented deck says a deployed system "cannot tell at
  runtime" which injection-certified questions it covers. `T1-RESULT` in the log
  corrects this. The reports and the deck's source are fixed; the presented
  `.pptx` and `.pdf` keep the old wording until the deck is next rebuilt.
- The midterm deck and the long technical report show numbers from before the code audit. `docs/ERRATA.md` has the corrected value of each figure.
- Run the second reader family on the HPC once a project code exists (`scripts/hpc/NEXT.md`).
- Next steps and open decisions: `docs/GUIDE.md`, section 11.
