# How a rehearsal works

```mermaid
flowchart LR
  O[Trusted originals] -->|before loss only| I[inventory.py]
  I --> M[Reference JSON]
  M --> A[Recovery coordinator]
  U[Private browser] -->|local ZIPs or Box IDs| A
  A -->|GET| G[Sprite gateway]
  G --> B[Authorized Box]
  A --> S[Numeric temporary slots]
  S --> V[Reopen and compare]
  V -->|evidence| U
  U -->|approve subset| E[Pack and recheck ZIP]
  S --> E
  E --> U
```

The device loss boundary is a data contract. The service accepts streams or identifiers, never a path to originals. The inventory program runs separately. For physical isolation use a separate Sprite containing only the service, trusted inventory and selected backups. The local simulation does not remove operating system access to other directories.

```mermaid
stateDiagram-v2
  [*] --> CREATED
  CREATED --> DISCOVERING
  DISCOVERING --> VALIDATING
  VALIDATING --> RESTORING
  RESTORING --> VERIFYING
  VERIFYING --> RESTORING
  VERIFYING --> CHECKPOINT
  RESTORING --> CHECKPOINT
  VALIDATING --> CHECKPOINT: rejected ZIP
  CHECKPOINT --> SEARCHING_ALTERNATIVES: gaps and more sources
  SEARCHING_ALTERNATIVES --> VALIDATING
  CHECKPOINT --> AWAITING_APPROVAL: matches
  CHECKPOINT --> PARTIAL: none or limited
  AWAITING_APPROVAL --> EXPORTING: approved indices
  EXPORTING --> PARTIAL: inventory gaps
  EXPORTING --> COMPLETED: full rehearsal
  PAUSED --> DISCOVERING: resume
  CANCELLED --> [*]
  FAILED --> [*]
```

Cancellation is cooperative. Worker errors fail closed. Any interrupted active phase without a worker becomes PAUSED at next status check. A single service holds a filesystem lock. Two worker threads can run, with a short shared lock on job lifecycle operations. Each job has private JSON files for configuration, state, report and approved indices. Atomic replacement and a flushed report checkpoint after every source allow a restart to skip completed sources. The most recent incomplete source runs again. Completed slots are checked against expected digests before continuing. An interruption after approval can redo packing into the same destination. It cannot authorize more files. Power-loss durability depends on the underlying filesystem.

## Matching rules

1. Validate inventory v1. Each file requires a relative path, integer size and lowercase SHA-256. Optional media and pair strings describe the trusted original. Snapshot ID and timezone-aware creation time identify the inventory. See [example](../fixtures/memories/reference.json).
2. Process latest first. Reject unsafe ZIPs before reading entries. Stream to one scratch file at a time. Classify the latest path independently of restoration. A changed file could be newer. The chosen target is the trusted reference version.
3. Index targets by size and hash. Expected paths take precedence over other names as a group. One copy may match multiple targets. Record up to eight matching entries per target in inspected snapshots. Restore each matched target once under a numeric name and read it independently. A failed read-back leaves it eligible for another match.
4. For missing bytes, search authorized earlier ZIPs in supplied order. Skip inaccessible sources with an evidence entry. Stop when all targets match. Retry transient downloads up to three total attempts. The browser polls real progress. Small jobs can finish between polls. The timeline keeps the last 100 transition records.
5. Only selected, read-back-verified copies can enter a new ZIP. Reopen the finished ZIP and check each digest, then expose it for download. COMPLETED describes coverage, not the size of a user-chosen subset. HTML and JSON show the exported paths separately.

## Evidence vocabulary

VERIFIED means a match at the latest path or a read-back-confirmed latest restoration, depending on column. MISSING, CHANGED and UNREADABLE describe the latest path. RECOVERABLE is an internal candidate before read-back. RECOVERED means a successful alternative copy. UNRESOLVED means no proven copy. UNVERIFIED marks an extra path or unknown inventory. UNSUPPORTED concerns decoding or format support. A reference with no files yields no percentage.

PNG and JPEG use Pillow decoding with a pixel limit. UTF-8, PDF headers, MOV signatures and ZIP-based document directories have narrower checks. HEIC depends on a registered decoder. An optional ExifTool pass on trusted originals collects Apple ContentIdentifier UUIDs. Only reference IDs establish pair membership. Equal stems alone are uncertain. Both byte matches still cannot prove playback, Photos import or paired behavior. A user may export just one component.
