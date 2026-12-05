# SPARK proof pilot — GF(3) arithmetic only

The units in this directory form an **independently specified bounded integer
model**, with exact postconditions for GF(3) addition, multiplication, additive
inverse and one-site symplectic arithmetic. The `Verify_Identities` procedure
states concrete algebraic relationships over the 0–2 domain.

They are not a proof of the configurable decoder, stabilizer row-rank
elimination, coset-leader construction, OPT cache binding, or QEC routing.

To execute with a locally installed compatible GNATprove:

~~~sh
sh scripts/prove_spark.sh
~~~

The command uses `--mode=all`, `--checks-as-errors=on` and
`--warnings=error`. A nonzero status must fail the proof gate. Merely compiling
these units, or seeing `SPARK_Mode => On` in the source, is not a proof.
Record the exact GNATprove version, source commit, analyzed units and any
unproved obligations. The runtime CI job does not silently claim that this
separate toolchain is present.

GNATprove can be installed separately through Alire when desired; there is no
added production runtime dependency or automatic remote service.

## QADA-103 production primitives

The previous isolated arithmetic and QADA-101 gate proof targets remain.
The additional project qec_production.gpr analyzes actual
codes/qec_proof_kernel.ad[sb] used by rank, circuit and toric execution.
Run `python3 scripts/prove_qada103.py --output /tmp/qada103-proof`
from an exact committed checkout. Caller bodies remain outside this target.

## QADA-105 admission kernel

The separate qec_trust.gpr target analyzes the executing qec_trust_gate
unit. Its contracts cover admission and revocation decision/capacity properties conditional
on supplied facts; cryptographic verification, SQLite transaction semantics,
replay history construction and operator custody are not analyzed.
