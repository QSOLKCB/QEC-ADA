<!-- SPDX-License-Identifier: MPL-2.0 -->
# Generation VII · The Harmonic Lattice

[Protocol](../research/QADA709_PROTOCOL.md) · [Candidate notes](RELEASE_NOTES_V7.md) ·
[Inner GKP model](QADA700-703_HARMONIC_LATTICE.md) ·
[Observer and control](QADA704-706_GEOMETRIC_SHIELD.md)

## QADA-707 · The Nested Invariant

Five four-mode GKP blocks supply 20 qubits to two independent packed
`[[5,1,3]]₄` words. Each word retains one ququart. Together the two words
carry four logical qubits in 20 modes. A single GKP block carries the same
payload in four modes. The outer layer costs five times as many modes.

Each byte is the residual phase-free inner Pauli at one site. Within a
byte, low-to-high bits are X0 Z0 X1 Z1 X2 Z2 X3 Z3. At site i the transport is

| Logical qubit | Outer word | Lane | X position | Z position |
|---|---|---|---:|---:|
| 0 | A | high | i | 5+i |
| 1 | A | low | 10+i | 15+i |
| 2 | B | high | i | 5+i |
| 3 | B | low | 10+i | 15+i |

[Native transport](../dec/qec_nested.adb) uses the existing trace-dual GF(4)
mapping via To_Field and To_Pauli. No integer mod-four substitution is made.
The 16 outer stabilizers lift to commuting displacements through
`nested.generators(grid)`. The transversal X and Z strings give four logical
pairs. Rank and commutation are checked modulo inner stabilizers for each grid.
The implementation works in Pauli frames. It does not prepare a wavefunction.

The simulator measures each inner block, recovers from the modular syndrome,
and uses the resulting logical Pauli labels to simulate the outer checks.
Only the two measured bytes enter the outer recovery interface. The existing
radius-one table admits 76 of 256 possibilities per word. If either refuses,
there is no joint correction and no logical class. The evaluator retains
three outcomes. CORRECTED includes stabilizer-equivalent residuals.
LOGICAL_FAILURE means a resolved but nonidentity class. DETECTED_UNRESOLVED
means the joint frame was withheld.

~~~sh
gprbuild -p -P qada707.gpr -cargs:Ada -O2 -gnata -gnato
printf '%s\n' 0110000000 0104000000 0101010101 | build/bin/qec_nested_cli measure
printf '%s\n' 0801 1800 0000 | build/bin/qec_nested_cli decode
~~~

Use one lowercase hexadecimal record per line. Measure accepts five bytes
in site order and returns A then B. Decode accepts two bytes and returns
the five-byte frame or a single minus sign. The example returns
`0110000000`, `-`, then `0000000000`. Discard a whole batch on nonzero exit.
The final error is a transversal X. Its zero correction leaves logical X.

~~~python
from dec import nested
binary = "build/bin/qec_nested_cli"
frame, = nested.recover([bytes.fromhex("0801")], binary)
displacements = nested.lift("e8", frame)
print(nested.simulate([bytes.fromhex("0101010101")], binary))
~~~

## QADA-708 · The Third Inquisition

[Checks](../scripts/qada708_inquisition.py) · [Independent evaluator](../dec/nested_reference.py) · [Pinned witnesses](../fixtures/qada709.json)

| Scope | Observed |
|---|---:|
| Local ordered Pauli pairings | 65,536 |
| Site and byte probes including identity | 1,280 |
| Joint syndrome pairs admitting a frame | 5,776 |
| Joint refusals | 59,760 |
| Single packed word patterns | 1,048,576 |
| Corrected / logical failure / unresolved in that census | 19,456 / 291,840 / 737,280 |
| Two nonidentity sites in word A | 2,250 |
| Logical failures / unresolved in that subset | 450 / 1,800 |

The independent evaluator uses Pauli strings, single-lane site agreement
and explicit stabilizer cosets. It also checks raw displacements by
two-coset nearest rounding and membership modulo 2L using the pinned
Darboux basis. These tests exhaust a single word and joint syndrome domain.
The full 40-bit physical error space is not enumerated.

