# INV-TOMO-002 — THE KERNEL INTERSECTION (candidate)

Standalone research checkpoint before QADA-203. The ten original QADA-202
blob identities remain recorded against the preregistered baseline commit
`43b17da6ea202283d6b5d6ed69d7d31b0f29ca9a` and tree
`598839a9b4b4b3a8b6097c5516941590f510e01f`. Original receipts remain
historical, never rewritten.

Integration correction: PR #22's approved evidence-hardening commit
`ddd8decf1de181ad8e075fc921ed5cc26ffca9bd` (tree
`c3cc8314143e1d81f7e975eb72ce3c2a89e2f013`) changed two of the ten
pinned files before PR #23 merged. The active checkout now requires the
exact corrected experiment and test blobs, plus the eight unchanged
original blobs. Receipts record both the historical inventory and the
active inventory, with the corrective commit/tree identity. Neither stale
nor arbitrarily modified working-tree files pass the active check. The
frozen protocol, original corpus, native math and proof targets are
unchanged; this is a provenance reconciliation, not a new experiment.

The 9-trit reduced stack contains positional rows and four of the five
bucket rows. The last bucket is reconstructed from the shared sum.
The quadratic alternative uses GF(81) = GF(3)[x]/(x^4+x+2), channel
labels 0..63 in little-endian polynomial coefficients. S0 is the
ordinary sum, S1 and S2 are the first and second field moments.
All signatures are linear in the error values (quadratic in labels).
They fit unsigned 15 bits, encoded as an integer 0..19682; not all
64-trit vectors are uniquely encoded. Collision-free weight<=2
including zero would attain the minimum fixed ternary width since
3^8 < 8193 <= 3^9. No general compression or arbitrary correction.

Full native field table, sparse fault catalogs through weight three
and dense matched workloads are checked by an independent shift/reduce
polynomial reference. Bounded Python lookup returns NONE/UNIQUE/AMBIGUOUS;
the reported uniqueness is conditional on the catalog's domain. Triple
aliases to weight<=2 are counted, including explicit witnesses: even
a unique candidate cannot authorize correction. Full exact verification
is independently required. No production recovery or routing integration.

The protocol was committed before the new native implementation at
3f73024dfd9856cbc7e6465685f09e0e5b575c67. Exploratory counts preceded
the protocol; no claim of blind discovery. Storage comparison includes
the actual length of a portable serialized catalog (key, weight,
encoded fault coordinates), not Python heap or native RSS. Process
timing includes setup, I/O, parsing, native execution; balanced cyclic
and reverse orders. Python catalog construction, lookup and candidate
comparison costs reported separately; no authenticated timing or
end-to-end acceleration claim. Receipt reexecutes the entire corpus.

```sh
gprbuild -p -P qec_ada.gpr qec_tomo_cli.adb -cargs:Ada -O2
uv run --no-project python -m unittest discover -s tests -p test_inv_tomo002.py -v
out="$(mktemp -d)"
uv run --no-project python scripts/inv_tomo002.py create "$out/receipt.json" --observations "$out/observations.json"
uv run --no-project python scripts/inv_tomo002.py verify "$out/receipt.json"
gnatprove -P spark/qec_tomo.gpr -u qec_tomo_primitives.adb --mode=all --level=2 --report=all --checks-as-errors=on --warnings=error --output=oneline -f
```

SPARK scope: executing scalar accumulation and packing digit operations
only; full field, rank and catalog injectivity are checked exhaustively,
not discharged as general formal theorems. No donor execution.
