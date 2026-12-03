# Scholarships

Seminaries fund students from donations, endowments, and staff-tuition benefits,
and they need that generosity to be **traceable** — every dollar forgiven should
be tied to a named fund, stay within a budget, and be reviewable each term. The
**Scholarships** module separates the *policy* (a reusable scholarship you
offer) from the *grant* (one student's award on one enrollment), computes the
discount at billing time rather than baking it into payer splits, and keeps a
running check that recipients still meet the conditions they were given the money
under.

## Overview

There are **two layers**, much like graduation requirements:

```
Scholarships         — the template: type, program, discounts per fee,
   (the policy)         funding, granting & retention criteria
        │  grant to a student's enrollment
        ▼
Scholarship Award    — one student's award on one Program Enrollment, with a
   (the grant)          snapshot of the terms and its own approval lifecycle
        │  at invoice time
        ▼
Discount on the student's own invoices
```

- A **Scholarship** is the reusable offer — "Merit Award for the MDiv, 50% off
  tuition, funded from the Scholarship Fund." You define it once.
- A **Scholarship Award** grants that offer to one student's enrollment. It
  **snapshots** the discount terms at the moment of granting, so later edits to
  the template never silently change awards already given.
- The discount is **computed when invoices are raised**, not stored on payer
  rows. The student keeps 100% of their own share, and their invoice shows the
  forgiven portion as a discount.

## The scholarship template

Create a **Scholarship** for each distinct offer. Its fields fall into four
groups:

- **Identity** — a name, a **Type** (Merit, Need, Work-Study, Staff, or Other),
  and the **Program** it applies to. **Active** controls whether it can be
  granted at all; **Show on Portal** lets students see and apply for it
  themselves.
- **Discounts per fee** — one row per fee category, each either a **Percent** of
  that fee or a **Flat** amount. This is what determines how much is forgiven.
- **Funding** — the **Cost Center** the forgiveness is booked against, and
  **Budget Slots**, the maximum number of awards that may be active at once.
- **Granting criteria** — the **minimum GPA** and **minimum total credits** a
  student must have to qualify, plus free-text **requirements / notes**.
- **Retention criteria** — the **minimum credits per term** and **minimum GPA to
  retain** the award once granted (see [Retention review](#retention-review)).

## The scholarship award

A **Scholarship Award** is one grant to one **Program Enrollment**. When you
pick the scholarship, its discount rows are copied onto the award's **Award
Terms** — this snapshot is what billing reads, so the award is insulated from
later template changes. The award also carries an **effective window**
(*Effective From* / *Effective To*); the discount only applies while today falls
inside it.

**One award per enrollment.** While an award for an enrollment is active or still
in progress, you cannot create a second one for the same enrollment — only a
rejected or ended award frees the slot.

### The approval lifecycle

Awards move through a workflow:

```
Draft ──Submit──► Submitted ──Send for Review──► Under Review
  │                   │  └──Approve──► Active        │
  │                   └──Reject──► Rejected          ├──Approve──► Active
  └──Grant Directly──► Active                        └──Reject──► Rejected

Active ──Suspend──► Suspended ──Reactivate──► Active
Active / Suspended ──End──► Ended
```

- **Students** can **Submit** a request (from the portal); **Registrars** drive
  every approval step.
- A registrar can skip the queue with **Grant Directly** (Draft → Active).
- An award only ever bills while it is **Active** and inside its effective
  window. **Suspended**, **Ended**, and **Rejected** awards never discount an
  invoice.

## How the discount reaches the invoice

Which invoices a scholarship discounts depends on the billing app your school
uses. With the ERPNext billing integration it discounts three kinds: **course
enrollment** invoices, **program enrollment** invoices, and **culminating project
extension** invoices. Fees charged on other events (a new term or year, monthly
fees, application, graduation, transcript and incomplete-extension fees,
readmission) are not discounted, even when the scholarship lists their fee
category.

When one of those invoices is raised, the system looks for the enrollment's
single **Active** award (within its window). For each fee on the invoice it then
applies the matching Award Term:

- **Percent** — that percentage of the student's share of the fee.
- **Flat** — the fixed amount, **capped across the term** so several course
  invoices in one term never forgive more than the flat value once.

The forgiven amount is never more than the student actually owes, and only the
student's own share is discounted, never a church's or sponsor's. The student's
invoice carries the discount, so they owe the reduced amount. With the ERPNext
billing integration, a second, fully-discounted invoice for the forgiven amount
goes to the scholarship customer, booked to the fund's cost center, so the fund's
use can be reported; it is never collected.

## Budget and availability

Funding is governed by the cost center and **Budget Slots**:

- Set an **ERPNext Budget** against the scholarship's cost center for the fiscal
  year to cap total forgiveness. No budget configured means unlimited.
- **Budget Slots** caps how many awards can be active at once.
- A scholarship is "open" only while it has budget and slots left — this is what
  gates whether students may apply for it on the portal.

## Portal applications

If the global **Seminary Settings → allow portal scholarships** toggle is on
*and* a scholarship's **Show on Portal** is ticked, an eligible student sees it
on the portal and can apply with a short comment. A student may apply only when
they have an active enrollment in the scholarship's program, the scholarship is
still open, and they don't already hold or await an award on that enrollment.
Applying creates a **Submitted** award for a registrar to review.

## Retention review

Scholarships usually come with strings attached, and the system checks them for
you. A **daily review** compares each active award against its template's
retention criteria (minimum credits per term, minimum GPA to retain). Awards
that fall short are marked **At Risk**, the reason is written on the award, and
the registrars are notified, so a human decides whether to suspend or continue
the award. Nothing is suspended automatically. Once the student meets the
criteria again, the review sets the award back to **OK**. A registrar may set
**Under Review** by hand; the review leaves that status alone.

Credits per term means the credits the student is **enrolled in** while
the term is open. Once all the term's grades are sent, it means the
credits they **earned**, so a failed or dropped course counts against
the minimum. The GPA and credit figures are the same ones the program
uses for academic standing (see [Grading](grading.md#academic-standing)).

## Reports

- **Scholarship Budget vs Given** — how much of each fund's budget has been
  committed this fiscal year.
- **Students at Scholarship Risk** — recipients currently failing their
  retention criteria.
- **Active Scholarships** lists — who currently holds what.

## Day-to-day for staff

| Task | Where |
| --- | --- |
| Offer a new scholarship | New **Scholarship** (template) with its discounts and funding |
| Let students apply themselves | Tick **Show on Portal** + Seminary Settings → allow portal scholarships |
| Grant an award directly | New **Scholarship Award** → **Grant Directly** |
| Review a student request | Open the **Submitted** award → Approve / Send for Review / Reject |
| Pause an award | **Suspend** it (it stops discounting immediately) |
| Close out an award | **End** it |
| Check a fund's remaining budget | **Scholarship Budget vs Given** report |
| Find recipients who slipped | **Students at Scholarship Risk** report |

## Related

- [Enrollment](enrollment.md) — how tuition is billed, where the discount lands.
- [Programs](program.md) — scholarships are scoped to a program and its fees.
- [Initial Setup](../getting-started/initial-setup.html#_8-fee-category) — the
  Fee Categories a scholarship discounts.
- [User Roles](../administration/user-roles.md) — who may grant and approve
  awards.
