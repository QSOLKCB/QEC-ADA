# Fixtures and provenance

- `qec_reference_manifest.json`: pinned source path/size/Git SHA-1 identity
  of copied QEC documentation and explicit exclusions.
- `gf3_vectors.json`: small, independently reviewable finite-field vectors.

Fixture changes require explicit rationale and versioning; never rewrite
historical QEC receipts to match new Ada code. Verify the docs snapshot via
`uv run --no-project python scripts/qecada.py verify`.

- `qada101_sources.json`: separate maintained QADA-101 source inventory
  for the exact QEC v177.2 circuit fixture and MIT notice, including
  pinned source paths, commit, Git blob identities and attributions.
  Validate with `python3 scripts/verify_qada101_sources.py --donor /path/to/pinned/QEC`.
