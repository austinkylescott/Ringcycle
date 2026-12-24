**The candidate does not satisfy the concept-to-model completion criteria.** The final score totals are accurate, but the acceptance evidence and decision trail overstate what was established.

All paths below are relative to the [candidate package](art/cubbyte/candidates/Bearrate/concept-a/Bearrate). TSV rows include the header.

1. **Kept changes reopened previously met targets.** `validation/ledger.json`, rounds 2, 19, 28, 35 and 58. Six regressions survive to round 62.

   | Item | Previously met | Final |
   |---|---:|---:|
   | Younger raised arm overlap | .970 | .944 |
   | Younger forearm ink | .800 | .728 |
   | Younger eye cream | .801 | .725 |
   | Older body outline | 1.50 | 1.64 |
   | Younger hands overlap | .960 | .955 |
   | Older feet outline | 1.47 | 1.57 |

   Restore those passes or explicitly disclose the exceptions. Younger eye cream was subsequently accepted, which conceals its regression in the open count.

2. **The 51 colour acceptances do not establish an atlas limitation.** `blender/fit/accept.py`, `ceiling.py`, `trace.json`, round 62. The test accepts any failing colour whose shifted reference scores below .8, irrespective of the model’s actual score. Forty-two accepted colours fall below even their reported shifted-reference value by more than .005. Older forearm ink scores zero against .54. Older belt cream and both younger chest and belt cream also score zero. The uniform half-texel displacement is a sensitivity experiment, not a demonstrated upper bound. Reopen these items unless individually justified. Correct the reasons that describe the required nearest-filtered atlas itself as an excluded technique.

3. **The 17 shading acceptances rely on stale and incomplete evidence.** `validation/lights.json`, `blender/fit/lights.py`, `trace.json`, README Verification. The 92-mix experiment predates the later geometry and normals changes. Round 62 already exceeds its recorded maxima for older body, chest, shoulder and hands. The final model meets 12 shading targets against the experiment’s maximum of 10. Limited lighting trials cannot establish that the remaining differences are painted shadows. Repeat the experiment on the final geometry or qualify the claims and reopen unsupported acceptances.

4. **The grey-model and residual-loop completion gates were missed.** `validation/decisions.tsv` row 7, ledger rounds 1–62, README Verification. The mirrored construction knowingly retained outline errors. No scored round meets every silhouette target. The final model has eight overlap and sixteen outline failures, plus 27 other open items. Rounds 60–62 are two eye experiments and a rollback. The README correctly admits the missing consecutive clean rounds. Label this an incomplete candidate and distinguish the unfinished stages explicitly.

5. **Several rounds combine unrelated changes.** Ledger rounds 18, 19, 21, 27, 30, 37, 38, 48 and 58. Round 19 combines buckle, belt, chest, mouth and tongue changes. Round 37 combines mane and claw changes. Round 58 combines iris and claw reversions with nape adjustments. The individual benefits and regressions cannot be attributed reliably. Record these as compound experiments and avoid claiming isolated results without separate evidence.

6. **The trail leaves material decisions unexplained.** `validation/decisions.tsv` rows 2–20 and ledger rounds 3, 5–7, 9–10, 12, 16, 20, 24, 26, 29 and 34. Examples include the expanded cuff allowance, wrist ring, albedo correction, toe profile, neck widening, darker fur and smile tick. Round 12 alone reduces the gap by 1.28. Round 34 raises it by .163 and falls outside the acknowledged backfill period. Append each missing disposition, reason and rollback status. Mark unknown decisions as unknown.

7. **The acceptance history is incomplete.** TSV rows 30 and 50, ledger rounds 40–52, `trace.json`. Row 30 records 70 acceptances. The final trace contains 68. Recalculating round 40 with the final list gives 3.519 instead of 3.235. Both forearm shading exclusions account exactly for the difference throughout rounds 40–51. Both reach target in round 52. Document when these exclusions were removed and preserve the historical acceptance sets. The numeric targets themselves show no evidence of loosening.

8. **The solve report omits two errors and mislabels its statistic.** `references/construction/measurements.md`, `blender/fit/fit.json`, TSV row 6. Older left foot `fo0` at 6.2 px and `R3` at 7.0 px have no stated reason. The solver reports 1.34 px RMS over 328 crisp corners, while the notes call it a mean over 380 corners. The saved fit has `holdout_median: null` and zero held corners. Add the two explanations, correct the statistic and retain the separate holdout output supporting 15.5 px. Describe held-out observations accurately, since the solver deliberately selects vertices visible in another pose.

9. **The README understates unresolved contacts.** `validation/check.txt`, `blender/check.py` lines 63–86, README Verification and Reviewers. The check detects same-solid self-intersections in all four paws, covering 49, 40, 157 and 60 frames respectively. It also reports older ear-to-paw contacts in Overhead, younger tongue-to-chest contacts in Left, Right and Down, and younger thigh-to-paw contacts in Crouch. These contacts do not by themselves prove visible clipping. Qualify the “Fixed” claims and record whether each remaining contact is intentional, visually harmless or unresolved.

10. **Some recorded outcomes contradict the ledger.** TSV rows 23, 24, 32 and 36. Older hands outline improved from 3.62 to 2.91 in round 36. The stated 2.1 baseline belongs to round 34. Round 37 changed several scores and reopened younger hands red from .803 to .798. Round 44 improved six of eight head marking scores, not nine of ten. Round 47 changed two shading scores. Append corrections and distinguish visually negligible changes from unchanged pixels.

11. **The character comparison and README disagree about reference authority.** `references/construction/character.md`, README Contradictions, `pass.json`. The trait sheet calls the older mouth and younger teeth coarser representations. The README calls them contradictions resolved in favour of the illustration, contrary to the method’s rule for actual contradictions. Clarify which classification applies. Explicitly identify the weaker smirk, grin, eyes and mass as protected traits whose preservation remains disputed. The younger bear also lacks dedicated ear and nose comparisons.

12. **Final-build provenance and reviewer coverage remain unverified.** The ledger ends at 10:37:08 UTC, before the saved Blender source at 10:37:16 and matched render at 10:37:20. Rounds 59 and 62 have identical regional results, but the ledger does not establish that the subsequent render was scored. Reviewer reports are referenced only in transcripts at TSV rows 21, 31 and 42. Git history contains the two tooling commits but no candidate commit. Record the final render’s score, retain reviewer findings or link accessible reports, and identify the eventual handoff commit.

**“Done when” assessment**

- **Step 2 — incomplete.** Trait coverage is incomplete. Mask and colour-panel inspection cannot be established from the reviewed records.
- **Step 3 — incomplete.** Two errors above 6 px lack explanations.
- **Step 4 — failed.** Regional silhouette targets remain unmet.
- **Step 5 — failed.** Fifty-one items remain open, acceptance reasons are inadequately supported, and consecutive clean rounds are absent.
- **Step 6 — incomplete.** Required contact dispositions and final-build scoring are insufficiently documented.
- **Step 7 — unverified.** The README answers many reviewer concerns, but the complete reports were unavailable for reconciliation.

I independently reproduced the README’s 80 met, 68 accepted and 51 open items, its endpoint gap calculations, and the reported Godot verification results from the saved records. No files were changed, and no builds or renders were run.
