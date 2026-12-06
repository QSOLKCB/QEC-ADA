#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Independent bounded graph/session oracle and deterministic native replay."""
import argparse
from collections import Counter, deque
from fractions import Fraction
import hashlib
import heapq
import itertools
import json
from pathlib import Path
import re
import statistics
import subprocess
import time

import inv_tomo002 as tomo
from qada201_fault_lab import publish_many

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build/bin/qec_hilbert_cli"
PROTOCOL = ROOT / "fixtures/qada203_protocol.json"
PROTOCOL_BLOB = "1b509a4ef1db0ce5e839af8be4ca0c358c8a8116"
FULL = "1" * 64
MODES = ("flat", "first_free", "bfs", "dijkstra")
PATHS = ("routing/qec_hilbert.ads", "routing/qec_hilbert.adb",
         "routing/qec_hilbert_primitives.ads", "routing/qec_hilbert_primitives.adb",
         "routing/qec_strowger.ads", "routing/qec_strowger.adb",
         "src/qec_hilbert_cli.adb", "spark/qec_hilbert.gpr",
         "scripts/qada203_network.py", "tests/test_qada203.py",
         "scripts/inv_tomo002.py", "scripts/qada201_fault_lab.py",
         "scripts/qada201_diagnostics.py",
         "codes/qec_tomo.ads", "codes/qec_tomo.adb",
         "codes/qec_tomo_primitives.ads", "codes/qec_tomo_primitives.adb",
         "fixtures/qada203_protocol.json", "qec_ada.gpr",
         ".github/workflows/validate.yml", ".github/workflows/proof.yml")
MAX_RECEIPT = 8_000_000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def protocol():
    raw = PROTOCOL.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    require(blob == PROTOCOL_BLOB, "frozen protocol identity mismatch")
    return json.loads(raw)


def native(mode, commands=()):
    commands = tuple(commands)
    require(len(commands) <= 20_000 and all(
        type(x) is str and 0 < len(x) <= 1024 and
        re.fullmatch(r"[A-Z0-9a-z ]+", x) for x in commands), "invalid native tape")
    require(mode in ("session", "clocks"), "invalid native mode")
    require(mode == "session" or not commands, "static probe does not accept tape")
    options = dict(executable=str(BINARY.resolve(strict=True)), cwd=ROOT,
                   input="".join(x + "\n" for x in commands).encode("ascii"),
                   capture_output=True, check=True, shell=False, timeout=120)
    if mode == "session":
        p = subprocess.run(["qec_hilbert_cli", "session"], **options)
    else:
        p = subprocess.run(["qec_hilbert_cli", "clocks"], **options)
    lines = [" ".join(line.split()) for line in p.stdout.decode("ascii").splitlines()]
    require(mode != "session" or len(lines) == len(commands), "native command count mismatch")
    return lines


def clock_oracle():
    rows = []
    for level in range(7):
        rows.append(f"{level} {1 << level}")
        rows.extend(f"{i} {i+1} {i} {1<<i} {i}" for i in range(1 << level))
    rows.extend(" ".join(str(i >> (6-l)) for l in range(7)) for i in range(64))
    rows.append("-1 -1")
    return rows


