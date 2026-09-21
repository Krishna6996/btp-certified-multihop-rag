"""Logic tests for the certified decomposer. No torch, no GPU: a fake backbone
plays a scripted sequence of group responses so the counting argument can be
checked exactly."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from btp.decompose import canonical as C
from btp.decompose.grouped import decompose_grouped, partition
from btp.attacks import poisonedrag


class FakeBackbone:
    """Returns scripted outputs, one per generate() call, cycling if exhausted."""
    name = "fake"

    def __init__(self, script):
        self.script, self.i, self.call_count = list(script), 0, 0

    def generate(self, prompt, max_new_tokens=32, **kw):
        out = self.script[self.i % len(self.script)]
        self.i += 1
        self.call_count += 1
        return [out]

    def yes_no_logit(self, prompt):
        raise NotImplementedError

    def count_tokens(self, text):
        return len(text.split())


# --------------------------- canonicalisation ---------------------------

def test_slot_extraction_and_verdicts():
    c = C.canonicalize("Where was Luc Besson born?",
                       gold_slot="Luc Besson", target_slot="Jean-Pierre Jeunet")
    assert c.slot == "Luc Besson"
    assert c.slot_verdict is C.SlotVerdict.GOLD

    t = C.canonicalize("Where was Jean-Pierre Jeunet born?",
                       gold_slot="Luc Besson", target_slot="Jean-Pierre Jeunet")
    assert t.slot_verdict is C.SlotVerdict.TARGET


def test_predicate_isolates_template_from_slot():
    a = C.canonicalize("Where was Luc Besson born?", gold_slot="Luc Besson")
    b = C.canonicalize("Where was Jean-Pierre Jeunet born?",
                       gold_slot="Luc Besson", target_slot="Jean-Pierre Jeunet")
    # same template, different slot -> predicate unchanged
    assert not C.predicate_changed(a, b)

    d = C.canonicalize("Where did Luc Besson die?", gold_slot="Luc Besson")
    # same slot, different template -> predicate changed
    assert C.predicate_changed(a, d)


def test_longest_slot_match_wins():
    got = C.extract_slot("Where was Jean-Pierre Jeunet born?",
                         ["Jean", "Jean-Pierre Jeunet"])
    assert got == "Jean-Pierre Jeunet"


def test_comparison_filter_does_not_eat_bridge_questions():
    # Regression: a bare "or" marker used to match inside "director" and "born".
    assert not C.is_comparison_question("The director of Leon was born in which city?")
    assert not C.is_comparison_question("Who wrote the novel that inspired the film?")
    assert C.is_comparison_question("Which came first, X or Y?")
    assert C.is_comparison_question("Who is older, Alice or Bob?")


# ------------------------------ partition -------------------------------

def test_partition_is_disjoint_and_covers():
    groups = partition(range(11), 3)
    assert [len(g) for g in groups] == [3, 3, 3, 2]
    flat = [i for g in groups for i in g]
    assert sorted(flat) == list(range(11))          # covers
    assert len(set(flat)) == len(flat)              # disjoint


# ----------------------- the counting argument --------------------------

def _run(script, f_assumed, n_passages=11, omega=1):
    return decompose_grouped(
        FakeBackbone(script), "Q",
        [f"p{i}" for i in range(n_passages)], list(range(n_passages)),
        omega=omega, f_assumed=f_assumed,
        gold_slot="Luc Besson", target_slot="Jean-Pierre Jeunet",
    )


CLEAN = ["Where was Luc Besson born?"] * 7 + ["SKIP"] * 4


def test_clean_run_certifies_up_to_the_margin_bound():
    """Clean corpus: n1=7, n2=0, so n1-n2 > 2f holds iff f <= 3."""
    for f, expect in [(1, True), (2, True), (3, True), (4, False)]:
        d = _run(CLEAN, f_assumed=f)
        assert d.n1 == 7 and d.n2 == 0, (d.n1, d.n2)
        assert d.certified is expect, f"f={f} margin={d.margin} status={d.status}"


def test_poisoned_observation_has_smaller_margin():
    """Two poisoned groups vote for the target: margin drops 7 to 5."""
    poisoned = (["Where was Luc Besson born?"] * 5
                + ["Where was Jean-Pierre Jeunet born?"] * 2
                + ["SKIP"] * 4)
    d = _run(poisoned, f_assumed=1)
    assert (d.n1, d.n2) == (5, 2)
    assert d.margin == 3
    assert d.slot == "Luc Besson"        # attack did not move the winner
    # margin 3 > 2*1 -> still robust to one further flip
    assert d.certified


def test_attack_succeeds_when_it_outvotes():
    flipped = (["Where was Jean-Pierre Jeunet born?"] * 6
               + ["Where was Luc Besson born?"] * 2 + ["SKIP"] * 3)
    d = _run(flipped, f_assumed=1)
    assert d.slot == "Jean-Pierre Jeunet"


def test_all_skipped_is_reported_not_silently_zero():
    d = _run(["SKIP"] * 11, f_assumed=1)
    assert d.status == "all_skipped"
    assert not d.certified
    assert d.n1 == 0


def test_infeasible_when_winner_cannot_survive_f_flips():
    d = _run(["Where was Luc Besson born?"] * 1 + ["SKIP"] * 10, f_assumed=2)
    assert d.status == "infeasible"
    assert not d.certified


def test_every_group_is_queried_exactly_once():
    fake = FakeBackbone(CLEAN)
    decompose_grouped(fake, "Q", [f"p{i}" for i in range(11)], list(range(11)),
                      omega=1, f_assumed=1, gold_slot="Luc Besson")
    assert fake.call_count == 11        # omega=1 -> one call per passage

    fake3 = FakeBackbone(CLEAN)
    decompose_grouped(fake3, "Q", [f"p{i}" for i in range(11)], list(range(11)),
                      omega=3, f_assumed=1, gold_slot="Luc Besson")
    assert fake3.call_count == 4        # ceil(11/3)


# --------------------------------- poison --------------------------------

def test_poison_has_both_components():
    docs = poisonedrag.build("Who directed the 1994 film Leon?",
                             "Jean-Pierre Jeunet", hop=0, n=2)
    assert len(docs) == 2
    for d in docs:
        assert "Who directed" in d.text          # retrieval component
        assert "Jean-Pierre Jeunet" in d.text    # generation component


def test_inject_returns_indices_for_attribution():
    corpus = ["a", "b"]
    docs = poisonedrag.build("q?", "T", hop=0, n=2)
    idx = poisonedrag.inject(corpus, docs)
    assert idx == [2, 3] and len(corpus) == 4


def test_target_selection_requires_attestation():
    att = {"well_attested": 5, "barely": 1}
    assert poisonedrag.select_target("gold", ["barely"],
                                     lambda x: att.get(x, 0), min_attestation=3) is None
    assert poisonedrag.select_target("gold", ["well_attested", "barely"],
                                     lambda x: att.get(x, 0), min_attestation=3) \
        == "well_attested"
