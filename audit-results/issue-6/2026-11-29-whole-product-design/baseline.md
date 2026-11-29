# Baseline verification (D1)

- Remote `v2-hardening-followups` fetched 2026-11-29 13:50 IST; HEAD `868f8046ad26614b6b7ac6c60009eb2f67cd6d75` ("Merge pull request #98"), identical to the previously verified planning base.
- Merged #6 work after runtime pass 2 (`613b352`): PR #92 (A-01 country ranking, A-02 count default, A-04 Browse People primary, A-22 Manual only candidates), #93 (A-03 decision card), #94 (A-14 notification popover), #95 (A-12 Add note / Edit note), #96 (A-11 qualifying wording and reason lines), and earlier #88 (#81–#84), #57 (shared confirmation dialog), #58 (movable notifications), #59 (screen wording), #56 (no invented times), #52 (readable names), #51 (clear messages), #54 (one window, forced password), #47/#90 (Bin with 30-day recovery).
- Standing operator decisions that this design keeps: World Explore default minimum relationship strength 2 (A-11) and the required, today-prefilled Event date (A-09); adding a Person without a photo stays as implemented; Issues #4, #89 and #99 stay deferred.
- Runtime verification of the served frontend against this revision is recorded in [d1-audit/runtime-setup.md](d1-audit/runtime-setup.md) once complete.
