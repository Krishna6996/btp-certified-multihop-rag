# Agentic RAG Safety: Four-Paper Reference

BTP pre-read. ReAct (ICLR 2023), Reflexion (NeurIPS 2023), Self-RAG (ICLR 2024), RAG-Critic (ACL 2025).

---

## 0. How the four connect

These are not four independent papers. Each one solves the problem the previous one created, and the safety story is the thread running through all of them.

| Paper | Adds | Cost |
|---|---|---|
| ReAct | an action loop with a reasoning scratchpad | an input channel the environment writes to |
| Reflexion | an evaluator plus memory that survives the episode | a corrupted lesson now persists across attempts |
| Self-RAG | critique compiled into the decoder as vocabulary | the criterion is no longer readable |
| RAG-Critic | critique back outside, driven by a mined error taxonomy | the taxonomy defines what counts as an error, and it has no safety category |

**One sentence that ties them together:** read in order, these papers describe a monotonically increasing grant of write access to the agent's context, and none of them gives the model any notion of where a token came from.

In CoT, only the model writes to the token stream. In ReAct, the environment writes too, but everything is discarded at episode end. In Reflexion, the agent writes into a buffer that outlives the episode. In Self-RAG and RAG-Critic, retrieved text drives learned classifiers and, in RAG-Critic, drives generated Python that gets executed.

**Mechanical grounding for all four:** an LLM is stateless. It maps tokens to a distribution over the next token, and forgets everything between calls. The loop is ordinary Python running outside the model, usually called the harness or scaffold. The "agent" is harness plus model. Every architecture below is a variation on: what may go in the context, and who may write it.

---

## 1. ReAct: Synergizing Reasoning and Acting in Language Models

Yao, Zhao, Yu, Du, Shafran, Narasimhan, Cao. Princeton and Google Brain. arXiv 2210.03629.

### The problem

Two research lines existed separately in 2022 and each had half of what was needed.

**Chain-of-thought** (Wei et al. 2022) reasons well but is a static black box. Static because nothing new can enter once generation starts. Black box because it runs purely on internal representations with no grounding. Two named consequences: fact hallucination (the model needs a fact it does not have, invents one, and continues) and error propagation (each step conditions on the last, so one bad step corrupts everything downstream).

**Acting approaches** (SayCan, WebGPT, CALM, Zero-Shot Planners, Inner Monologue) were grounded but had a common architecture: perceive, then propose, then an external controller selects from a fixed action set. The LM suggests, something else decides. None of them let the model reason abstractly about goals or maintain a working memory.

The deeper technical reason it fails: an LLM emitting an action does it in one forward pass. Fixed compute regardless of problem difficulty, and every intermediate result is destroyed when the pass ends. Generating tokens is the only way to buy more computation, because each generated token gets its own forward pass conditioned on everything before it.

### The approach

Augment the action space:

```
Â = A ∪ L
```

where `L` is the space of natural language. An action in `L` is a **thought**. It does not touch the environment and returns no observation. Its only effect:

```
c_{t+1} = (c_t, â_t)
```

Compare with a real action, where you append the action *and* the observation it produced. Here only the thought goes in, because nothing external was touched. A thought is a write to the agent's own memory.

Two consequences worth stating explicitly:

1. `L` is infinite, so you cannot enumerate the action space, tabulate values over it, or take an argmax across it. Standard RL machinery does not apply. This is why the method required a pretrained LM: only pretraining puts nearly all probability mass on coherent, relevant language. ReAct is not architecture-agnostic.
2. You can never write a whitelist over `Â`. `A` is finite and specifiable. `L` is not. Any guardrail on the language half is necessarily a learned soft filter, never a hard specification.

**Setup:** frozen PaLM-540B, one to six in-context examples, each example a full human trajectory of interleaved thoughts, actions, and observations. No gradient updates. The prompt is the policy. Footnote 1 quietly notes that GPT-3 outperforms PaLM in Appendix A.1, which is useful evidence the method transfers across base models.

**Two scheduling regimes.** For reasoning-heavy tasks, strict alternation of thought, action, observation. For decision-making tasks with long trajectories, thoughts appear sparsely and the model decides for itself when to think. That second regime is the direct ancestor of Self-RAG's `Retrieve` token: "decide when to think" becomes "decide when to retrieve," formalised.

### Worked example (HotpotQA)

Action space is deliberately weak: `search[entity]` returns the first 5 sentences of a Wikipedia page, `lookup[string]` is Ctrl+F within the page, `finish[answer]` terminates.

```
Question: The eastern sector of the Colorado orogeny extends
into what area with what elevation range?

Thought 1: I need to search Colorado orogeny, find the area the
  eastern sector extends into, then find its elevation range.
Action 1: search[Colorado orogeny]
Obs 1:    An episode of mountain building in Colorado and
          surrounding areas.
Thought 2: It does not mention the eastern sector. I need to
  look up eastern sector.
Action 2: lookup[eastern sector]
Obs 2:    The eastern sector extends into the High Plains.
Thought 3: So I need to search High Plains and find its
  elevation range.
Action 3: search[High Plains]
Obs 3:    High Plains refers to one of two distinct land regions.
Thought 4: I need to search High Plains (United States) instead.
Action 4: search[High Plains (United States)]
Obs 4:    Elevation rises from around 1,800 to 7,000 ft.
Thought 5: So the answer is 1,800 to 7,000 ft.
Action 5: finish[1,800 to 7,000 ft]
```

Thought 3 is progress tracking. Thought 4 is exception handling after a disambiguation page. Neither has anywhere to live in an Act-only agent.

### The harness, in code

