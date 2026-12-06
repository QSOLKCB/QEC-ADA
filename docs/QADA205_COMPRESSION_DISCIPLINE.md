# QADA-205 — THE COMPRESSION DISCIPLINE (candidate)

Protocol frozen at f9abfd7c8e335373480b04744210b7db464681fa:
[fixture](../fixtures/qada205_protocol.json). No QADA-106 workload,
QADA-202 original/approved blobs or later experimental receipt rewritten.

## Canonical signed-coefficient wire

Each vector has exactly 64 coefficients in [-1000000,1000000].
Header is four octets: 0x51, version 1, mode (0 dense, 1 sparse, 2 mask),
nonzero count 0..64. Each coefficient is biased by 1000000 and encoded
as an unsigned three-byte big-endian integer, with values above 2000000
rejected. No implicit normalization or arithmetic wrap.

| Representation | Wire bytes including header |
| --- | --- |
| Dense | 196 |
| Sparse index/value | 4 + 4k |
| Mask + values (CLI name masked) | 12 + 3k |
| Adaptive | Minimum of the above, ties dense then sparse then masked |

Sparse indices are strictly ascending unique bytes 0..63. The conventional
bitset representation is the mask method: eight bytes little endian,
bit i indicates nonzero channel i, coefficients follow in ascending
channel order. The mask is an ordinary occupancy bitset, not an algebraic
compression theorem. Dense zeros are explicit; sparse/mask zeros, count
mismatches, invalid versions/modes/indices, noncanonical adaptive mode,
trailing/truncated data and out-of-range coefficients fail closed.
Each declared mode is canonical; adaptive chooses one canonical mode
for each vector. Encodings for different declared modes intentionally differ.

## Packed ternary observations

Fixed 13-byte encoding: twelve base-3 groups of five trits, then one
group of four, each least-significant trit first within an octet.
Reject bytes >=243 (first twelve) or >=81 (last). This occupies 104
bits, close to the information minimum of 102 for 64 trits.
A quadratic nine-trit signature uses a two-byte big-endian integer
0..19682 (15 information bits; 16 wire bits). No header is included in
these fixed-width subformats; their containing schema identifies them.
They are not substitutes for complete coefficient data. All 19683
canonical signature values are decoded in the qualification.

## Sparse Dixon and reconstruction

The immutable private OPT plan precomputes all signed basis products
using the existing native Dixon convention. Scan each input once into
occupied-index lists; only multiply occupied pairs, preserving signed
wide accumulation and final bounded narrowing. The original native
multiply is the scalar comparator (already skips zeros); independent
recursive Python products are the reference. No donor source or code
change. Wide cancellation and overflow controls retained.

Native temporal plan obtains the 18-frame observation matrix from
actual quadratic readouts of the 64 basis states and independently
eliminates it over GF(3), augmenting by the identity to obtain a
left inverse. Reconstruct from the 162 observations and re-observe
the entire sequence before returning a consistent candidate.
An inconsistent sequence is refused. A consistent sequence may still
describe another state: no correction authority. No assumed reduction
in the 18-frame observation horizon. The independent oracle selects
64 independent equations (13 packed bytes) for comparison; the native
solver consumes the full 36-byte observation sequence, including
redundancy. The selected equations alone do not retain consistency
evidence, nor reduce the arbitrary state information below 64 trits.

## Evidence and measurements

81 exhaustive small-domain states, five boundary states and 1152 new
mixed-density states per codec (nine densities, 128 each), independent
byte-level oracle and native decoding of the oracle bytes. 1152 mixed
products across the same densities, bounded small coefficients.
Temporal reconstruction compares 64 basis and 128 newly seeded states
against independent GF(3) elimination and includes an inconsistent
readout. Native qualification tests malformed wires and overflow.

Preflight full parity, then four cyclic codec orders and alternating
scalar/OPT order with identical inputs and output bytes within each
density. Retain raw preparation, encode/decode, product kernel, process
latencies and Linux post-exec VmHWM; medians printed separately.
Fixed-capacity benchmark arrays are deliberately the same for codec
methods: report actual type sizes, alignments and component stride,
not hypothetical heap savings. Serialized bytes are actual canonical
wire bytes, not hex CLI transport length. Process time includes parsing,
startup, verification and output; native kernel excludes these.
Memory is process peak, not a precise per-object allocation counter.
No universal compression or acceleration claim, and all slower cases
remain evidence. Timing observations are separate from deterministic
semantic receipts.

SPARK scalar contracts cover coefficient bias/unbias and size arithmetic.
The full codec, multiplication loops and temporal elimination are
bounded oracle-tested, not generally formally proved. Existing proofs
remain mandatory. No change to decoder, routing or trust admission.

## Reproduce (Linux)

~~~sh
gprbuild -p -P qec_ada.gpr qec_codec_cli.adb -cargs:Ada -O2
uv run --no-project python -m unittest discover -s tests -p test_qada205.py -v
out="$(mktemp -d)"
uv run --no-project python scripts/qada205_compression.py create "$out/receipt.json" --observations "$out/observations.json"
uv run --no-project python scripts/qada205_compression.py verify "$out/receipt.json"
gnatprove -P spark/qec_codec.gpr -u qec_codec_primitives.adb --mode=all --level=2 --report=all --checks-as-errors=on --warnings=error --output=oneline -f
~~~

Candidate until CI and review. No release claim.
