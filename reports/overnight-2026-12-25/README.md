# Overnight run, 2026-12-25

Colab T4, llama.cpp b12387, concurrency 3, LFM3-1.7B-Q8_0 and Qwen3.5-4B-UD-Q4_K_XL.
"Master" is Pivon b4be72f; "merged" is all six local branches together. Both use the
corrected suites, so stale-fixture fixes do not count as product gains. `cases.csv` has every run.

| Suite | LFM master | LFM merged | Qwen master | Qwen merged |
|---|---|---|---|---|
| cases ×2 | 71/92 | 69/92 | 83/92 | 85/92 |
| hard ×3 | 26/48 | 28/48 | 38/48 | 41/48 |
| harness_v2 ×3 | 20/30 | 20/30 | 22/30 | 26/30 |
| file_answers | 76/80 | 79/80 | 53/80 | 76/80 |
| file_answers_fresh (held out) | 55/60 | 59/60 | 43/60 | 56/60 |
| HotpotQA | 71/100 | 89/100 | 81/100 | 85/100 |
| DROP | 58/68 | 58/68 | 60/68 | 60/68 |
| BFCL, exact calls | 66/120 | 64/120 | 80/120 | 78/120 |
| BFCL, first call only | 76/90 | 79/90 | 76/90 | 73/90 |
| IFEval, strict | 92/100 | 92/100 | 78/100 | 78/100 |
| Runs that ended without an answer | 51/698 | 0/698 | 1/698 | 0/698 |

- Clear gains: HotpotQA on LFM (16 of the 19 newly right answers were "couldn't finish"
  on master) and file answers on Qwen. The other differences are within noise.
- The DROP number rule and the BFCL first-call score were added after seeing the results,
  for both arms. With the first DROP rule (digits only, no commas) it was LFM 56 → 51 and
  Qwen 59 → 57: the merged build answers more often in sentences ("four years").
- These are samples in Pivon's own agent loop, not leaderboard scores. HotpotQA searches a
  small fixed set of pages per question; BFCL tools only reply "Done.".
- Recall on LongMemEval-S (no model, 189 questions): the answer text is visible in 157
  results instead of 137; the right conversation is found equally often (155).
