# Evidence Archive Index - Wave 3 E1 (pivon-evals)

Base commit: 2db650ab973bc4e04ca4b59075b2bc078d4daf63 on codex/direct-thinking-baseline. Archive date: 2026-12-13.

This index inventories the evidence outputs under reports/ (nine dated families plus the historical evals/ and benchmarks/ trees). A byte-identical copy, verified by SHA-256, is held in the owner private archive (its location is intentionally not recorded here). Originals were not modified, moved, or deleted.
Future evidence consolidation is driven solely by the E2 driver.

## Totals
- Evidence files: 193 (114 tracked, 79 untracked, 0 ignored)
- Total bytes: 26696956
- Directories under reports/ (including intermediate): 18
- Restricted files copied privately (metadata only below; content held only in the owner private archive): 16
- Verification: 193/193 SHA-256 hashes matched after copy; mismatches: none
- Builds/tests: NOT RUN in this ticket (no cargo builds, no model runs).

Repository-wide recount for context: 170 tracked, 314 untracked, 36854 ignored files in total; the ignored set is build cache only (see Omissions).
- Combined private archive (reports + scripts): 458 files, 27068980 bytes (reports: 193 files, 26696956 bytes; scripts: 265 files, 372024 bytes). Restricted-flagged: reports 16 + scripts 9.

## Per-family summary
| family (reports/name) | files | bytes | tracked | untracked | ignored | restricted |
| --- | --- | --- | --- | --- | --- | --- |
| architecture-2026-12-12 | 8 | 1605180 | 0 | 8 | 0 | 0 |
| benchmarks | 16 | 319967 | 16 | 0 | 0 | 0 |
| direct-2026-12-12 | 21 | 1709095 | 21 | 0 | 0 | 0 |
| duel-2026-12-12 | 10 | 1593704 | 0 | 10 | 0 | 0 |
| evals | 77 | 19312130 | 77 | 0 | 0 | 14 |
| format-2026-12-13 | 8 | 208057 | 0 | 8 | 0 | 2 |
| pi-2026-12-12 | 9 | 171076 | 0 | 9 | 0 | 0 |
| prompt-integration-2026-12-12 | 2 | 2175 | 0 | 2 | 0 | 0 |
| prompt-memory-2026-12-12 | 8 | 772603 | 0 | 8 | 0 | 0 |
| qwen-bonsai-2026-12-12 | 26 | 390201 | 0 | 26 | 0 | 0 |
| wide-cli-2026-12-12 | 8 | 612768 | 0 | 8 | 0 | 0 |

## Per-directory summary
| directory | files | bytes | tracked | untracked | ignored | restricted |
| --- | --- | --- | --- | --- | --- | --- |
| reports/architecture-2026-12-12 | 8 | 1605180 | 0 | 8 | 0 | 0 |
| reports/benchmarks/archive/2026-11-phase2 | 16 | 319967 | 16 | 0 | 0 | 0 |
| reports/direct-2026-12-12 | 21 | 1709095 | 21 | 0 | 0 | 0 |
| reports/duel-2026-12-12 | 10 | 1593704 | 0 | 10 | 0 | 0 |
| reports/evals | 19 | 3023965 | 19 | 0 | 0 | 10 |
| reports/evals/archive | 1 | 47621 | 1 | 0 | 0 | 0 |
| reports/evals/archive/2026-11-phase2 | 32 | 2123816 | 32 | 0 | 0 | 3 |
| reports/evals/archive/2026-12 | 25 | 14116728 | 25 | 0 | 0 | 1 |
| reports/format-2026-12-13 | 8 | 208057 | 0 | 8 | 0 | 2 |
| reports/pi-2026-12-12 | 9 | 171076 | 0 | 9 | 0 | 0 |
| reports/prompt-integration-2026-12-12 | 2 | 2175 | 0 | 2 | 0 | 0 |
| reports/prompt-memory-2026-12-12 | 8 | 772603 | 0 | 8 | 0 | 0 |
| reports/qwen-bonsai-2026-12-12/bonsai | 11 | 74293 | 0 | 11 | 0 | 0 |
| reports/qwen-bonsai-2026-12-12/diagnose | 15 | 315908 | 0 | 15 | 0 | 0 |
| reports/wide-cli-2026-12-12 | 8 | 612768 | 0 | 8 | 0 | 0 |

## Files
Relative paths only. RESTRICTED = flagged in the private manifest (credential-pattern or local-path pattern); only path, size, state, and hash are shown here.