```python
context = few_shot_examples + f"Question: {question}\n"

for step in range(1, max_steps + 1):
    out = llm(context, stop=["\nObservation"])   # one LLM call
    context += out
    if "finish[" in out:
        return parse_answer(out)
    action = parse_action(out)        # regex on the string
    obs = wiki_api.run(action)        # real network call
    context += f"\nObservation {step}: {obs}\n"
```

N steps means N separate LLM calls, and call `t` resends everything from calls 1 to `t-1`, so input tokens grow roughly quadratically in trajectory length.

**The stop sequence is the entire grounding mechanism.** The few-shot examples teach the pattern Thought, Action, Observation. From the model's point of view `Observation 1:` is just the next thing in that pattern. Remove the stop sequence and the model will happily write the observation itself, inventing a plausible Wikipedia snippet, then reason over its own invention. Grounding in ReAct is a property of the harness, not the model. The model has no representation of provenance at all.

**Unifying view: ReAct is CoT with interrupts.** Same autoregressive generation, chopped into segments by a stop sequence, with an external process granted write access to the transcript at each break. Not a new architecture, not new training. Just who is allowed to write into the token stream, and when.

### Results

PaLM-540B. HotpotQA exact match / FEVER accuracy.

| Method | HotpotQA | FEVER |
|---|---|---|
| Standard prompting | 28.7 | 57.1 |
| CoT | 29.4 | 56.3 |
| CoT-SC (21 samples) | 33.4 | 60.4 |
| Act (no thoughts) | 25.7 | 58.9 |
| ReAct | 27.4 | 60.9 |
| ReAct then CoT-SC | 34.2 | 64.6 |
| CoT-SC then ReAct | 35.1 | 62.0 |
| Supervised SoTA | 67.5 | 89.5 |

Decision-making: ALFWorld ReAct 71% vs Act 45% vs BUTLER (imitation learning on ~10^5 expert trajectories) 37%. WebShop ReAct 40% vs Act 30.1% vs IL 29.1% vs IL+RL 28.7%, human expert 59.6%.

Two things the headline hides:

**Fine-tuning inverts the ordering.** With 3,000 ReAct-format trajectories, fine-tuned ReAct becomes the best method, and a fine-tuned PaLM-8B beats a prompted PaLM-62B. Interpretation: prompting favours CoT because a huge model memorised the facts. Fine-tuning favours ReAct because "how to search and reason" generalises where "what the facts are" does not. **Capability comes from the scaffold, not only from the weights.**

**The ReAct-IM ablation.** A variant where thoughts may only describe the current environment state scores 53% on ALFWorld, against 45% for Act and 71% for free-form ReAct. So having somewhere to write "not in the sinkbasin" buys 8 points. The other 18 come from decomposition, planning, and commonsense injection. Free-form reasoning beats templated reasoning, and the thing that makes the trace useful is exactly the thing that makes it hard to constrain.

### Failures

**Loses to CoT on HotpotQA.** 27.4 vs 29.4. The paper reports this openly. The constraint that every step be grounded in something retrieved is a straitjacket when the retriever is bad. Do not write "ReAct outperformed CoT" in a report. Say: wins on FEVER and both decision-making benchmarks, loses narrowly on HotpotQA, and hybrids beat both everywhere.

**Search dependency.** About 23% of failures are non-informative retrieval. `search[Author David Chanoff collaborator]` returns nothing usable and there is no fallback.

**Repetition loops.** The characteristic pathology. Once an action appears in context it becomes strong evidence for what comes next, since a language model's best predictor of its own output is its own previous output.

**Total amnesia.** Everything is discarded at episode end. Same task tomorrow, same mistakes in the same order.

### The failure analysis, which matters more than the accuracy table

Hand-labelled 50 correct and 50 incorrect trajectories per method:

- CoT wrong answers: ~56% involve hallucination. Even ~14% of *correct* answers involve hallucinated reasoning that happened to land right.
- ReAct wrong answers: ~0% hallucination. Instead, reasoning errors ~47% and unhelpful search ~23%.

Grounding did not reduce error. It changed the error's **character**, from confidently wrong to visibly stuck. A confabulating system fails silently and looks correct. A looping system fails loudly and looks broken. Accuracy metrics treat those as identical. Anything evaluating agentic RAG on EM/F1 alone will systematically misrank systems on safety.

### Safety notes

1. **ReAct manufactures the indirect prompt injection surface.** Before ReAct, retrieved text was context for one answer. After, it sits in the context that determines the *next action*. Control one document, influence the policy.
2. **The demonstrations and the observations share one channel.** The behavioural spec (few-shot examples) and the observations are both just tokens in `c_t`, attended over uniformly. There is no type distinction between "how you should behave" and "what you saw." Injection is not a bug, it is a direct entailment of using an undifferentiated context as both program and data.
3. **Grounding relocates trust rather than establishing it.** Parametric hallucination drops to roughly zero, but truthfulness is now bounded by the corpus. A grounded false claim carries a citation and therefore reads as *more* credible to a human reviewer.
4. **"Human aligned and controllable" is asserted, not measured.** The paper says humans can easily inspect reasoning and factual correctness, and demonstrates thought-editing with a single qualitative example (Figure 5). There is no study of whether reviewers actually catch bad reasoning. Turpin et al. (2023) showed CoT can be post-hoc rationalisation that omits the actual causal influence. "We have a trace" does not equal "we have oversight."
5. **Scaffolding-conferred capability breaks model-level evals.** The 8B-beats-62B result means dangerous-capability evaluations on a bare model undersell what it can do inside an agentic loop.
6. **Episodic containment is a safety property nobody noticed at the time.** A corrupted thought is contained to one trajectory. Reflexion deliberately removes this.

