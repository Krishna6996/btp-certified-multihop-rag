"""Write a small TSV in psgs_w100 layout (id \\t text \\t title) from MuSiQue
paragraphs, so H1 and H2 can be exercised end to end on a laptop.

Not a measurement corpus: MuSiQue pools have R = 1 per hop by construction
(S7). Its only job is to make the cluster scripts known-good before they burn
GPU hours. Dedupes by (title, text).
"""
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from btp.data import musique  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--musique", default="data/musique_ans_v1.0_dev.jsonl")
    ap.add_argument("--items", type=int, default=400)
    ap.add_argument("--out", default="data/smoke_psgs.tsv")
    args = ap.parse_args()
    seen = set()
    n = 0
    with open(args.out, "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        w.writerow(["id", "text", "title"])
        for it in musique.load(args.musique, n_hops=None, limit=args.items):
            for p in it.paragraphs:
                key = (p.title, p.text)
                if key in seen:
                    continue
                seen.add(key)
                n += 1
                w.writerow([n, p.text.replace("\n", " ").replace("\t", " "), p.title.replace("\t", " ")])
    print(f"wrote {n} passages to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
