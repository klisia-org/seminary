# 048 — Donor ↔ Person soft cross-app link

**Date:** 2026-06-12
**Status:** Accepted 2026-06-12; implemented 2026-06-12 (4679c45c)

## Context

Donors live in a separate giving app (its `Donor` doctype), sharing
the bench (and the `portal-shell`) with Seminary but deliberately installable on
its own. ADR 042 envisioned donors as Persons directly, but where both apps run
the same human is often a `Donor` *and* a Person (alumnus, member). We want them
linked — without making the giving app depend on Seminary, and without breaking a
giving-only install. So a native `Person.donor` Link is out: it would
fail to migrate whenever `Donor` is absent.

## Decision

Keep the dependency one-directional and optional, owned entirely by Seminary.
The **canonical FK is `Donor.person`** — a Custom Field created programmatically
in `setup_donor_person_field()` (run from `after_migrate`) **only when the
`Donor` doctype exists**, re-checked every migrate so installing the giving app
later still wires it. A read-only `Person.donor` reverse mirror is kept in sync
by `seminary.seminary.integrations.giving` via `doc_events` on `"Donor"` — a
hook on a missing doctype never fires, so the code is inert without
the giving app, and the giving app never imports Seminary. No fixtures (can't be
conditional; would clobber). Mirrors the Customer↔Person pattern (ADR 042).
Backfill patch links existing Donors by shared Customer, then User/email
(unambiguous matches only; never creates a Person), reporting the rest.

## Consequences

Easier: one human, one identity across both apps; Seminary Person views surface
the linked Donor; either app installs alone. Harder: the link is Seminary's
responsibility, so the giving app's UI shows `Donor.person` only post-migrate. Open:
whether a future bridge app should own this if a third consumer appears.

## Found in implementation

- **2026-12-03: the giving app may own `Donor.person`.** A giving app that requires Seminary ships
  `person` as a standard field on its Donor. `setup_donor_person_field()` then creates no Custom
  Field, and creates one only when the Donor has no standard `person`. The `Person.donor` mirror,
  its `doc_events` and the backfill are unchanged.