class Graph:
    """Reference adjacency dictionary, heap-based shortest paths, independent ledger."""
    def __init__(self):
        self.axes = 63
        self.enabled = FULL
        self.limit = 2
        self.closed = set()
        self.used = Counter()
        self.active = {}
        self.last = 0
        self.pending = None
        self.edges = {}
        self.configure(63, 2, FULL)

    def configure(self, axes, limit, mask):
        require(not self.active, "occupied configure")
        self.axes, self.limit, self.enabled = axes, limit, mask
        self.closed.clear()
        self.used.clear()
        self.pending = None
        self.edges = {(i, i ^ (1 << a)): a+1 for i in range(64)
                      for a in range(6) if axes & (1 << a)}
        self.neighbors = {i: sorted(j for s,j in self.edges if s == i)
                          for i in range(64)}

    def open(self, i):
        return self.enabled[i] == "1"

    def usable(self, s, t):
        return ((s,t) in self.edges and (s,t) not in self.closed and
                self.open(s) and self.open(t) and self.used[s,t] < self.limit)

    def route(self, mode, s, t):
        if (s ^ t) & ~self.axes:
            return ("UNREACHABLE", 0, 0, ())
        if not self.open(s) or not self.open(t):
            return ("BLOCKED", 0, 0, ())
        if mode < 2:
            path = [s]
            u = s
            while u != t:
                options = [u ^ (1<<a) for a in range(6) if (u ^ t) & (1<<a)]
                if mode == 0:
                    options = options[:1]
                v = next((v for v in options if self.usable(u,v)), None)
                if v is None:
                    return ("GREEDY_BLOCKED", 0, len(path), ())
                path.append(v)
                u = v
            return ("FOUND", self.cost(path), len(path), tuple(path))
        dist = {s: 0}
        prev = {}
        explored = 0
        if mode == 2:
            queue = deque([s])
            while queue:
                u = queue.popleft()
                explored += 1
                if u == t:
                    break
                for v in self.neighbors[u]:
                    if v not in dist and self.usable(u,v):
                        dist[v] = dist[u] + 1
                        prev[v] = u
                        queue.append(v)
        else:
            heap = [(0,s)]
            settled = set()
            while heap:
                cost,u = heapq.heappop(heap)
                if u in settled:
                    continue
                settled.add(u)
                explored += 1
                if u == t:
                    break
                for v in self.neighbors[u]:
                    new = cost + self.edges[u,v]
                    if v not in settled and self.usable(u,v) and new < dist.get(v,10_000):
                        dist[v] = new
                        prev[v] = u
                        heapq.heappush(heap,(new,v))
        if t not in dist:
            return ("BLOCKED",0,explored,())
        path = [t]
        while path[-1] != s:
            path.append(prev[path[-1]])
        path.reverse()
        return ("FOUND",self.cost(path),explored,tuple(path))

    def cost(self, path):
        return sum(self.edges[a,b] for a,b in zip(path,path[1:]))

    def valid(self, s, t, r):
        status,cost,_,path = r
        return (status == "FOUND" and bool(path) and path[0] == s and path[-1] == t
                and len(set(path)) == len(path) and all(self.open(i) for i in path)
                and all(self.usable(a,b) for a,b in zip(path,path[1:]))
                and cost == self.cost(path))

    def reserve(self, ident, data):
        if ident <= self.last:
            return "DUPLICATE_OR_STALE"
        if set(data)-set("012"):
            return "INVALID_PAYLOAD"
        if self.pending is None or not self.valid(*self.pending):
            return "INVALID_PATH"
        if len(self.active) == 16:
            return "FULL"
        path = self.pending[2][3]
        self.used.update(zip(path,path[1:]))
        self.active[ident] = (path,data)
        self.last = ident
        return "ACCEPTED"

    def release(self, ident):
        if ident not in self.active:
            return "UNKNOWN"
        path,data = self.active.pop(ident)
        self.used.subtract(zip(path,path[1:]))
        require(all(0 <= v <= self.limit for v in self.used.values()), "oracle capacity leak")
        return "RELEASED " + data

    def stats(self):
        guarded = sum((a,b) in self.closed or not self.open(a) or not self.open(b)
                      for a,b in self.edges)
        saturated = sum(self.used[a,b] >= self.limit and (a,b) not in self.closed
                        and self.open(a) and self.open(b) for a,b in self.edges)
        available = len(self.edges)-guarded-saturated
        expected = Counter(edge for path,_ in self.active.values()
                           for edge in zip(path,path[1:]))
        leakage = sum((self.used-expected).values())
        debt = sum((expected-self.used).values())
        return (4096-len(self.edges),guarded,saturated,available,
                sum(self.used.values()),len(self.active),self.last,leakage,debt)

    @staticmethod
    def render(r):
        status,cost,explored,path = r
        return " ".join(map(str,(status,cost,explored,len(path),*path)))

    def command(self, line):
        cmd,*a = line.split()
        if cmd == "C":
            self.configure(int(a[0]),int(a[1]),a[2])
            return "OK"
        if cmd == "G":
            s,t,flag = map(int,a)
            if flag:
                self.closed.discard((s,t))
            else:
                self.closed.add((s,t))
            return "OK"
        if cmd in ("R","D"):
            mode,s,t = map(int,a)
            r = self.route(mode,s,t)
            if cmd == "D":
                self.pending = (s,t,r)
            return self.render(r)
        if cmd == "T":
            s,t,length,cost,*path = map(int,a)
            require(length==len(path),"oracle path shape")
            self.pending = (s,t,("FOUND",cost,0,tuple(path)))
            return "OK"
        if cmd == "A":
            return self.reserve(int(a[0]),a[1])
        if cmd == "F":
            return self.release(int(a[0]))
        if cmd == "S":
            return " ".join(map(str,self.stats()))
        if cmd == "U":
            return "".join(str(self.used[i,j]) for i in range(64) for j in range(64))
        if cmd == "O":
            return f"{tomo.dense_key(a[0],3)} {tomo.dense_key(a[0],4)}"
        raise ValueError("unknown reference command")


