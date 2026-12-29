# Synthetic recovery benchmark

Run `python benchmark.py > BENCHMARKS.md` on Linux. Recorded with 3.12.14 Linux-6.18.64-x86_64-with-glibc2.41 .
model name	: INTEL(R) XEON(R) PLATINUM 8573C

A accepts names at expected paths. B checks SHA-256 at those paths. B2 streams every file in the latest ZIP into a size and SHA-256 index and matches the inventory independently of names, including renames. C runs the REWIND rehearsal with rename search, older snapshots, temporary writes and read-back. One wall-clock observation per method and size in separate processes, warm local filesystem possible. Peak RSS includes interpreter and libraries. Excludes generation, manifest parsing, ground-truth scoring, HTTP, journaling and approved ZIP packaging.

For every ten 8 KiB synthetic files, five exact paths match, two are edited and three paths are absent. One of the absent files was renamed. An older ZIP can supply one edited and one absent file. Six are recoverable from current content and eight across both ZIPs, except the final 100-file block where the older ZIP is deliberately unreadable and only six per ten are recoverable. Wrong counts positive findings that accept incorrect bytes, compared separately against regenerated ground truth. Gap counts expected files without a correct result from that method. Only C writes restored files.

| Expected | Method | Accepted | Correct | Wrong | Restored | Gap | ms | Peak MiB |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| 10 | A | 7 | 5 | 2 | 0 | 5 | 0.75 | 16.5 |
| 10 | B | 5 | 5 | 0 | 0 | 5 | 0.80 | 16.6 |
| 10 | B2 | 6 | 6 | 0 | 0 | 4 | 0.77 | 16.6 |
| 10 | C | 8 | 8 | 0 | 8 | 2 | 5.56 | 16.8 |
| 100 | A | 70 | 50 | 20 | 0 | 50 | 1.06 | 17.3 |
| 100 | B | 50 | 50 | 0 | 0 | 50 | 6.68 | 17.3 |
| 100 | B2 | 60 | 60 | 0 | 0 | 40 | 2.34 | 17.3 |
| 100 | C | 80 | 80 | 0 | 80 | 20 | 32.79 | 17.3 |
| 1000 | A | 700 | 500 | 200 | 0 | 500 | 5.31 | 25.5 |
| 1000 | B | 500 | 500 | 0 | 0 | 500 | 21.29 | 25.5 |
| 1000 | B2 | 600 | 600 | 0 | 0 | 400 | 19.75 | 25.5 |
| 1000 | C | 800 | 800 | 0 | 800 | 200 | 309.25 | 25.5 |
| 100 | A | 70 | 50 | 20 | 0 | 50 | 1.04 | 25.5 |
| 100 | B | 50 | 50 | 0 | 0 | 50 | 4.30 | 25.5 |
| 100 | B2 | 60 | 60 | 0 | 0 | 40 | 3.32 | 25.5 |
| 100 | C | 60 | 60 | 0 | 60 | 40 | 31.88 | 25.5 |
