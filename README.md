# REWIND

**Would your backup survive losing your device?**

**[▶ Watch the 84-second Hack-mas demo](https://github.com/Yashmko/rewind/releases/download/v0.1.2/REWIND-Hackmas.mp4)** · [Hack-mas announcement on X](https://x.com/heisyaashhh/status/2138948929572282813) · [Original 90-second live recording](https://github.com/Yashmko/rewind/releases/download/v0.1.2/REWIND.mp4)

The narrated presentation uses actual live recovery footage, AI-generated narration, original instrumental music, and a clearly labeled synthetic benchmark.

Try a recovery before you need one. Rewind restores real copies from ZIP backups, reads each copy back and checks it against a trusted inventory. If a file is missing or different, it looks for the original bytes under other names and in earlier backups. You choose which copies to keep.

**Verified live on a private Fly.io Sprite using the official Box connector.** One file matched the latest backup, two came from the earlier backup and one remained unresolved. The approval checkpoint survived a cold restart. [Verification](VERIFICATION.md)

![Rewind home](docs/desktop.png)

## Try it in a minute

On a Linux system with Python 3.11+ and venv, run from this directory.

```sh
sh scripts/install.sh
.venv/bin/python app.py
```

Open [127.0.0.1:7341](http://127.0.0.1:7341) and choose **Try a sample backup**. Open **First snow.png** to compare the two versions. Review the timeline, approve the files you want, then download the ZIP and both reports. The app binds only to loopback. No account, API key, client build or external AI is needed. Initial installation downloads open-source packages.

In the four-photo example, two names are in the latest ZIP. Just one file matches. Two more come back from an earlier ZIP. **Summit.png** remains missing. These are synthetic data, not a recovery rate prediction.

[Desktop results](docs/desktop-results.png) · [Mobile home](docs/mobile.png) · [Mobile results](docs/mobile-results.png) · [Example report](examples/report.html) · [Benchmarks](BENCHMARKS.md)

## Check the evidence without the app

The first command uses only Python's standard library. It checks the recorded archive digest, approved names, sizes and every exported digest against a separate trusted reference. The second replays the rehearsal with the engine and compares findings, including provenance and gaps.

```sh
python3 verify.py fixtures/memories/reference.json examples/report.json examples/recovery.zip
.venv/bin/python replay.py fixtures/memories/reference.json examples/report.json fixtures/memories/0.zip fixtures/memories/1.zip
```

Expect three matches out of four. For your own export use the **post-approval** JSON and exact reference file. ZIPs for replay must be in inspection order. A report cannot establish trust in its own reference or prove that an unavailable snapshot never existed.

## How it works

```mermaid
flowchart LR
  A[Trusted inventory] --> B[Recovery agent]
  C[Local ZIPs or authorized Box snapshots] --> B
  B --> D[Restore and read back]
  D -->|Gaps| E[Search earlier backups]
  E --> D
  D --> F[Review evidence]
  F -->|Approve| G[Recheck export ZIP]
```

The agent saves progress after each snapshot. After an interruption it rechecks saved files before resuming. No model decides whether a file matches.

## What the rehearsal adds

In a [synthetic test](BENCHMARKS.md) with 1,000 expected files, counting names overestimated the latest backup. A full hash search found 100 renamed files. **Earlier snapshots contributed another 200 exact copies** beyond what a search of every current file could find.

| Method | Correct files | Incorrect accepts | Elapsed |
| --- | ---: | ---: | ---: |
| Name exists | 500 | 200 | 5.31 ms |
| Hash at expected path | 500 | 0 | 21.29 ms |
| Hash every current file, including renames | 600 | 0 | 19.75 ms |
| Rewind restore and read-back across snapshots | 800 | 0 | 309.25 ms |

Only Rewind wrote temporary copies. 200 files stayed unresolved. Each method ran once in a separate process using known 8 KiB originals. Times are machine-specific. When the older ZIP was unreadable, Rewind and the full current search both found 60 of 100.

## Your own backups

1. **Before loss**, choose a stable folder you trust. Keep your output outside that folder. The command refuses to overwrite an existing inventory.
   ```sh
   .venv/bin/python inventory.py /path/to/originals reference.json
   ```
   Keep the inventory somewhere independent and trustworthy. Use `--apple-ids` only with an installed, updated ExifTool to record available Apple content UUIDs. Archive paths should be relative to the folder. No original contents are stored in the JSON.
2. Choose **Run a recovery rehearsal**. Select the latest ZIP, up to five earlier ZIPs and the inventory. Select **Simulate Device Loss**. Without a trusted reference you can only inspect the latest archive. An empty inventory cannot establish coverage.
3. Inspect rows, including other names and media limitations. Select copies, approve and download. The target is the version in the reference. An edited version can be valuable too. Your existing ZIPs remain unchanged.
4. To resume, restart the same service with the same storage, port and browser profile. Choose **Return to last rehearsal**, then **Resume rehearsal** if interrupted. Only the last job is remembered by this browser. Save downloads before clearing, starting another job or waiting for expiry.

Defaults are 128 MiB for an expanded snapshot and reference contents, 2,000 entries, a 150× per-entry ratio and a 4 MiB manifest. Keep local ZIPs within 128 MiB combined. Use ordinary stored or Deflate ZIPs. Encrypted, split, ZIP64, link and conflicting entries are unsupported. See [privacy and limits](SECURITY.md), [configuration](.env.example) and [troubleshooting](docs/operations.md).

## Reproduce and review

```sh
make dev                 # includes browser and QA packages
make check               # Python tests, lint, format, type and JS syntax
make browser             # installed Chromium or .venv/bin/playwright install chromium
make package-check       # check committed files, links, images and evidence
make samples             # rebuild synthetic fixtures
make bench
```

For Box, follow the [private Sprite setup](docs/sprite.md). The Box connector fetched both synthetic snapshots during the live rehearsal. The offline adapter is available for local development.

Python handles the recovery engine and coordinator. Flask and Waitress serve the private interface. The client is plain browser JS, HTML, SVG and CSS. No bundler is required. Use Node for the JS syntax check. The optional recording workflow is in [the shot list](docs/submission.md).

- [Architecture and state transitions](docs/architecture.md)
- [Sprite and Box deployment](docs/sprite.md)
- [Verification and audit](VERIFICATION.md)
- [Dependencies](docs/dependencies.md) · [MIT license](LICENSE) · [Contributing](CONTRIBUTING.md)
- [Hack-mas checklist and drafts](docs/submission.md)
