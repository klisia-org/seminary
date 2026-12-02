# 127 — Academic advisors and the student schedule

**Date:** 2026-12-02
**Status:** Accepted 2026-12-02; implemented 2026-12-02
**Delivers:** SIS-POR-01 (Yes), SIS-POR-02 (Yes)
**Related:** 059 (faculty capabilities), 067 (cohort mentors), 082 (due dates), 097 (course discussions), 117 (degree audit), 125 (academic standing)

## Context

Faculty advise theses, culminating projects and internships, and cohort mentors look after groups.
No one is a student's academic advisor for the whole program. So no faculty member can list "my
advisees" with their audit, standing and holds. 125 says advisors see at-risk students mid-term,
but there is no advisor to see them. Students have the opposite gap: each section's meeting times
show only while enrolling and on that course's calendar. No single page lists the student's week.

## Decision

1. **A new capability.** `Faculty Capability.routes_to` gains *Academic Advisor*, with capacity on.
   The install hook seeds it on every migrate. Schools give it to faculty through unit memberships
   (059 §2) of the program's unit, which is its Program Committee, with a `max_students` cap like
   thesis advising.
2. **On the Program Enrollment.** New field `academic_advisor` (Link to Instructor). The enrollment
   already tracks changes, so the history stays on it. It is separate from `mentors` (067). A mentor
   looks after a cohort, and an advisor looks after one student's program. A hidden `advisor_unit`
   records which unit's place was counted. It is set when a place is claimed and cleared when the
   place is given back, so a release runs once and against the right unit.
3. **Assigned from the 059 pool.** When an enrollment is submitted and the field is blank,
   `claim_capability(program.academic_unit, "Academic Advisor")` fills it. Manual entry always wins.
   An advisor outside the pool is kept but not counted. Changing the advisor releases the old place.
   A terminal status (Graduated, Withdrawn, Dismissed, Transferred) or cancelling the enrollment
   releases it too, in the status spine, since `db_set` skips the save hooks. A leave of absence
   keeps the advisor. Imported history never claims. If no one in the unit has room, the field
   stays blank, and the 059 faculty audit counts the students left without one. It counts them only
   for a unit that has an advisor wired, since a school that doesn't use the pool has nothing to fix.
4. **No silent backfill.** Existing enrollments get advisors only when staff press *Assign Advisors*
   (Program, Actions menu). Some schools advise by hand or with outside faculty.
5. **My Advisees.** The faculty worklist gets a tab for anyone who holds the capability or was set
   as an advisor by hand. Each row shows the advisee's program, term, credits, GPA, standing and
   standing flag (125), active holds and current courses with the grade so far and attendance alerts.
   A row opens the student's degree audit (117) read-only (`/program-audit?enrollment=`). The audit
   endpoint lets the advisor on that enrollment through. Staff with full access (059 §5) see every
   advisor's list. Advisors get no Desk access to the enrollment.
6. **Students see their advisor** with a message link (097) on the program audit and on My Schedule.
   Messaging rules gain the audience *Academic Advisor*. New installs seed `Student → Academic
   Advisor`. A patch adds it on sites where students already reach their course instructors.
7. **My Schedule.** A new student page `/schedule` shows two weeks of class meetings and due dates
   for the student's sections, as a week view and a list. Meetings come from `Course Schedule
   Meeting Dates` for every section the student is on the roster of, with room, or the join link
   for an online meeting. Due dates come only from published sections. Each is the student's own,
   from `deadlines.effective()`, so an extension (082) moves it. Work turned in and excused work
   are marked, and a click opens the course.
8. **Own sections only.** A test confirms that the roster, students, gradebook, meeting-dates,
   attendance-standings and mark-attendance endpoints refuse an instructor who doesn't teach the
   section. All six already did, so none needed a fix.

## Consequences

- Every active student can have one named advisor, drawn from a capped pool the school already
  maintains, and the advisor's load is visible on the 059 report.
- 125's at-risk students reach a person while the term is open.
- Students see their week in one place instead of course by course.
- One more claim to keep in step. The release lives in the status spine, so a status change that
  skips the form still gives the place back.
- Advisor approval of registration is out of scope. It needs its own decision on holds and
  deadlines.
