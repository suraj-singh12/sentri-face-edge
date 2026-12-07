# M8 verification and provenance

Read the [current-head addendum](current-head.md) for the final short-window correction, exact source and additional verification.

The final application source and committed assets were built from `3bafaaf253bbaefbe5a90ff509ab602432413276`, full tree `d3f80a4eaacd289eea3b8a1b2774daefbd15b3f7`. In the subsequent feature-branch checkpoint, the source, test, lockfile and generated asset paths are identical to this application commit.

| Gate | Observation |
| --- | --- |
| Consolidated Python | 1,339 passed, 170 skipped and 167 subtests passed. The default run omits Chromium opt-in cases and environment-specific tests. |
| Consolidated Chromium | 109 passed across three shards. The added combined-role Chromium case passed separately, for 110 distinct successful cases. |
| Final World scope and layout | All 18 affected Chromium cases passed on the final generated assets, including the two compact widths, pagination, proof media focus, Source Event return and five-role proof navigation. |
| Frontend | 236 passed, 0 failed, 0 skipped on the final source. |
| Production frontend assets | Successful build and byte-for-byte repeat build match. The committed generated asset tree is `56d7e8fe949a312d33099acff79c16a8021a41b3`. |
| Dependencies | `pip check` reported no broken requirements. npm modules resolved from the committed lockfile. |
| Lint and static checks | ESLint 0 errors and 1,049 pre-existing warnings, the same count before the final layout change. Ruff reported 254 existing repository findings and zero in the two recorder modules. The edited browser module had four existing findings, with no new messages. New scripts compiled successfully. |
| Git integrity | Full comparison against the kickoff integration base passed whitespace checks. Git object integrity was checked and the remote source tree was independently compared on publication. |
| Bounded World performance smoke | A 100-Person and 10,000-Event authority returned 25 People and a next cursor, with 8 SQL statements and a 71,750-byte response. 109.59 ms cold and 83.67 ms warm were observed for the sampled read. |
| Paired live UI | See the chapter index for the exact final application, authentic Chromium video and representative 44-Person/44-Event fixture. |

The full Python and broad Chromium run began on application commit `08041c53c1c1887f2b5ea550a2750a19abea8563`. The final source change was confined to layout and markup of the narrow World relationship row. All affected World cases were rerun with the final assets. Backend modules and dependencies were identical. During the final World run, the paging test initially tried to focus a visible Next button during its disabled loading state. The test now waits for readiness and verifies each request and focus transition. The corrected case passed. This history is retained in the case report.

The existing regular and dense fixture tests independently validate Event pagination and World discovery membership. The separate 10,000-Event smoke excludes UI rendering and uses one cold and one warm reportable sample. The previously accepted million-Event benchmarks and installed portrait timing have different scale, data and host assumptions. See [the agent handoff](../../docs/AGENT_HANDOFF.md) for their provenance and native follow-up.

The evidence bundle contains the case-by-case report, video sizes and durations, paired images, the bounded benchmark, dependency metadata and file checksums. Consult the [operation register](operation-register.md) for per-operation limitations and the [role matrix](authorization-matrix.md) for direct authorization evidence.

The existing automatic Windows validation policy applies to the final PR head. Use the exact run's evidence and provenance before naming a Windows package as qualified. Installed Windows behavior remains addressed by the [native checklist](native-qualification.md).
