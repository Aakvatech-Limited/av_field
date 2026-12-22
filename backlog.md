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

## Customer meeting scheduling and shared sales calendar (4.10)

Architecture: standard Frappe `Event` is the single source of truth. Do not create a Customer Meeting DocType or duplicate calendar records. Inspect native v16 Event and Event Participants metadata first; reuse native fields, recurrence, reminders and calendar where compatible. Extend only through migration-safe app-owned custom fields and hooks, never Frappe core edits. All tasks below are Pending.

| ID | Priority | Task and acceptance |
| --- | --- | --- |
| CMS-01 | P1 | Audit native Event schema and existing AV Field models; add only necessary custom fields, scoped to sales appointments. |
| CMS-02 | P1 | Link Customer, Lead, Opportunity and CRM Deal where installed; support optional CRM without hard dependency. |
| CMS-03 | P1 | Reuse Event Participants for internal attendees and customer contacts where compatible; resolve Sales Person to User. |
| CMS-04 | P1 | Select customer Address and reuse its geolocation; support physical, online and telephone meetings. |
| CMS-05 | P1 | My Calendar and permission-filtered shared team calendar, daily/weekly/monthly views and salesperson filters. |
| CMS-06 | P1 | Check all internal attendees' availability, overlapping events and recurrence; protect private event details. |
| CMS-07 | P1 | Use Geoapify and existing Address routing for travel feasibility, configurable buffer and explicit unavailable-estimate handling. |
| CMS-08 | P1 | Configurable warning versus strict blocking for overlaps and travel conflicts; final policy during discovery; enforce server-side including concurrent saves and audited authorized overrides. |
| CMS-09 | P1 | Integrate physical appointments as fixed time windows in existing route planning; link visits to Event, avoid duplicates, preserve confirmed times and reconcile reschedules/cancellations and offline outcomes. |
| CMS-10 | P1 | Reuse native reminders and recurrence where supported; prevent duplicate notifications and handle changed appointments. |
| CMS-11 | P1 | Reschedule, cancel and administratively reassign with reason, actor, timestamp and previous values; preserve history. |
| CMS-12 | P1 | Track customer confirmation, meeting outcomes, no-show, completion and follow-up; reuse existing visit logs where suitable. |
| CMS-13 | P1 | Enforce salesperson/manager role and company permissions in calendar, API and analytics; no disclosure of private event content. |
| CMS-14 | P1 | Mobile-friendly scheduling and calendar access; define offline conflict handling before enabling offline writes. |
| CMS-15 | P2 | Optional external calendar sync; verify native capabilities and prevent duplicate records. |
| CMS-16 | Mandatory | Update Desktop/Dock, Sidebar, Workspace, Number Cards, Dashboard Charts and Dashboard with permission-safe meeting metrics and drilldowns. |
| CMS-17 | Mandatory | Follow frappe-maintenance and feature PR governance; verify clean install, upgrade, roles, conflicts, route integration and onboarding on demo16; update user manual with actual screenshots. |

Discovery decisions: warning vs strict blocking, override authority, travel buffer, reminder defaults and external calendar scope. Existing non-sales Events must remain unaffected.
