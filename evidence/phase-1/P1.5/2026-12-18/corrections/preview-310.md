# 3.1.0 preflight while macOS capacity is pending

18 December 2026 · [Integration checkpoint](promotion-184.md) · [Second attempts](promotion-184-retry.md)

Keep the first browser focus failure open as an unresolved intermittent finding. Both workflow results now include 151 passing browser cases. The promotion run reused its earlier successful browser job. Preserve these results and limit further retry to one attempt per outstanding macOS backend job when capacity returns. Stop if allocation fails again.

The simulated release tree 10bc40960c5d69bfd7e19b16ef267a8b3484b3b5 differs from ec0dd186d381d2fcf38b0b8ae96d8423c0b425a6 only in the version authority. Using its Git blobs in an isolated directory, validate_release_ref accepted refs/heads/release-3.1.0 and require_commercial_approvals passed. The expected Commercial list contains 12 distinct asset names and passes the public filename exclusions. Generated 3.1.0 default notes passed verify_distribution_privacy with SHA-256 14db2cfd5ab8b99173dfd03ed06326ec17fbdefbf3759c96fa6ccb78c6a3c7b6 (UTF-8, LF). The release pipeline, formal workflow, compliance register, Worker, EULA and notices match the reviewed 7b1f549 checkpoint.

The live verification endpoint and both checksum slots still returned HTTP 200 holding text. [Owner verification procedure](../landing.md#release-controls). Actual asset hashes, final text, private provenance and branded asset verification depend on the formal producer and subsequent approvals.