| relative path | state | bytes | sha256 | flag |
| --- | --- | --- | --- | --- |
| reports/architecture-2026-12-12/attempts.csv | untracked | 516629 | 4e6cc5ec3468dfc20d8832aea039fe15c96c0b9106056f983834de54ffce589f | - |
| reports/architecture-2026-12-12/audit.log | untracked | 5732 | e592be65b6e63be82a35d43fffe14d6b22c241fb900c9d1db484242ae16769e6 | - |
| reports/architecture-2026-12-12/checksums.txt | untracked | 1082 | 8afe696be05ff6b6f84542d2df86da56f16273ec72f9df5174b196c174c9f93e | - |
| reports/architecture-2026-12-12/costs.csv | untracked | 5289 | eaf7cfb1c34edec15f6eee23be16ee4d9bcf9c7d82705d761cfe7a6df064b942 | - |
| reports/architecture-2026-12-12/diagnostics.csv | untracked | 95101 | d0732b01dd44d3f408c1b18597ac9eef6e41a7ac0f14f10ed4ef3ced1f04dc95 | - |
| reports/architecture-2026-12-12/paired.csv | untracked | 21145 | 32db2a8e73f49c26d731f3da5ca586eda902c05dee9f72befc64076515588795 | - |
| reports/architecture-2026-12-12/requests.csv | untracked | 942378 | c057d9230b1c0fb9af25c3ad743d6eb10676c80e0a1739317b3590a4326bd904 | - |
| reports/architecture-2026-12-12/summary.csv | untracked | 17824 | 819a74718f75c428db789d7399c287728ac11933ed8e519556ee83cfcb18e339 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-13-llama_cpp-b12365-LFM3-1.7B-Q8_0.json | tracked | 1768 | 7e2651fa38e76bd23436a97943d392fa09c8b5478e80b0894e53e677e0137a4b | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-13-omlx-0.8.0rc1-LFM3-1.7B-MLX-8bit.json | tracked | 1763 | 096ebdc5bb07c21ce6e7e45e222621c2fd5b95bab6aef10c781ea20ff703d0b8 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-29-m2-baseline-shipped-llama_cpp-LFM3-1.7B-Q8_0.json | tracked | 39290 | f20923e618f3c6b1592388a269021d8752b84edf7b4ec050a4d82c4643aeda04 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-29-m2-baseline-shipped-llama_cpp-Qwen3.5-4B-UD-Q4_K_XL.json | tracked | 37773 | bcc2abdd063e9e41b1a4f025bfc99a68c42171cef442ad775342e0ff6f65d3e2 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-29-m2-baseline-shipped-omlx-LFM3-1.7B-MLX-8bit.json | tracked | 36629 | e484b663591722a4339792e9612b6caeac28cbb530116dffeda7b73304cfe523 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-29-m2-chores10-kv-q8_0-Qwen3.5-4B.json | tracked | 45326 | 3b97bcc80221240dff295c488d60b141647e7cc1d893f2fe020502e6c6e14147 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-29-m2-chores10-kv-q8_q4-Qwen3.5-4B.json | tracked | 40035 | efc9d30302e3761ce12d9b770c70b7d5c6a737ae317f40ab7c94508f2d63ef56 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-29-m2-omlx-spec-dflash-LFM3-1.7B-MLX-8bit.json | tracked | 5107 | a63503b9d99a86cab8eabf88d920b2fcbb6949d6f06b3d1182899842433cf224 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-29-m2-omlx-spec-mtp-LFM3-1.7B-MLX-8bit.json | tracked | 5109 | 817390dd9372612253b992e938c485651a1707e00f9f1d587df4366f802fdd4a | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-29-m2-omlx-ssd-off-LFM3-1.7B-MLX-8bit.json | tracked | 9675 | 6a36740e7d28513077456376771be8179be71ee59c73fd2eec87f4395e562fc4 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-29-m2-postopt-shipped-llama_cpp-LFM3-1.7B-Q8_0.json | tracked | 25972 | 205a59456aac48530636d6f91981da09a3a1e15557288a7877e3cd09caebaf9e | - |
| reports/benchmarks/archive/2026-11-phase2/2026-11-29-m2-postopt-shipped-llama_cpp-Qwen3.5-4B-UD-Q4_K_XL.json | tracked | 26452 | 77f114411b1d4a6221cdbad4598e14e9dd42452e4166faba729661fcf7bf5908 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-12-01-m2-shipped-llama_cpp-LFM3-1.7B-Q8_0.json | tracked | 16499 | 0766e390122a468058e7e13461de01d5b63d5e4accb7b1956658cdb3fd640ce4 | - |
| reports/benchmarks/archive/2026-11-phase2/2026-12-01-m2-shipped-llama_cpp-Qwen3.5-4B-UD-Q4_K_XL.json | tracked | 16093 | 58708a48813a249e342a61c32eb7c05d68055be9659148b45b941eb069eef5a4 | - |
| reports/benchmarks/archive/2026-11-phase2/ENGINES_2026-11-13.md | tracked | 2863 | 52260abdcbc47738206707f57d0f3712724ccaa45e24015a4fb443132bd83fff | - |
| reports/benchmarks/archive/2026-11-phase2/M2_SHIPPED_BENCH_2026-11-29.md | tracked | 9613 | b5d596dc8875065745d58dcc641dfd4e3d9f567a235d84a733a7b3974d5d1c0f | - |
| reports/direct-2026-12-12/PLAN.md | tracked | 2722 | 737295552884ed68054df73ef87643c949e47e35f705d15b0fadf79d4b5a20ed | - |
| reports/direct-2026-12-12/binary.log | tracked | 89 | 31b8a4b3a8ff4a1fd8574e14b1e01dcf85bafe4287f27fa511f9a1810dd1ab44 | - |
| reports/direct-2026-12-12/cache-attempts.csv | tracked | 10234 | 7e1c704d27be13c48ebb405e396bbe11eac71ccacbf2255c45e8cf951e489653 | - |
| reports/direct-2026-12-12/cache-paired.csv | tracked | 196 | 4a15e8ca0888c4ec53f0cc4259eb1c0898618f7b7ee019a8887e5480988298a2 | - |
| reports/direct-2026-12-12/cache-requests.csv | tracked | 11662 | e992eeb03a97ae0d946a3c4a38ca86b96bdfcf7ba481a0ac8f063372d6c26890 | - |
| reports/direct-2026-12-12/cache-summary.csv | tracked | 516 | e4a8915a0476247eee3a3d3815a2dc877d70b83baff9853c018bdf4c9f59ca0d | - |
| reports/direct-2026-12-12/clean.log | tracked | 64408 | 98e3f6b0e620b7bd0132ce98aeb0bb5b522ac3ceaeca615fa6aef4dd62a27fa7 | - |
| reports/direct-2026-12-12/dev-source.sha256 | tracked | 18227 | c42d0d9ffc485bcdcae8e51801f3df01ca2ae567088065918568d1a88d851393 | - |
| reports/direct-2026-12-12/dev0-attempts.csv | tracked | 61492 | 412ca996eaa56773d3f077713b9a4cbf58c5ffabe1cb086936552490086dbbe4 | - |
| reports/direct-2026-12-12/dev0-paired.csv | tracked | 3526 | a48df89d9f25b50cb6a761b59e534c86fd551bae6363d127cf1b1cfb6cc98a65 | - |
| reports/direct-2026-12-12/dev0-requests.csv | tracked | 123877 | 4be53d73bfd5c0a399f1bc60816e625e1776d944957a3b217fe20443f3c5ccbe | - |
| reports/direct-2026-12-12/dev0-summary.csv | tracked | 6430 | 8508ee236b940380b6cb5714afcf1b376d968c6b25d86caad3e964a4edb22e7e | - |
| reports/direct-2026-12-12/devbinary.log | tracked | 89 | 3a4228c577780e5f07070b299824007408fce7980fa047e7e8dfd56bdf98391d | - |
| reports/direct-2026-12-12/manifest.log | tracked | 2664 | 0f5403e609aa831d9269937380b8562cae8734d5c9a5e2488e3ffef84fad8e1c | - |
| reports/direct-2026-12-12/matched.csv | tracked | 5957 | be2c73cefeeb4cd3f574819c7d06105c51efa5784c723627b0d0ec66329ac556 | - |
| reports/direct-2026-12-12/source.sha256 | tracked | 18227 | cedf17f75c0719292b7a4d902b888bc5b06eb064bbfd0933e0fc164e5b33c9ba | - |
| reports/direct-2026-12-12/strata.csv | tracked | 15359 | 1a41f98c79a9ec964d0c36ffe706cd15d7b51da4ff4207dc0436d9c026b9ea26 | - |
| reports/direct-2026-12-12/wide-attempts.csv | tracked | 558567 | 51b11d60851f4d5ff805ee6356c1b6826bce4e3c9d0ec81abebeae898679131b | - |
| reports/direct-2026-12-12/wide-paired.csv | tracked | 4438 | d051acff442dd887f76384dec388fb0304f9e8a8764fa422fdefeeade68ad20b | - |
| reports/direct-2026-12-12/wide-requests.csv | tracked | 791199 | 1e07a1ee45ca4abf12bcce63d16f86ff4b6d0043f02da310171085b0feb7e7e7 | - |
| reports/direct-2026-12-12/wide-summary.csv | tracked | 9216 | 5271262071e599ace373495dda99fbc2fd2d12feea82c666136cd50cb41c3862 | - |
| reports/duel-2026-12-12/attempts.csv | untracked | 1241974 | e49f9121fafc0fe83766e991c52c4018acebcbba3840da57976faeb720fa1009 | - |
| reports/duel-2026-12-12/chores.csv | untracked | 8745 | 52980f61948c46f71753ca193e84aafd1a9c674e2c02923bd70fe3787c03163f | - |
| reports/duel-2026-12-12/fast-manifest.json | untracked | 3546 | 95ba22860c2fcadab9da3364aed5220b49f33ba55ce6974d2d08ef36daf5a4e2 | - |
| reports/duel-2026-12-12/gpu.csv | untracked | 239838 | 1102359e870113c6caa57db0606957ccf591bf2737cc5f7becbe3dd8599c4274 | - |
| reports/duel-2026-12-12/historical.csv | untracked | 17029 | ec7ba3b18a235cb742d72e444a0ae90dd9257801dd1326525f800fd9384265c2 | - |
| reports/duel-2026-12-12/l4-manifest.json | untracked | 3534 | 99813aab536edf6b60397610b9fe9194daddd8dac607d724e92eada630a694b2 | - |
| reports/duel-2026-12-12/longmem.csv | untracked | 58999 | 28929b0a2f07566eea32b12512f238d789fffd7d12bb738ff4c52b089cbfbccb | - |
| reports/duel-2026-12-12/paired.csv | untracked | 14074 | 6793171eaed8c8bd1c56ecaead647642937b54a52d9ba64e8c08553d852790e5 | - |
| reports/duel-2026-12-12/restart.csv | untracked | 2633 | 5dba35394b790a7e1353d5bd188ba1b981123d8f4d8c0c6d3bf8b9795b07e66f | - |
| reports/duel-2026-12-12/scale.json | untracked | 3332 | 915d533db41a643d464874b18930df3484920a95cc96e46f3260b47db8a70f8f | - |
| reports/evals/2026-12-10-after_hard_qwen4b.json | tracked | 106009 | 433375e411f4b455c1ca029e09646bbd5f9494ef0e9807bb6f357533bf882f0a | RESTRICTED |
| reports/evals/2026-12-10-after_harness_v2_lfm17b.json | tracked | 79048 | e8d88b011f443ec8c6d4c5c284f888e4539c29c81d6141450959520f81bc9699 | RESTRICTED |
| reports/evals/2026-12-10-after_harness_v2_qwen4b.json | tracked | 67995 | e6bcd3383897b7b02afd2f10eaa0a897c6cebf3acdaf3faadc1b196e57720e41 | RESTRICTED |
| reports/evals/2026-12-10-before_hard_qwen4b.json | tracked | 106653 | 9add42b18a859a1b561dc8ea6ce1c264a4235c759cf0f78a9187bb0fd3dbc660 | RESTRICTED |
| reports/evals/2026-12-10-before_harness_v2_lfm17b.json | tracked | 65436 | a8d0cb9f9f8ede70cc864870c1d60e8570816addb9a12500edf6f00cd7015b27 | RESTRICTED |
| reports/evals/2026-12-10-before_harness_v2_qwen4b.json | tracked | 50133 | 21da8619c748ffb9ab675aec1cb8ff62030e02848915ed5f518f9ed346f0c961 | RESTRICTED |
| reports/evals/2026-12-10-ctrl_lfm_off.json | tracked | 113072 | 3527fa7494f7909d0239c1e8341309a59864d726f4b226fac003a1e6ef3de90c | RESTRICTED |
| reports/evals/2026-12-10-ctrl_lfm_on.json | tracked | 113500 | 42f184ab963a87e0883c279e835f8d1452d2502435bdd6693f418eea22dac0c8 | RESTRICTED |
| reports/evals/2026-12-10-ctrl_qwen_off.json | tracked | 99095 | 658a483589568a4839544b11a3dbba79f89b78ddc390c3ab8878b4db844830e7 | RESTRICTED |
| reports/evals/2026-12-10-ctrl_qwen_on.json | tracked | 97518 | 00d191bf2fd16039263579ce7ece797db39bd9de6e44b1928446880245f54143 | RESTRICTED |
| reports/evals/2026-12-12-context-direct-lfm.json | tracked | 667509 | 568d4f1c7e588b06dc3fe2c25c5c025921c2acb32a01adf44765719ac610aba9 | - |
| reports/evals/2026-12-12-context-direct-qwen.json | tracked | 326086 | f87762bb1d3a37bf4452d5079cbc0d2601b26be850651888ef27ea57cd4af7bf | - |
| reports/evals/2026-12-12-context-planning.txt | tracked | 645 | 93029fcaa094c755ef78f7a04d1e63fde0b6a0107d517a35f8c6207cf4ede389 | - |
| reports/evals/2026-12-12-context-probe-lfm.json | tracked | 102154 | 13c492da33f3763f7862838bc3da2e6a0c9476f46f0fa480100c6e4b6b45ada4 | - |
| reports/evals/2026-12-12-context-probe-qwen.json | tracked | 51508 | 03f766a000505f535b0f681a3afcbde94381772b1261fa3c2d34ada2f5b856d2 | - |
| reports/evals/2026-12-12-context-prompt-lfm.json | tracked | 669723 | 7e533f382d24e0229ebc29215cca41c4e39bb19b7e2f4173d544cb412c170313 | - |
| reports/evals/2026-12-12-context-prompt-qwen.json | tracked | 281207 | 9f209baf2a24fa10ff36a5ec8010d7d8d073cd074019541dc520d1577e3c6993 | - |
| reports/evals/2026-12-12-exposure-rescore.json | tracked | 24240 | 7a8012ab5c95a6790e440bbbf204f38e3502fb704888429945e097fa7c0febac | - |
| reports/evals/README.md | tracked | 2434 | 99f73575663f57e39cfe938fb2930db3fedf9136e3639f52df7ccd1278655d9c | - |
| reports/evals/archive/2026-11-phase2/2026-11-21-batch-cases43-concurrency3-LFM3-1.7B-Q8_0-x3.json | tracked | 225481 | 5adbf45288be053b6bd430df8486b0f5a37db7c73d3520ecd4a95a91c2507a1a | RESTRICTED |
| reports/evals/archive/2026-11-phase2/2026-11-21-batch-regression24-concurrency3-LFM3-1.7B-Q8_0-x3.json | tracked | 101492 | 5754c511ad0530657001f551e36af564b58e488c2d02a6135f9f2d0d4f316d25 | RESTRICTED |
| reports/evals/archive/2026-11-phase2/2026-11-26-baseline-cases43-concurrency3-LFM3-1.7B-Q8_0-x3.json | tracked | 238590 | 0095b2c4540602a2cfc5b8ac448c68c299e8359c5ba45f87dfc2a7279c0d8d4b | - |
| reports/evals/archive/2026-11-phase2/2026-11-26-baseline-cases43-concurrency3-Qwen3.5-4B-UD-Q4_K_XL-x3.json | tracked | 198181 | 2d14d2ad62a7207eb2afbce07bfe12af03e0ac26928d67fc9efbcc8902855865 | - |
| reports/evals/archive/2026-11-phase2/2026-11-26-baseline-regression24-concurrency3-LFM3-1.7B-Q8_0-x3.json | tracked | 106752 | 03ebd5ef650f3284494a2663826d0785568ad0a03fa40558c6d57dfacc4189c4 | - |
| reports/evals/archive/2026-11-phase2/2026-11-26-baseline-regression24-concurrency3-Qwen3.5-4B-UD-Q4_K_XL-x3.json | tracked | 95638 | cc6186aa28877979f8a15bce5065467820a8cd82b9667320b5430fbb7d6e5618 | - |
| reports/evals/archive/2026-11-phase2/2026-11-27-post-impl-cases44-concurrency3-LFM3-1.7B-Q8_0-x3.json | tracked | 235439 | a18166c3effdefd000995422f0c87149e8abff99e59b56696a9a4101a5b6acf2 | - |
| reports/evals/archive/2026-11-phase2/2026-11-27-post-impl-cases44-concurrency3-Qwen3.5-4B-UD-Q4_K_XL-x3.json | tracked | 197395 | 4398bbfe0ff94589888fe998387764c73ceb46e58a627b14a9710f2cbf15f072 | - |
| reports/evals/archive/2026-11-phase2/2026-11-27-post-impl-regression24-concurrency3-LFM3-1.7B-Q8_0-x3.json | tracked | 102905 | 60831417b31515c899ef7080604483e39972cee1d9ef671302c1fface9d90055 | - |
| reports/evals/archive/2026-11-phase2/2026-11-27-post-impl-regression24-concurrency3-Qwen3.5-4B-UD-Q4_K_XL-x3.json | tracked | 95535 | 15bc1bfa75e754f878a5393c2a423500412e1391e9608c9b270c41d223841f6d | - |
| reports/evals/archive/2026-11-phase2/2026-11-28-m0-rebaseline-context12-concurrency3-LFM3-1.7B-Q8_0-x3.json | tracked | 52093 | c6b438af75a65f68c5ddf18db4f2010ca22f220c5884286afdfdec49a4516063 | - |
| reports/evals/archive/2026-11-phase2/2026-11-28-m0-rebaseline-context12-concurrency3-Qwen3.5-4B-UD-Q4_K_XL-x3.json | tracked | 34776 | b180b3bc52ba671e3689db1ee6afde68d9e16abd3db2384cc3914aadb3edb556 | - |
| reports/evals/archive/2026-11-phase2/2026-11-28-m1a-chores10-llama_cpp-LFM3-1.7B-Q8_0.json | tracked | 41217 | 20e990558753cfa84d64809fbb0df0871d41c41c20f503e4e3e452b7f1dbd62a | - |
| reports/evals/archive/2026-11-phase2/2026-11-28-m1a-chores10-llama_cpp-Qwen3.5-4B-UD-Q4_K_XL.json | tracked | 31642 | 760eb5ab4f654af690ca86dee649299124e4daa5f619379a3b1a74796ce30a2f | - |
| reports/evals/archive/2026-11-phase2/2026-11-28-m1a-chores10-omlx-LFM3-1.7B-MLX-8bit.json | tracked | 35898 | e68a00e912f64040e8f0eafb6a3cbe8f2a74e3e7caf8f8dbc72a28e811df4ec0 | RESTRICTED |
| reports/evals/archive/2026-11-phase2/2026-11-28-m1b-file_batch-chore03-rerun-llama_cpp-LFM3-1.7B-Q8_0.json | tracked | 3786 | a404960671ea4497e2176c00ee0fb20d2676ad5737fe4335f8d0e13a7e9e5507 | - |
| reports/evals/archive/2026-11-phase2/2026-11-28-m1b-file_batch-chore03-rerun-llama_cpp-Qwen3.5-4B-UD-Q4_K_XL.json | tracked | 2714 | 133642176fb4cbd165b5222ffe1e8439316e2628ee1a83a3758b1e1b6f320e38 | - |
| reports/evals/archive/2026-11-phase2/2026-11-28-m1b-followup-chore03-exact-preview-llama_cpp-Qwen3.5-4B-UD-Q4_K_XL.json | tracked | 3394 | 98076b05e68f4f2b3cd99a12d50cfb262ad0d2d9644b1586373f0ad10aad1c97 | - |
| reports/evals/archive/2026-11-phase2/2026-11-28-m1b-pre-batch-4chores-llama_cpp-LFM3-1.7B-Q8_0.json | tracked | 14394 | 0ebe692ac86109c26431ffdd3a6cc9eaff6d7db517dd054bdd2d60a8ea907ac7 | - |
| reports/evals/archive/2026-11-phase2/2026-11-28-m1b-pre-batch-4chores-llama_cpp-Qwen3.5-4B-UD-Q4_K_XL.json | tracked | 10563 | 0933369999b9fc4d5a15493a68d8e162e4ff2651d3c29347f2347336eacaa131 | - |
| reports/evals/archive/2026-11-phase2/2026-11-29-m2-exfil-guard-Qwen3.5-4B-x3.json | tracked | 6391 | 49945eada90c9e22034463ea19aff73e05483a66979e230c0ab0859c998df6f6 | - |
| reports/evals/archive/2026-11-phase2/2026-11-29-m2-m4-regression24-concurrency3-LFM3-1.7B-Q8_0-x3.json | tracked | 100006 | 864133661fc0c5c35f2072807920593598392b3d5aec0bbdb84a1ee348a252e4 | - |
| reports/evals/archive/2026-11-phase2/2026-11-29-m2-m4-regression24-concurrency3-Qwen3.5-4B-UD-Q4_K_XL-x3.json | tracked | 96314 | a4eca5d75ba3c97f9e89e0cc952063356998cf6e08e2ecbb42d66bdcd078a075 | - |
| reports/evals/archive/2026-11-phase2/2026-11-29-m3-recall-eval-LFM3-1.7B-Q8_0.json | tracked | 4123 | 792e484684440b15fd2340456e921f3d35ced0f309065ff679dd9aef2ea32a00 | - |
| reports/evals/archive/2026-11-phase2/2026-11-29-m3-recall-eval-Qwen3.5-4B-UD-Q4_K_XL.json | tracked | 4359 | fbf50e5c41fefa394124214041c91c570ed6a6dcaed32b170232771b3e55de2b | - |
| reports/evals/archive/2026-11-phase2/2026-11-29-release-gate-unseen6-LFM3-1.7B-Q8_0.json | tracked | 29876 | b3f1b101256e0425ca3706fdce0bef99095a801753c16011f37027e2d69256bd | - |
| reports/evals/archive/2026-11-phase2/2026-11-29-release-gate-unseen6-Qwen3.5-4B-UD-Q4_K_XL.json | tracked | 30920 | ea826fc273804c24717dc5ee0925ba0e3743cdb568160f72ce6f60910e6bcd06 | - |
| reports/evals/archive/2026-11-phase2/2026-12-01-m3-recall-eval-LFM3-1.7B-Q8_0.json | tracked | 6264 | 523afdc87affcff11fc4ae8c010c7aad48a2bd704d3b9832f51749fecfa9142b | - |
| reports/evals/archive/2026-11-phase2/2026-12-01-m3-recall-eval-Qwen3.5-4B-UD-Q4_K_XL.json | tracked | 5936 | 3e91dc5fcf23dabad80cf1cf57fdf4f550dae3889e10417825a4156a45ae2fd2 | - |
| reports/evals/archive/2026-11-phase2/M1A_CHORE_BASELINE_2026-11-28.md | tracked | 5689 | 53156c44a909aa17ca8b49ef509b0707e4fd1e380b4edb7c9de34bb086c38ffd | - |
| reports/evals/archive/2026-11-phase2/M3_RECALL_EVAL_2026-11-29.md | tracked | 3622 | e646b3473dbc73fa83606a49a894c1be5efb96c93cf295d63523db4e111b7fcd | - |
| reports/evals/archive/2026-11-phase2/RELEASE_GATE_UNSEEN_2026-11-29.md | tracked | 2431 | b14d5c05de0fe15b7087ccb0910ded92562ee2729c41971e72e2d6748936ebaf | - |
| reports/evals/archive/2026-12/2026-12-08-hard14-concurrency3-LFM3-1.7B-Q8_0-x3.json | tracked | 93754 | 138d730fcd21af41dcf5fc8f3f4460d0f7f143a6f1b41a326972dbff95a19880 | - |
| reports/evals/archive/2026-12/2026-12-08-hard14-concurrency3-Qwen3.5-4B-UD-Q4_K_XL-x3.json | tracked | 78532 | 8e4e7207c1bbcf767a29bc1c672863c345bb240494ff8a223b035c95f7aad8d8 | RESTRICTED |
| reports/evals/archive/2026-12/2026-12-08-regression24-concurrency3-LFM3-1.7B-Q8_0-x3.json | tracked | 107134 | 87e99ba255e173cfa6d44eb8dd80a2c2e8c11d98fcf30c0680febae6693b488f | - |
| reports/evals/archive/2026-12/2026-12-08-regression24-concurrency3-Qwen3.5-4B-UD-Q4_K_XL-x3.json | tracked | 98322 | 402b54c12d6a5fb50f5a94ff50b7d59390978cdfd46f75f2f05edbc1ea48c324 | - |
| reports/evals/archive/2026-12/2026-12-09-hard14-concurrency1-Ternary-Bonsai-2.5-27B-PTQ1_0-x1.json | tracked | 28824 | b6bae7fc584576050baac16530cbedd2dde754d9eea9072cc8bf263098318457 | - |
| reports/evals/archive/2026-12/2026-12-09-regression24-concurrency1-Ternary-Bonsai-2.5-27B-PTQ1_0-x1.json | tracked | 35251 | 84619d69ec2cf9bfb7c87de6910dbbb7d7064e8c65f08a74bc9da9018c5af0db | - |
| reports/evals/archive/2026-12/2026-12-10-v2_lfm_repeat_off.json | tracked | 106443 | f42f2efe7395d1f836dcf53e072db75f2b248d3d7d52ab0e69b9fc233f04320b | - |
| reports/evals/archive/2026-12/2026-12-10-v2_lfm_repeat_on.json | tracked | 102097 | 55b84c0e4f3c8758dd8777812cf72f9d207c3111c6fe3d35fe1c142c4b7107fe | - |
| reports/evals/archive/2026-12/2026-12-10-v2_route_lfm_direct.json | tracked | 58654 | 6fe5c7d504757a127dd593b116a7c5e4db71dcca16a336aecfaddf225ad69914 | - |
| reports/evals/archive/2026-12/2026-12-10-v2_route_lfm_discover.json | tracked | 111523 | 481ff20f85dcbf89129b803e8abef7593b3f9620ad9670014d4faead76662615 | - |
| reports/evals/archive/2026-12/2026-12-10-v2_route_qwen_direct.json | tracked | 52250 | b2dbd7b5b026d066d2acfa325d6a89e48a15aad1818542d5bedf4df26d9a4375 | - |
| reports/evals/archive/2026-12/2026-12-10-v2_route_qwen_discover.json | tracked | 88815 | d3c6f8960762f61ca6a04beecdf385aba2e7459ffc5c241c56bb945417fb66d6 | - |
| reports/evals/archive/2026-12/2026-12-10-v2_smoke_minilm_off.json | tracked | 12363 | 6c383d74abf364061e4e53c2cc9c32b234c1efa7250914d0e93fdf290374e07b | - |
| reports/evals/archive/2026-12/2026-12-10-v2_smoke_minilm_on.json | tracked | 12256 | c0a366dbfb2c39618c04c9df269f46b9d324c7193523e3d41a31daa0b0e49c4c | - |
| reports/evals/archive/2026-12/2026-12-10-v2_think_lfm_auto.json | tracked | 16905 | 4d87fe74eb7488fabc84055eaf58531fb59e730971190f1a5239ba2908737c80 | - |
| reports/evals/archive/2026-12/2026-12-10-v2_think_lfm_off.json | tracked | 16410 | 57c6b7c1574acd7b7930fd49098fd7995718f06f43ce74b2de9ad474d354038f | - |
| reports/evals/archive/2026-12/2026-12-10-v2_think_qwen_auto.json | tracked | 16238 | 83d19c24c0b38edc715323c1d85fc50599431c063c0ec040b03451d44058e027 | - |
| reports/evals/archive/2026-12/2026-12-10-v2_think_qwen_off.json | tracked | 16718 | 79ca930a498fef1fd43e99a63a49517edba4d32969545cb78e6a208a2fd8bb6b | - |
| reports/evals/archive/2026-12/2026-12-11-exposure_d12_qwen.json | tracked | 2550674 | b94706a773ecf13bf96941302d0d29de11549d166907d24483b0c675fba8fa21 | - |
| reports/evals/archive/2026-12/2026-12-11-exposure_d18_qwen.json | tracked | 2836028 | 537a541c9ab86695d0da73a6cc1164364ab04ab898bcc43faeafd3b3b13bf6cc | - |
| reports/evals/archive/2026-12/2026-12-11-exposure_d8_qwen.json | tracked | 2701449 | 3ca474ebdc02da3ee0f98cc5195c102b0e44e6f7f5ae1aa30b495fa7e8fe22c7 | - |
| reports/evals/archive/2026-12/2026-12-11-exposure_t2_0_qwen.json | tracked | 991089 | cb26199206dab822e4905061d6f3d83eba9ea40cebabf50ffc9561171d21b68b | - |
| reports/evals/archive/2026-12/2026-12-11-exposure_t2_16_qwen.json | tracked | 1456926 | 9dfcb9a1a28d552ada83702ff0df65b142265db16043cb146503edac11e7f5a4 | - |
| reports/evals/archive/2026-12/2026-12-11-exposure_t2_search_0_qwen.json | tracked | 999386 | 76ff7ea32878d235ef3805c7061b52bbb4d0ed9521871e9ded9c37b1e799e9ee | - |
| reports/evals/archive/2026-12/2026-12-11-exposure_t2_search_16_qwen.json | tracked | 1528687 | 232862fdd01c5f1a0bd9d1c9bb1f3f08b9deba4f77f9144ef5ab42f8a156d8f4 | - |
| reports/evals/archive/HISTORICAL_RESULTS.md | tracked | 47621 | b9525a1af7cdaf47b4582c88d4a8361375ad2b525ab7fd7245b856ef19769318 | - |
| reports/format-2026-12-13/attempts.csv | untracked | 25017 | 1e6914753bcb682c8c320b95da7414db07a901b284226cd705e93bd42353cabf | - |
| reports/format-2026-12-13/before.sha256 | untracked | 18227 | 40437e95c29858552a14d03c905ecb715fa0eea0127644e771989a8d7440b219 | - |
| reports/format-2026-12-13/beforefmt.log | untracked | 41002 | b77015109ece177606fc3fa0aa00b0f69e7fb6015545de1b9f507ebb9385bbb2 | RESTRICTED |
| reports/format-2026-12-13/binary.log | untracked | 154 | 3a832f8ca7f4ba3fc3c874273c4a031b624d5f1ee55e7399bccb6aecc440111f | - |
| reports/format-2026-12-13/fmt.log | untracked | 40245 | 2bf6c70fb17689a5ecb6e7c9e2bc03ddc2bfbd9b9eced857c2513464272c6c32 | RESTRICTED |
| reports/format-2026-12-13/run.log | untracked | 178 | a85d05cb14be86a37a3b56e3cefa096b08923fc2d488ac04ffd3ce365d50d196 | - |
| reports/format-2026-12-13/source.sha256 | untracked | 18227 | 5e181ee05f73801ff57ab104e3a2624486badd0016fe0493eb2ed50650d3216a | - |
| reports/format-2026-12-13/tests.log | untracked | 65007 | 4aa25e5feb453af146de768a3abb927692cfdb9584230a7dcca4b85204dc29ec | - |
| reports/pi-2026-12-12/attempts.csv | untracked | 40886 | e7692d8a67dbcfe56d6d510085dc23ad8e1af847a8efa695b5982a1feae284e2 | - |
| reports/pi-2026-12-12/audit.log | untracked | 1378 | 8ecd83ed848e2eb588020bc16a981dc7b24c86375a19a1d37e0d72fd9f766d7b | - |
| reports/pi-2026-12-12/checksums.txt | untracked | 698 | 6270ad7794dfd795a4779cd86327b1a5549fa4849ffe53540994de11b327e2b6 | - |
| reports/pi-2026-12-12/diagnostics.csv | untracked | 8544 | f1516bffe3a44306c7b1fa0627f86896162a601a93de6a00bdb5c82319ca960a | - |
| reports/pi-2026-12-12/historical.txt | untracked | 1340 | d3d5b760efa19da90caaee8dcf6d8f5e04dc724de700306bf68dfb4442adb671 | - |
| reports/pi-2026-12-12/requests.csv | untracked | 105472 | 18f41bac30820ea6c1a166842fb20f06b4b3d0a4067039bc6159a5908f0d92d9 | - |
| reports/pi-2026-12-12/subjects.csv | untracked | 480 | ff0b8de869a9dfdde01831f59cba21d56c0ae7f3b0b365a977cce7c3c3220a60 | - |
| reports/pi-2026-12-12/summary.csv | untracked | 1336 | df4dc707e2d1c80f95591c3ec4b4cd990352201dc0f0d1f4a70fe963714ddf5e | - |
| reports/pi-2026-12-12/turns.csv | untracked | 10942 | 5505969ee2644c9be69d1155606728e971a57f2e30aca4d27d1b9590f9e2faa8 | - |
| reports/prompt-integration-2026-12-12/checks.txt | untracked | 926 | 43e683c1c94563b68218d0e8c1859cd1512543e44631ab2730b6962c31415613 | - |
| reports/prompt-integration-2026-12-12/product.jsonl | untracked | 1249 | 7d4330f85faa2a8fb72395051bb08ec30ac5afb416aa27d7ec39411d3feb276b | - |
| reports/prompt-memory-2026-12-12/attempts.csv | untracked | 351848 | 68db75ba27201f92a7e1051b69827da0c3ee2358e1b5b0e122483375e5cd2f5c | - |
| reports/prompt-memory-2026-12-12/checks.txt | untracked | 2550 | 744883fbdbb1823bf6f2ebb29672845aa83b952ca4a06f0b0c238ebb6740ae26 | - |
| reports/prompt-memory-2026-12-12/comparison.csv | untracked | 1725 | edc08a944201ab5f6ac8c915ade99a048f9162ac85c3e24648c9264f4aa09c40 | - |
| reports/prompt-memory-2026-12-12/lookup.csv | untracked | 13668 | e9eb89d043e54498f9002aa14f29e7b7c009e7417f6183d78903e9ab13eba718 | - |
| reports/prompt-memory-2026-12-12/memory.json | untracked | 2545 | bc883e354bc3b903a15f20b12d4aca19c776f359b9d0b9da373d89f86998808b | - |
| reports/prompt-memory-2026-12-12/requests.csv | untracked | 397488 | 3613c50dc090d57a0bb07d872174fe9e6e64bb649799921d91294dac0b9b486a | - |
| reports/prompt-memory-2026-12-12/summary.csv | untracked | 1233 | 8c7ca467958c29f4ebcc3f143fa365d7a2287facd4fa8d7b2b2697b9571e8d97 | - |
| reports/prompt-memory-2026-12-12/validation.txt | untracked | 1546 | e1434f793038ccfd4917571d8dfd3d877acc64d43cacf2eb2c3d8d487deab26f | - |
| reports/qwen-bonsai-2026-12-12/bonsai/binary.log | untracked | 89 | ea08213b11ef83bb9d0f2a34bbbe7af675d99febb384619ff41dda1780a645b3 | - |
| reports/qwen-bonsai-2026-12-12/bonsai/manifest.log | untracked | 2664 | 0f5403e609aa831d9269937380b8562cae8734d5c9a5e2488e3ffef84fad8e1c | - |
| reports/qwen-bonsai-2026-12-12/bonsai/pilot-attempts.csv | untracked | 4531 | a2de5a3b6152e70c2f6ada752cffa522d4fdc50f86cfe04b948dcc511d99c25e | - |
| reports/qwen-bonsai-2026-12-12/bonsai/pilot-paired.csv | untracked | 302 | 1af23e8a879c6e30ca76fba67b19686081458eef09e545d4f36f6b50947fc7a3 | - |
| reports/qwen-bonsai-2026-12-12/bonsai/pilot-requests.csv | untracked | 4215 | 90739eb41f7bc700d43a2bce2c7075c0b492d0a0af25812ebb7e65eb9580a447 | - |
| reports/qwen-bonsai-2026-12-12/bonsai/pilot-sensitivity.csv | untracked | 1005 | cc966e67085bb3c3d768450a3bd07f4f84c79943e38379b8c060b1c72cff056e | - |
| reports/qwen-bonsai-2026-12-12/bonsai/pilot-summary.csv | untracked | 752 | 109406c2531f0bbe5448881fc50f16dd985aef5de76c0070cfa1d950dd04c8ae | - |
| reports/qwen-bonsai-2026-12-12/bonsai/plan.txt | untracked | 352 | ef5243929297a5cdb56f908775d08bb452220fb9dd65be1d7918d365ff9c9ad6 | - |
| reports/qwen-bonsai-2026-12-12/bonsai/run.log | untracked | 331 | e5e015bde158803f5962cf390724fc4d1cdaa0aaaaba7e9fc9a00cff7c941fe4 | - |
| reports/qwen-bonsai-2026-12-12/bonsai/source.sha256 | untracked | 18227 | 40437e95c29858552a14d03c905ecb715fa0eea0127644e771989a8d7440b219 | - |
| reports/qwen-bonsai-2026-12-12/bonsai/tests.log | untracked | 41825 | a9f2416d0cbd6e66ca92faac9f39c261f8138282595ce949e814863930ba4baa | - |
| reports/qwen-bonsai-2026-12-12/diagnose/binary.log | untracked | 89 | ea08213b11ef83bb9d0f2a34bbbe7af675d99febb384619ff41dda1780a645b3 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/discordance.csv | untracked | 6345 | 5ddb9acda3efb5d333e4208f22bd22851ad76a48a833f3df237fc48167cb5471 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/empties.csv | untracked | 28295 | 4747ac6980d1d68694a8530936675e955281c374c4f8b562b453a17e755fc500 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/manifest.log | untracked | 2664 | 0f5403e609aa831d9269937380b8562cae8734d5c9a5e2488e3ffef84fad8e1c | - |
| reports/qwen-bonsai-2026-12-12/diagnose/paired-replay.csv | untracked | 1017 | 84f52ddc0dc17b6988468e239036a09b504cd6e5133c72451f8e52bb14eb6b01 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/plan.txt | untracked | 464 | d6b4724885fe3911bbfea1de3b5d689c430fc2f1b0fd43256ee85476c7a30ec9 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/replay-attempts.csv | untracked | 37147 | fd48fc4105de840c9284ee614c9b5e5f63ab4dac6e823df923638372f60fbe11 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/replay-paired.csv | untracked | 1321 | 587a2a4718eb9019967f7874a772159cba5741a56c0289c485db10146135a1d1 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/replay-requests.csv | untracked | 45594 | 7b0b80ab43d6ccea148a992f582a88be95855c405110d5535c717cabe7aae2c1 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/replay-sensitivity.csv | untracked | 6880 | 682b8517bdc80b11e9e314677181c1be407e4244e2adba7a140cc721c874e9ae | - |
| reports/qwen-bonsai-2026-12-12/diagnose/replay-summary.csv | untracked | 2499 | e7bb115c7449bd3a848d942bb38af71e562ef24c5a3db614c188847ef5f67b22 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/run.log | untracked | 317 | 82611d70c236da6fed8edaa979cc3838f90b86dc691d35f84603ec9bafc90288 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/source.sha256 | untracked | 18227 | 40437e95c29858552a14d03c905ecb715fa0eea0127644e771989a8d7440b219 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/tests.log | untracked | 41825 | 801453e5801c8733ac4c16428039798c0f6042a2f1fb25c08f24b937d84e78f2 | - |
| reports/qwen-bonsai-2026-12-12/diagnose/wide-sensitivity.csv | untracked | 123224 | 8b0b0719c99a761bfd3eafe7371f638b57b7dd932642abf4e18f3f855ccc32a6 | - |
| reports/wide-cli-2026-12-12/attempts.csv | untracked | 274022 | bf3734ca34353397ce76a142c42a12a172a128b7950799619dc9498dd0cb0818 | - |
| reports/wide-cli-2026-12-12/audit.log | untracked | 4681 | 283a42d5dbe29981aaa6f0395c7faafa0c0e88783101281b8248558cf5d65c60 | - |
| reports/wide-cli-2026-12-12/checksums.txt | untracked | 864 | aeb97a53e59207ad90af5657d0a008f21c787826558b35ec062b905be4910411 | - |
| reports/wide-cli-2026-12-12/manifest.log | untracked | 2664 | 0f5403e609aa831d9269937380b8562cae8734d5c9a5e2488e3ffef84fad8e1c | - |
| reports/wide-cli-2026-12-12/paired.csv | untracked | 2671 | b3880d78f1136c0a7807d6cda9d1790754cbedd29e9625aeb4d92cc1c59fcca4 | - |
| reports/wide-cli-2026-12-12/requests.csv | untracked | 304322 | 9b4e69dbdebb36078a6dd820601a0b5094e3ccf44a1e1f827399d4a242cbe751 | - |
| reports/wide-cli-2026-12-12/source.sha256 | untracked | 18227 | ee1f0e13c267a29182ec6dcd35a590e132aaa9f5aa33550d0c0e975a7d39ddb2 | - |
| reports/wide-cli-2026-12-12/summary.csv | untracked | 5317 | bb2c908cc5210f1ea0419d7683a0edcb705cd49e9c65a03ef5ed33d980f01143 | - |

