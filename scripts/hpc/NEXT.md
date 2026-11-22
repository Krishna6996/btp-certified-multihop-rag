# What to run on the cluster, as of 2026-11-22

**The BTP project is `vizanalytics.spons` on PARAM Pragya.** Prof. Mukherjea asked the HPC team on 22 Nov to add 2023EE30213 and 2023EE10728. Membership is not confirmed until `amgr ls project` lists it. Do not use the course project `col7341.ee3230213.course`.

Pragya is a separate login, `pragya.iitd.ac.in` (PBS Pro; 50 nodes, each 2 x EPYC 7763, 1 TB RAM, 8 x A100 80 GB SXM; Rs 1.50 per GPU-hour on the standard queue). Its host keys, seen identically from the Mac and from a PADUM login node on 22 Nov:
- ED25519 `SHA256:zAR6A+I0bNKey7Co2xgFT+BOg6Nvt/KinhLiddsL8Ck`
- RSA `SHA256:X1Xeyd0MKELduqCY+HkSIGQO029vXSDjGzxrXJsGSvc`

The user opens the connection and types the password and `amgr login` themselves:

```
ssh -o ControlMaster=auto -o ControlPath=~/.ssh/cm-%r@%h:%p -o ControlPersist=12h ee3230213@pragya.iitd.ac.in
```

Then set `HPC_HOST=pragya.iitd.ac.in` for `sync_to_padum.sh` and `stream_hf_model.py`. Still to check on Pragya: whether `$HOME` and `/scratch` are shared with PADUM (the Qwen3-8B weights are on PADUM scratch), GPU driver and CUDA version, and the queues.

---

# Notes from PADUM, 2026-11-22

**Blocked on one thing: a project to charge.** The account's only project is an
expired course allocation (`col7341.ee3230213.course`, end date 2026-05-10), which we
are not using for BTP work. The user is asking the BTP supervisor for one.

## Already on the cluster

- Code in `~/btp`, with `runs/` linked to `/scratch/ee/btech/ee3230213/btp/runs`.
- Reader weights (Qwen3-8B) at `/scratch/ee/btech/ee3230213/btp/models/Qwen3-8B`: 14 files,
  revision b968826d9c46dd6066d109eabc6255188de91218, each large file checked by SHA-256
  (`scripts/hpc/stream_hf_model.py`). Scratch auto-deletes old files, so re-verify before use.

Retriever and reranker comparisons are dropped from the project (decision of 22 Nov):
they would not change the paper's result. No such models are being transferred.

## Order of work once a project exists

1. **Two-minute GPU check** on the debug queue for `amdepyc`, `icelake` and `skylake`:
   GPU model, driver and CUDA version. Current vLLM needs torch 2.14 on CUDA 13, which
   an older driver cannot run, so this decides the builds.
2. **Python environment**: stream the matching wheels (198 packages, about 4.2 GB for
   vLLM 0.34) and build `~/btp/.venv` on Python 3.11 with no internet.
3. **Open reader**: run `experiments/t3_open_reader.py prepare` on the Mac, sync the prompts,
   then run Qwen3-8B on every saved list, the census reads and the T4 planted chunks. This is
   the second reader family the paper lists as its main missing check.

Ask the user before any step above about 2 GPU-hours.

---

# Earlier queue (2026-09-22), kept for reference only

The retriever items below (Priorities 1 and 3) are no longer planned.

Everything that can run without a cluster has run. This is the queue, ordered
by what it would change about the paper, not by what is easy.

**Blocked on one thing: the PADUM project code.** Every job needs
`qsub -P <project>` or it is rejected. Nothing else is missing.

## What is already settled, so do NOT re-run it here

