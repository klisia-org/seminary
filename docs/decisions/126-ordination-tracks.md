# 126 — Ordination tracks on the program enrollment

**Date:** 2026-12-02
**Status:** Accepted 2026-12-02; implemented 2026-12-02
**Delivers:** SIS-FOR-04 (Yes)
**Related:** 012 (graduation requirements), 053 (partner organizations), 056 (emphasis-scoped requirements), 098 (substitutions and waivers)

## Context

Many students study for ordination in their denomination as well as for a degree. Each denomination
sets its own courses (such as polity or its own history) and steps (an endorsement, an interview, a
council). The requirement library (012) can hold the steps, and 056 can scope them to an emphasis.
But an emphasis belongs to one program and one catalog year, counts toward the degree, and shows as a
degree emphasis. Nothing records which denomination's track a student follows, and no one can list the
students on each track.

## Decision

1. **Ordination Track** (new doctype, Seminary Manager): name, `denomination` (a Partner
   Organization whose type is Denomination), `active`, description, and two tables. *Courses* lists the
   courses the track requires. *Steps* lists Graduation Requirement Items with a quantity, as on a
   catalog year. The school defines its own tracks, and one track serves every program.
2. **On the Program Enrollment.** A new table `ordination_tracks` (track, declared date, status
   Active / Completed / Dropped, dropped date) is filled by staff: Registrar, Seminary Manager or
   Program Chair. A student who changes denomination drops one track and declares another, and the
   history stays on the enrollment. *Completed* is derived when every course and step is met. Only
   *Dropped* is set by hand.
3. **Steps become requirement rows.** Declaring a track adds a Student Graduation Requirement row
   for each step. The row has a new `ordination_track` field and is not mandatory. If the program
   already requires the same item, its row serves both, so there is no duplicate (as in 056). Dropping
   a track removes its rows that aren't Fulfilled or Waived. Waivers and exceptions work as on any
   row (098).
4. **Courses.** A track course is met when the course counts as passed for this enrollment, using the
   same passed-course set the audit uses. That set already includes transfer credit and approved
   substitutions. Track courses add nothing to the degree's credits.
5. **No block by default.** The track has `blocks_graduation`, off by default. When it's on, the
   track's rows are mandatory and block the Graduation Request, and graduation candidacy also waits
   for the track's courses. A denomination-run seminary turns it on for its own track. Other tracks it
   hosts stay off.
6. **Seeing it.** The Desk and portal audits show an *Ordination* section under the degree
   requirements, listing courses and steps with their status. A new script report, **Ordination
   Tracks**, lists each declaration with its program, denomination, status, courses met (x of y) and
   steps met (x of y). It filters by track, denomination and program.

Not doing now: declaration by students in the portal (some schools or denominations may have special entrance requirements), and ordination tracks on transcripts or
diplomas.

## Alternatives considered

- **Emphases (056).** They work today, but a school would rebuild each track for every program and
  catalog year, and the track would count toward the degree and show as a degree emphasis.
- **On Person.** Rejected by the owner. Denominations change, and each enrollment keeps the track it
  studied under.
- **One blocking switch in Seminary Settings.** A denomination-run school still hosts students of
  other denominations, whose tracks it shouldn't enforce.

## Consequences

- Schools define each denomination's requirements once and see who is on each track, with their
  progress.
- Ordination steps sit beside degree requirements but don't hold up a degree unless the school
  chooses.
- A track change made after enrollment adds or removes rows on the spot. Rows already fulfilled stay,
  so evidence isn't lost when a student returns to an earlier track.
- An item shared between the program and a track has one row. Waiving it waives it for both.
