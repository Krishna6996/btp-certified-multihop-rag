#!/usr/bin/env python3
"""Copy a local file to the cluster over several connections, then check its SHA-256 there.

Single connections to Pragya are slow, so the file goes in 8 MB pieces in parallel. Finished pieces
are remembered in runs/hpc_state, so an interrupted copy resumes where it stopped.

    python3 scripts/hpc/put_file.py LOCAL REMOTE_PATH [connections]
"""
import hashlib, json, os, queue, shlex, subprocess, sys, threading, time

USER, HOST = os.environ.get("HPC_USER", "ee3230213"), os.environ.get("HPC_HOST", "pragya.iitd.ac.in")
SSH = ["ssh", "-i", os.path.expanduser("~/.ssh/id_ed25519_iitd"), "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20",
       "-o", "ServerAliveInterval=30", "-o", "ControlMaster=no", "-o", "ControlPath=none", f"{USER}@{HOST}"]
PIECE = 8 * 1024 * 1024
STATE = "runs/hpc_state"


def remote(cmd):
    while True:
        r = subprocess.run(SSH + [cmd], capture_output=True, text=True)
        if r.returncode != 255:           # 255 is ssh itself failing: wait out the network drop
            return r
        time.sleep(30)


local, dest = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 4
size, q = os.path.getsize(local), shlex.quote(dest)
total = (size + PIECE - 1) // PIECE
os.makedirs(STATE, exist_ok=True)
sf = os.path.join(STATE, hashlib.sha256(f"{local}|{dest}|{size}".encode()).hexdigest()[:16] + ".json")
done = set(json.load(open(sf))) if os.path.exists(sf) else set()
if not done:
    remote(f"mkdir -p $(dirname {q}) && rm -f {q}.part && touch {q}.part && truncate -s {size} {q}.part")
todo = queue.Queue()
for i in range(total):
    if i not in done:
        todo.put(i)
lock, n0, t0 = threading.Lock(), len(done), time.time()


def save():
    with open(sf + ".tmp", "w") as fh:
        json.dump(sorted(done), fh)
    os.replace(sf + ".tmp", sf)


def work():
    while True:
        try:
            i = todo.get_nowait()
        except queue.Empty:
            return
        with open(local, "rb") as fh:
            fh.seek(i * PIECE)
            blob = fh.read(PIECE)
        while subprocess.run(SSH + [f"dd of={q}.part bs=1M iflag=fullblock oflag=seek_bytes seek={i * PIECE} conv=notrunc status=none"],
                             input=blob, stderr=subprocess.DEVNULL).returncode != 0:
            time.sleep(10)
        with lock:
            done.add(i)
            save()
            if len(done) % 32 == 0 or len(done) == total:
                print(f"{len(done)}/{total} pieces, {(len(done) - n0) * PIECE / 1e6 / max(1, time.time() - t0):.2f} MB/s", flush=True)


ts = [threading.Thread(target=work, daemon=True) for _ in range(n)]
[t.start() for t in ts]
[t.join() for t in ts]
h = hashlib.sha256()
with open(local, "rb") as fh:
    for block in iter(lambda: fh.read(1 << 20), b""):
        h.update(block)
got = remote(f"sha256sum {q}.part | cut -d' ' -f1").stdout.strip()
if got != h.hexdigest():
    os.remove(sf)
    sys.exit(f"CHECKSUM FAILED for {dest}: rerun to copy it again")
remote(f"mv {q}.part {q}")
os.remove(sf)
print(f"copied {local} ({size / 1e6:.1f} MB) in {time.time() - t0:.0f} s, checksum verified", flush=True)
