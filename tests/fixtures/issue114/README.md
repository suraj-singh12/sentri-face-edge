# Issue #114 baseline artifacts

Encrypted portable backups produced by the **unmodified** integration baseline
`b1d3b2b0a16bcea21d50bb9b48cff6444e1e576c` through production storage and
`BackupService` authorities. Each was recorded as `BLOCKED` /
`restorable: false` by `P11-IDENTITY-003` under the former active-only survivor
contract. They are regression evidence that the original artifacts restore
without prior reactivation; never regenerate them with fixed code.

All content is synthetic. Fixture secrets (test-only, never production):

- export passphrase: `issue-114 synthetic passphrase`
- SQLCipher storage key: `sha256(b"issue-114-disposable-synthetic-key")`

| File | Terminal survivor state | SHA-256 |
| --- | --- | --- |
| `simple-blocked.sfbackup.enc` | A→B, B `ARCHIVED` | `9821b995ed6683d740fd68d370c1efb81a585f47cb8b14c601eb29d9a4193fdd` |
| `rich-blocked.sfbackup.enc` | Alias One→Intermediate→Survivor, Alias Two→Survivor; Survivor `ARCHIVED`; 3 Events, 10 media, Reference Only sources, Person and Sighting Notes, selected mentions, manual association, Event correction | `fd99a354b416245d10129577b09835fe2717396d36944047d708c546c0eef008` |
| `deleted-blocked.sfbackup.enc` | A→B, B `DELETED` within the Bin window | `1dd24c91abe42feb141632ea0d33483e01b02dd50e98023f60fb6bd4770f0267` |
| `archived-deleted-blocked.sfbackup.enc` | A→B, B archived then `DELETED` | `a05ec9f0e872dd16fda1214e8aff2cfa64ae0444ea4147b3e7954f64a893cb4c` |
| `expired-deleted-blocked.sfbackup.enc` | A→B, B `DELETED` with `restore_until` 2026-11-19 (expired) | `cceff2f366a29053047b5038ffa1b562896368a1dea296ee4ab6f6ee5589a16c` |
