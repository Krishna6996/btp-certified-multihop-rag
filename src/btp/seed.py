"""Determinism.

numpy and torch are OPTIONAL here on purpose. The API-backed experiments need
no ML stack at all, and requiring torch to seed a random number generator would
mean a reviewer cannot reproduce the API arm without a GPU box. Seed whatever
is installed, report nothing, fail on nothing.

Ordering variance from list(set(...)) was a real bug in the original baseline.
Use `dedupe` and never iterate a set in a path that affects results.
"""
import os
import random

SEED = 42


def set_seed(seed: int = SEED) -> None:
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)

    try:
        import numpy as np
        np.random.seed(seed)
    except ImportError:
        pass

    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass


def seeded_components() -> dict:
    """Which RNGs were actually seeded. Log this with results so a run is
    reproducible by someone with a different subset of packages installed."""
    out = {"python_random": True, "numpy": False, "torch": False}
    try:
        import numpy  # noqa: F401
        out["numpy"] = True
    except ImportError:
        pass
    try:
        import torch  # noqa: F401
        out["torch"] = True
    except ImportError:
        pass
    return out


def dedupe(items):
    """Order-preserving dedupe. Use instead of list(set(...)) everywhere."""
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
