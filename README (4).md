# REWIND

**Lose your device on purpose. See what comes back.**

A filename in your latest backup can hide a changed copy. Another file may be missing altogether. REWIND is a personal recovery agent that rehearses losing your device, so you can find these gaps while there is still time to fix them.

Give it a file inventory made while your files were safe, plus the backup ZIPs you choose. It restores what it can, checks the bytes, searches earlier backups on its own and shows what still needs attention. You approve which verified copies to export.

**[▶ Watch the 90-second live demo](https://github.com/Yashmko/rewind/releases/download/v0.1.2/REWIND.mp4)** (MP4) · **[Try the local sample](#try-the-local-sample)** · **[Check the evidence](#verify-it-yourself)**

![REWIND sample results showing 3 of 4 files recoverable: Coast.png verified in the latest ZIP, First snow.png and Cabin.png recovered from an earlier ZIP, and Summit.png unresolved](docs/desktop-results.png)

*A local sample run using synthetic photos.*

## Four photos, one rehearsal

In the demo, the latest backup contains two of four expected filenames. Only one of those files still matches.

- **`Coast.png` is fine.** The latest copy matches the inventory.
- **`First snow.png` has changed.** It could be a deliberate edit. REWIND finds the version you inventoried in an earlier ZIP.
- **`Cabin.png` is missing from the latest ZIP.** The earlier one still has it.
- **`Summit.png` stays unresolved.** Neither backup has a matching copy, and REWIND says so.

One verified file becomes three, and you know which one still needs a backup. If the original `Summit.png` is still on your device, you can save it today.

You get a finding for every expected file, including which backup supplied it. After you approve, REWIND builds a ZIP of only the copies you selected and checks it again before download. HTML and JSON reports record what happened. Your backup archives stay unchanged.

No AI model decides what counts as a match. File sizes and SHA-256 hashes do.

## Why Fly.io Sprites and Box

A recovery tool that lives only on your laptop disappears with your laptop.

- **A private Sprite is the recovery workspace.** It runs the rehearsal separately from the device you are pretending to lose.
- **The official Box connector reaches the backups.** In our live run, REWIND downloaded the inventory and both ZIPs through Fly’s gateway. Their hashes matched the repository fixtures, and Box credentials stayed with the gateway.
- **Persistent storage keeps your place.** In a live run separate from the demo recording, we cold-stopped the Sprite while it awaited approval, then restarted it. The boot ID changed, the saved report stayed identical and the approved export passed independent verification. [Sanitized restart evidence](docs/box-restart-evidence.json)

## 600 → 800 exact files

Our synthetic benchmark expects 1,000 files:

| Method | Accepted | Correct | Incorrect accepts |
| :--- | ---: | ---: | ---: |
| Filename check | 700 | 500 | 200 |
| Full content-hash search of latest ZIP | 600 | 600 | 0 |
| **REWIND across both ZIPs** | **800** | **800** | **0** |

The fair comparison is with the full search, which already finds 100 renamed files. Checking the earlier backup adds 200 exact copies, while 200 files remain unresolved.

Only REWIND wrote restored copies and read them back. It was also slower: 309 ms against 20 ms in this single run. These fixtures were built to contain such failures, so the result does not predict your recovery rate. [Methodology and full results](BENCHMARKS.md)

## Try the local sample

You need Linux and Python 3.11+ with `venv`. No cloud account or API key is needed.

```sh
git clone https://github.com/Yashmko/rewind.git
cd rewind
sh scripts/install.sh
.venv/bin/python app.py
```

Open http://127.0.0.1:7341 and choose **Try a sample backup**.

## Verify it yourself

Check the included export without starting or installing the app. From the repository root:

```sh
python3 verify.py fixtures/memories/reference.json examples/report.json examples/recovery.zip
```

Expected result:

```text
3 exported files verified against 4 expected. 1 outside this ZIP.
```

After installation, you can also replay the rehearsal and compare its findings:

```sh
.venv/bin/python replay.py fixtures/memories/reference.json examples/report.json fixtures/memories/0.zip fixtures/memories/1.zip
```

More evidence: [passing CI](https://github.com/Yashmko/rewind/actions/runs/52534655873) (39 Python tests and browser checks) · [live Sprite and Box verification](VERIFICATION.md#live-sprite-and-box-verification--december-29-2026) · [release and checksums](https://github.com/Yashmko/rewind/releases/tag/v0.1.2)

## Rehearse with your own files

While your originals are safe, create a trusted inventory:

```sh
.venv/bin/python inventory.py /path/to/originals reference.json
```

Keep `reference.json` outside that folder, somewhere trustworthy that will survive the loss. In the app, choose **Run a recovery rehearsal**, then select the inventory, your latest ZIP and up to five earlier ones.

## Know the limits

- **Exact means exact against your inventory.** Create it before the loss. Without it, REWIND can only inspect the latest ZIP.
- **It searches only what you select.** By default, selected ZIPs are capped at 128 MiB combined, and each snapshot at 128 MiB expanded. Encrypted, split and ZIP64 archives are unsupported.
- **It recovers files, not your operating system.** It cannot recover bytes absent from every selected backup. A matching file is not guaranteed to be safe or open correctly.
- **Keep the service private.** It has no multi-user login. Run it locally or on a private Sprite, never at a public URL.

## Go deeper

[Architecture](docs/architecture.md) · [Sprite and Box deployment](docs/sprite.md) · [Operations](docs/operations.md) · [Security](SECURITY.md) · [MIT License](LICENSE)

Built for Fly.io Hack-mas 2026.
