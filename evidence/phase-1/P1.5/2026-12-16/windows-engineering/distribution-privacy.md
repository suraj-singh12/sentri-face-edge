# Distribution privacy addendum · 17 December 2026

The owner selected Suraj Singh as legal licensor and the product and download domains sentriface.in and downloads.sentriface.in. This applies to the upcoming unsigned 3.1.0 Commercial release. Historical 3.0.0 downloads remain frozen.

The installed engineering checkpoint fails this new requirement. Scanning the original installed tree found the previous account identifier in EULA, LICENSE, THIRD_PARTY_NOTICES and the generated uninstaller. The installer source used it in copyright metadata. The installed UI scan found no account or repository reference. The retained 3.0.0 release has the identifier in installer resources, EULA, notices and the corresponding-source ZIP copy of the notices. The earlier public provenance exposed checkout branch and tag fields. Upstream source links, producer workflows and licences are required evidence.

Revision 179d4924c78bc2278c8b91a08c24886f3f3291d3 updates legal and Windows publisher details, product and download references, and release notes. The build retains full engineering provenance separately and emits commit and evidence digests for customers. The release check scans installed bytes including UTF-16 metadata and uninstaller files, the public installer and sidecars, and each outer LGPL ZIP entry. Test the customer-facing text again when resuming a draft. The check targets known identifiers and internal paths. Inspect rendered dialogs, redirects and final published text separately. GitHub controls the owner and repository shown on its hosting pages and automatically generated source archives.

Reproduce with Python 3.12 and pytest on tests/test_release_pipeline.py, tests/test_p14_packaging.py and tests/test_ci_packaging_acceptance.py. Local Windows result 237 passed and one skipped. Rendered documentation checker covered 20 files. The guest could not resolve either domain. A separate public DNS query returned IPv4 records for downloads and no IPv4 or IPv6 address for the apex. HTTPS content and redirects remain unverified.

Require the native Commercial checks and corrected installed 3.1.0 acceptance. Retain the original performance and runtime holds.
