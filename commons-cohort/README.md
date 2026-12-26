# Phase 2 exploratory Commons actor cohort · source records · 26 December 2026

Source and attribution records for the private exploratory photographic cohort used under
#177 (#197, #198, #211, #212, #218). **The photographs themselves are not in this branch.**
They stay in owner-controlled private storage pending the owner's decision on where to keep
them, because this repository is public.

- `sources.json`: 742 Wikimedia Commons files for 41 actors (36 from the existing list plus five added to reach the target cohort), with the exact upload URL,
  SHA-256 of the downloaded bytes, author, licence, Commons page, capture year and the
  person category the label came from.
- `attribution.csv`: author and licence per file, as required by the CC BY and CC BY-SA
  licences.
- `acquisition.json`: per-actor category counts and selection.

**Labels are Commons person categories, not human-verified identities.** Owner
authorization is recorded in #211 and #212. Splits, roles, faces, embeddings and scores
are not recorded here.

Restore the identical bytes privately (hash-checked; no other files are fetched):

```sh
mkdir -p "$PRIVATE/commons" && cp commons-cohort/sources.json "$PRIVATE/commons/manifest.json"
python scripts/fetch_marvel_photos.py --out "$PRIVATE/commons" --restore
python scripts/fetch_marvel_photos.py --out "$PRIVATE/commons" --verify
```

Collector: `qa-evidence/phase2/commons_cohort.py` on `feature/phase2-photographic-paired`.