| | result |
|---|---|
| H0 | CONFIRMED, AUROC 0.916 (retrieved support), 0.540 (corpus R), n=600 |
| H1 | FALSIFIED, ratio 0.905, CI [0.68, 1.19], direction reversed |
| H3 | FALSIFIED at f=1, k=10 (0.027). Measured to k=100 on all 300 items; the conjunction **saturates at k=75** at 0.110 [0.079, 0.150] |
| H4 depth | bounded lever, saturates k=75 |
| H4 augmentation | E7: per-hop significant, conjunction +1 item in 50, McNemar p=1.0000 |
| M7 | P(correct \| certified) 0.962-1.000 vs 0.272-0.418 uncertified |
| M8 | coverage is 87-99% of all certificate failures at every (f, k) |
| prompt fidelity | RobustRAG's own prompt certifies MORE; my rates are lower bounds |

The BM25 arm is done on a laptop over 21,015,324 passages. Re-running it burns
walltime and answers nothing.

## Priority 1: the dense-retriever arm (`h2_measure_r.pbs`)

**The one open question that could overturn the paper's central claim.**

BM25 is **answer-rich and support-poor**: median corpus occurrences of the gold
answer are 412 and 324, only 5.3% of items are provably corpus-limited, and yet
median retrieved support at k=10 is 1. Of questions the certificate cannot
reach, **66% have zero supporting passages in their top 20** and 55% have no
gold string there at all. Depth does not fix it because depth buys mentions,
not support (precision(support | string hit) falls 0.736 -> 0.401).

If a dense retriever concentrates genuine support where BM25 does not, the
bottleneck is a BM25 artifact and the paper is much weaker. If it does not, the
claim is about multi-hop support itself and the paper is strong.

Encoders: **Contriever** and **e5-large-v2**. `--retriever dense`.

**Score the CONJUNCTION, not the per-hop marginal.** This is not a style
preference. Two separate experiments now show per-hop gains that do not
coincide across hops are worth nothing end to end: E7's augmentation
(+4pp and +8pp per hop, +1 item in 50 on the conjunction) and depth 75->100
(+2 and +4 items per hop, **+0** on the conjunction). A dense arm reported
per-hop would look like a success and mean nothing.

## Priority 2: the other corpora (Q31)

Is "answer-rich, support-poor" a property of multi-hop QA or of MuSiQue?
**2WikiMultihopQA** and **HotpotQA** construct supporting paragraphs
differently. If the gap holds there, it is the paper's central measurement; if
not, it is a dataset finding and must be reported as one. Needs index builds,
which is the real cost here.

2WikiMultihopQA also unblocks **3-hop template determinacy** (M5 is open past
2 hops; MuSiQue has only 26 items whose final hop carries a relation label).

## Priority 3: redundancy-seeking retrieval (`h3_redundancy_seeking.pbs`)

Four strategies: plain, MMR, dedup, redundancy-seeking. Read that script's
header first: it previously framed this as "retriever objectives are
misaligned", which is **retracted** (Weller et al., EACL 2024, anticipated it).

Why it is still worth walltime: `redundancy` is the only arm of the four that
could plausibly produce **correlated** per-hop gains, because it optimises the
quantity the certificate consumes rather than relevance. That is Q30, and it is
the only direction E7 and the depth curve left open for moving the conjunction.

## Priority 4: open-weight decomposers (Q27)

E5-C's 24-56% vanilla hijack is on a frontier model. KidnapRAG reported on
Llama-3-70B, Qwen2.5-32B, QwQ. If open models are hijacked at 80%+, the
certificate is worth more there, and the three-model bar is met on the
decomposer side. Same script, different backbone.

## Two things to fix before trusting any new numbers

1. **Item selection is `items[:n]` with no shuffle**, so every sample here is a
   prefix of MuSiQue file order. The 50-item depth slice was checked against
   the other 250: marginals matched (p 0.25-1.00) but the **conjunction ran
   1.8-2x**. Shuffle with the seed before any new sampling, and say so.
2. **API jobs need `timeout=120.0, max_retries=5`** on the client. A laptop
   sleep on 2026-09-22 killed in-flight sockets and an untimed client blocked
   worker threads for two hours at 0% CPU with nothing in the log. On a
   compute node the equivalent is a network blip against an 8-hour walltime.
   Check CPU time against elapsed time, not the progress counter.
