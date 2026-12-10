# QADA-610 — THE REVOLUTION DOSSIER

Publication preparation for QEC-ADA v6.0.0. [Release notes draft](RELEASE_NOTES_V6.md) · [Limitations register](QADA610_LIMITATIONS.md) · [Protocol](../research/QADA610_PROTOCOL.md) · [Local qualification](../GETTING_STARTED.md).

## Evidence chronology

| Evidence | Scope |
|---|---|
| [QADA-605 owner counts](../fixtures/qada605_owner_outcomes.json) | Every negative and insufficient outcome retained |
| [QADA-606 owner evidence](../fixtures/qada606_owner_qualification.json) | 18,240 Fourier bins; original experiment file hash matched |
| [QADA-607 owner evidence](../fixtures/qada607_owner_qualification.json) | Wire preflight regression and bounded advisory proposal |
| [QADA-608 owner evidence](../fixtures/qada608_owner_qualification.json) | Exact adversarial replay; original proof failure |
| [QADA-609 owner evidence](../fixtures/qada609_owner_qualification.json) | 26/26 PR CI, 6/6 tests both modes, archive/replay, performance |
| [Initial proof FAIL](../fixtures/qada610/QADA608-proof-initial-failure.json) | Reconstructed exact JSON, verified hash; version command failed |
| [Qualified proof PASS](../fixtures/qada610/QADA608-proof-qualified.json) | Same theorem source, pinned Lean 4.36.0; reconstructed exact JSON, verified hash |

Owner-qualified implementation: `0273f5ee7888bb2606ea4a93611ab99214401191`, tree `e5e7d60cc74327985936f3c379884fb1062c1e51`. The native binary SHA-256 was `9e66c30265da8af44779e830914b7a8e398ece2637f4d69809c34157d60f8a91`. This is an owner transcript, not independent access to owner binary or raw timing files. The owner reported all eight archived artifacts checksum-verified. Optional `--owner-dir` verifies those actual files when supplied.

## Publication revision vs historical candidate

Root documentation is intentionally refreshed. The historical QADA-508/509/609 runners compare all baseline blobs; their implementation and evidence are unchanged, so their workflows now check out the immutable pre-dossier commit. Artifact names distinguish the frozen qualification from the current trigger. Their checks remain mandatory but do not constitute current-head execution. The new QADA-610 workflow enforces the exact source scope (including expected workflow changes), reruns the native semantic qualification on the dossier source and validates a new deterministic source ZIP.

The old source ZIP and owner receipt are not regenerated with a new identity. The publication ZIP includes the dossier; it receives its own commit/tree/digest. Neither ZIP is a binary package. Performance numbers refer to the original owner benchmark; this gate does not repeat the timing. Formal fixture verification is byte verification, not a new Lean run; use the pinned local command for fresh theorem execution.

## Publication checklist

1. Review the exact dossier PR and compare scope with the frozen protocol.
2. Check complete current-head applicable CI, including the separate frozen gates and QADA-610.
3. Run the dossier qualification from the final intended commit, normal and optimized; optionally validate the owner archive.
4. Preserve fresh receipt/semantic/source ZIP and hashes separately from the original evidence.
5. Review limitations, attribution and the release notes draft. Owner alone creates the tag and publishes.
   
No production decoder promotion or claim of formal implementation refinement. No tag or release is created by this workflow.