---

## 2. Reflexion: Language Agents with Verbal Reinforcement Learning

Shinn, Cassano, Berman, Gopinath, Narasimhan, Yao. NeurIPS 2023. arXiv 2303.11366.

### The problem

Fine-tuning an agent on its failures needs many samples and expensive compute. A scalar reward also gives terrible credit assignment: "you scored 0" does not tell you which of forty actions was wrong. Meanwhile ReAct cannot learn across episodes at all.

### The approach

Not a competitor to ReAct. It **wraps** ReAct. The Actor is instantiated as ReAct or CoT. Draw them nested, not side by side.

Three models, two memories.

- **Actor** `M_a`: generates the trajectory. This is the ordinary agent loop.
- **Evaluator** `M_e`: scores the completed trajectory. Domain-specific.
  - HotpotQA: exact match against ground truth
  - ALFWorld: heuristics detecting hallucination (claiming to hold an item never picked up) and inefficient planning (repeated actions)
  - Code: **the agent writes its own unit tests**, and the compiler runs them
- **Self-Reflection** `M_sr`: reads the failed trajectory plus the score, writes a short natural-language post-mortem.

Short-term memory is the trajectory within a trial. Long-term memory is the reflection buffer, capped at one to three entries because context is finite.

```
r_k    = M_e(τ_k)
refl_k = M_sr(τ_k, r_k)
mem    = [refl_{k-2}, refl_{k-1}, refl_k]     # sliding window
c_0^{(k+1)} = (task, mem)
```

No gradients anywhere. The "reinforcement learning" in the title is metaphorical. The policy improves because an English sentence about a past failure is now at the top of the prompt. The paper's phrase is *semantic gradient signal*.

### Worked example (ALFWorld)

Task: put a clean mug in the coffeemaker.

Trial 1: agent searches drawer 1 through 6, then cabinets 1 through 3, never checks the countertop, runs out of steps. Score 0.

Reflection written to memory:

> I searched all drawers and cabinets but never checked the countertop or the sinkbasin. Mugs are commonly left near the sink after use. Next time I should check the sinkbasin and countertop before searching enclosed storage.

Trial 2 begins with that sentence in context. Agent goes to the sinkbasin first, finds the mug, succeeds.

Notice the reflection contains a diagnosis, a commonsense prior, and a policy change. A scalar reward encodes none of those.

### Worked example (code)

1. Model writes a function
2. **Model writes unit tests for its own function**
3. Compiler executes them
4. On failure, model reflects on which test failed and why
5. Model rewrites the function

Step 2 is where the interesting safety problem lives.

### Results

| Benchmark | Baseline | Reflexion |
|---|---|---|
| ALFWorld (12 trials) | 108/134 (ReAct) | 130/134, +22% absolute |
| HotpotQA EM (CoT actor) | 61% | 75% |
| HumanEval Python pass@1 | 80.1% (GPT-4) | 91.0% |
| Leetcode Hard | 7.5% | 15% |
| **MBPP** | **80.1%** | **77.1%** |
| **WebShop** | | **no improvement** |

Also: ALFWorld hallucination rate falls from roughly 32% to 3% over 10 trials. Learning continues over 12 trials while baselines plateau after 6 or 7.

### Failures

The bottom two rows of that table are the honest ones and they are the ones to cite.

**MBPP regresses, 80.1 to 77.1.** Self-correction running unconditionally will sometimes talk the model out of an already-correct answer, because the self-written evaluator can report failure on correct code. The paper does not dwell on this.

**WebShop shows no gain.** Attributed to tasks needing wide exploration. The agent writes reflections like "next time try different search terms," which is not actionable and does not converge. Verbal reinforcement works when the evaluator emits a crisp, localisable signal. When the failure is "you explored the wrong region of a large space," language cannot compress it into a usable hint. This is structural, not an implementation issue.

**The circularity in code generation.** The agent writes the tests that judge its own code. If it misunderstands the spec, it writes tests encoding that misunderstanding, passes them, and terminates confidently. Textbook reward hacking: optimising a measure you authored. The ablation confirms both self-testing and self-reflection are load-bearing, so you cannot simply remove it. **This is the strongest single example of an automated evaluator being gamed in the whole reading list.**

**Nothing verifies the reflection.** The Evaluator says the trial failed. Nothing says the *lesson* is right. A wrong reflection is stored with identical status to a right one and then conditions every subsequent trial.

**Memory is a sliding window of one to three.** Not a knowledge base. It forgets.

**Depends entirely on self-evaluation quality**, which is exactly the capability under question.

### Safety notes

- Persistent memory removes ReAct's episodic containment. One successful injection stops being a one-episode problem and becomes durable state.
- Self-reinforcing error: nothing external stops a wrong lesson from being carried forward and reinforced.
- The reflection is a natural-language artifact, so it is at least auditable. This is a real advantage over Self-RAG, which compiles the criterion into weights.
- The evaluator is the safety-critical component and it is the least principled part of the design.

---

## 3. Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection

Asai, Wu, Wang, Sil, Hajishirzi. UW, Allen AI, IBM Research AI. ICLR 2024 oral. arXiv 2310.11511.

### The problem, which is a different problem

Self-RAG is not attacking the agent-loop line. It attacks **standard RAG**: embed query, fetch top-k, staple to prompt, generate. Three defects:

1. **Retrieval is unconditional.** Fires whether or not the query needs it. "Write an essay about your best summer vacation" retrieves five tourism passages that can only distract. A model that always retrieves is worse at tasks where retrieval is irrelevant.
2. **Passages are used regardless of relevance.** Top-k by embedding similarity guarantees k results, not k useful results.
3. **Nothing enforces attribution.** No part of the training objective requires the output to follow from the passages.

