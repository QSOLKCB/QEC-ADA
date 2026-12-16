<!-- SPDX-License-Identifier: MPL-2.0 -->
# Generation VII · The Geometric Shield

The laboratory sends one noisy eight-channel reference stream to two causal
controllers. After a fixed delay, the simulated drive adds to the physical
displacement **before** measuring the ideal GKP syndrome. The
[QADA-700–703 decoders](QADA700-703_HARMONIC_LATTICE.md) stay unchanged.
A separate evaluator computes logical outcomes. Each controller sees only
the spectator samples, the delay and the budget. It has no access to the
planted frequency, phase, family name, true displacement or logical labels.

This is a classical feedforward model in four-mode phase space. There is
no audio output, acoustic coupling model, circuit simulation, energy in
joules or hardware protection claim. The assumed actuator has unit gain,
a known latency and independent access to all eight displacement coordinates.

## Run the paired experiment

Use Python 3.11+, GNAT with Ada 2022 and GPRbuild. From the repository root
run the following in Bash.

~~~bash
set -eu
gprbuild -p -P qada701.gpr -cargs:Ada -O2 -gnata -gnatwe
gprbuild -p -P qada706.gpr -cargs:Ada -O2 -gnata -gnatwe -gnato
export QADA701_NATIVE="$PWD/build/bin/qec_e8_cli"
export QADA706_NATIVE="$PWD/build/bin/qec_shield_cli"
uv run --offline --no-project python -m unittest discover -s tests -p 'test_qada70*.py' -v
uv run --offline --no-project python -O -m unittest discover -s tests -p 'test_qada70*.py' -v
out=$(mktemp -d)
args=(--seed 706 --frames 4096 --delay 2 --budget 1100 --controller "$QADA706_NATIVE" --decoder "$QADA701_NATIVE")
uv run --offline --no-project python -m scripts.qada706_lab "${args[@]}" > "$out/paired.json"
uv run --offline --no-project python -O -m scripts.qada706_lab "${args[@]}" --verify "$out/paired.json"
git rev-parse HEAD 'HEAD^{tree}'
sha256sum "$QADA701_NATIVE" "$QADA706_NATIVE" "$out/paired.json"
echo "$out"
~~~

Omit both binary flags for the reference-only run. Native-only tests require
the corresponding environment variables. The input range is 32 + delay to
20,000 frames per family. The seed is an unsigned 64-bit integer. The
[receipt generator](../scripts/qada706_lab.py) records source and executable
hashes, tape, sensor, ordered decision and applied-drive hashes, exact ordered
logical Pauli bytes, failure counts, and paired improvements and regressions.
Verification regenerates and compares every byte. Compare family records
separately across builds since binary identities can differ. As in QADA-703,
input generation uses Python's seeded Random and floating-point math.
Controller and decoding operations on the resulting ticks are integer only.

## QADA-704 · The Harmonic Observer

[Native state and stream interface](../dec/qec_shield.ads) ·
[Native algorithm](../dec/qec_shield.adb) · [Reference](../dec/harmonic.py)

A sliding window holds 32 consecutive readings in y ticks. One lattice unit
is 4096 ticks. For each of bins 1–4 and each coordinate, sum the observations
times cosine and sine separately. Divide each sum by 16 after accounting
for the Q15 table scale of 32768, with nearest rounding and half ties away
from zero. The oldest sample has phase zero. For a channel with coefficients
A and B, the estimated waveform is A cos(θ) + B sin(θ). Retaining both
coefficients distinguishes opposite phases even when power is identical.

Select the largest P = ‖A‖² + ‖B‖², preferring the lowest bin on equality.
The controller locks if P ≥ 512² and 160P ≥ 6E, where E is the sum of
squared input ticks over the window. The second test asks the selected bin
to account for approximately 60% of total energy, including DC. Both
criteria are experimental choices. The observer can abstain on broadband,
weak or competing signals. A coherent but unrelated reference can still pass.

## QADA-705 · The Counterwave

For sample t, forecast the selected bin at window index 31 + delay.
The first eligible drive arrives at zero-based frame 31 + delay. The
observer never reads the sample at the arrival frame before issuing the
drive. The negative forecast gives the direct command, clipped to a vector
norm budget of 0–4096 ticks. If needed, allocate each axis the integer
magnitude floor(√(component² × budget² / forecast norm²)). Rounding inward
keeps the command within the cap. Delay is 1–32 frames. A gap clears phase
history and the next 31 readings warm the observer. Earlier commands already
in flight still arrive. Commands landing beyond the tape are excluded from
the score. All warmup and gap frames remain in the denominator.

