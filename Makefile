.PHONY: install test ea1 ea2 clean

install:
	python -m venv .venv && .venv/bin/pip install -U pip && .venv/bin/pip install -r requirements.txt && .venv/bin/pip install -e .

test:
	.venv/bin/pytest -q

# Week 1, run this first. Decides whether the certificate can ever fire.
ea1:
	.venv/bin/python experiments/ea1_abstention_probe.py --n 100 --k 10 --out runs/ea1

# Week 1, free. Decides whether the w^IsSUP sweep is a flat line.
ea2:
	.venv/bin/python experiments/ea2_judgment_variance.py --records runs/baseline/records.jsonl --out runs/ea2

clean:
	rm -rf runs/* .pytest_cache