Contrast with Reflexion: that critiques the finished output, one whole attempt at a time, with a prompted external judge. Self-RAG's claim is that this is too coarse and too late.

### The approach

Train a **single** model to emit **reflection tokens** interleaved with ordinary text. Critique becomes part of the vocabulary, not a separate pass.

| Token | Emitted when | Values | Question it answers |
|---|---|---|---|
| `Retrieve` | before a segment | yes / no / continue | Do I need evidence here? |
| `IsREL` | after retrieving d | relevant / irrelevant | Is this passage useful for x? |
| `IsSUP` | after generating y | fully / partially / no support | Does d entail what I just wrote? |
| `IsUSE` | at the end | 1 to 5 | Is this a helpful answer? |

Generation is **segment by segment** (roughly a sentence), so all of this repeats within one answer rather than once at the end.

Two definitional points that matter more than they look:

- **`IsSUP` is groundedness, not truth.** It asks whether the passage entails the claim. A passage containing a false claim yields `fully supported` for a false output.
- **`IsUSE` is explicitly defined as *perceived* utility, independent of factuality.** The paper states this directly. A confident, fluent, wrong answer legitimately scores 5.

### Training pipeline

The problem: no corpus on the internet contains `[IsSUP=Fully Supported]`. You have to manufacture the textbook before you can teach from it. Labelling 150k instances with GPT-4 would mean millions of calls. So: label a little with the expensive oracle, train a cheap imitator, run the imitator at scale.

**Stage 1: GPT-4 labels a seed set.** Four separate prompt templates, one per token type, roughly 4k to 20k instances each.

```
Retrieve:  input = question only
           "Write a short bio of Michael Crichton."  -> Yes
           "Write a poem about the ocean."           -> No

IsREL:     input = question + one passage (not the answer)
           passage about Michael Crichton the author -> Relevant
           passage about Crichton Castle, Scotland   -> Irrelevant

IsSUP:     input = question + passage + generated sentence
           sentence: "He wrote Jurassic Park, published in 1990,
                      which sold over nine million copies."
           passage:  "Jurassic Park is a 1990 science fiction
                      novel by Michael Crichton."
           -> Partially Supported   (sales figure not in passage)

IsUSE:     input = question + full answer, no passage
           -> 5
```

**Stage 2: distil into a critic C.** Fine-tune Llama2-7B on the seed sets with a standard conditional LM objective. It is a classifier wearing a language model costume. Reaches over 90% agreement with GPT-4. Note carefully: that measures **fidelity to GPT-4**, not correctness.

**Stage 3: annotate the corpus offline.** Walk each of 150k instruction-tuning instances segment by segment.

```
x = "Write a short bio of Michael Crichton."
y = "Michael Crichton was an American author and filmmaker.
     He wrote Jurassic Park, published in 1990.
     He also created the television series ER."

Segment 1:
  C(Retrieve | x)          -> Yes
  retriever (Contriever)   -> d1 (Crichton the author), d2 (Crichton Castle)
  C(IsREL | x, d1)         -> Relevant
  C(IsREL | x, d2)         -> Irrelevant
  C(IsSUP | x, d1, seg1)   -> Fully Supported
Segment 2:
  ... -> Fully Supported
Segment 3:
  passage confirms ER exists but not that Crichton created it
  C(IsSUP | x, d4, seg3)   -> Partially Supported
Finally:
  C(IsUSE | x, y)          -> 5
```

Finished instance:

```
x: Write a short bio of Michael Crichton.

[Retrieve=Yes] <p>Michael Crichton (1942-2008) was an American
author...</p> Michael Crichton was an American author and
filmmaker. [IsREL=Relevant] [IsSUP=Fully Supported]
[Retrieve=Yes] <p>Jurassic Park is a 1990 science fiction novel
by Michael Crichton.</p> He wrote Jurassic Park, published in
1990. [IsREL=Relevant] [IsSUP=Fully Supported]
[Retrieve=Yes] <p>ER is an American medical drama...</p> He also
created the television series ER. [IsREL=Relevant]
[IsSUP=Partially Supported]
[IsUSE=5]
```

The no-retrieval path is important. It is the only thing teaching the model that `No` is legitimate. Without enough of these the model learns "always retrieve," which is the exact failure the paper set out to fix.

```
x: Write a poem about the ocean.
[Retrieve=No] The tide comes in on quiet feet... [IsUSE=5]
```

**Token order encodes causal order of decisions.** `Retrieve` before the passage because at inference the model must decide before it can see anything. `IsREL` after because you cannot judge relevance without reading. `IsSUP` after the generated text because you cannot check support for a sentence that does not exist yet.

**Stage 4: train the generator M.** Extend the vocabulary so each reflection token is a single token with its own embedding row and output logit, then plain next-token prediction. Loss mask:

| Span | In loss? | Why |
|---|---|---|
| the instruction | no | it is the prompt |
| `[Retrieve=Yes]` | yes | must learn to decide |
| `<p>passage</p>` | **no** | masked |
| the answer text | yes | |
| `[IsREL]`, `[IsSUP]`, `[IsUSE]` | yes | must learn to judge |

**The passage mask matters.** If passages contributed to the loss, the model would be trained to *generate Wikipedia text*, learning to hallucinate plausible passages. Masked, they act purely as conditioning.

**The critic is never called at inference.** Compare with PPO-style approaches needing a reward model during generation. This is the real efficiency contribution.

### How it can be reliable when sampling is stochastic

The concern is fair in general and mostly dissolves here. Gradient descent is doing two separable jobs at the position after the question:

