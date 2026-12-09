# QADA-603 — THE TRIPLE LATTICE (v5.4.0 candidate)

Three dense observational address spaces, independent of the Glass Box and Switchboard. Inspired by QEC's historical geometry, not a physical hardware simulation. Native Ada reuses QADA-501's GF(4) word access; a standard-library Python oracle and immutable data interface provide separate qualification.

| Geometry | Cells | GF(4) words | GF(4) bytes | Pauli bytes | Mask bytes |
|---|---:|---:|---:|---:|---:|
| Sierpiński address cube | 27 | 1 | 8 | 16 | 8 |
| Neutral-atom address cube | 125 | 4 | 32 | 64 | 16 |
| Rubik address cube | 512 | 16 | 128 | 256 | 64 |
| Total | 664 | 21 | 168 | 336 | 88 |

GF(4) payload plus masks is 256 bytes; phase-free Pauli payload plus masks is 424 bytes. Excludes metadata and process allocation. Valid zero is distinct from absent, and nonzero padding is refused. No implicit field/Pauli conversion. No phase storage or physical atom claim.

The 48 symmetries permute and reflect coordinates without changing symbols. Independent sample projections select endpoint-floor anchors: 3³ uses [0,3,7], 5³ uses [0,1,3,5,7]. Neither is invertible in general; index 2 can change without affecting either target. These are deliberately simple diagnostic maps, not historical projection parity or a claim of useful noise classification. QADA-604 will choose observation sources and semantics.

## Owner qualification

```sh
gprbuild -p -P qada603.gpr -cargs:Ada -O2 -gnata
export QADA603_NATIVE="$PWD/build/bin/qec_lattice_603_cli"
OUT=$(mktemp -d)
QADA603_EVIDENCE="$OUT/normal.json" uv run --no-project python -m unittest discover -s tests -p test_qada603.py -v
QADA603_EVIDENCE="$OUT/optimized.json" uv run --no-project python -O -m unittest discover -s tests -p test_qada603.py -v
cmp "$OUT/normal.json" "$OUT/optimized.json" && echo "PASS: Exact geometric replay"
git rev-parse HEAD
git rev-parse 'HEAD^{tree}'
sha256sum "$QADA603_NATIVE" "$OUT/"*.json
```

Without QADA603_NATIVE the native gate skips explicitly. No proof or performance result implied.

## Local interface

```python
from dec import triple_lattice as l
source = l.pack(8, 2, [i % 4 for i in range(512)])
small = l.project(source, 3)
other = l.project(source, 5)
moved = l.transform(source, 19)
assert l.transform(moved, l.inverse(19)) == source
receipt = l.projection_receipt(source, 3)
l.verify_projection(source, 3, l.canonical(receipt))
```

Native example, empty 3³ GF(4) identity transform:
```sh
./build/bin/qec_lattice_603_cli transform 3 2 0 0000000000000000 0000000000000000
```

The decoder never imports this module. Independent native execution and existing receipts are unchanged. See [protocol](../research/QADA603_PROTOCOL.md) for the exact indexing, mask, symmetry, projection and replay contracts.
