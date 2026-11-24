"""Build the anonymized supplementary-material archive for ARR, locally. Nothing is uploaded or published.

Copies the code, the paper's generation scripts, the result summaries, the prompts and the research log into
runs/supplement/one_document_many_votes/, replaces identifying strings, refuses to finish if any remain, and zips it.
Cached reader outputs are large, so they are listed with their sizes in MANIFEST.json and added only with --with-outputs.

    python3 scripts/make_supplement.py [--with-outputs]
"""
import argparse, glob, json, os, re, shutil, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "runs", "supplement")
NAME = "one_document_many_votes"
INCLUDE = ["src/btp", "experiments", "scripts", "tests", "docs/paper/paper_values.py", "docs/paper/acl_tables.py", "docs/paper/predictions.py",
           "docs/paper/build_main.py", "docs/paper/main_figures.py", "docs/paper/acl/main.tex", "docs/paper/acl/generated", "results/h2", "logs/RESEARCH_LOG.md",
           "docs/ERRATA.md", "docs/judge_validation/README.md"]
SKIP = re.compile(r"(__pycache__|\.pyc$|scripts/hpc/(probe_login|interactive|sync_to_padum)\.sh|\.DS_Store)")
# identifying strings and what replaces them; the check afterwards searches for each left side case-insensitively
SCRUB = [("Krishna Goel", "Author One"), ("Naman Sharma", "Author Two"), ("Sougata Mukherjea", "the advisor"), ("Krishna6996", "anonymous"),
         ("krishnagoel22@gmail.com", "anonymous@example.com"), ("krishnagoel", "user"), ("ee3230213", "user"), ("2023EE30213", "ID1"), ("2023EE10728", "ID2"),
         ("vizanalytics.spons", "PROJECT"), ("vizanalytics", "PROJECT"), ("col7341.ee3230213.course", "PROJECT"), ("pragya.iitd.ac.in", "cluster.example"),
         ("hpc.iitd.ac.in", "cluster.example"), ("PARAM Pragya", "the cluster"), ("Pragya", "the cluster"), ("PADUM", "the cluster"), ("IIT Delhi", "the institution"),
         ("IITD", "the institution"), ("Indian Institute of Technology Delhi", "the institution"), ("Krishna", "Author One"), ("Naman", "Author Two"), ("Mukherjea", "the advisor")]
OUTPUTS = ["runs/re2_one_chunk/answers_*.jsonl", "runs/re5/answers_*.jsonl", "runs/re1_released/*.jsonl", "runs/b1_dense/raw_*.jsonl", "runs/t4_onedoc/raw_*.jsonl"]


def scrub(text):
    for a, b in SCRUB:
        text = re.sub(re.escape(a), b, text, flags=re.I)
    return text


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--with-outputs", action="store_true"); a = ap.parse_args()
    dst = os.path.join(OUT, NAME)
    shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
    files = []
    for inc in INCLUDE:
        p = os.path.join(ROOT, inc)
        found = [p] if os.path.isfile(p) else [os.path.join(d, f) for d, _, fs in os.walk(p) for f in fs]
        files += [f for f in found if not SKIP.search(f)]
    if a.with_outputs:
        files += [f for g in OUTPUTS for f in glob.glob(os.path.join(ROOT, g))]
    sizes = {}
    for f in files:
        rel = os.path.relpath(f, ROOT)
        t = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(t), exist_ok=True)
        try:
            body = open(f, encoding="utf-8").read()
            open(t, "w", encoding="utf-8").write(scrub(body))
        except UnicodeDecodeError:
            shutil.copyfile(f, t)
        sizes[rel] = os.path.getsize(t)
    outputs = {os.path.relpath(f, ROOT): os.path.getsize(f) for g in OUTPUTS for f in glob.glob(os.path.join(ROOT, g))}
    json.dump({"files": len(sizes), "bytes": sum(sizes.values()), "cached_outputs_available": outputs, "cached_outputs_included": a.with_outputs}, open(os.path.join(dst, "MANIFEST.json"), "w"), indent=1)
    left = []
    for d, _, fs in os.walk(dst):
        for f in fs:
            try:
                body = open(os.path.join(d, f), encoding="utf-8").read()
            except UnicodeDecodeError:
                continue
            for s_, _ in SCRUB:
                if re.search(re.escape(s_), body, flags=re.I):
                    left.append((os.path.relpath(os.path.join(d, f), dst), s_))
    if left:
        sys.exit(f"identifying strings remain, e.g. {left[:5]}")
    z = os.path.join(OUT, NAME + ".zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as fh:
        for d, _, fs in os.walk(dst):
            for f in fs:
                fh.write(os.path.join(d, f), os.path.relpath(os.path.join(d, f), OUT))
    print(f"{len(sizes)} files, {sum(sizes.values()) / 1e6:.1f} MB before compression; archive {os.path.getsize(z) / 1e6:.1f} MB at {z}")
    print(f"cached reader outputs available but not included: {len(outputs)} files, {sum(outputs.values()) / 1e6:.0f} MB" if not a.with_outputs else "cached outputs included")


if __name__ == "__main__":
    main()
