# M8 authorization and disclosure evidence

This capability matrix describes schema v37 on the recovered and refined application. Read each operation together with its evidence below. Availability remains subject to the authenticated session, local window, licence and relevant workflow gates. An Administrator must also provide action-specific confirmation where required.

| Operation | Viewer | Operator | Custodian | Technician | Administrator | Operator + Technician |
| --- | --- | --- | --- | --- | --- | --- |
| Read People, Events, World, allowed media and Find | Allow | Allow | Allow | Allow | Allow | Allow |
| Check a photo for suggestions | Allow | Allow | Allow | Allow | Allow | Allow |
| Record, review, attach or enroll | Deny | Allow | Allow | Deny | Allow | Allow |
| Archive, delete, correct and restore qualifying Person data | Deny | Deny | Allow | Deny | Allow | Deny |
| Technical profile, Activity log and support | Deny | Deny | Deny | Allow | Allow | Allow |
| Create and export ordinary backups | Deny | Deny | Allow | Allow | Allow | Allow |
| Delete ordinary backups | Deny | Deny | Allow | Deny | Allow | Deny |
| Import or restore database backups | Deny | Deny | Deny | Deny | Allow | Deny |
| Configure Safety Copy | Deny | Deny | Deny | Deny | Allow | Deny |
| Manage accounts or activate a licence | Deny | Deny | Deny | Deny | Allow | Deny |

- Source of permissions is `src/sentriface/auth.py` and endpoint capability admission in `src/sentriface/api_server.py`. Combined roles use the union.
- `test_backend_enforces_each_role_boundary` runs direct authenticated API calls for all five roles, verifies ordinary versus diagnostic response fields, history and Bin behavior, and rejects denied mutations. `test_combined_operator_technician_has_both_capabilities_without_recovery` exercises successful queue, activity and backup reads, plus denied recovery, restore, lifecycle, account and licence calls.
- `test_roles_limit_navigation_and_disabled_accounts_cannot_sign_in` exercises Viewer read-only recognition, Technician backup access without import, disabled accounts and session revocation. `test_combined_operator_technician_can_review_and_back_up_without_owner_controls` covers the combined role's actual Settings and Review entry points, backup affordances, and missing owner controls.
- `test_world_five_roles_read_the_same_finalized_sighting_proof` exercises each existing role in Chromium and the API for Find disclosure, supporting proof, Source Event return, refusal of unregistered media, forced-password and unauthenticated admission, and invariant counts after read-only navigation. The combined role's media and Find permissions follow its constituent view grant. It has a separate combined Settings/API test.
- `test_world_bounded_overview_evidence_event_return`, `test_event_viewer_zoom_doubles_fitted_photograph` and `test_evidence_media_shortcut_keeps_keyboard_focus_in_the_proof` open authorized photographs and exercise viewer return. `test_restore_is_admin_only_session_attributed_and_model_independent` and `test_drive_selection_rechecks_mounts_and_preserves_existing_configuration` cover recovery authorization and stale destinations.
- `test_encrypted_download_import_and_wrong_password_cleanup`, `test_plaintext_download_and_import_are_rejected`, `test_non_local_browser_origin_is_rejected` and the licence tests retain encryption, offline application controls and legitimate activation requirements.
- Role observations are representative. A cell states the production capability. Consult the identified browser/API cases before interpreting a specific cell as a separately exercised UI operation. The original Devin authorization matrix is needed for a row-by-row comparison.