A 160-frame polarity control at seed 708 produced 60 E8 failures without
control, 25 with the matched direct drive and 90 with reversed polarity.
Phase lag, false reference, missing samples, changed future samples,
stabilizer aliases and refusal cases remain in the qualification record.

## QADA-709 · Independent qualification and release dossier

From a Git checkout containing the protocol baseline, with Python 3.11+,
GNAT, GPRbuild and Git available, run the following in Bash.

~~~bash
set -eu
for project in 502 701 706 707; do
  gprbuild -p -P "qada$project.gpr" -cargs:Ada -O2 -gnata -gnato
done
export QADA502_NATIVE="$PWD/build/bin/qec_ququart_oracle_cli"
export QADA701_NATIVE="$PWD/build/bin/qec_e8_cli"
export QADA706_NATIVE="$PWD/build/bin/qec_shield_cli"
export QADA707_NATIVE="$PWD/build/bin/qec_nested_cli"
uv run --offline --no-project python -m unittest discover -s tests -p 'test_qada70*.py' -v
uv run --offline --no-project python -O -m unittest discover -s tests -p 'test_qada70*.py' -v
out=$(mktemp -d)/QEC-ADA-v7.0.0-candidate.zip
uv run --offline --no-project python -m scripts.qada709_release --output "$out"
uv run --offline --no-project python -O -m scripts.qada709_release --output "$out" --verify
git rev-parse HEAD 'HEAD^{tree}'
sha256sum "$out"
~~~

The [builder](../scripts/qada709_release.py) checks the predecessor inventory,
tracked bytes and executable modes, then compiles in a new temporary folder.
It imports the verified study copy in an isolated interpreter. Both runs
rebuild all binaries and repeat every qualification calculation. Creation
uses a no-overwrite hard link. Verification compares the full ZIP bytes
against a regenerated package. Keep the exact commit, toolchain and build
environment for byte replay. A new merge commit changes the manifest even
when the tree is identical. Compare semantic digests across builds. A source
ZIP alone lacks the Git history required for the provenance gate.

The ZIP contains REPORT.md, RELEASE_NOTES.md, PROTOCOL.md, dossier.json,
inquisition.json, study.json, SHA256SUMS and a tracked-source ZIP. Each
study record stores input bytes, syndrome bytes, frame or null, and logical
label or null. Paired matrices use rows for the earlier arm and columns for
the later arm in the outcome order stored in the study. The fixture pins
are regression checks from the initial execution. Independence comes from
separate algorithms. The original test suite and CI remain additional gates.

### Fixed experiment

All nine QADA-706 conditions, seeds 2709 through 2713, 256 frames per
condition, two-frame delay and 1100-tick budget. Cells list corrected /
logical failure / unresolved. The replicated arm repeats site zero exactly.

| Streams and grid | Off | Direct | Shield |
|---|---:|---:|---:|
| Separate E8 | 1426 / 327 / 551 | 1896 / 199 / 209 | 1893 / 201 / 210 |
| Separate square | 1359 / 733 / 212 | 1748 / 393 / 163 | 1748 / 389 / 167 |
| Replicated E8 | 1763 / 541 / 0 | 2000 / 304 / 0 | 1995 / 309 / 0 |
| Replicated square | 1661 / 643 / 0 | 1867 / 437 / 0 | 1866 / 438 / 0 |

The separate E8 axis-tone condition improved from 82 to 214 corrected
blocks with direct cancellation. The late-sensor condition fell from 87 to
75. For replicated errors the syndrome is always zero, and the output
label equals the repeated input. A larger corrected total in this arm
does not indicate protection against shared errors.

These descriptive results use ideal readout, shared random inputs and
temporally correlated frames. No gain at equal mode cost, physical
threshold, acoustic protection or formal proof follows. Owner execution,
release approval and any tag remain outstanding.