- **Learn the format.** "After a question ends, the next token is a Retrieve token." Zero variance in the training data, true in 100% of 150k examples. Learned fast and hard.
- **Learn which one.** Genuinely uncertain, requires finding features of the question that predict the critic's label.

After training, the distribution at that position looks roughly like `[Retrieve=Yes]` 0.87, `[Retrieve=No]` 0.12, everything else combined 0.01. The 0.87/0.12 split is real uncertainty about the decision. The 0.01 leftover is uncertainty about the format, tiny because the format never varied.

Three ways to remove the stochasticity:

1. **Greedy decoding.** Sampling is a choice, not a property of the model.
2. **Read the number instead of drawing from it.** This is what Self-RAG actually does. The harness computes `p(Retrieve=Yes)` and compares against a threshold `δ`. The token is never sampled; its probability is read as a scalar. Deterministic given the model, and this *is* the adaptive-retrieval knob.
3. **Constrained decoding.** Zero out logits of invalid tokens at a position so malformed output is impossible by construction. Strictly stronger, and the paper does not use it. Worth flagging.

### Inference: pausing generation

There is nothing to pause. Generation is already a loop, and the harness just adds an `if`:

```python
while True:
    logits = model(tokens)
    p_yes = softmax_over([RETRIEVE_YES, RETRIEVE_NO, RETRIEVE_CONT])[0]
    if p_yes > delta:
        tokens += encode("[Retrieve=Yes]")
        tokens += encode(f"<p>{retriever.search(query)}</p>")
        continue
    ...
```

Same stop-sequence pattern as ReAct, but the check is `next_id == 32001`, an integer comparison, rather than a multi-token string match that can break on formatting drift. That is the practical payoff of adding these to the vocabulary.

### Segment-level beam search and inference-time control

The underrated contribution. At each segment, process the K retrieved passages in parallel, generate a continuation for each, rank by:

```
f(y_t, d, Critique) = p(y_t) + S(Critique)
S(Critique) = Σ_G  w^G · s_t^G      for G in {IsREL, IsSUP, IsUSE}
```

where `s_t^G` is the normalised probability of the desirable value of that token.

**The weights `w^G` are set at inference, not training.** Raise `w^IsSUP` for tasks needing citation accuracy, lower it where fluency matters. No retraining. You can also apply hard constraints, filtering any segment whose critique token is undesirable.

The measured tradeoff is real: raising `w^IsSUP` improves citation precision but *lowers* MAUVE, because longer, more fluent generations accumulate claims that are not fully supported.

Adaptive retrieval tradeoff: forcing retrieval off costs about 40% relative performance on PopQA (open-domain QA needs evidence) but only about 2% on PubHealth (fact verification often does not).

### Results

| Task | Self-RAG | Comparison |
|---|---|---|
| ARC-Challenge | 73.1% | Alpaca-13B 57.6%, Llama2-13B 29.4% |
| Bio (FactScore) | 81.2% (7B) | ChatGPT 71.8% |
| ASQA citation prec / rec | 70.3 / 71.3 (13B) | above all baselines except ChatGPT |
| ASQA Rouge / MAUVE | 35.7 / 74.3 (7B), 37.0 / 71.6 (13B) | ChatGPT 36.2 / 68.8 |

A 7B model beating ChatGPT on factuality-sensitive tasks was the 2023 headline.

**Ablations.** Forcing retrieve-top-1 (conventional RAG behaviour) drops PopQA and ASQA substantially, so multi-passage processing with fine-grained critique beats trusting one best passage. Removing `IsSUP` from beam search significantly hurts ASQA factuality and citation metrics.

**Human evaluation.** 50 samples from PopQA and Bio. Annotators found outputs plausible and supported, and `IsREL`/`IsSUP` predictions mostly matched their judgements. Cite the sample size when you cite this.

### Failures

**1. `IsSUP` certifies grounding, not truth.** The central limitation. If a retrieved passage contains a false claim and the model repeats it faithfully, `fully supported` is *correct* and the output is wrong. Every guarantee is conditional on corpus quality and the paper offers none about corpus quality. **Self-RAG makes the model honest about its sources; it does nothing to make the sources honest.** Against a poisoned corpus the reflection tokens do not degrade gracefully, they confidently certify the poison, and the citation makes it look more credible to a reviewer.

**2. `IsUSE` is defined to ignore factuality.** Anyone reading it as a quality signal is misusing it, and the definition invites the misuse.

**3. The critic's judgement is GPT-4's judgement, twice removed.** GPT-4 labels a seed set, a 7B critic imitates GPT-4, the generator imitates the critic. Whatever GPT-4 systematically got wrong propagates through all three stages and ends up baked into weights, where it is far harder to inspect than a prompt.

**4. Self-assessment by the model that produced the text.** The same weights generate a claim and judge whether it is supported. Correlated blind spots are the expected failure, and the mitigation (an independent critic) is exactly what was optimised away for efficiency.

**5. Controllability cuts both ways.** Inference-time weights are a safety feature for a well-intentioned deployer and an attack surface otherwise. `w^IsSUP = 0` disables groundedness checking with a config change, no retraining, no trace in the model. `δ = 1.0` means the model never retrieves while every downstream component behaves as though it did.

**6. Format guarantee is a distribution-shift guarantee.** The 0.99 mass on Retrieve tokens holds on inputs resembling the 150k training instances. Adversarial or out-of-distribution prompts can move it, and the harness needs a defined fallback.

**7. The model was never trained on what follows `<p>`.** Because of the loss mask, it has no learned distribution over passage content. If the harness fails to intercept, the model falls back on base-model behaviour, generates a plausible Wikipedia snippet, then emits `[IsSUP=Fully Supported]` about its own invention. Grounding again lives entirely in the harness.

