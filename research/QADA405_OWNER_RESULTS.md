# QADA-405 owner results — PR-head qualification

Owner terminal output, 2026-12-08. PR #46 head
37c84803f3a7750ed8d015e6b9d8c2d6d3e19d46, tree
11c266a7b8855c7f96ec06d84da3b44c1e0b692f. Eleven tests in 1.286 s,
no skips, native workers rebuilt, receipt replay and SHA256SUMS passed.
Merged commit be6421c679a1b272b23e694f64ef83861da37b6f has the same tree.
Owner evidence directory ~/QEC-ADA-QADA405-validation-20261208-081054-OCaMPe.
This is a transcription of owner results, not independently retrieved receipt bytes.

Receipt SHA-256 785a45ee8975cf2e361ccfa4652ee60360327954baf53819590005435ff0ba19.
Result SHA-256 b01d5478f8a687f98d69d82829acc4a201c3ed2d291372ea962e4b54451cec28.
Archive SHA-256 84efb5f3f099ec2fae9388affe37b5d0351f900dadaa04c765d794e9e1e2b28c.

| Policy | Success | Logical failure | Unresolved |
| --- | ---: | ---: | ---: |
| terminal_only | 126 | 30 | 132 |
| spacetime_osd | 140 | 37 | 111 |
| pool_geometry | 152 | 33 | 103 |
| global_frequency | 158 | 27 | 103 |
| conditional_history | 155 | 25 | 108 |
| guarded_history | 151 | 25 | 112 |
| shuffled_history | 138 | 21 | 129 |

Each policy evaluated 288 histories. Development 96 frames: all
persistence variants match geometry (45/5/46); chain holdout 96:
conditional/global/guarded equal geometry (34/8/54), shuffled 15/1/80.
Mixed fixed5 48: geometry 25/20/3; conditional 28/12/8;
global 31/14/3; guarded 24/12/12; shuffled 30/15/3.
Size holdout toric33: all five geometry/persistence policies 48/0/0.
Conditional class prediction 98 correct, 47 incorrect, 98 tied,
45 unsupported out of 288. Three changed-coset targets (four frames),
all in fixed5, refused by guarded policy. Seen-family observation overlap
27 frames. Eight occupied feature buckets, three ambiguous and two
unsupported; global frequency tied on all frames. The conditional
ranking is not established superior to unconditional or shuffled
controls across all families. Global frequency is balanced, but still
penalizes other archetypes. No promotion. QADA-304/307 negatives retained.
