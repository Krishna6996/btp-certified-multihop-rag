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

- **One planted document breaks certified RAG.** Pipelines split documents into chunks, so one document can hold many of the retrieved passages. At k = 10, a 5-chunk document changes 93.2% (MuSiQue) and 100.0% (2Wiki) of certified hops, and a 10-chunk document gets our run-time check to certify the attacker's answer on 97.0% and 100.0%. This holds for six retrieval pipelines, three readers, depths up to 50, prose documents, RobustRAG's released aggregators, the benchmarks' own closed paragraph pools, and a system that writes its own sub-questions.
- **One vote per source repairs it, under conditions.** Sources must come from the full ranking, adding a document must not reorder the existing passages, and source ids must be unforgeable. Under those conditions no certified hop changed. Per-query min-max fusion (OpenSearch's default) breaks the second condition, and then one planted chunk, inside the certificate's budget, changes 6.3% of certified hops.
- **The corpus limits what can be certified.** No voting rule without a prior can certify below an evidence floor, and the best lists support at most 21.7% and 11.7% of questions. By the census estimate, both hops have the three distinct articles an undeniable guarantee needs under insertion on 39.3% of MuSiQue and 26.3% of 2Wiki questions (25.3% and 12.0% when the articles must state the fact).

## Read first

1. `docs/review/FOR_KRISHNA.md`: what is waiting on the authors, in order, with time estimates.
2. `docs/paper/acl/main.pdf`: the ACL draft (8-page body plus appendices), built by `docs/paper/build_main.py`; `docs/ERRATA.md` lists every correction.
3. `slides/btp_endterm_talk.pptx` (and `.pdf`): the 30-minute end-term talk, with backup slides and an appendix after the thank-you slide.
4. `docs/GUIDE.md`: the project, every term and statistic in plain words, the papers we build on, and the plan.
5. `results/FINDINGS.md` (top block), then `logs/RESEARCH_LOG.md`. The log is the authoritative record: every prediction is written there before its run.
6. `docs/review/`: the 24 November review, the agent brief, the prediction ledger and the pre-submission check.

## Repository map

| Path | What's there |
|---|---|
| `src/btp/` | The library. `theory/runtime.py` holds every certificate (offline, runtime, article-level, lookahead). |
| `experiments/` | One script per experiment, named after its log entry (`n5_`, `w1_`, `t01_` to `t07_`, `t1_` to `t4e_`). `common_labels.py` loads every experiment's saved answers in one shape. |
| `tests/` | 115 tests, including proofs checked by enumeration and recomputed paper numbers. |
| `results/` | Derived summaries (JSON) that the deck and paper read. |
| `logs/RESEARCH_LOG.md` | Every prediction, written before running, and every result, in order. |
| `slides/` | The end-term talk (`endterm/`: `collect.py` gathers every number into `data.json`, `build.js` writes `btp_endterm_talk.pptx`) and the midterm deck (`build_deck.js`). |
| `docs/paper/` | The ACL draft (`acl/main.tex`; `build_main.py` writes the values, tables and figures from saved results), the reference audit (`refs_audit.md`), and the older paper and technical report. |
| `docs/judge_validation/` | The 200-row census sheet the two authors label by hand (`census_sheet.csv`, instructions in its README). |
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

- Label `docs/judge_validation/census_sheet.csv`, each author separately (instructions in its README). The older `sheet.csv` is no longer needed.
- The decisions and steps in `docs/review/FOR_KRISHNA.md`: title, commit hashes in the prediction tables, the AI-use statement, the ARR cycle, and the submission itself.
- The midterm deck and the long technical report show numbers from before the code audit. `docs/ERRATA.md` has the corrected value of each figure.