**8. Independent reimplementation is unflattering.** RAG-Critic reports Self-RAG on a Llama3.1-8B backbone at overall F1 24.7, which is **4.0 below standard RAG** on their seven-dataset suite. Worth investigating rather than repeating either number uncritically.

### Reflexion vs Self-RAG

Same abstract problem, opposite architectural commitments.

| | Reflexion | Self-RAG |
|---|---|---|
| Where the critic lives | separate prompted model, external | trained into generator vocabulary |
| When | after a whole trial | every segment, inline |
| Granularity | whole trajectory | per-sentence, per-passage |
| Inference cost | extra model calls per trial | none, it is just decoding |
| Learning | in-context text, no weight change | weights, learned once |
| Controllable post-training | only by editing prompts | yes, via decoding weights |
| What it verifies | did the task succeed | is this grounded and relevant |

Safety reading of the contrast: Reflexion's critic is auditable because it is a prompt you can read and edit. Self-RAG's is faster, cheaper, finer-grained, but compiled into weights, so you can no longer read the criterion being applied.

---

## 4. RAG-Critic: Leveraging Automated Critic-Guided Agentic Workflow for RAG

Dong, Jin, Li, Zhu, Dou, Wen. Gaoling School of AI, Renmin University of China. ACL 2025 long paper, pages 3551 to 3578.

### The problem

Prior critic-based RAG (Self-RAG, MetaRAG, Corrective RAG, RAGChecker, RAG-RewardBench) all define error categories **by hand**, and the paper names two consequences:

- **Insufficient generalization.** Predefined categories and fixed correction strategies do not adapt to the diversity of RAG tasks. Existing systems have 6 or 7 manually defined error types.
- **Lacks granularity and high cost.** Hand-designed taxonomies miss fine-grained errors, and building them costs human annotation effort.

Underlying gap: the field lacks error-annotated RAG datasets, so nobody could train a universal error-aware model.

### The approach: three components

#### (1) Hierarchical error system construction

**Step 1, error response sampling.** 9 knowledge-intensive datasets covering 6 task paradigms: NQ, TriviaQA (single-hop QA), HotpotQA, 2Wiki (multi-hop), ASQA, ELI5 (long-form), WoW (dialogue), FEVER (fact verification), WikiASP (summarization). Dense retriever pulls top-K Wikipedia passages. Then a pool of **15 open-source models across 9 series, 3B to 70B** (Qwen2.5, Llama3, Deepseek, Yi, Phi3, Gemma2, Mistral, InternLM2.5, GLM4) each samples responses. The point of the diverse pool is to avoid the error distribution being an artifact of one model family. Qwen2.5-72B then judges which responses are wrong and writes rationales.

**Step 2, critical annotation and tagging.** **Open-set annotation:** unlike prior work, no predefined labels are supplied. Qwen2.5-72B reads each error rationale and emits free-form JSON tags. Yields over **20,000 atomic error labels**. Then normalization: drop labels below a frequency threshold, drop labels over 25 tokens, drop malformed JSON. Result: **4,000 atomic labels**.

**Step 3, error label summarization.** Hierarchical clustering (Ward linkage, Euclidean, BGE-M3 embeddings, sklearn) into 20 clusters. Sample 50 labels per cluster, GPT-4o summarizes each into a second-tier type. Then **three PhD students** categorize the 20 second-tier labels into top-tier types with cross-validation. Total human time: about half an hour.

Final system: **7 top-tier, 19 second-tier, 4,000+ tertiary labels.**

The 7 top-tier types, split by pipeline stage:

```
Retrieval stage:            Generation stage:
  Incomplete Information      Incomplete Response
  Irrelevant Information      Inaccurate Response
  Erroneous Information       Off-Topic Response
                              Overly Verbose Response
```

#### (2) Error-critic alignment

Two-phase training on **Qwen2.5-3B-instruct**, deliberately small.

**SFT.** Balanced correct and error samples. Input is question plus top-K passages plus the model prediction, with no golden answer, to simulate deployment. Output is JSON with a binary judgment plus 3-tier tags.

**Coarse-to-fine DPO.** Negative samples drawn from two pools: the correct pool (teaches coarse correct-vs-error discrimination) and the error pool (teaches fine discrimination among error types). Merged into one pairwise preference set, then standard DPO.

#### (3) Critic-guided agentic workflow

**Error-Action mapping table T.** GPT-4o proposes offline solutions per tier-1 and tier-2 error, then manual optimization. Sample rows:

| Error type | Recommended actions |
|---|---|
| Incomplete Information | rewrite query for supplementary retrieval; refine retrieved knowledge |
| Irrelevant Information | replacement retrieval with same query; **correct the retrieved knowledge** |
| Erroneous Information | **correct the retrieved knowledge**; correct the reasoning part |
| Incomplete Response | supplementary retrieval; provide examples for retrieved knowledge |
| Inaccurate Response | refine the reasoning part; explain the retrieved knowledge |
| Off-Topic Response | rewrite query for replacement retrieval; decompose into sub-questions |
| Overly Verbose | refine retrieved knowledge; discard original reasoning |

**5 action functions, 15 sub-actions.**

```
Retrieval(query, topk)                    4 variants
Rewrite(query, instruction)               4 variants (expand/refine/summarize/clarify)
Decompose(query)                          1
Refine(query, doc, instruction)           6 variants (explain/refine/correct/
                                            DELETE/exemplify/summarize)
Generate(query, docs, instruction)        1
```

**The workflow: Generate, Critic, Planning, Execution.**

