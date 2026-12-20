# Prompt and memory experiments, 12 December 2026

These are disposable Colab experiments. They patch a copy of the source in place. Use a fresh VM without a mounted drive, secrets or user data. Keep the original repositories untouched. See docs/PROMPT_AND_MEMORY_RESULTS.md in Pivon for the interpretation.

## Inputs

Use sibling checkouts of Pivon 55c02c1 and pivon-evals bbd74cc. Run pack.py from the Pivon root to make source.tar.gz in the working directory, then move the archive to a separate staging directory. Stage the scripts here plus src/common/mod.rs as common/mod.rs and src/lib.rs as lib.rs from the eval checkout. The archive below excludes the app and all runtime data.

```sh
tar czf ab.tgz common lib.rs duel.rs source.tar.gz env.sh install.sh tasks.py fileset.py datasets_run.py long.rs
```

Upload ab.tgz to /ab.tgz on Colab and the scripts here to /content. The commands below assume /content as the working directory. Run python boot.py. Wait for successful build.log, data.log, both GGUF checksums and both CUDA archive checksums, and verify emb.log. Use the same MiniLM hashes as the recorded run. Require nine supported data files of 100 questions each. Prompt hashes must agree with the prior comparison. The exports omit questions and model output.

## GPU runs

Run bash -e prepare.sh once. The debug duel executable calls the shared API and the experimental switch is applied in its copied turn loop. Keep that executable unchanged for all inference runs. Run bash -e on run.sh, lfm.sh, follow.sh and held.sh in that order. Each uses three independent servers, a new session per question and separate JSONL streams. Prefer sequential batches to avoid GPU contention. The original batches overlapped. Confirm q0–2 each have 210 rows, l0–2 have 54, f0–2 have 10 and h0–2 have 294. Check all errors before aggregating. If shutdown reports an active inference lease after the last result, release the disposable VM or verify the affected child belongs to this benchmark before stopping it.

## CPU memory probes on the same VM

Run bash -e on memory.sh, big.sh, thin.sh, narrow.sh, corrected.sh and paired.sh in order, each once. Use fresh scale.db and big.db. narrow.sh is the recorded failed experiment and its final library test is expected to fail. Continue with corrected.sh. Run the corrected lookup and paired rebuild sequentially to avoid a database lock. The experimental switches are confined to the remote workspace. The tests run against the copied memory crate. The scale and lookup probes use release builds.

## Collection

Run python status.py to create /ab-out.tgz when all jobs have finished. monitor.sh can also snapshot ongoing work. The archive contains raw answers and logs. Keep it private. Download it into a separate analysis directory, copy analyze.py, compare.py and export.py there and run the following with the prior comparison directory available.

```sh
python3 analyze.py . ../duel-2026-12-12/attempts.csv
python3 compare.py ../duel-2026-12-12/attempts.csv
python3 export.py
```

The comparison win and loss columns always take the new lean arm's perspective. The secondary parser matches the earlier report. stable counts screen or file questions correct in all three repeats. mini in summary.csv is the previous single-sample count over distinct IDs. Lookup times are microseconds, rebuild times are milliseconds. The narrow rows failed the correctness suite. Only corrected rows represent the revised lookup.

## Exploratory follow-up

Run bash -e thinking.sh after held.sh. This repeats the final six shuffled GSM8K questions three times each in the lean arm with native thinking enabled. Each t worker should have six results. Keep these out of the 882-question comparison.

The observed MiniLM SHA-256 digests were 66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc for the quantized ONNX and b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441 for tokenizer.json.

After all workers finish, repeat the corrected probe with bash -e quiet.sh. The final quiet rows were collected with no inference running. Run finish.sh with the prior attempts.csv path to regenerate all tables and validation.txt in one step. The latter records hashes and checks the expected worker coverage. The original checkpoint watcher emitted a progress-display error when it mistook quiet.jsonl for a Qwen answer file. The data exporter uses explicit file names and retained the complete probe.
