# Hack-mas 2026 · private preparation

**Live Sprite and Box rehearsal verified.** Repository visibility and submission actions await the owner’s approval. [Verification](../VERIFICATION.md)

## Submission fields · hold until authorized

| Field | Prepared value |
| --- | --- |
| Agent | REWIND |
| Entrant, contact email, Fly email | Owner to enter privately |
| Connector | Official Box connector via Fly.io Sprites 2 |
| Code | https://github.com/Yashmko/rewind stays private pending explicit public-release approval |
| Demo | Use a public link to the reviewed live video after approval. |
| Social post | URL pending approval and publication |
| Judge notes | In the synthetic 1,000-file benchmark, hashing the entire latest ZIP located 600 exact matches including renames. Rehearsing across snapshots restored 800. Check benchmark.py and verify.py for reproducible evidence. |

## Description

**Rewind** answers “What could I actually recover if my device disappeared?” It rehearses a restore using a trusted inventory, searches older ZIP backups for missing or changed files, and gives you a verified download plus an honest list of what is still missing.

Judge notes can link to the independently reproducible example and sanitized live evidence. The demo link points to a reviewed recording. The recovery service stays private.

## Social draft · publication pending

A backup can look complete until you try restoring it. I built Rewind for @flydotio Hack-mas to rehearse device loss on a Sprite. It pulled synthetic backups through the Box connector, searched older snapshots, and checked what I could recover. In this four-photo test, one survived the latest ZIP and two more came back. [public demo] [public GitHub]

## 90-second script and shot list

The live cut shows the REWIND dashboard forwarded to the private Sprite. It selects three synthetic fixtures through Box, runs the rehearsal, approves the export and shows the independent verifier output. The restart evidence is a separate verified run.

| Time | Shot and action | Spoken script |
| --- | --- | --- |
| 0–10 | Hold the headline and introduce the completed synthetic backup. | “The upload finished. But if my device disappeared tonight, how many of these four photos could I get back?” |
| 10–25 | Select latest, previous and trusted inventory. Show the private source label. Start Simulate Device Loss. | “I saved a list of filenames, sizes and hashes while the photos were safe. Rewind gets that list and two backups. It gets no originals.” |
| 25–40 | Let the run finish at real speed. Point to 75 percent, the latest path column and the restored count. Open First snow. | “Two names are still there. Only one matches in the latest backup. Rewind writes a temporary copy and checks it again from disk.” |
| 40–55 | Compare the changed file's 120 bytes with its reference. Close the dialog, open Summit, show the unresolved finding. | “First snow changed. Maybe I edited it. The older copy matches exactly. Cabin was missing too. Summit is missing everywhere I looked.” |
| 55–70 | Close the evidence view. Expand the timestamped recovery timeline. Show the earlier search and second checkpoint. Return to the selection. | “The first attempt left gaps, so the agent searched the earlier backup automatically. Those two extra matches brought us from one file to three. I can inspect where each came from.” |
| 70–80 | Hold approval summary. Approve and download recovery.zip. | “I choose what to keep. Rewind opens the new archive and checks every approved file again before I download it.” |
| 80–90 | Save JSON and HTML. Show final count. Show verify.py output. | “I checked the download independently. Three out of four match. Now I know which photo still needs another backup.” |

The [Sprite guide](sprite.md) has the live capture commands. The renderer adds [live captions](demo-live.srt) and trims the trailing hold to 90 seconds. The earlier local cut remains available in v0.1.1.

## Compliance and release checklist

- [x] Original implementation begun during December 26–January 1 window. Synthetic material only. Checkpoints in local Git.
- [x] Personal agent, deterministic decisions, read-back verification, approval and evidence. Local exercise and benchmarks documented.
- [x] Draft description, social post, local video, launch guide and public-safe examples prepared.
- [ ] Owner confirms eligibility, jurisdiction, account, [Fly terms](https://fly.io/legal/terms-of-service/) and current [official rules](https://fly.io/hackmas/). Review daily partner updates before entering. The main page lists Box but no extra Box-specific task was found there.
- [x] Confirmed no-card Free credit, deployed a private Sprite and used the official Box connector. Verified recovery, restart at approval and independent export. [Sanitized evidence](box-restart-evidence.json)
- [ ] With separate approval, publish the reviewed source on public GitHub and the sanitized demo at a public link. Confirm both open while signed out.
- [ ] With approval, post a short demo on X, Bluesky, LinkedIn or Reddit and tag @flydotio. Save the post URL.
- [ ] With approval, complete the [official form](https://docs.google.com/forms/d/e/1FAIpQLSfyfa0GMCBakU0rt54H54aFKYaVroS7R0yL96fNtbItREuRxg/viewform) with name, email, Fly email if different, agent name, description, connector and code, demo and post links. Save confirmation.

Internal target January 1, 2027 at 11:59 AM PST. Official cutoff January 1 at 11:59 PM PST (January 2 at 07:59 UTC). Never assume an end-of-day extension.