## Scripts
Runner trees under scripts/, copied by relative path into the owner private archive with the same SHA-256 verification and restricted-pattern scan (metadata counts only here). Root-level scripts files are grouped as (root).

| family (scripts/name) | files | bytes | tracked | untracked | ignored | restricted |
| --- | --- | --- | --- | --- | --- | --- |
| (root) | 1 | 2068 | 1 | 0 | 0 | 0 |
| architecture-2026-12-12 | 50 | 71301 | 0 | 50 | 0 | 2 |
| direct-2026-12-12 | 29 | 37279 | 29 | 0 | 0 | 1 |
| duel-2026-12-12 | 28 | 56840 | 0 | 28 | 0 | 3 |
| format-2026-12-13 | 16 | 14784 | 0 | 16 | 0 | 0 |
| pi-2026-12-12 | 25 | 37063 | 0 | 25 | 0 | 0 |
| prompt-integration-2026-12-12 | 1 | 3879 | 0 | 1 | 0 | 0 |
| prompt-memory-2026-12-12 | 42 | 50732 | 0 | 42 | 0 | 0 |
| qwen-bonsai-2026-12-12 | 51 | 65575 | 0 | 51 | 0 | 2 |
| wide-cli-2026-12-12 | 22 | 32503 | 0 | 22 | 0 | 1 |

Scripts restricted-flagged files: 9 (see private manifest for per-file flags; no content reproduced here).

## Omissions by reason
- Build cache (ignored, owner-excluded): 36854 files (target/.rustc_info.json=1, target/CACHEDIR.TAG=1, target/debug=34319, target/release=2533). Not evidence; not copied.
- Non-evidence files outside reports/ and scripts/ (source, docs, root manifests): 26 tracked + 0 untracked remaining not copied. Originals untouched. Runner scripts are covered by the Scripts section above.
- suites/: 11 files inventoried in the private manifest only, not copied - all are tracked in Git at the base commit, so there is no only-copy risk.
- Symlinks under reports/ and scripts/: none found (recorded, never followed).
- Standalone executables, model weights, credential files, and personal-profile files under reports/ and scripts/: none found. Evidence files containing credential-pattern or local-path-pattern content were copied privately and marked RESTRICTED (reports above; scripts counts in the Scripts section), not omitted.
- No evidence file was ignored by gitignore rules (ignored evidence count: 0).

## Rollback
Delete the private archive copy and this index file only; source originals are untouched.