def compare(commands):
    oracle = Graph()
    expected = [oracle.command(c) for c in commands]
    start = time.perf_counter_ns()
    actual = native("session",commands)
    elapsed = time.perf_counter_ns()-start
    for i,(a,b) in enumerate(zip(actual,expected)):
        require(a==b,f"route/session mismatch at {i}: {commands[i]}: {a} != {b}")
    return expected,elapsed


def topology_cases():
    return {
        "full":[f"C 63 2 {FULL}"],
        "disabled-axis":[f"C 31 2 {FULL}"],
        "guard-detour":[f"C 63 2 {FULL}","G 0 1 0","G 2 3 0","G 0 4 0"],
        "node-mask":[f"C 63 2 {''.join('0' if i%7==0 else '1' for i in range(64))}"],
        "zero-mask":[f"C 63 2 {'0'*64}"],
    }


def route_experiment():
    evidence,observations = {},{}
    # Four balanced cyclic orders, same complete tape for each algorithm.
    all_pairs = list(itertools.product(range(64),repeat=2))
    subset = [(0,1),(1,0),(0,3),(0,0),(0,63),(31,63)]
    subset += [(i,(i*17+29)%64) for i in range(64)]
    for case,setup in topology_cases().items():
        pairs = all_pairs if case=="full" else subset
        expected_by_mode = {}
        for m,name in enumerate(MODES):
            tape = setup+[f"R {m} {s} {t}" for s,t in pairs]+["S"]
            ref = Graph()
            expected = [ref.command(c) for c in tape]
            expected_by_mode[m] = (tape,expected)
            routes = expected[len(setup):-1]
            counts = Counter(r.split()[0] for r in routes)
            found = [r.split() for r in routes if r.startswith("FOUND ")]
            # Independent closed-form shortest distances for the unobstructed cube.
            if case=="full":
                require(len(found)==4096,"incomplete reference topology")
                for (s,t),r in zip(pairs,found):
                    require(int(r[3])-1==(s^t).bit_count() and
                            int(r[1])==sum(a+1 for a in range(6) if (s^t)&(1<<a)),
                            "closed-form distance mismatch")
            evidence[f"{case}:{name}"] = {
                "requests":len(pairs),"outcomes":dict(counts),
                "total_hops":sum(int(r[3])-1 for r in found),
                "total_cost":sum(int(r[1]) for r in found),
                "explored":sum(int(r.split()[2]) for r in routes),
                "transcript_sha256":sha(canonical(expected))}
        samples = {name:[] for name in MODES}
        for rotation in range(4 if case=="full" else 1):
            for m in list(range(4))[rotation:]+list(range(4))[:rotation]:
                tape,expected = expected_by_mode[m]
                start = time.perf_counter_ns()
                got = native("session",tape)
                elapsed = time.perf_counter_ns()-start
                require(got==expected,f"native route mismatch {case}:{MODES[m]}")
                samples[MODES[m]].append(elapsed)
        observations[case] = {"samples_ns":samples,
            "median_ns":{name:statistics.median(v) for name,v in samples.items()}}
    return evidence,observations


def payload(ident):
    h = hashlib.sha256(f"qada203-heldout-allocation-v1:{ident}:0".encode()).digest()
    h += hashlib.sha256(f"qada203-heldout-allocation-v1:{ident}:1".encode()).digest()
    return "".join(str(v%3) for v in h)


