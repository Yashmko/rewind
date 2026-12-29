# Synthetic recovery benchmark

Run `python benchmark.py > BENCHMARKS.md` on Linux. Recorded with 3.12.14 Linux-6.18.64-x86_64-with-glibc2.41 .
model name	: INTEL(R) XEON(R) PLATINUM 8573C

A accepts names at expected paths. B checks SHA-256 at those paths. C runs the REWIND rehearsal with rename search, older snapshots, temporary writes and read-back. One wall-clock observation per method and size in separate processes, warm local filesystem possible. Peak RSS includes interpreter and libraries. Excludes generation, manifest parsing, ground-truth scoring, HTTP, journaling and approved ZIP packaging.

For every ten 8 KiB synthetic files, five exact paths match, two are edited and three paths are absent. One of the absent files was renamed. An older ZIP can supply one edited and one absent file. Six are recoverable from current content and eight across both ZIPs, except the final 100-file block where the older ZIP is deliberately unreadable and only six per ten are recoverable. Wrong counts positive findings that accept incorrect bytes, compared separately against regenerated ground truth. Gap counts expected files without a correct result from that method. Only C writes restored files.

| Expected | Method | Accepted | Correct | Wrong | Restored | Gap | ms | Peak MiB |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|
| 10 | A | 7 | 5 | 2 | 0 | 5 | 0.62 | 16.6 |
| 10 | B | 5 | 5 | 0 | 0 | 5 | 1.02 | 16.6 |
| 10 | C | 8 | 8 | 0 | 8 | 2 | 10.26 | 16.6 |
| 100 | A | 70 | 50 | 20 | 0 | 50 | 0.76 | 17.2 |
| 100 | B | 50 | 50 | 0 | 0 | 50 | 4.91 | 17.2 |
| 100 | C | 80 | 80 | 0 | 80 | 20 | 37.21 | 17.2 |
| 1000 | A | 700 | 500 | 200 | 0 | 500 | 10.75 | 25.6 |
| 1000 | B | 500 | 500 | 0 | 0 | 500 | 17.81 | 25.6 |
| 1000 | C | 800 | 800 | 0 | 800 | 200 | 620.08 | 25.6 |
| 100 | A | 70 | 50 | 20 | 0 | 50 | 0.85 | 25.6 |
| 100 | B | 50 | 50 | 0 | 0 | 50 | 2.44 | 25.6 |
| 100 | C | 60 | 60 | 0 | 60 | 40 | 45.44 | 25.6 |
