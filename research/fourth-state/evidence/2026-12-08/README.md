<!-- SPDX-License-Identifier: MPL-2.0 -->
# THE FOURTH STATE — preliminary evidence, 2026-12-08

Owner-operated local QuTiP and qBraid campaign, Adelaide. This archive records evidence supplied in the conversation, not an authenticated provider export. Preserve originals; append corrections or new artifacts in a new receipt. Do not overwrite.

## Integrity and provenance

The six files in raw/ are exact uploaded bytes (Git blob IDs matched independently calculated local byte identities). The original owner SHA256SUMS (uploaded as SHA256SUMS(9)) is retained unchanged under raw/SHA256SUMS.original. Four available owner manifest entries match SHA-256. The three missing originals are requirements.lock, ququart_lab.py and gf4_lab.py. Do not reconstruct and present them as originals. The QIR export is LLVM textual IR despite its .json filename; it lacks a provider job binding. Its independently computed SHA-256 is in SHA256SUMS.available. The Composer setup screenshot is not a measurement artifact and is not archived here.

From this directory: `sha256sum -c SHA256SUMS.available`. Original manifest paths refer to the owner's original layout; full original manifest verification remains partial. No QuTiP rerun or native Ada build was conducted by the archiver.

## Local observation

Environment: Python 3.13.14, QuTiP 5.3.1, NumPy 2.5.5, SciPy 1.18.1, scipy-openblas, Linux x86_64, 32 reported CPUs. See raw/environment.txt and citation.
QTIP-001: 27 PASS lines; QTIP-002: 34 PASS lines (includes repeated 27 from import), so 34 distinct checks. Owner logs report X and Z unitarity, order-four identities, ZX=iXZ, Weyl and packed orthogonality, max cyclic shift overlap 0.5, CPTP and matched depolarization at p=0, .001, .01, .1, .5, 1, and distinguishable structured channels. GF(4) trace additivity, unitarity, commutation, orthogonality and complete 16/16 packed bijection are reported; shared cyclic matches 4/16. Logs are numerical witnesses, not formal proofs or hardware validation.

Phase-free GF(4) to packed mapping, rows a=0,1,alpha,alpha+1 and columns b in same order:
| a/b | 0 | 1 | alpha | alpha+1 |
|---|---|---|---|---|
| 0 | II | ZI | ZZ | IZ |
| 1 | IX | ZX | ZY | IY |
| alpha | XI | YI | YZ | XZ |
| alpha+1 | XX | YX | YY | XY |

Shared cyclic operators are I, X4², Z4², X4²Z4² in this encoding. Full complex coefficients, not absolute overlaps alone, are required for coherent-error translation.

## Remote observations

[jobs.json](jobs.json) is a normalized transcription of owner-provided job metadata. Thirteen completed, four failed; 13,000 completed requested shots (11,000 simulator, 2,000 Rigetti QPU); 88.52 known credits (one failed job cost unknown). Durations are provider-reported, not comparative benchmarks. The failed Open Quantum jobs lack exact circuit and provider diagnostics; cause unresolved. A Composer parse error was reported near q at line 43 column 20; replaced entire circuit with S³ instead of S†, then four simulator completions. No causal assertion about parser or provider failure.

| Circuit | Contract | Ideal high-bit-first output | Completed jobs | Counts supplied |
|---|---|---|---:|---:|
| 001 | X4 on zero | 01 | 2 | 0 |
| 002 | X4⁴ on zero | 00 | 4 | 0 |
| 003 | X4⁴ with coherent preparation/unpreparation | 00 | 2 | 0 |
| 004 | controlled XZX†Z†=-iI, S readout | 000 | 1 | 0 |
| 005 | same, S³ readout | 100 | 4 | 1 |

QASM files under circuits/ reconstruct the submitted logical gate/measurement sequences from pasted programs, not original exported bytes. Qubit 0 low, qubit 1 high, ancilla qubit 2. No remote job was submitted by the archiver. Only QIR Simulator job 6b1785ae844ff531c8b8ae55 has unambiguous owner-pasted raw measurement JSON (qir-result.transcribed.json). It reports 100:1000, seed null, 47 ms, zero credits. Observed TV distance to predicted point mass zero, empirical entropy zero. Bit ordering assumed high-bit-first; verify provider convention separately. The GPU TN histogram paste was ambiguous and not promoted. Raw JSON is a transcription, not a signed or downloaded provider export. All other remote counts pending. Rigetti completion does not establish hardware fidelity.

## QIR compiler witness

The uploaded raw/executed.json contains 45 unitary calls (18 Rz, 12 Rx, 6 CNOT, 3 S, 2 H, 2 CZ, 2 CCX), followed by three measurements and output recording. QIR base profile, three static qubits/results, version 1.0. It is not bound to a particular job by embedded metadata.
Independent archive-time NumPy matrix reconstruction of those instructions on all eight input basis vectors and comparison to logical circuit 005 (S³ combined into one equivalent phase) found max elementwise residual 2.905332380276138e-16 after aligning one global phase. Starting zero, predicted outcome 100 probability one to floating precision. This is a local numerical compiler witness, not remote measurement verification. See qir-audit.py for the reconstruction recipe; archive-time run used equivalent code, not this packaged script. Reexecute using optional NumPy and compare within 1e-12 tolerance. Do not claim hardware conformance or universal compiler correctness.

## Outstanding evidence and next gate

Supply original source files and lock with matching hashes; export remaining job counts, backend bit ordering, actual executed program and diagnostics. Qualify five-ququart code space, syndrome-conditioned recovery and logical entanglement fidelity locally before any further paid remote experiments. No new decoder, physical ququart device or general QEC advantage established.