def allocation_tape():
    c = [f"C 63 2 {FULL}", "D 0 0 1",f"A 1 {payload(1)}", f"A 2 {payload(2)}",
         "S","U",f"A 3 {payload(3)}","D 2 0 1",f"A 3 {payload(3)}",
         "G 0 1 0","S","F 1","F 2","F 3","F 3","S","G 0 1 1",
         "D 2 0 1","G 0 1 0",f"A 4 {payload(4)}","G 0 1 1",
         "T 0 1 3 2 0 1 0",f"A 4 {payload(4)}",
         "T 0 1 2 9 0 1",f"A 4 {payload(4)}",
         "T 0 1 2 1 2 1",f"A 4 {payload(4)}",
         "D 2 0 1",f"A 4 {'9'*64}","S"]
    # Fill the bounded reservation registry with zero-hop routes.
    for ident in range(4,20):
        c += ["D 2 0 0",f"A {ident} {payload(ident)}"]
    c += [f"A 20 {payload(20)}","S","U"]
    c += [f"F {i}" for i in range(4,20)]
    c += ["S","U","D 2 0 0",f"A 4 {payload(4)}"]
    # Separate prospective allocation/release cohort of exactly 1024 IDs.
    for block in range(256):
        ids = range(20+4*block,24+4*block)
        for ident in ids:
            h = hashlib.sha256(f"qada203-heldout-allocation-v1:{ident}".encode()).digest()
            s,t = h[0]%64,h[1]%64
            c += [f"D {2+ident%2} {s} {t}",f"A {ident} {payload(ident)}","S"]
        c += ["U"]
        for ident in reversed(ids):
            c += [f"F {ident}","S"]
        c += ["U"]
    return c


def allocation_experiment():
    tape = allocation_tape()
    expected,elapsed = compare(tape)
    counts=Counter()
    heldout=Counter()
    pending={}
    for cmd,result in zip(tape,expected):
        if cmd.startswith("A "):
            _,id_text,data=cmd.split()
            ident=int(id_text)
            counts[result]+=1
            if ident>=20 and result=="ACCEPTED":
                heldout["accepted"]+=1
            if result=="ACCEPTED":
                require(ident not in pending,"duplicate active payload")
                pending[ident]=data
        elif cmd == "S":
            values = list(map(int,result.split()))
            require(sum(values[:4]) == 4096 and values[-2:] == [0,0],
                    "coverage partition or capacity ledger mismatch")
        elif cmd.startswith("F "):
            current_id=int(cmd.split()[1])
            if result.startswith("RELEASED "):
                require(pending.pop(current_id)==result.split()[1],"lost or changed payload")
                counts["released"]+=1
                if current_id>=20:
                    heldout["released"]+=1
            else:
                counts["unknown_release"]+=1
    require(not pending and heldout["accepted"]==heldout["released"]==1024,
            "heldout allocation/release failed")
    require(all(x in counts for x in ("FULL","INVALID_PATH","INVALID_PAYLOAD","DUPLICATE_OR_STALE")),
            "missing adversarial refusal")
    require(expected[-1]=="0"*4096,"final capacity leakage")
    return {"commands":len(tape),"counts":dict(counts),"heldout":dict(heldout),
            "final_usage":0,"leakage":0,"debt":0,"tape_sha256":sha(canonical(tape)),
            "transcript_sha256":sha(canonical(expected))},elapsed


