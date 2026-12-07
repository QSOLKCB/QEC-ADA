# QADA-306 — THE ADAPTIVE KERNEL

[Protocol](../research/QADA306_PROTOCOL.md). Eight candidate ordering policies
on 120 matched synthetic Generation II-compatible inputs. Full 64-trit
reference and legacy gate are mandatory; the adaptive stage never replaces
the independent oracle. Reuse of recurrence diagnostics, the audited historical corpus, HMM/Markov
ranking and raw/structural observations is experimental. QADA-305 continuous
refinement is a separate replay lane. No physical fault or decoder claim.

~~~sh
gprbuild -p -P qec_ada.gpr qec_adaptive_cli.adb qec_resilient_cli.adb -cargs:Ada -O2 -gnata
uv run --no-project python -m unittest discover -s tests -p test_qada306.py -v
OUT="$(mktemp -d /tmp/qada306.XXXXXX)"
uv run --no-project python scripts/qada306_adaptive.py create "$OUT/receipt.json"
uv run --no-project python scripts/qada306_adaptive.py verify "$OUT/receipt.json"
sha256sum "$OUT/receipt.json"
~~~

Separate proof gate if GNATprove is installed:

~~~sh
gnatprove -P spark/qec_adaptive.gpr -u qec_adaptive_gate.adb --mode=all --level=2 --report=all --checks-as-errors=on --warnings=error --output=oneline -f
~~~

Record native build, differential, proof and timing evidence separately.
A SPARK contract is not a discharged proof. Receipts require matching
native executable hashes and current committed source. Owner-controlled
Linux output directory; no overwrite. Timing observations include
policy work and separate legacy/oracle/prepare/native verification cost;
candidate count reductions cannot be presented as end-to-end speedup.
