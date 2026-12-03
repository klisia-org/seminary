# Degree Audit, Exceptions and Advisors

The degree audit shows where a student stands against their program. Substitutions and waivers
change what counts toward it, and an academic advisor follows the student through it.

## The degree audit

Students open their audit from the portal (**Program Audit**). Staff open it from the Program
Enrollment with **Program Audit** or **View Full Audit**. Both show the same thing:

- **The catalog.** The audit opens with the program and the student's catalog year, and the
  disclaimer names the catalog and any declared emphases. A student is held to the catalog their
  enrollment was bound to when it was submitted; adding a catalog later for an earlier term moves
  no one.
- **What still blocks graduation.** One banner lists every unmet condition. The student is
  eligible only when the list is empty.
- **Credits or terms**, with how many of the earned credits are transfer credits.
- **Program and track requirements.** A requirement met by transfer credit is marked
  **Transfer**, with the partner school, its course code and the term.
- **Leveling.** Each leveling course and placement exam, with its status. A required leveling
  course not yet passed blocks graduation.
- **Limits.** Each limit the program sets: the current GPA against the catalog's minimum (this
  one blocks), transfer credits used against the cap, and the graduate-by date, amber in the last
  term before it and red once it has passed.
- **Other courses.** Passed and in-progress courses that aren't program or track requirements,
  with their credits; these make up the electives. Leveling courses here are marked *Doesn't
  count toward the degree*.
- **Graduation requirements** that aren't courses.

Registration follows the catalog too. The portal offers a student an open section when its course
is in their catalog or in the program as it is now, so a course later dropped from the program
stays open to students whose catalog has it.

## Substitutions and waivers

A **Requirement Exception** records one change to what a student must do, with who asked and who
decided:

- **Substitution.** A required course counts as done once another course is passed, including
  one that arrives as transfer credit. You can approve it ahead of time; until the substitute is
  passed, the audit shows the requirement as to be satisfied by it. A substitute can stand in for
  only one requirement, and can't itself be a required course of the program or the student's
  emphases.
- **Course Waiver.** A required course counts as done with nothing in its place.
- **Requirement Waiver.** A graduation requirement that isn't a course is waived.

Credits don't move. A substitute's credits count as its own, and the program's credit total
still has to be reached; the decision dialog warns when the substitute carries fewer credits.

**Who asks and who decides.** The student asks from their audit with **Request substitution or
waiver** on a requirement not yet met, and their mentor can ask for them; both give a reason and
may attach a document. A registrar or Seminary Manager decides for any program, and a Program
Chair for the programs they direct, with **Approve** or **Deny** and a decision note. When a
registrar or Seminary Manager creates the exception themselves, saving records it as approved by
them, so the quick path still leaves a record. The requester can **Withdraw** a request still
open, and a registrar can **Revoke** an approved one with a note. Requesters and registrars are
emailed on each request and decision.

The audit shows met requirements as *Satisfied by …* or *Waived*, with the reason. The transcript
doesn't change: it shows the courses taken, not how they were counted. If a requirement later
stops applying (after a curriculum change or a new emphasis), its exception shows on the **Orphan
Graduation Requirements** report instead of disappearing.

## Academic advisors

An academic advisor looks after one student's whole program. A mentor, by contrast, looks after
a cohort.

**Setting it up.** Give the **Academic Advisor** capability to faculty through their membership
in the program's academic unit, with a **Max Students** limit (see
[Academic Units](academic-units.md)). When a Program Enrollment is submitted with no advisor, one
is picked from that unit's faculty who have room. If nobody has room, the field stays blank and
the **Academic Unit Faculty Audit** counts the students left without one.

- You can always set **Academic Advisor** on the enrollment by hand; someone outside the unit is
  kept but not counted against anyone's limit.
- Changing the advisor gives the old one's place back, and so does the student graduating,
  withdrawing, being dismissed or transferring. A leave of absence keeps the advisor.
- Existing students get advisors only when you use **Actions → Assign Advisors** on the program,
  since some schools advise by hand.

**What advisors see.** Advisors get a **My Advisees** list on their Faculty Worklist: each
student's program, term, credits, GPA and standing, active holds, and current courses with the
grade so far and attendance alerts. A row opens the student's degree audit, read-only. Advisors
get no Desk access to the enrollment.

**What students see.** Students see their advisor, with a link to message them, on their Program
Audit and on **My Schedule**, which shows the next two weeks of class meetings and due dates.
