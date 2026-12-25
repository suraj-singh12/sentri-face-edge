# Evidence · development profile selection (#242)

Public-safe screenshots from the browser regression `test_development_profiles_switch_restricted_fields_without_losing_them` in `tests/test_browser_operator_flows.py`. Do not merge this branch into a product branch.

| Field | Value |
|---|---|
| Source | `feature/242-development-profile-selection` at `33e3de29d8e6f6fffa27f1999291e3d3f8dfa234` (interface and backend identical to `c8d9d365`) |
| Runtime | Synthetic `dev` runtime, in-process test key vault, disposable data root |
| Browser | Chromium (Playwright), 1440 × 1000, Linux sandbox, 25 December 2026 |
| Data | Fictional only: owner `smoke-owner`, person *Fictional Traveller*, Rank *Quartermaster*, Country *India* |
| Sequence | Defence → Civilian → Defence restarts against one library |

| File | Shows |
|---|---|
| `242-defence-create-person.png` | Defence *Add a person without a photo* with Rank and Country |
| `242-defence-person-details.png` | Defence person details showing *Quartermaster · India* |
| `242-defence-notification.png`, `242-defence-settings-license.png` | Defence simulated-profile notification and Settings row |
| `242-civilian-create-person.png` | Civilian form without Rank or Country |
| `242-civilian-people-search.png` | Civilian search placeholder *Search name, ID or labels* |
| `242-civilian-person-details.png` | Same person under Civilian without Rank or Country |
| `242-civilian-notification.png`, `242-civilian-settings-license.png` | Civilian simulated-profile notification and Settings row |

Reproduce: `SENTRIFACE_BROWSER_SMOKE=1 SENTRIFACE_SMOKE_SHOTS=<dir> python -m pytest -q tests/test_browser_operator_flows.py -k development_profiles`. Verify files with `sha256sum -c SHA256SUMS` in the dated directory.
