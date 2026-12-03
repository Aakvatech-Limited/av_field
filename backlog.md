# AV Field backlog

Target branch: `version-16-hotfix` for Frappe and ERPNext v16. The first backlog is based on the current repository, [merged route work](https://github.com/Aakvatech-Limited/av_field/pulls?q=is%3Apr+is%3Amerged), and the rollout guides.

## Current work

| Item | Status | Acceptance |
| --- | --- | --- |
| Align setup guides with the current version and Address-based routes | Implemented | README renders correctly and explains manual, optimized, and legacy routes. |
| Apply Customer and Address read permissions to mobile routing | Implemented | Assigned routes and location downloads omit stops whose masters the salesperson can no longer read. |
| Serialize visit-outcome uploads | Implemented | Lost acknowledgements return the original log. Competing outcomes for one stop leave one log and one terminal status. |
| Let managers retry Geoapify with a smaller route | Implemented | Desk accepts an optional Address selection and passes it to existing eligibility and limit checks. |
| Harden the Geoapify request and response | Implemented | The request omits the salesperson login. The parser rejects partial, conflicting, or malformed responses. |
| Stabilize the browser session-expiry check | Implemented | The fixture waits for startup sync before expiring the session and triggering a manual sync. |

## Rollout acceptance

| Item | Status | What is needed |
| --- | --- | --- |
| Install, migrate and build on Frappe/ERPNext v16 | Blocked | A test site running the target versions and access to deploy the branch. |
| Validate roles, User Permissions, workspace, dashboard and Dock | Blocked | Test site with two Field Agents and one Field Manager. Follow [site acceptance](docs/acceptance.md) and [navigation QA](docs/route-navigation-analytics.md). |
| Verify ERPNext draft Sales Order conversion and concurrent uploads | Blocked | Test site, selling defaults, priced items, and two concurrent sessions. |
| Optimize a representative Dar es Salaam route | Blocked | Test-site Geoapify credentials and 10–15 representative ERPNext Addresses. Follow [Geoapify QA](docs/geoapify-mvp.md). |
| Field-device acceptance | Blocked | Android and iOS target devices, offline reload, GPS, outcome replay and directions checks. |

## Product roadmap

| Item | Open decision |
| --- | --- |
| In-day reprioritization and postponed visits | Decide who can regenerate a published route, what happens to pending offline outcomes, and whether postponements carry forward automatically. |
| Visit check-in and check-out | Define when timing begins and ends, GPS requirements, and correction rules. |
| Merchandising surveys and photos | Define templates, attachment limits, sync behavior and retention. |
| Collections and payment reconciliation | Agree on receipts, approval, ERPNext posting, and reconciliation. |
| Van stock and deliveries | Agree on warehouse custody, stock movement, proof of delivery, and offline conflicts. |
| Offline customer-specific indicative prices | Agree on price lists, currencies, freshness, and access. ERPNext remains authoritative when converting orders. |
| Manager analytics beyond current dashboards | Confirm metrics and role visibility with pilot users. |
| Native wrapper | Reassess if background location becomes a field requirement. |
