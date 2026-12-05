# SPDX-License-Identifier: MPL-2.0
"""Independent data-only finite GF(3) oracle; never executes donor code."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/qutrit-css-decoupling-v1.json"
BINARY = ROOT / "build/bin" / ("qec_algebra.exe" if os.name == "nt" else "qec_algebra")
DONOR = "27bbc798c4e38138ca5b0fff70b15c3271a1917d"
BLOB = "9a2ed76f9810d000495da496ac2fa64374e5399e"
NAMES = ("identity", "sum_weight_one", "sum_weight_two", "swap", "mixed", "toric_general")


def load_fixture():
    raw = FIXTURE.read_bytes()
    if hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() != BLOB:
        raise ValueError("pinned fixture Git blob mismatch")
    data = json.loads(raw)
    if (data["schema"], data["prime"], data["dimension"]) != (
        "qec.qutrit-css-decoupling-conformance.v1", 3, 2
    ) or tuple(c["name"] for c in data["circuits"]) != NAMES:
        raise ValueError("fixture inventory mismatch")
    if data["provenance"]["donor_commit"] != "a48048c1097f4d1b37a55eca9a1796a823f0c124":
        raise ValueError("donor revision mismatch")
    return data


def finite(encoded, lx, ly):
    # Laurent action maps the source cell to source + exponent, unlike the
    # native direct gate replay (control at target + displacement).
    r, c = encoded["rows"], encoded["cols"]
    out = [[0] * (c * lx * ly) for _ in range(r * lx * ly)]
    for row, col, terms in encoded["entries"]:
        for (dx, dy), w in terms:
            for x, y in itertools.product(range(lx), range(ly)):
                i = (((x + dx) % lx) * ly + (y + dy) % ly) * r + row
                j = (x * ly + y) * c + col
                out[i][j] = (out[i][j] + w) % 3
    return out


def transpose(a):
    return [list(c) for c in zip(*a)]


def mul(a, b):
    return [[sum(x * y for x, y in zip(r, c)) % 3 for c in zip(*b)] for r in a]


def ident(n):
    return [[int(i == j) for j in range(n)] for i in range(n)]


def command(*args):
    return subprocess.run([str(BINARY), *map(str, args)], capture_output=True,
                          text=True, timeout=30, check=False)


def encode(v):
    return "".join(map(str, v))


def native_matrix(case, lx, ly, direction):
    args = ["circuit", lx, ly, case["qudits"], direction]
    for g in case["gates"]:
        if g["kind"] == "SUM":
            args += ["sum", g["control"], g["target"], *g["displacement"], g["weight"]]
        elif g["kind"] == "SWAP":
            args += ["swap", g["left"], g["right"]]
        else:
            raise ValueError("unknown gate")
    p = command(*args)
    if p.returncode:
        raise AssertionError(p.stderr)
    n = lx * ly * case["qudits"]
    columns = p.stdout.splitlines()
    if len(columns) != 2 * n or any(len(c) != 2 * n or set(c) - set("012") for c in columns):
        raise AssertionError("native action shape")
    matrix = transpose([list(map(int, c)) for c in columns])
    # Verify the full 2n × 2n map including the off-diagonal CSS blocks.
    if any(matrix[i][j] for i in range(2*n) for j in range(2*n)
           if (i < n) != (j < n)):
        raise AssertionError("unexpected mixed X/Z block")
    return ([r[:n] for r in matrix[:n]], [r[n:] for r in matrix[n:]])


class FixtureTests(unittest.TestCase):
    def test_pinned_blob_and_inventory(self):
        d = load_fixture()
        self.assertEqual(17, len(d["circuits"][-1]["gates"]))
        self.assertEqual(4, d["toric"]["metadata"]["qca_input_ancillas"])
        self.assertEqual(FIXTURE.read_bytes(), (
            json.dumps(d, sort_keys=True, separators=(",", ":")) + "\n").encode())


@unittest.skipUnless(BINARY.is_file(), "native algebra executable not built")
class NativeTests(unittest.TestCase):
    def test_all_six_circuits_forward_inverse_and_pairing(self):
        for case, (lx, ly) in itertools.product(load_fixture()["circuits"],
                                                 ((1, 1), (3, 2), (2, 3))):
            with self.subTest(case=case["name"], lx=lx, ly=ly):
                x, z = native_matrix(case, lx, ly, "forward")
                ix, iz = native_matrix(case, lx, ly, "inverse")
                for f, inv, component in ((x, ix, "X"), (z, iz, "Z")):
                    self.assertEqual(finite(case["actions"][component], lx, ly), f)
                    self.assertEqual(finite(case["inverse_actions"][component], lx, ly), inv)
                    self.assertEqual(ident(len(f)), mul(f, inv))
                    self.assertEqual(ident(len(f)), mul(inv, f))
                self.assertEqual(ident(len(x)), mul(transpose(x), z))

    def test_negative_gate_conventions(self):
        import copy
        case = load_fixture()["circuits"][4]
        expected = finite(case["actions"]["X"], 3, 2)
        for mutation in ("weight", "shift", "order", "swap"):
            altered = copy.deepcopy(case)
            g = altered["gates"]
            if mutation == "weight":
                g[0]["weight"] = 1
            elif mutation == "shift":
                g[0]["displacement"][0] *= -1
            elif mutation == "order":
                g.reverse()
            else:
                g.pop(1)
            self.assertNotEqual(expected, native_matrix(altered, 3, 2, "forward")[0])

    def test_rank_and_membership_against_exhaustive_span(self):
        # Enumerate all 81 two-row, two-column matrices and all nine queries;
        # an independent enumeration rather than another elimination algorithm.
        vectors = tuple(itertools.product(range(3), repeat=2))
        for rows in itertools.product(vectors, repeat=2):
            span = {tuple((a * rows[0][j] + b * rows[1][j]) % 3 for j in range(2))
                    for a, b in vectors}
            rank = {1: 0, 3: 1, 9: 2}[len(span)]
            p = command("rank", 2, *map(encode, rows))
            self.assertEqual(0, p.returncode, p.stderr)
            self.assertEqual(rank, int(p.stdout))
            for v in vectors:
                p = command("contains", 2, encode(v), *map(encode, rows))
                self.assertEqual(0, p.returncode, p.stderr)
                self.assertEqual(str(v in span).upper(), p.stdout.strip())

    def test_toric_rank_and_commutation(self):
        t = load_fixture()["toric"]
        for case in t["periodic"]:
            lx, ly = case["periods"]
            hx, hz = (finite(t[c], lx, ly) for c in ("HX", "HZ"))
            n = len(hx[0])
            ranks = []
            for matrix, name in ((hx, "rank_x"), (hz, "rank_z")):
                p = command("rank", n, *map(encode, matrix))
                self.assertEqual(0, p.returncode, p.stderr)
                ranks.append(int(p.stdout))
                self.assertEqual(case[name], ranks[-1])
            self.assertEqual(case["logical_qudits"], n - sum(ranks))
            self.assertFalse(any(v for r in mul(hx, transpose(hz)) for v in r))

    def test_invalid_input_and_zero_span(self):
        for args in [
            ("rank", 0), ("rank", 97), ("rank", 2, "3x"),
            ("contains", 2, "0"), ("rank", "2#10#"),
            ("circuit", 0, 1, 2, "forward"),
            ("circuit", 1, 1, 2, "invalid"),
            ("circuit", 1, 1, 2, "forward", "sum", 0, 0, 0, 0, 1),
            ("circuit", 1, 1, 2, "forward", "sum", 0, 1, 0, 0, 0),
            ("circuit", 1, 1, 2, "forward", "sum", 0, 1, 5, 0, 1),
            ("circuit", 1, 1, 2, "forward", "swap", 0, 2),
            ("circuit", 1, 1, 2, "forward", "swap", 0),
            ("circuit", 1, 1, 2, "forward", "swap", 0, 1, "swap", 1, 1),
        ]:
            p = command(*args)
            self.assertNotEqual(0, p.returncode, args)
            self.assertEqual("", p.stdout, args)
        for args, want in [(("rank", 2), "0"), (("contains", 2, "00"), "TRUE"),
                           (("contains", 2, "01"), "FALSE")]:
            p = command(*args)
            self.assertEqual(0, p.returncode, p.stderr)
            self.assertEqual(want, p.stdout.strip())


if __name__ == "__main__":
    unittest.main()
