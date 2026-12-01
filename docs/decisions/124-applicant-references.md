# 124 — Applicant references

**Date:** 2026-11-30
**Status:** Accepted 2026-11-30; implemented 2026-11-30
**Delivers:** SIS-ADM-03 (Yes)
**Related:** 091 (agreements and documents), 111 (application questions), 112 (applicant review),
121 (message notices)

## Context

Seminaries ask for a pastoral or church reference with most applications. Under 111, the
applicant types each referee's name, relation, phone and email into the *References* table, and
nothing more happens. Staff email the referee by hand, and the letter comes back outside the
system. Reviewers can't see it, and 112 can send an application to review before it arrives.
Referees are pastors and church leaders who will not create an account. 091 delivered the
documents half of SIS-ADM-03. This ADR delivers the references half.

## Decision

1. **Reference Request** is one record per referee on an application. It holds the applicant,
   the referee's name, relation and email (copied from the 111 row), a status (*Requested*,
   *Received*, *Declined*, *Expired*, *Waived* by staff, *Cancelled*), requested on, last sent,
   received on, the answers, a letter (typed, or a private file), and the applicant's waiver
   (§5). The 111 row gains a read-only `reference_request` link to the current request.
2. **Sent on submit.** When an application is submitted, each reference row with an email gets a
   Reference Request, and the referee gets a message through `comms.send` with a link. A row
   without an email is created as *Requested*, and the Registrars get a ToDo.
3. **Link, no account.** The link opens `/reference/<token>`. The token is the request name and a
   random secret, and only hashes of secrets are stored. The last three links sent stay valid,
   so a reminder doesn't break the first email. All of them stop when the request is received,
   declined or expired, or when staff send it again. The page shows the applicant's name and
   program, the waiver, the program's reference questions, a letter box and upload (10 MB), and
   *Decline*. The referee confirms "I am <name>" before submitting. Submit time and IP are kept.
   Answers can't be changed after submit. Submitting is rate limited by token.
4. **Questions reuse the 111 pool.** `Program.reference_questions` links Application Questions,
   with *Required* and *Order*, but not Table sections. A program with none asks only for a
   letter. Install seeds a short pastoral reference set (how long known, in what role, character,
   ministry, recommendation) and links it to programs that require references.
5. **Waiver.** Each reference row has *I waive my right to read this reference*, defaulting from
   Seminary Settings. The referee sees whether it was waived. The applicant's status page shows
   each request's status, never its content. A student who did not waive can ask the registrar
   for it.
6. **Reminders and expiry.** A daily job reminds referees after `reference_reminder_days` (default
   7), twice at most, and expires a request after `reference_expiry_days` (default 30). A
   withdrawn or decided application stops asking. The applicant's status page can correct a
   referee's email, which sends a new link, or replace a referee. An open request that is
   replaced is *Cancelled*. A declined or expired one keeps its status for the record. Either
   way, the old referee leaves the applicant's page.
7. **Counts toward completeness.** `Program.references_required` (default 1 when the *References*
   section is required) sets how many must be *Received* or *Waived*. 112 §2 treats the
   application as complete only when that many are in. A Registrar can *Record Received* with a
   file or a note for a reference that came by post or email, or *Waive* a request with a reason.
8. **Reviewers read them.** The 112 Application Review shows the references beside the answers.
   Reference Requests are readable by the application's reviewers, the program director, the
   admissions unit's chair, Registrars and Seminary Managers only.

## Consequences

- References reach reviewers inside the system, and an application waits for them.
- Referees need only an email address. A referee without email is handled by staff (§7).
- References stay on the applicant, as 111 §6 decided. They aren't copied to the Student or
  the Person.
- A school that wants a different reference form per program does it with the question links.
- References aren't reused by a later application (118). The applicant asks again.
- Applications from before 124 have no requests, so they aren't held for references.
- The emailed link is in the Communication Log, which staff can read, as with Recommendation
  Letter.

**Rejected:**
- A Frappe Web Form for guests. It can't bind a submission to one referee or one application.
- Storing the letter as a Person Document (091). The applicant can read their own documents,
  which breaks the waiver.
- Asking referees to sign up. Pastors won't, and the reference would stall.
- Reusing Recommendation Letter. It belongs to a Student and an enrollment, and runs a staff
  workflow. Its token pattern is reused.
