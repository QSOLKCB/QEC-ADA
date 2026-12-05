# SPDX-License-Identifier: MPL-2.0
"""Native toric conformance against independently expanded pinned GF(3) data."""
import itertools
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest

from test_qada101 import load_fixture, finite, encode, mul, transpose

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "build/bin" / ("qec_toric_cli.exe" if os.name == "nt" else "qec_toric_cli")


def checks(lx, ly):
    data = load_fixture()["toric"]
    return finite(data["HX"], lx, ly), finite(data["HZ"], lx, ly)


def syndrome(hx, hz, x, z):
    return tuple(sum(a*b for a, b in zip(row, z)) % 3 for row in hx) + tuple(
        -sum(a*b for a, b in zip(row, x)) % 3 for row in hz)


def rank(rows):
    a = [list(row) for row in rows]
    r = 0
    for j in range(len(a[0]) if a else 0):
        p = next((i for i in range(r, len(a)) if a[i][j]), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        a[r] = [v * a[r][j] % 3 for v in a[r]]
        for i in range(len(a)):
            if i != r:
                f = a[i][j]
                a[i] = [(u - f*v) % 3 for u, v in zip(a[i], a[r])]
        r += 1
        if r == len(a):
            break
    return r


def in_span(rows, v):
    return rank(rows) == rank([*rows, v])


def classify(hx, hz, x, z):
    if any(syndrome(hx, hz, x, z)):
        return "DETECTED_UNRESOLVED"
    if in_span(hx, x) and in_span(hz, z):
        return "STABILIZER_EQUIVALENT_SUCCESS"
    return "NONTRIVIAL_LOGICAL"


def candidates(n):
    zero = (0,) * n
    yield zero, zero
    for j in range(n):
        for a, b in itertools.product(range(3), repeat=2):
            if a or b:
                x, z = list(zero), list(zero)
                x[j], z[j] = a, b
                yield tuple(x), tuple(z)


def groups(hx, hz):
    result = {}
    for x, z in candidates(len(hx[0])):
        result.setdefault(syndrome(hx, hz, x, z), []).append((x, z))
    return result


def difference(a, b):
    return tuple((x-y) % 3 for x, y in zip(a, b))


def plus(a, b):
    return tuple((x+y) % 3 for x, y in zip(a, b))


def lookup_oracle(hx, hz, group):
    if not group:
        return {"status": "NO_REPRESENTATIVE"}
    x, z = group[0]
    if any(classify(hx, hz, difference(x, a), difference(z, b))
           != "STABILIZER_EQUIVALENT_SUCCESS" for a, b in group[1:]):
        return {"status": "AMBIGUOUS"}
    return {"status": "FOUND", "correction_x": encode([-v % 3 for v in x]),
            "correction_z": encode([-v % 3 for v in z])}


def run(*args):
    return subprocess.run([str(BINARY), *map(str, args)], text=True,
                          capture_output=True, timeout=30, check=False)


def output(*args):
    p = run(*args)
    if p.returncode or p.stderr:
        raise AssertionError((args, p.returncode, p.stderr))
    return p.stdout.strip()


def mapping(s):
    return dict(line.split("=", 1) for line in s.splitlines())


class OracleTests(unittest.TestCase):
    def test_inverse_laurent_shift_direction(self):
        # A Laurent monomial with exponent -1 moves the source column
        # into the previous ROW. Gathering a fixed row instead needs
        # the opposite column offset. Period 2 alone hides this error.
        for lx, ly in ((2, 3), (3, 2), (3, 3), (4, 5)):
            hx, hz = checks(lx, ly)
            c = lx * ly
            wrong = [[0] * (2*c) for _ in range(c)]
            for i, j in itertools.product(range(lx), range(ly)):
                r = i*ly+j
                wrong[r][2*r] = 1
                wrong[r][2*(i*ly+(j-1)%ly)] = 2
                wrong[r][2*r+1] = 2
                wrong[r][2*(((i-1)%lx)*ly+j)+1] = 1
            self.assertNotEqual(hz, wrong)
            self.assertTrue(any(v for row in mul(hx, transpose(wrong)) for v in row))
            self.assertFalse(any(v for row in mul(hx, transpose(hz)) for v in row))

    def test_fixture_oracle_rank_and_ambiguity(self):
        for lx, ly in ((2, 2), (2, 3), (3, 3)):
            hx, hz = checks(lx, ly)
            self.assertEqual(lx*ly-1, rank(hx))
            self.assertEqual(lx*ly-1, rank(hz))
            self.assertFalse(any(v for row in mul(hx, transpose(hz)) for v in row))
        hx, hz = checks(2, 2)
        self.assertTrue(any(lookup_oracle(hx, hz, g)["status"] == "AMBIGUOUS"
                            for g in groups(hx, hz).values()))
        hx, hz = checks(3, 3)
        self.assertEqual(145, len(groups(hx, hz)))


@unittest.skipUnless(BINARY.is_file(), "native toric CLI not compiled")
class NativeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("gnatmake"), "Ada compiler unavailable")
    def test_prepared_requires_initialization(self):
        # Positive control uses the same compiler, package and switches.
        # The negative probe must specifically reject a bare private
        # indefinite object, not merely fail for a missing dependency.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, declaration, valid in (
                ("prepared_positive", "M : QEC_Toric.Prepared := QEC_Toric.Prepare (2, 3);", True),
                ("prepared_negative", "M : QEC_Toric.Prepared;", False),
            ):
                source = root / (name + ".adb")
                source.write_text(
                    f"with QEC_Toric;\nprocedure {name} is\n   {declaration}\nbegin\n"
                    f"   if QEC_Toric.Sites (M) /= 12 then\n"
                    f"      raise Program_Error;\n   end if;\nend {name};\n",
                    encoding="ascii")
                p = subprocess.run(
                    ["gnatmake", "-c", "-gnatc", "-gnat2022",
                     "-I" + str(ROOT / "codes"), source.name],
                    cwd=root, capture_output=True, text=True, timeout=60)
                if valid:
                    self.assertEqual(0, p.returncode, p.stderr)
                else:
                    self.assertNotEqual(0, p.returncode, p.stderr)
                    self.assertIn(source.name + ":3:", p.stderr)
                    self.assertRegex(p.stderr.lower(), r"(indefinite|unconstrained|initializ)")

    def test_native_construction_and_sparse_inventory(self):
        for lx, ly in ((2, 2), (2, 3), (3, 2), (3, 3), (4, 4), (5, 5), (6, 6)):
            with self.subTest(lx=lx, ly=ly):
                hx, hz = checks(lx, ly)
                lines = output("inspect", lx, ly).splitlines()
                self.assertEqual([encode(row) for row in hx],
                                 [s[3:] for s in lines if s.startswith("hx=")])
                self.assertEqual([encode(row) for row in hz],
                                 [s[3:] for s in lines if s.startswith("hz=")])
                g = groups(hx, hz)
                n = 2*lx*ly
                ambiguous = sum(lookup_oracle(hx, hz, v)["status"] == "AMBIGUOUS"
                                for v in g.values())
                self.assertEqual({
                    "sites": str(n), "rank_x": str(rank(hx)), "rank_z": str(rank(hz)),
                    "logical": "2", "candidates": str(1+8*n),
                    "distinct_keys": str(len(g)), "ambiguous_keys": str(ambiguous),
                }, mapping("\n".join(s for s in lines if not s.startswith(("hx=", "hz=")))))

    def test_all_144_single_site_errors_and_identity(self):
        hx, hz = checks(3, 3)
        count = 0
        for x, z in candidates(18):
            with self.subTest(x=encode(x), z=encode(z)):
                s = syndrome(hx, hz, x, z)
                for path in ("scalar", "opt"):
                    self.assertEqual(encode(s), output("syndrome", 3, 3, path, encode(x), encode(z)))
                r = mapping(output("lookup", 3, 3, encode(s)))
                self.assertEqual(lookup_oracle(hx, hz, [(x, z)]), r)
                rx = plus(x, tuple(map(int, r["correction_x"])))
                rz = plus(z, tuple(map(int, r["correction_z"])))
                self.assertEqual("STABILIZER_EQUIVALENT_SUCCESS", classify(hx, hz, rx, rz))
                self.assertEqual("STABILIZER_EQUIVALENT_SUCCESS",
                                 output("classify", 3, 3, encode(rx), encode(rz)))
                count += bool(any(x) or any(z))
        self.assertEqual(144, count)

    def test_2x2_exhaustive_collision_policy(self):
        hx, hz = checks(2, 2)
        ambiguous = 0
        for s, g in groups(hx, hz).items():
            expected = lookup_oracle(hx, hz, g)
            got = mapping(output("lookup", 2, 2, encode(s)))
            self.assertEqual(expected, got)
            ambiguous += got["status"] == "AMBIGUOUS"
        self.assertGreater(ambiguous, 0)
        self.assertEqual({"status": "NO_REPRESENTATIVE"},
                         mapping(output("lookup", 2, 2, "10000000")))

    def test_multi_site_scalar_opt_and_residual_classes(self):
        rng = random.Random(102)
        for lx, ly in ((2, 3), (3, 3), (4, 4), (6, 6)):
            hx, hz = checks(lx, ly)
            n = 2*lx*ly
            for _ in range(4):
                x, z = ([rng.randrange(3) for _ in range(n)] for _ in range(2))
                expected = encode(syndrome(hx, hz, x, z))
                for path in ("scalar", "opt"):
                    self.assertEqual(expected, output("syndrome", lx, ly, path, encode(x), encode(z)))
        hx, hz = checks(3, 3)
        zero = [0]*18
        self.assertEqual("STABILIZER_EQUIVALENT_SUCCESS",
                         output("classify", 3, 3, encode(hx[0]), encode(zero)))
        logical = None
        for support in itertools.combinations(range(18), 3):
            x = [int(j in support) for j in range(18)]
            if classify(hx, hz, x, zero) == "NONTRIVIAL_LOGICAL":
                logical = x
                break
        self.assertIsNotNone(logical)
        self.assertEqual("NONTRIVIAL_LOGICAL",
                         output("classify", 3, 3, encode(logical), encode(zero)))
        self.assertEqual("DETECTED_UNRESOLVED",
                         output("classify", 3, 3, "1"+"0"*17, "0"*18))

    def test_missing_classify_argument_diagnostic(self):
        p = run("classify", 2, 2, "0"*8)
        self.assertNotEqual(0, p.returncode)
        self.assertEqual("", p.stdout)
        self.assertIn("invalid toric command or argument count", p.stderr)

    def test_invalid_inputs_and_determinism(self):
        for args in (("inspect", 1, 3), ("inspect", 7, 3), ("lookup", 3, 3, "0"),
                     ("lookup", 2, 2, "0000000x"),
                     ("syndrome", 2, 2, "bad", "0"*8, "0"*8),
                     ("classify", 2, 2, "0"*8), ("inspect", 2, 2, "extra")):
            p = run(*args)
            self.assertNotEqual(0, p.returncode, args)
            self.assertEqual("", p.stdout)
            self.assertTrue(p.stderr.strip(), args)
        self.assertEqual(output("inspect", 3, 3), output("inspect", 3, 3))
        self.assertEqual(output("lookup", 3, 3, "0"*18),
                         output("lookup", 3, 3, "0"*18))


if __name__ == "__main__":
    unittest.main()