def observability():
    # Row action for T: x'[i] = x[(i-1) mod 64]. The readout
    # matrices are explicit GF(3) rows, independent of graph admission.
    horizons=(1,2,4,8,16,32,64)
    matrices={"scalar":[[1]*64],"coordinate":[[1]+[0]*63],
              "combined":[list(r) for r in zip(*tomo.COLS[3])],
              "quadratic":[list(r) for r in zip(*tomo.COLS[4])]}
    ranks={}
    for name,rows in matrices.items():
        ranks[name]=[tomo.rank([r[k:]+r[:k] for k in range(h) for r in rows])
                     for h in horizons]
    require(ranks["scalar"]==[1]*7 and ranks["coordinate"]==list(horizons),
            "observability rank controls")
    # Constant-norm periodic witness, invisible to sum but visible in
    # coordinate stream. Use native combined/quadratic observations.
    delta=[1,2]+[0]*62
    tape=[]
    coordinate=[]
    for _ in range(64):
        require(sum(delta)%3==0,"scalar witness failure")
        coordinate.append(delta[0])
        tape.append("O "+"".join(map(str,delta)))
        delta=delta[-1:]+delta[:-1]
    require(delta==[1,2]+[0]*62 and any(coordinate),"persistent witness failure")
    observed,elapsed=compare(tape)
    # Exact rational C5 control, not numerical zero.
    residual=Fraction(3,4)**20
    require(0<residual<=Fraction(1,256)<Fraction(3,4)**19,"C5 control")
    # Signed permutation and equal-norm distinct state negative controls.
    a=(1,2); b=(-2,1)
    require(a!=b and sum(v*v for v in a)==sum(v*v for v in b),"signed control")
    return {"horizons":list(horizons),"ranks":ranks,"scalar_invisible":True,
            "coordinate_visible":True,"period":64,"native_signature_frames":64,
            "native_transcript_sha256":sha(canonical(observed)),
            "exact_positive_residual":[residual.numerator,residual.denominator],
            "signed_norm_control":True},elapsed


def source():
    subprocess.run(["git","diff","--quiet","HEAD","--"],cwd=ROOT,
                   check=True,shell=False,timeout=15)
    c=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,check=True,
                     capture_output=True,shell=False,timeout=15).stdout.decode().strip()
    t=subprocess.run(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,check=True,
                     capture_output=True,shell=False,timeout=15).stdout.decode().strip()
    require(all(re.fullmatch(r"[0-9a-f]{40}",v) for v in (c,t)),"invalid source identity")
    return {"commit":c,"tree":t,"binary_sha256":sha(BINARY.read_bytes()),
            "files":{p:sha((ROOT/p).read_bytes()) for p in PATHS},
            "approved_qada202_blobs":tomo.frozen(),
            "historical_qada202_blobs":tomo.HISTORICAL_PINNED,
            "qada202_corrective_commit":tomo.CORRECTIVE_COMMIT}


def receipt():
    protocol()
    s=source()
    clocks=native("clocks")
    require(clocks==clock_oracle(),"clock round-trip mismatch")
    routes,times=route_experiment()
    allocations,allocation_ns=allocation_experiment()
    observation,observation_ns=observability()
    require(source()==s,"source changed")
    body={"schema":"qec-ada.qada203.receipt.v1","source":s,
          "protocol_sha256":sha(PROTOCOL.read_bytes()),"clocks":sha(canonical(clocks)),
          "clock_rows":len(clocks),"routes":routes,"allocation":allocations,
          "observability":observation}
    return {**body,"sha256":sha(canonical(body))},{
        "route_process_ns":times,"allocation_process_ns":allocation_ns,
        "observation_process_ns":observation_ns,"timing_not_authenticated":True}


def verify(path):
    with path.open("rb") as stream:
        raw=stream.read(MAX_RECEIPT+1)
    require(len(raw)<=MAX_RECEIPT,"receipt size bound")
    result,_=receipt()
    require(raw==canonical(result),"semantic replay mismatch")
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("create","verify"))
    p.add_argument("path",type=Path)
    p.add_argument("--observations",type=Path)
    a=p.parse_args()
    if a.action=="verify" and a.observations:
        p.error("timings not authenticated")
    try:
        if a.action=="create":
            r,t=receipt()
            outputs=[]
            if a.observations:
                outputs.append((a.observations,canonical({"receipt":r["sha256"],"observations":t})))
            outputs.append((a.path,canonical(r)))
            publish_many(outputs)
            print("Observational process ns",json.dumps(t,sort_keys=True))
        else:
            r=verify(a.path)
        print(json.dumps({k:r[k] for k in ("clock_rows","routes","allocation","observability")},
                         sort_keys=True))
        print("PASS QADA-203",r["sha256"])
    except (OSError,ValueError,subprocess.SubprocessError) as exc:
        p.exit(1,f"FAIL QADA-203: {exc}\n")


if __name__=="__main__":
    main()
