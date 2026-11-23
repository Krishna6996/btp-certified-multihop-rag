#!/usr/bin/env python3
"""Copy a local file to the cluster over several connections, then check its SHA-256 there.

Single connections to Pragya are slow, so the file goes in 4 MB pieces in parallel.

    python3 scripts/hpc/put_file.py LOCAL REMOTE_PATH [connections]
"""
import hashlib, os, queue, shlex, subprocess, sys, threading, time

USER, HOST = os.environ.get("HPC_USER", "ee3230213"), os.environ.get("HPC_HOST", "pragya.iitd.ac.in")
SSH = ["ssh", "-i", os.path.expanduser("~/.ssh/id_ed25519_iitd"), "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20",
       "-o", "ServerAliveInterval=30", "-o", "ControlMaster=no", "-o", "ControlPath=none", f"{USER}@{HOST}"]
PIECE = 4 * 1024 * 1024

local, dest = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 4
size, q = os.path.getsize(local), shlex.quote(dest)
subprocess.run(SSH + [f"mkdir -p $(dirname {q}) && rm -f {q}.part && touch {q}.part && truncate -s {size} {q}.part"], check=True)
todo = queue.Queue()
for i in range((size + PIECE - 1) // PIECE):
    todo.put(i)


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


t0 = time.time()
ts = [threading.Thread(target=work, daemon=True) for _ in range(n)]
[t.start() for t in ts]
[t.join() for t in ts]
want = hashlib.sha256(open(local, "rb").read()).hexdigest()
got = subprocess.run(SSH + [f"sha256sum {q}.part | cut -d' ' -f1"], capture_output=True, text=True, check=True).stdout.strip()
if got != want:
    sys.exit(f"CHECKSUM FAILED for {dest}")
subprocess.run(SSH + [f"mv {q}.part {q}"], check=True)
print(f"copied {local} ({size / 1e6:.1f} MB) in {time.time() - t0:.0f} s, checksum verified", flush=True)