## QADA-706 · The Geometric Shield

For forecast residual v in ticks, pressure is the maximum dot product of v
with any doubled E8 root. The origin cell boundary occurs at pressure 8192.
Ada enumerates all 240 doubled roots. Python independently scores the larger
of twice the sum of the two largest absolute coordinates and the largest
even-sign sum. The latter equals the sum of absolute values minus twice
the smallest absolute value when the negative sign count is odd.

When the forecast exceeds the budget, compare the direct drive, a drive
opposing the most exposed root (lexicographically first tie), and a
rescaled sum of those two drives. Each alternative uses at most the
direct command's actual squared norm. Minimize predicted pressure, then
squared residual, squared drive and candidate index in order. Otherwise
use the exact inverse. This finite search guarantees no worse **predicted**
pressure than the direct command. It cannot guarantee logical improvement
under noise. Index 0 is direct, 1 is the facet drive and 2 is the blend.

## Native stream format

Run `build/bin/qec_shield_cli 2 1100` for a two-frame horizon and 1100-tick
budget. Each input line holds eight signed decimal ticks in [−16384,16384]
separated by single spaces, or a single minus sign to report a missing
sample. Lines must have fewer than 128 characters. Discard the whole batch
on a nonzero exit. Output fields in order are status (WARM, GAP, HOLD or
LOCK), frequency bin, window energy, five vectors (cosine, sine, forecast,
direct command, shield command), then candidate index. Each vector uses the
usual q0,p0,…,q3,p3 ordering. Command vectors refer to the future arrival,
not the reading frame. The lab compares every native field with its
reference before applying any command.

## Results and controls

Observed failures per 4,096 frames with seed 706, two-frame delay and
1100-tick budget. All arms share each family's physical tape. The square
comparator receives the same E8-directed drives. No square-specific
steering is fitted.

| Family | E8 off | E8 counter | E8 shield | Square off | Square counter | Square shield |
|---|---:|---:|---:|---:|---:|---:|
| Independent Gaussian | 23 | 23 | 23 | 142 | 142 | 142 |
| Axis tone | 1514 | 406 | 406 | 2455 | 1207 | 1207 |
| Diagonal tone | 1563 | 435 | 433 | 1461 | 621 | 621 |
| Spatial correlation | 448 | 448 | 448 | 73 | 73 | 73 |
| Temporal correlation | 31 | 31 | 31 | 200 | 200 | 200 |
| Oblique tone | 1508 | 425 | 454 | 1930 | 829 | 836 |
| Sensor 90° late | 1563 | 1676 | 1670 | 1461 | 1585 | 1580 |
| Sensor dropouts | 1514 | 765 | 765 | 2455 | 1633 | 1633 |
| False reference tone | 23 | 107 | 106 | 142 | 350 | 351 |

The first five physical tapes come directly from QADA-703. The sensor
adds independent noise with standard deviation 0.05 in x units to each
coordinate. The Gaussian reference contains sensor noise alone. The
spatial sensor observes the common component. A second AR(1) reference
shares half of the innovation variance. Matched tone references observe
the shared sinusoid. Oblique uses the unit direction proportional to
(3,2,1,0,1,−1,0,1). The late sensor lags the diagonal tone by eight samples.
Dropouts remove axis readings at t mod 96 = 63. The false reference pairs
the diagonal sensor with the Gaussian-only physical tape.

On the oblique tape the shield reduced predicted pressure 1,513 times.
Versus the direct counterwave, it rescued 19 E8 blocks and lost 48. On the
diagonal it rescued six and lost four. Neither the small diagonal difference
nor these correlated frames establish a general advantage. Sensor coherence
alone cannot establish coupling. The false reference and unknown lag both
increased failures compared with leaving control off. No controller is
enabled in the baseline decoder.

[Regression tests](../tests/test_qada704_706.py) include an independent
complex DFT, all-root pressure checks, malformed input, changed future
samples, delayed actuation, gap handling, native parity and tampered replay.
The [96-frame fixture](../fixtures/qada704-706.json) pins regression output.
No formal proof or physical validation is claimed.
