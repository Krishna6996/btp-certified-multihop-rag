#!/usr/bin/env python3
"""Stream a Hugging Face model from the internet to PADUM scratch through this Mac.

PADUM has no direct internet, and the Mac may not have room for the weights. So each
file goes curl -> ssh -> a file on scratch, and nothing is written to the Mac's disk.
The repository is pinned to one commit, each large file's SHA-256 is checked on the
cluster against the value Hugging Face publishes, and verified files are skipped on a
rerun, so an interrupted transfer simply resumes at the next file.

Needs the shared SSH connection described in scripts/hpc/sync_to_padum.sh.

    python3 scripts/hpc/stream_hf_model.py Qwen/Qwen3-8B [more repos ...]
    python3 scripts/hpc/stream_hf_model.py --list REPO ...     # sizes only, nothing transferred
"""
import hashlib, json, os, queue, shlex, subprocess, sys, threading, time, urllib.request

USER = os.environ.get("HPC_USER", "ee3230213")
HOST = os.environ.get("HPC_HOST", "hpc.iitd.ac.in")       # HPC_HOST=pragya.iitd.ac.in for PARAM Pragya
SCRATCH = os.environ.get("HPC_MODELS", f"/scratch/ee/btech/{USER}/btp/models")       # Pragya: ~/flash/btp/models, as an absolute path
KEY = os.environ.get("HPC_KEY")                            # with a key, transfers run in parallel and reconnect by themselves
PARALLEL = int(os.environ.get("HPC_PARALLEL", "1"))
PIECE = 8 * 1024 * 1024                                     # under the roughly 10 MB after which the CDN can cut a slow download
STATE = "runs/b2_open/stream_state"
if KEY:
    SSH = ["ssh", "-i", KEY, "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "-o", "ServerAliveInterval=30",
           "-o", "ControlMaster=no", "-o", "ControlPath=none", f"{USER}@{HOST}"]
else:
    SSH = ["ssh", "-o", f"ControlPath={os.path.expanduser('~')}/.ssh/cm-{USER}@{HOST}:22", "-o", "BatchMode=yes", f"{USER}@{HOST}"]
SKIP = (".gitattributes",)
LIST_ONLY = "--list" in sys.argv


