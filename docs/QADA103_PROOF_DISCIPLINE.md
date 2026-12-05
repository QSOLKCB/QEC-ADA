# QADA-103 — The Proof Discipline

Candidate on merged QADA-102 `e8cc6d181c598ad62ac86989b32ea428ada70f55`. Production-linked
local proof obligations, not a proof of the entire decoder. The prior
two SPARK targets and pinned donor fixture remain intact.

| Executing primitive | Required formal contract | Caller |
| --- | --- | --- |
| Add, Negate | Exact GF(3) integer arithmetic | OPT accumulation, correction |
| Scale | Exact reversible entry scaling and pivot normalization | Rank elimination |
| Eliminate | Exact entry subtraction, pivot cancellation and inverse relation | Rank elimination |
| Cell, Site | Periodic formula and active extent bounds | Toric construction, circuit replay |
| Slot | Nonidentity enumeration and per-site block bounds | Toric preparation and OPT |
| Contribution | Exact signed syndrome products | Toric preparation |
| Bound_To_Check | Stored pair equals code-column products | Post-store toric admission |
| May_Return | Only canonical matching nonconflicting key permits correction | Toric lookup |

Integer subtypes keep local arithmetic bounds explicit. The original
modular GF(3) scalar syndrome remains an independent execution path.
Rank uses the same pivot ordering; native QADA-101 and QADA-102 tests
compare actual outputs with independent Laurent, rank/span and error
oracles. The native probe exhaustively covers the bounded index and
arithmetic domains, both contribution corruption controls and all
admission booleans. It is not formal proof.

## Reproduction

```sh
gprbuild -p -P qec_ada.gpr
./build/bin/qec_proof_probe
uv run --no-project python -m unittest discover -s tests -v
uv run --no-project python scripts/prove_qada103.py --output /tmp/qada103-proof
```

Run from an exact committed checkout with GNATprove (CI pin 16.1.0).
The strict proof command uses --mode=all --level=2 --report=all
--checks-as-errors=on --warnings=error --output=oneline -f.
Receipts include commit/tree, SHA-256 of analyzed and caller-context
files, policy hashes, command, prover version, status and raw log digest.
The proof driver invokes only fixed version and proof argument vectors,
without a shell, using the same absolute executable selected from the
operator/CI-controlled PATH. A malicious toolchain or PATH is outside
this source-level command-injection boundary; the output directory
argument never enters the subprocess command. Mocked invocation tests
are regression checks, not proof evidence.
CI retains the report and receipt per run. No proof count is inferred
from diagnostic line counts. PASS requires successful strict execution.

## Open obligations

Full Gaussian-elimination rank and row-space equivalence, global circuit
composition and symplectic preservation, caller-side preconditions and
refinement, inductive whole-cache construction/collision completeness,
and full bounded decoder/residual correctness are still open. The local
proof does not establish these even if every check discharges. Existing
runtime and independent test gates remain mandatory. No assumptions,
suppressed checks, hardware, threshold or speedup claims.

Status: implementation candidate; exact-head proof and full native
regression required before merge.
