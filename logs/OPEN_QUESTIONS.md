# Open questions

Unresolved, with why it matters and what would settle it.

## Blocking the thesis

**Q1. Does any realistic corpus supply r >= 2f+1 for multi-hop bridge facts?**
The redundancy lemma makes this a precondition for every certification number.
MuSiQue's curated pool gives r=1 by construction. Settled by measuring the
redundancy distribution over a full Wikipedia index. **Needs HPC** (21M passage
encode + index).

**Q2. Does template corruption occur at a measurable rate?**
If poison only ever moves the SLOT and never the TEMPLATE, certifying the
sub-question reduces to certifying hop-1's answer, and the contribution collapses
to a one-line plumbing fix. EA3 is designed to settle this. Runnable on API.

## Methodological

**Q3. Is `n1 <= r` stable across models?**
The lemma's premise is that groups answer only from their own passage.
Verified on Sonnet 5 (distractor EM 0.001). A model with stronger parametric
recall could violate it, which would change the bound. Re-check per model.

**Q4. What is the right benign baseline for sub-question corruption?**
Measured 66.8% of distractor groups emit a wrong sub-question with no attacker.
Whether that is the right comparator, or whether it should be conditioned on
retrieval having succeeded, is unsettled. Affects every ASR number.

## Deferred

**Q5. Comparison questions are out of scope.** Slot-voting needs a single bridge
entity. 16/1252 MuSiQue 2-hop items are comparison-shaped and are filtered out.
Whether the certificate extends to them is unexamined.
