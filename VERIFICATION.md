# Evidence log
python -m unittest -v · initial 6 recreated tests passed. No original test code available.

## Local QA · 29 December 2026

- Python 3.12.14, Debian 13 x86-64, Chromium and Playwright. `make check` passed 37 tests, Ruff lint and format, mypy with checked untyped function bodies for top-level Python modules and node --check for the static client. No frontend compilation step.
- `CAPTURE=1 .venv/bin/python browser.py` passed. Four viewport widths, sample flows, mobile dialog sizing, selectable export, approval, browser reload, real ZIP inputs, limited inspection, offline Box selection and download checks. Viewed home and results captures. Fixed the main focus outline, grammar, evidence labels and stale approval/resume responses.
- `python -m unittest tests.test_crash` forces an abrupt child exit at a snapshot checkpoint. Other tests cover an interrupted approved export, disk limits, traversal, collisions, media limitations, job isolation, escaping and transport failures.
- `record.py` downloaded examples from a private local service. `verify.py` independently checked 3 of 4 files. `replay.py` reproduced findings for the two original ZIPs. FFprobe measured 90.000 seconds. The captioned recording is a separate deliverable.
- [Benchmark methodology and results](BENCHMARKS.md) use synthetic ground truth. In the 1,000-file case, 700 names existed, 500 matched at their expected path, 800 exact files were restored across both backups and 200 remained unresolved. In the failed older ZIP case 60 of 100 survived.
- `python connector.py` outside a Sprite correctly reported no connected environment. No Fly CLI, sprite-env or authorized live session here. Simulated gateway transport, denial, timeouts, stream, redirect guard, live-check CLI against mock transport and local selector passed. Real gateway prefix, Box policy, download redirects, private forwarding, free credit and Sprite durability remain unverified. ExifTool extraction used a mocked metadata response. Real Apple pairing, HEIC, playback and Photos import remain unverified.

## Judge audit

| Objection | Reproducible evidence or open risk |
| --- | --- |
| Just a checksum? | Inspect older sources, read-back, rename, approval and independent verification. |
| Staged result? | Replace the sample input with arbitrary supported ZIPs. Rebuild fixtures and replay report evidence. |
| What if interrupted? | Run the forced exit test. Resume rechecks existing copies and repeats an incomplete snapshot. |
| Why Sprites? | A separate persistent recovery environment can access cloud backups without originals or provider keys. Actual hosting and connector use are still release gates. |
| Can a green result hide gaps? | Missing files stay visible. Limited mode has no percentage. Media status and selected export coverage remain separate. |
| Is it private? | Single-user loopback, no public upload route, dedicated data directory. A local account with access can read files. Security review is internal, not a third-party certification. |

## Distribution checks

Extracted a Git archive into an empty directory, created a new venv with scripts/install.sh and checked dependencies with pip check. Runtime-only installation passed all 37 tests and both example verification commands. Development installation passed make check. A subsequent visual check identified header wrapping at 320 px. The header is now compact at narrow widths and browser.py asserts every navigation button remains within the header.
Final browser run against the unpacked release passed at 320, 390, 860 and 1440 px, including the header assertion. Refreshed the narrow captures. Code in the final archive matches that run.

## v0.1.1 · stronger baseline and restart gate

The latest-only full-content index found 600 of 1,000 files in 19.75 ms including 100 renamed files. The multi-snapshot run restored 800 in 309.25 ms with no incorrect accepts. Both reported 25.5 MiB peak RSS. The 100-file unreadable-older case produced 60 correct results from both. See BENCHMARKS.md for measured timings and scope.

39 Python tests passed locally including the new renamed-file baseline and the restart gate with simulated transport and boot IDs. Neither that test nor the local video establishes a real Sprite restart or Box authorization. The official CLI was installed separately and its cold-stop semantics checked. No account-specific credit, live transfer, deployment or restart has been verified.
