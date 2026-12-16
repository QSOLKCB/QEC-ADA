<!-- SPDX-License-Identifier: MPL-2.0 -->
# QADA-707–709 · Fixed qualification protocol

Baseline is QEC-ADA commit `935b261fdb5f15c169596faa99bfe62e126bb04b`,
tree `4acb958d6bd79da32dcabafec51c15535beb91b8`. Preserve all existing
implementations, historical receipts and tests. Only the README may change
among baseline files. The candidate targets v7.0.0, subject to owner review.

## Encoding and scoring

Use five sites in order. Each site is one four-mode inner block. Map qubits
0 and 1 to the high and low lanes of outer word A, then 2 and 3 to the high
and low lanes of B. Use the existing packed radius-one policy separately
on each ideal measured byte. Release a joint Pauli frame only if both words
return a representative. Otherwise report DETECTED_UNRESOLVED and no frame
or logical label. A resolved block succeeds iff both residuals are in the
stabilizer. Preserve all nonidentity logical classes. No history, family,
actuator, geometric score or planted pattern may enter outer decoding.

## Fixed comparisons

Use site seeds 2709 through 2713, 256 frames each, all nine QADA-706
families, both E8 and square, delay 2, norm cap 1100, with off, counter
and shield arms. No tuning. Include the first 33 frames before the first
possible command arrival. Contrast five separate streams with exact
replication of site zero across five sites. Replication is an adversarial
common-mode control. It shares data with the first experiment.

Record corrected, logical failure and unresolved counts separately and
compare paired outcomes by frame. The primary outcome is the joint
four-logical-qubit block. Any comparison to a single inner block must
disclose the fivefold mode cost. Frames are correlated. No independent
sample inference, universal advantage or fault-tolerance threshold.

## Admission checks

* All 256 labels at every site, all local pairings, 65,536 ordered joint
  syndromes and 1,048,576 patterns of a single packed word.
* Check native wire order, malformed input, refusal on either word,
  stabilizer degeneracy, zero-syndrome logical errors, a radius-one
  miscorrection and cross-site bursts. Preserve even harmful controls.
* Exercise phase lag, false reference, lost samples, future-prefix
  invariance and actuator polarity reversal. Check raw displacements
  independently of the syndrome decoder and audit the final logical class.
* Verify tracked bytes and modes, build native binaries on the qualified
  tree, regenerate the semantic record, check source ZIP coverage, then
  replay in optimized Python. Rehashed changes must fail. No proof,
  owner execution, release or deployment follows from this record.