def wanted(sib):
    """Weights, configs and tokenizers only: no ONNX/OpenVINO/TF exports or duplicate .bin weights."""
    names = [x["rfilename"] for x in sib]
    has_st = any(n.endswith(".safetensors") for n in names)
    has_shards = any(n.startswith("model-") and n.endswith(".safetensors") for n in names)
    out = []
    for x in sib:
        n, l = x["rfilename"], x["rfilename"].lower()
        if n in SKIP or any(t in l for t in ("onnx", "openvino", ".h5", "flax_model", "tf_model", "rust_model", ".msgpack", ".ot",
                                             "imgs/", "images/", "assets/", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf")):
            continue
        if has_st and "pytorch_model" in l and l.endswith(".bin"):
            continue
        if has_shards and l.startswith("consolidated"):       # Mistral repos ship the same weights twice
            continue
        out.append(x)
    return out


def remote(cmd, check=True):
    for _ in range(720 if KEY else 1):                      # with a key, wait out a network drop for up to 12 hours
        r = subprocess.run(SSH + [cmd], capture_output=True, text=True)
        if r.returncode != 255 or not KEY:
            break
        time.sleep(60)
    if check and r.returncode != 0:
        raise RuntimeError(f"remote command failed: {cmd}\n{r.stderr}")
    return r.stdout.strip()


def put_parallel(url, qpath, size, name):
    """Copy one file in 16 MB pieces over several connections. Finished pieces are remembered, so a stop loses little."""
    os.makedirs(STATE, exist_ok=True)
    sf = os.path.join(STATE, hashlib.sha256(qpath.encode()).hexdigest()[:16] + ".json")
    total = (size + PIECE - 1) // PIECE
    if os.path.exists(sf):
        st = json.load(open(sf))
        st = {"piece": 16 * 1024 * 1024, "done": st} if isinstance(st, list) else st      # older runs saved a bare list of 16 MB pieces
        k = st["piece"] // PIECE
        done = {i * k + j for i in st["done"] for j in range(k) if i * k + j < total}
    else:
        have = int(remote(f"stat -c %s {qpath}.part 2>/dev/null || echo 0", check=False) or 0)
        done = set(range(min(have // PIECE, total))) if have <= size else set()      # an earlier sequential copy wrote these in order
    remote(f"touch {qpath}.part && truncate -s {size} {qpath}.part")

    def save():
        with open(sf + ".tmp", "w") as fh:
            json.dump({"piece": PIECE, "done": sorted(done)}, fh)
        os.replace(sf + ".tmp", sf)

    save()
    retried = {}
    todo = queue.Queue()
    for i in range(total):
        if i not in done:
            todo.put(i)
    lock, t0, n0 = threading.Lock(), time.time(), len(done)

    def work():
        while True:
            try:
                i = todo.get_nowait()
            except queue.Empty:
                return
            a, b = i * PIECE, min(size, (i + 1) * PIECE) - 1
            while True:
                cur = subprocess.Popen(["curl", "-sSL", "--fail", "--retry", "3", "--speed-limit", "1000", "--speed-time", "120", "-r", f"{a}-{b}", url], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
                put = subprocess.run(SSH + [f"dd of={qpath}.part bs=1M iflag=fullblock oflag=seek_bytes seek={a} conv=notrunc status=none"], stdin=cur.stdout, stderr=subprocess.DEVNULL)
                cur.stdout.close()
                cur.wait()
                if cur.returncode == 0 and put.returncode == 0:
                    break
                with lock:
                    why = f"curl {cur.returncode}, ssh {put.returncode}"
                    retried[why] = retried.get(why, 0) + 1
                time.sleep(5)
            with lock:
                done.add(i)
                save()
                if len(done) % 16 == 0 or len(done) == total:
                    rate = (len(done) - n0) * PIECE / 1e6 / max(1, time.time() - t0)
                    print(f"    {name}: {len(done)}/{total} pieces, {rate:.2f} MB/s, retried {retried or 'none'}", flush=True)

    ts = [threading.Thread(target=work, daemon=True) for _ in range(PARALLEL)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    remote(f"mv {qpath}.part {qpath}")
    return sf


def main(repo):
    info = json.load(urllib.request.urlopen(f"https://huggingface.co/api/models/{repo}?blobs=true", timeout=60))
    rev = info["sha"]
    files = wanted(info["siblings"])
    if LIST_ONLY:
        print(f"{repo:44s} {len(files):3d} files  {sum(x.get('size') or 0 for x in files) / 1e9:6.2f} GB  license={(info.get('cardData') or {}).get('license')}  rev {info['sha'][:10]}")
        return
    name = repo.split("/")[-1]
    dest = f"{SCRATCH}/{name}"
    total = sum(s.get("size") or 0 for s in files)
    print(f"{repo} @ {rev}: {len(files)} files, {total / 1e9:.2f} GB -> {dest}", flush=True)
    remote(f"mkdir -p {shlex.quote(dest)}")
    for s in files:
        f, size = s["rfilename"], s.get("size") or 0
        sha = (s.get("lfs") or {}).get("sha256")
        path = shlex.quote(f"{dest}/{f}")
        parent = shlex.quote(os.path.dirname(f"{dest}/{f}"))

        def ok():
            have = remote(f"stat -c %s {path} 2>/dev/null || echo -1", check=False)
            if str(size) != have:
                return False
            return not sha or remote(f"sha256sum {path} | cut -d' ' -f1") == sha

        if ok():
            print(f"  ok already: {f}", flush=True)
            continue
        url = f"https://huggingface.co/{repo}/resolve/{rev}/{f}"
        if KEY and PARALLEL > 1 and size > PIECE:
            sf = put_parallel(url, path, size, f)
            if not ok():
                remote(f"rm -f {path}"); os.remove(sf)
                sys.exit(f"CHECKSUM FAILED for {f}: rerun this command to fetch it again")
            os.remove(sf)
            print(f"  done: {f} ({size / 1e9:.2f} GB, checksum verified)", flush=True)
            continue
        for attempt in range(1, 31):                          # a dropped connection resumes from the bytes already on the cluster
            t0 = time.time()
            offset = int(remote(f"stat -c %s {path}.part 2>/dev/null || echo 0", check=False) or 0)
            if offset > size:
                remote(f"rm -f {path}.part"); offset = 0
            finish = f"if [ \"$(stat -c %s {path}.part)\" = \"{size}\" ]; then mv {path}.part {path}; fi"
            if offset == size:
                remote(finish); code, sent = 0, 0
            else:
                cur = subprocess.Popen(["curl", "-sSL", "--fail", "--retry", "3"] + (["-r", f"{offset}-"] if offset else []) + [url], stdout=subprocess.PIPE)
                put = subprocess.run(SSH + [f"mkdir -p {parent} && cat >> {path}.part && {finish}"], stdin=cur.stdout)
                cur.stdout.close()
                cur.wait()
                code, sent = cur.returncode or put.returncode, size - offset
            if code == 0 and ok():
                print(f"  done: {f} ({size / 1e9:.2f} GB, {sent / 1e6 / max(1, time.time() - t0):.1f} MB/s)", flush=True)
                break
            if str(size) == remote(f"stat -c %s {path} 2>/dev/null || echo -1", check=False):
                remote(f"rm -f {path}")                       # complete but failed its checksum: start this file again
            if not KEY and subprocess.run(["ssh", "-O", "check"] + SSH[1:-1] + [SSH[-1]], capture_output=True).returncode != 0:
                sys.exit(f"CONNECTION LOST during {f}: the user must log in to {HOST} again. Rerun this command to resume.")
            print(f"  retry {attempt}: {f} (exit {code}, resuming from {remote(f'stat -c %s {path}.part 2>/dev/null || echo 0', check=False)} bytes)", flush=True)
            time.sleep(min(300, 15 * attempt))                  # ride out a short network drop
        else:
            sys.exit(f"FAILED after 30 attempts: {f}")
    remote(f"cat > {shlex.quote(dest + '/DOWNLOAD_MANIFEST.json')} <<'EOF'\n" + json.dumps({"repo": repo, "revision": rev, "files": len(files), "bytes": total}) + "\nEOF")
    print(f"verified {len(files)} files of {repo} at revision {rev}", flush=True)


if __name__ == "__main__":
    for r in [a for a in sys.argv[1:] if not a.startswith("--")]:
        main(r)