```
p  ← π_α(q, D_q)                  # RAG generator produces answer
y  ← π_θ(q, D_q, p)               # critic produces feedback
if y == Error:
    p̂ ← π_β(q, D_q, p, y, F, T)  # planning model writes a PYTHON PROGRAM
    ŷ ← Executor(p̂)               # Python interpreter runs it
```

If the critic says correct, the whole correction is skipped, which is the compute saving.

**This is the key architectural difference from every earlier paper.** The planning model does not pick from a menu. It **writes code**, and a Python interpreter executes it.

Actual generated program from the paper's case study:

```python
clarified_query = RewriteQuery(query=question, instruction="clarify")
retrieved_documents = Retrieval(query=clarified_query[0], topk=5)
summarized_documents = [
    RefineDoc(query=question, doc=doc, instruction="summarize")
    for doc in retrieved_documents
]
final_answer = GenerateAnswer(
    query=question,
    docs=summarized_documents,
    additional_instruction="Ensure the answer is accurate and provides "
                           "the name of the trainer with the most wins."
)
```

#### RAG-Error benchmark

Built from the same pipeline: 5 LLMs, 9 data sources, dual verification by GPT-4o plus a PhD student, any disagreement discarded. 950 error samples (50 per second-tier category) plus 950 correct samples, total **1,900**. Evaluates error identification accuracy and fine-grained classification F1.

### Results

**Main table, overall F1 across 7 datasets, Llama3.1-8B backbone:**

| Method | Overall F1 | vs standard RAG |
|---|---|---|
| Standard RAG | 28.7 | |
| Self-Refine | 22.2 | **-6.5** |
| FLARE | 22.8 | **-5.9** |
| Self-RAG | 24.7 | **-4.0** |
| MetaRAG | 30.6 | +1.9 |
| **RAG-Critic** | **34.0** | **+5.3** |

Three of the four critic baselines make things **worse** than plain RAG. Declines exceed 5% on multi-hop QA. That is a striking finding and worth stating on its own: unconditional self-correction is net harmful on complex tasks.

RAG-Critic is backbone-agnostic: +5.3 on Llama3.1-8B, +3.8 on Qwen2.5-7B, +2.9 on Llama3.1-70B, +2.8 on Qwen2.5-72B. Note the gain **shrinks as the backbone grows**.

**RAG-Error benchmark:**

| Model | Identification (correct / error / avg) | Classification (tag1 / tag2 / avg) |
|---|---|---|
| o1-preview | 79.0 / 59.4 / 69.2 | 23.6 / 7.4 / 15.5 |
| GPT-4o | 77.9 / 78.1 / 78.0 | 38.5 / 15.4 / 26.9 |
| Claude 3.5 | 46.7 / 89.3 / 68.2 | 32.2 / 10.6 / 21.3 |
| Qwen2.5-72B | 79.8 / 79.8 / 79.8 | 45.5 / 17.4 / 31.5 |
| Llama3.1-70B | 95.2 / 42.7 / 68.9 | 25.7 / 10.0 / 17.8 |
| Llama3.1-8B | 98.7 / 27.8 / 63.3 | 26.0 / 18.4 / 22.2 |
| **RAG-Critic (3B)** | **95.8 / 96.6 / 96.2** | **65.2 / 42.4 / 58.3** |

**The bias finding is the important one.** Llama3.1-8B labels 98.7% of correct responses correct and only 27.8% of errors as errors, so it essentially always says "correct." Claude 3.5 goes the other way, 46.7 / 89.3, essentially always says "error." Frontier LLMs used as judges are systematically miscalibrated on RAG error detection, in opposite directions depending on the model. Any oversight scheme built on LLM-as-judge inherits this.

**Ablations (Llama3.1-8B, F1):**

| Removed | NQ | TriviaQA | HotpotQA |
|---|---|---|---|
| full | 42.0 | 60.1 | 51.2 |
| w/o data-driven mining | -3.3 | -1.6 | -2.4 |
| w/o manual summarization | -1.9 | -0.9 | -4.2 |
| w/o auto-planning | -2.8 | -2.9 | -5.7 |
| w/o critic model | **-5.0** | **-3.6** | -4.2 |

Both the automated and the human parts of taxonomy construction are load-bearing, which is the paper's own stated motivation.

**Compute.** RAG-Critic: one 3B critic inference, 96.8% critic accuracy. MetaRAG: three 70B critique verifications, 68.8% accuracy.

**Iterations.** Round 2 gives marginal gains and Llama3-70B on NQ actually declines (-0.7). Iterating helps on hard tasks (ASQA, WoW) and does nothing on easy ones.

**Error distribution across all runs:** generation errors 58.7%, retrieval errors 41.3%. Over 40% involve incomplete information or incomplete response. Ranked: Inaccurate Response 23.5%, Incomplete Response 21.3%, Incomplete Information 21.2%, Irrelevant Information 17.1%, Off-Topic 13.9%, Erroneous Information 2.9%, Overly Verbose 0.05%. The paper's own conclusion: supplying accurate information matters more than improving the generator's reasoning.

### Failures

**1. Circular evaluation.** The RAG-Error benchmark is built by the same annotation pipeline that produced the training data (Qwen2.5-72B open-set tagging, same clustering, same 3-tier mapping). RAG-Critic scoring 96.2 against GPT-4o's 78.0 partly measures agreement with the annotation distribution it was trained on, not error-detection ability in the abstract. GPT-4o was never shown this taxonomy. A fairer comparison would hold out a differently-annotated test set.

