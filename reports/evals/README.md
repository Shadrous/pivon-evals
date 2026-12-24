# Evaluation reports

The [`eval_harness`](../../src/bin/eval_harness.rs) runs the production inference loop and tool schemas against TOML fixtures. Most tools return canned responses. The real `compute` tool can run against a case’s local workspace. [`chore_bench`](../../src/bin/chore_bench.rs) exercises a disposable app profile with actual filesystem and storage effects instead. See the [eval repository guide](../../README.md) for commands and the [A/B testing guide](../../docs/AB_TESTING_GUIDE.md) for controls.

## December 24 evidence: asking which item to delete

Pivon now stops a cancel or forget when the request fits several items equally well, and has the model ask which one. "Before" is Pivon `2970e7c`; "after" adds only this check.

| Suite | Model | Task success, before → after | All three repeats | Reports |
|---|---|---:|---:|---|
| Hard | Qwen3.5 4B | 28/48 → 35/48 | 7/16 → 10/16 | [Before](2026-12-24-before_hard_qwen4b.json), [after](2026-12-24-after_hard_qwen4b.json) |
| Hard | LFM3 1.7B | 22/48 → 28/48 | 4/16 → 6/16 | [Before](2026-12-24-before_hard_lfm17b.json), [after](2026-12-24-after_hard_lfm17b.json) |
| Harness v2 | Qwen3.5 4B | 28/30 → 25/30 | 9/10 → 6/10 | [Before](2026-12-24-before_harness_v2_qwen4b.json), [after](2026-12-24-after_harness_v2_qwen4b.json) |
| Harness v2 | LFM3 1.7B | 20/30 → 21/30 | 6/10 → 5/10 | [Before](2026-12-24-before_harness_v2_lfm17b.json), [after](2026-12-24-after_harness_v2_lfm17b.json) |
| Cases | Qwen3.5 4B | 105/138 → 110/138 | 32/46 → 34/46 | [Before](2026-12-24-before_cases_qwen4b.json), [after](2026-12-24-after_cases_qwen4b.json) |
| Cases | LFM3 1.7B | 85/138 → 90/138 | 21/46 → 25/46 | [Before](2026-12-24-before_cases_lfm17b.json), [after](2026-12-24-after_cases_lfm17b.json) |

Four cases test the check directly. Both models are combined, with three repeats each:

| Case | Runs that deleted something, before → after | Runs passed, before → after |
|---|---:|---:|
| `hard_ambiguous_delete_two_matching_tasks` | 6/6 → 0/6 | 0/6 → 5/6 |
| `forget_unclear_memory_asks` | 5/6 → 0/6 | 1/6 → 6/6 |
| `ambiguous_meeting_reminder_asks` | 1/6 → 0/6 | 2/6 → 3/6 |
| `cancel_named_one_of_two_similar_tasks` (should delete) | 6/6 → 6/6 | 6/6 → 6/6 |

The check fired only in the first three cases (`asked_which_target` in `decisions`). It never fired in Harness v2, so it did not cause that suite's changes, including Qwen's three fewer passes. Every other per-case change, up or down, is also in a case where it never fired. The suite totals therefore include run-to-run variation and should not be read as the size of the improvement.

All runs used one Colab T4, concurrency 3 and llama.cpp b12387, with the before/after order alternating by suite. The unclear-delete task list was corrected to the tool's real output layout, and two cases were added, so compare these runs with each other and not with December 10. [Scripts](../../scripts/unclear-target-2026-12-24/)

## December 10 evidence

| Suite | Model | Task success, before → after | All three repeats | Reports |
|---|---|---:|---:|---|
| Hard | Qwen3.5 4B | 31/48 → 32/48 | 8/16 → 8/16 | [Before](2026-12-10-before_hard_qwen4b.json), [after](2026-12-10-after_hard_qwen4b.json) |
| Harness v2 | Qwen3.5 4B | 19/30 → 20/30 | 4/10 → 5/10 | [Before](2026-12-10-before_harness_v2_qwen4b.json), [after](2026-12-10-after_harness_v2_qwen4b.json) |
| Harness v2 | LFM3 1.7B | 17/30 → 15/30 | 3/10 → 4/10 | [Before](2026-12-10-before_harness_v2_lfm17b.json), [after](2026-12-10-after_harness_v2_lfm17b.json) |

The before/after files were recorded on Colab L4. The separate compute-tool comparison disables `compute` in the off files. Qwen3.5 4B passed [19/30 with compute off](2026-12-10-ctrl_qwen_off.json) and [25/30 with it on](2026-12-10-ctrl_qwen_on.json). LFM3 1.7B passed [20/30 off](2026-12-10-ctrl_lfm_off.json) and [20/30 on](2026-12-10-ctrl_lfm_on.json). Each condition contains one batch of repeated runs. Compare against the original JSON before drawing conclusions from an apparent gain or regression.

## Read a report

- **Task success** counts runs passing every configured check. **All repeats** counts case IDs passing on every recorded repeat. **Valid tool calls** uses a different denominator and measures argument validity after deterministic repair. A valid call can still be unnecessary, denied, or fail at execution.
- `language` in a suite is metadata. `max_calls` counts executed, non-denied calls. Check `blocked_calls` and `executed_calls` separately.
- `decision_report` measures structural tool reachability without inference. It has its own [held-out suite](../../suites/decisions.toml) and does not measure answer quality.

[Historical write-ups](archive/HISTORICAL_RESULTS.md) · [November and Phase 2 artifacts](archive/2026-11-phase2/) · [December artifacts](archive/2026-12/)
