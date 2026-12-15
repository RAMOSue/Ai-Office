---
name: client-profile
description: Loads one client's rules, claims and files for a job, and no other client's. Use first in every job, before any brief, idea or check, and whenever the client changes or isn't clear.
---

# Client profile
Updated: 2026-12-08. Review by: 2027-06-08.

## Rules
1. Get the client id from `client:` in the job's `brief.yaml`. No job yet: take it from Runard's request.
2. Read only `clients/<that id>/`. Never open, list or search another client's folder, jobs or projects, not even for an example.
3. Don't search all of `clients/`, `jobs/` or `projects/`. Search inside this client's folder.
4. No folder, or not sure which client? Stop and ask Runard. Never borrow another client's rules.
5. Start with `profile.md` and `claims.md`. Then open only what the task needs, such as product, customer, production, lessons or `rules.json`. For lessons run `python agent.py lessons for <id>`: this client's approved lessons and the approved general ones, never another client's.
6. Use a client's own skill only when its name is this job's client. The same goes for installed plugins made for one client.
7. When rules conflict, follow the order in `CLAUDE.md`, and say what was overridden.
8. Tell Runard what is missing from the profile: regulated or not, approver, never-list, offers, safe area.
9. Offers and prices need a recent check date. Recheck them before use.
10. Client rules stay in the client's folder. Change them only with Runard's OK.

## QA checks this adds
- [ ] The client id matches `brief.yaml`
- [ ] No file, name, product, rule or claim from another client
- [ ] The client's must-always and never lists are followed
- [ ] Offers have a recent check date
- [ ] Overrides are written in `JOB.md`

## Sources
- House rules from the earlier agent team, general parts only (`docs/redesign.md`, 8 Dec 2026).
