"""Determinism. Ordering variance from list(set(...)) was a real bug; do not
introduce set iteration into any code path that affects results."""
import os
import random

import numpy as np
import torch

SEED = 42


def set_seed(seed: int = SEED) -> None:
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def dedupe(items):
    """Order-preserving dedupe. Use this instead of list(set(...)) everywhere."""
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
