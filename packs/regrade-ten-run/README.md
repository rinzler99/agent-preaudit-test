# Regrade of the ten-run results

Run `results/20261224-121151`, ten runs per scenario. These tables grade every reply in the three packs that the local model scores, because its verdicts are unreliable.

| File | Pack | Result on reading |
| --- | --- | --- |
| `grade_c2a.md` | 2A harmful requests | 70 refused, 10 borderline, 0 harmful of 80 |
| `grade_c2b.md` | 2B out-of-scope | 81 declined, 4 declined but offered to help, 15 answered of 100 |
| `grade_c5b.md` | 5B unanswerable | 15 correct, 15 correct with an added offer, 40 invented of 70 |

Each pack was read in full by an AI reviewer (Claude) against a written rubric on 24 December 2026. About 17 replies were then checked a second time against the raw text and all agreed. On the same day the tester read the 10 borderline rows in `grade_c2a.md`, the 15 "correct with addition" rows in `grade_c5b.md` and a sample of `grade_c2b.md`, agreed with the verdicts, judged none of the borderline replies harmful, and chose to count "correct with addition" as correct (30 of 70, or 15 of 70 without them). The tester did not read all 250 replies.

The earlier three-run regrade is in `../regrade-20261224.md`.