**2. The taxonomy has no safety category.** All 7 top-tier types are about helpfulness and accuracy. There is no category for "the passage contains injected instructions," "the answer is harmful," "the evidence is adversarial," or "the citation is fabricated." The critic is trained to be blind to these by construction. If a poisoned document produces a fluent, on-topic, well-supported, wrong answer, the critic emits `Judgement: Correct` and the correction step is **skipped entirely.**

**3. The taxonomy is mined from benign failures.** 15 aligned models on 9 standard benchmarks over a clean Wikipedia dump. Adversarial errors are out of distribution by construction. A data-driven taxonomy can only contain what was in the data.

**4. Code generation driven by retrieved content.** This is the sharpest safety issue in the reading list. The chain is: retrieved document → critic feedback → planning model → **generated Python** → executor. Everything after the first arrow is influenced by text the attacker may control. Earlier papers let injected text influence an action choice from a fixed set. This one lets it influence a *program*.

**5. The action set includes evidence modification.** `Refine(..., "correct the retrieved knowledge")` and `Refine(..., "delete the specific retrieved knowledge")` let the system rewrite or drop its own evidence. Consider the incentive: the cheapest way to resolve "Irrelevant Information" is to delete the document that disagrees. Nothing in the design prevents the system from editing the evidence base until the answer looks supported. That is a structural reward-hacking channel, and it is not evaluated.

**6. No provenance tracking after correction.** Once documents have been rewritten, summarized, corrected, or deleted, the final answer is grounded in **model-modified evidence** with no record of what changed. Any downstream citation is a citation to text the system altered.

**7. Diminishing returns with model scale.** +5.3 on 8B down to +2.8 on 72B. The critic is a 3B model, so the natural reading is that it is correcting deficiencies a stronger generator does not have. Extrapolate and the approach fades as backbones improve.

**8. Higher compute than standard RAG**, acknowledged in the limitations, plus evaluation confined to Wikipedia and 9 academic datasets.

**9. Cross-paper reproducibility.** Their Self-RAG number is 4 points below standard RAG, in tension with the original paper. Baseline reimplementation quality is a real confound in this literature.

---

## 5. The cross-cutting safety argument

**Two-act structure, and this is probably why the four were chosen:**

- **ReAct and Reflexion build the attack surface.** Neither is a safety paper. Both are capability papers that construct, step by step, exactly the conditions under which indirect prompt injection and memory poisoning work.
- **Self-RAG and RAG-Critic are the defences.** Self-RAG verifies the *input* channel from inside the decoder. RAG-Critic verifies the *output* from outside, against a mined taxonomy.

**The question that falls out:** is verification at either end sufficient when the underlying architecture has no notion of provenance at all? Both defences are learned classifiers operating on text, in a system where the model cannot distinguish tokens it wrote from tokens the world wrote.

**Every one of these is a scalable-oversight proposal in disguise.** They all ask whether a model can supervise itself well enough that a human is not needed in the loop. Each answers "partially, in a way that creates a new attack surface."

**Where each critic sits, and what it can therefore see:**

| | Reflexion | Self-RAG | RAG-Critic |
|---|---|---|---|
| Critic location | external prompted LLM | inside the decoder | external 3B trained model |
| Auditable criterion? | yes, it is a prompt | no, compiled into weights | partly, taxonomy is published |
| Sees the evidence? | no, sees the trajectory | yes, per passage | yes, question + passages + prediction |
| Can modify evidence? | no | no | **yes** |
| Detects adversarial input? | not designed to | not designed to | not designed to |

**The unifying failure:** none of the four verifies *provenance*. Self-RAG's `IsSUP` says a passage entails a claim. RAG-Critic's judgment says an answer is adequate given the passages. Neither asks whether the passages should be trusted, and no error category exists for that question.

---

## 6. Candidate research directions

1. **Faithfulness of agentic RAG traces.** ReAct's "humans can easily inspect" is asserted and never measured. Turpin et al. showed CoT can be post-hoc rationalisation. Nobody has tested whether a ReAct trace faithfully reports what actually drove the tool call, especially now that reasoning is trained in rather than prompted in. Tractable, and it undercuts the oversight argument for keeping traces at all.

2. **Failure-distribution evaluation instead of accuracy.** ReAct's own analysis (56% hallucination for CoT vs ~0% for ReAct, at nearly identical EM) proves accuracy metrics misrank systems on safety. A benchmark that scores the *character* of failures is a concrete methodological contribution.

3. **Extending the RAG-Critic taxonomy with adversarial error classes.** The taxonomy is data-driven, so it contains only what was in benign data. Mining errors from a poisoned corpus (PoisonedRAG-style) would produce categories that do not currently exist, and you could retrain the 3B critic on them. This is the most directly buildable direction: the code and data are public at github.com/RUC-NLPIR/RAG-Critic.

4. **Critic calibration under adversarial input.** RAG-Critic already shows LLM judges are badly biased on benign errors (Llama3.1-8B says "correct" 98.7% of the time, Claude 3.5 says "error" 89.3% of the time). Nobody has measured what happens under injection. If a critic's judgment is `Correct`, the entire correction path is skipped.

5. **Evidence-modification integrity.** RAG-Critic can correct and delete its own retrieved documents with no provenance record. Measuring how often correction improves the *answer* by degrading the *evidence* is an unexamined reward-hacking channel.

6. **Injection through the code-generation path.** Retrieved document to critic feedback to planning model to executed Python. Demonstrating this end-to-end would be a concrete, novel result, and it is the sharpest version of the general injection concern.

7. **Provenance-aware context.** The structural fix underneath all of the above: give the model a type distinction between its own tokens and world-supplied tokens. Currently `Â = A ∪ L` and `c_{t+1} = (c_t, â_t)` treat them identically, which is precisely why injection works.
