# P1.5 private origin replay

PR #168 commit aa3c2594952bf3a64ade8f0619aadacd852fdee8 and merge preview tree 398f87e6bb8795a907a1da114c602863cb828373. Worker Git blob content SHA-256 (LF) 2663e3eb395826516754c3ee06ba0659cfeb53631f1c596811bfc611addc2f7e.

From the product checkout on Node 24.22.2 run `node --test tests/downloads.test.mjs` and `node <path-to-replay.mjs> <accepted-3.0.0-assets-directory>`. Use the preserved #150 manifest (SHA-256 c8150c17c72d126ecf95dfbdcd528c93302ced13b69b96e5a7cc5b05483fce0b) and SHA256SUMS.txt. The replay simulates GitHub metadata and redirects offline. Only an in-memory copy changes. Three routing tests passed, including disabled slots with populated pins. See [replay output](result.txt).

The owner confirmed the holding page is intentional. Live authenticated verification awaits deployment. Keep downloads disabled pending approval. Production route verification, formal write preflight, Windows and performance holds remain open. The root README describes the product and needs no verification endpoint instructions.
