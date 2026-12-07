# Decode — native and experimental decoder capabilities

The `decode/` directory contains the original pure deterministic
`QEC_Decode.Single_Check_Syndrome` operator. The three-term CLI demo
exercises that operator; its API accepts matching bounded GF(3) vectors.
It is not the full decoder implementation.

Subsequent bounded decoders are implemented in [codes/](../codes/).
Python research decoders and independent evaluators are in
[scripts/](../scripts/). Keep decoding, observational diagnostics,
benchmarking, UI and authorization separate.

## Current decoder inventory

| Component | Implementation and declared domain | Evidence and limits |
| --- | --- | --- |
| [QEC_Decode](qec_decode.ads) | Native GF(3) single parity-check syndrome | Original demonstration; no correction |
| [QEC_Qutrit](../codes/qec_qutrit.ads) | Native fixed cyclic [[5,1,3]]₃ coset-leader decoder, radius one | [Phase 1A](../docs/PHASE1A_DECODER_ROUTING.md): 40 nonidentity single-site errors; exhaustive 59,049 scalar/OPT syndrome inputs |
| [QEC_Configurable](../codes/qec_configurable.ads) | Native GF(3), 1–5 sites and 1–4 independent commuting checks; radius one | [Phase 1B](../docs/PHASE1B_CONFIGURABLE.md): exact degeneracy, ambiguity rejection and code-bound preparation |
| [QEC_Toric](../codes/qec_toric.ads) | Native GF(3) periodic rectangular CSS codes, 2–6 cells per axis; syndrome-only radius-one lookup | [QADA-102](../docs/QADA102_TORIC_ENGINE.md): 144 nonidentity single-site errors on 3×3, 2×2 ambiguity control; scalar/cached/OPT paths |
| [QEC_Binary_CSS](../codes/qec_binary_css.ads) | Native GF(2) CSS residual classifier, up to 128 sites and 128 rows per check matrix | [QADA-104](../docs/QADA104_CORRELATED_DECODER.md): commutation, syndrome and row-space membership; not a standalone syndrome-to-correction decoder |
| [Phase 1I](../scripts/phase1i_css_pauli.py) | Python syndrome-only CSS Pauli research decoder | [Ideal-syndrome protocol](../docs/PHASE1I_CSS_PAULI_LOGICAL.md): source-bound trials and exact logical classification |
| [QADA-104](../scripts/qada104_decoder.py) | Python paired X/Z affine repair and joint-support heuristic; native CSS classifier | Released experimental research; prespecified promotion criterion failed. Not joint BP or circuit-level decoding |

Generation I was released as [v1.0.0 — The Verified Quantum Kernel](https://github.com/QSOLKCB/QEC-ADA/releases/tag/v1.0.0). The published release
contains bounded native decoders and experimental research, not a general
decoder certification. The executing arithmetic and gate proof scope is
documented separately in [QADA-103](../docs/QADA103_PROOF_DISCIPLINE.md).
Do not equate passing finite tests with a proof over arbitrary codes.

## Running the native decoders

From the repository root, with GNAT and GPRbuild:

~~~sh
gprbuild -p -P qec_ada.gpr
./build/bin/qec_ada selftest qutrit
./build/bin/qec_ada qutrit lookup 0002
./build/bin/qec_ada selftest config
./build/bin/qec_ada config decode 2 10 01 0010 0001
./build/bin/qec_toric_cli inspect 3 3
./build/bin/qec_toric_cli lookup 3 3 000000000000000000
~~~

Lookup results are conditional on the admitted code and bounded error
catalog. Toric AMBIGUOUS and NO_REPRESENTATIVE are explicit valid outcomes;
zero syndrome is not sufficient to establish successful recovery. Logical
classification requires checking the residual against the stabilizer
space. The evaluation oracle may use actual errors to classify outcomes;
the syndrome-only lookup must not receive planted errors.

## Outstanding decoding work

The [released Generation II roadmap](../ROADMAP-V2.md) investigates
classical computational resilience. INV-TOMO signatures, temporal
observability and algebraic routing are not new quantum logical decoders.
No signature, observed zero or successful route independently authorizes
recovery. The QADA-104 negative logical-error result remains unpromoted.

Generation II is released. [Generation III](../ROADMAP-V3.md) investigates persistence; advanced decoding is deferred to [Generation IV](../ROADMAP-V4.md).
A common decoder interface, scalable native GF(2)/GF(3) BP, beyond-radius-one
decoding, dynamic repeated-syndrome decoding (Phase 1J), geometry-aware
correlation and independently evaluated INV-TOMO integration remain
future work. Full historical QEC parity, general mathematical proofs,
physical error thresholds and hardware fault tolerance are not claimed.

See [documentation index](../docs/README.md) and
[Generation I release record](../ROADMAP.md).
